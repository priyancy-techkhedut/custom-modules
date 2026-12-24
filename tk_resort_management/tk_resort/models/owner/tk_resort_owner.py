# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Owners (L5): villas, apartments or rooms that belong to someone else and that the resort rents out.

A contract ties an owner to units with a scheme:
* revenue share: the owner gets a percentage of the room revenue of their units (after commissions);
* rental pool: the units share one pot (the room revenue of every unit of the pool); each unit gets its part by
  its points times the nights it was available (not used by its owner, not out of order);
* fixed rent: a monthly amount, whatever the bookings.
A guaranteed minimum can top up a share or a pool. Owners stay in their units as reservations at no price (they
count against the nights the contract allows a year), and the expenses of their units (a repair charged to the
owner, utilities) come off their statement."""
from datetime import date, timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

SCHEMES = [('share', 'Revenue Share'), ('pool', 'Rental Pool'), ('fixed', 'Fixed Rent')]


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_is_owner = fields.Boolean(string='Unit Owner', index=True, copy=False)
    tk_owner_contract_ids = fields.One2many('tk.resort.owner.contract', 'owner_id', string='Owner Contracts')


class TkResortUnit(models.Model):
    _inherit = 'tk.resort.unit'

    tk_pool_points = fields.Float(string='Pool Points', default=1.0, digits=(16, 2),
                                  help="Weight of the unit in a rental pool: a villa worth twice a room has 2.")
    tk_owner_contract_id = fields.Many2one('tk.resort.owner.contract', compute='_compute_tk_owner_contract_id',
                                           string='Owner Contract')

    def _compute_tk_owner_contract_id(self):
        contracts = self.env['tk.resort.owner.contract'].search([('state', '=', 'active'),
                                                                 ('unit_ids', 'in', self.ids)])
        for unit in self:
            unit.tk_owner_contract_id = contracts.filtered(lambda c: unit in c.unit_ids)[:1]


class TkResortRentalPool(models.Model):
    _name = 'tk.resort.rental.pool'
    _description = 'Rental Pool'
    _inherit = ['mail.thread']
    _order = 'property_id, name'

    name = fields.Char(required=True, tracking=True)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', required=True, index=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    owner_percent = fields.Float(string="Owners' Share (%)", default=60.0, tracking=True,
                                 help="Of the pool's room revenue (after commissions): what goes to the owners; the "
                                      "resort keeps the rest.")
    deduct_commission = fields.Boolean(string='Commissions Come Off First', default=True,
                                       help="Agent and channel commissions are taken from the revenue before it is "
                                            "shared.")
    contract_ids = fields.One2many('tk.resort.owner.contract', 'pool_id', string='Contracts')
    unit_count = fields.Integer(compute='_compute_unit_count')

    _percent = models.Constraint('CHECK(owner_percent >= 0 AND owner_percent <= 100)',
                                 "The owners' share is between 0 and 100%.")

    @api.depends('contract_ids.unit_ids', 'contract_ids.state')
    def _compute_unit_count(self):
        for pool in self:
            pool.unit_count = len(pool.contract_ids.filtered(lambda c: c.state == 'active').unit_ids)


class TkResortOwnerContract(models.Model):
    _name = 'tk.resort.owner.contract'
    _description = 'Owner Contract'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'state, date_start desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Reference', required=True, readonly=True, copy=False, default='/')
    owner_id = fields.Many2one('res.partner', string='Owner', required=True, index=True, tracking=True,
                               domain=[('tk_is_owner', '=', True)])
    property_id = fields.Many2one('tk.resort.property', required=True, index=True, tracking=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    unit_ids = fields.Many2many('tk.resort.unit', 'tk_resort_owner_contract_unit_rel', 'contract_id', 'unit_id',
                                string='Units', domain="[('property_id', '=', property_id), ('parent_id', '=', False)]",
                                tracking=True)
    scheme = fields.Selection(SCHEMES, required=True, default='share', tracking=True)
    owner_percent = fields.Float(string="Owner's Share (%)", default=60.0, tracking=True,
                                 help="Of the room revenue of the units (after commissions).")
    deduct_commission = fields.Boolean(string='Commissions Come Off First', default=True)
    pool_id = fields.Many2one('tk.resort.rental.pool', string='Rental Pool', index='btree_not_null', tracking=True,
                              domain="[('property_id', '=', property_id)]")
    fixed_amount = fields.Monetary(string='Monthly Rent', tracking=True)
    minimum_amount = fields.Monetary(string='Guaranteed per Month', tracking=True,
                                     help="The owner gets at least this each month (before expenses).")
    owner_nights = fields.Integer(string='Owner Nights per Year', default=30, tracking=True,
                                  help="Nights the owner may stay in their units each calendar year. 0: no limit.")
    date_start = fields.Date(string='Start', required=True, default=fields.Date.context_today, tracking=True)
    date_end = fields.Date(string='End', tracking=True)
    state = fields.Selection([('draft', 'Draft'), ('active', 'Running'), ('ended', 'Ended')], default='draft',
                             required=True, tracking=True, index=True)
    note = fields.Html(string='Terms')
    statement_ids = fields.One2many('tk.resort.owner.statement', 'contract_id', string='Statements')
    expense_ids = fields.One2many('tk.resort.owner.expense', 'contract_id', string='Expenses')
    statement_count = fields.Integer(compute='_compute_counts')
    owner_stay_count = fields.Integer(compute='_compute_counts')
    owner_nights_used = fields.Integer(compute='_compute_counts', string='Owner Nights This Year')

    _percent = models.Constraint('CHECK(owner_percent >= 0 AND owner_percent <= 100)',
                                 "The owner's share is between 0 and 100%.")
    _dates = models.Constraint('CHECK(date_end IS NULL OR date_end >= date_start)', "The contract ends before it starts.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('tk.resort.owner.contract') or '/'
        contracts = super().create(vals_list)
        contracts.owner_id.filtered(lambda p: not p.tk_is_owner).tk_is_owner = True
        return contracts

    def _compute_counts(self):
        Reservation = self.env['tk.resort.reservation']
        for contract in self:
            stays = Reservation.search([('tk_owner_contract_id', '=', contract.id)]) if contract.id else Reservation
            contract.statement_count = len(contract.sudo().statement_ids)
            contract.owner_stay_count = len(stays)
            contract.owner_nights_used = contract._tk_owner_nights_used(fields.Date.context_today(self).year)

    @api.constrains('scheme', 'pool_id', 'unit_ids', 'property_id', 'state', 'date_start', 'date_end')
    def _check_contract(self):
        for contract in self:
            if contract.scheme == 'pool' and not contract.pool_id:
                raise ValidationError(self.env._("%(contract)s: choose the rental pool.", contract=contract.name))
            if contract.pool_id and contract.pool_id.property_id != contract.property_id:
                raise ValidationError(self.env._("The pool belongs to another property."))
            if contract.unit_ids.filtered(lambda u: u.property_id != contract.property_id):
                raise ValidationError(self.env._("Every unit of %(contract)s must be at %(property)s.",
                                                 contract=contract.name, property=contract.property_id.name))
            if contract.state != 'active':
                continue
            others = self.search([('id', '!=', contract.id), ('state', '=', 'active'),
                                  ('unit_ids', 'in', contract.unit_ids.ids)])
            for other in others:
                if contract._tk_overlaps(other.date_start, other.date_end):
                    units = (contract.unit_ids & other.unit_ids).mapped('name')
                    raise ValidationError(self.env._("%(units)s already belong to %(other)s for these dates.",
                                                     units=', '.join(units), other=other.name))

    def _tk_overlaps(self, start, end):
        self.ensure_one()
        return (not self.date_end or not start or start <= self.date_end) and (not end or self.date_start <= end)

    def action_activate(self):
        for contract in self:
            if not contract.unit_ids:
                raise UserError(self.env._("Add the owner's units first."))
        self.write({'state': 'active'})
        return True

    def action_end(self):
        for contract in self:
            contract.write({'state': 'ended', 'date_end': contract.date_end or fields.Date.context_today(self)})
        return True

    def action_reset(self):
        self.write({'state': 'draft'})
        return True

    def action_portal_access(self):
        """Odoo's portal wizard: give the owner a login to their owner pages. The wizard is created first, as Odoo
        does (portal.wizard.action_open_wizard): its lines' Grant Access buttons need saved lines, or the web client
        says "Please save your changes first"."""
        self.ensure_one()
        wizard = self.env['portal.wizard'].with_context(active_model='res.partner',
                                                        active_ids=self.owner_id.ids).create({})
        return wizard._action_open_modal()

    def action_open_statements(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_owner_statement_action')
        action.update(domain=[('contract_id', '=', self.id)], context={'default_contract_id': self.id})
        return action

    def action_open_owner_stays(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_owner_stay_action')
        action.update(domain=[('tk_owner_contract_id', '=', self.id)])
        return action

    def _tk_active_on(self, day):
        self.ensure_one()
        return self.state in ('active', 'ended') and self.date_start <= day and (not self.date_end or day <= self.date_end)

    def _tk_all_units(self):
        """The contract's units with their keys (multi-key villas)."""
        return self.unit_ids | self.unit_ids.child_ids

    # ------------------------------------------------------------------ owner stays

    def _tk_owner_nights_used(self, year, exclude=None):
        self.ensure_one()
        if not self.id:
            return 0
        nights = self.env['tk.resort.reservation.night'].sudo().search([
            ('reservation_id.tk_owner_contract_id', '=', self.id), ('date', '>=', date(year, 1, 1)),
            ('date', '<=', date(year, 12, 31)), ('line_id.state', 'not in', ('cancelled', 'no_show')),
            ('reservation_id', 'not in', exclude.ids if exclude else [])])
        return len(nights)

    def _tk_check_owner_stay(self, unit, date_from, date_to, exclude=None):
        """An owner stay must fit the contract: its dates, the owner's units, the nights allowed a year (not counting
        `exclude`, the stay being linked)."""
        self.ensure_one()
        if self.state != 'active' or not self._tk_active_on(date_from) or not self._tk_active_on(date_to - timedelta(days=1)):
            raise UserError(self.env._("The contract does not run on these dates."))
        if unit not in self._tk_all_units():
            raise UserError(self.env._("%(unit)s is not one of the owner's units.", unit=unit.name))
        if date_to <= date_from:
            raise UserError(self.env._("The departure must be after the arrival."))
        if date_from < self.property_id.business_date:
            raise UserError(self.env._("An owner stay starts today at the earliest."))
        if self.owner_nights:
            for year in sorted({date_from.year, (date_to - timedelta(days=1)).year}):
                wanted = sum(1 for i in range((date_to - date_from).days)
                             if (date_from + timedelta(days=i)).year == year)
                used = self._tk_owner_nights_used(year, exclude=exclude)
                if used + wanted > self.owner_nights:
                    raise UserError(self.env._(
                        "%(year)s: %(used)s of %(allowed)s owner nights used, %(wanted)s more asked.",
                        year=year, used=used, allowed=self.owner_nights, wanted=wanted))

    def _tk_book_owner_stay(self, unit, date_from, date_to, adults=2, children=0, note=False):
        """A stay of the owner in one of their units, at no price, within the nights the contract allows."""
        self.ensure_one()
        self._tk_check_owner_stay(unit, date_from, date_to)
        plan = self.env['tk.resort.rate.plan']._tk_owner_plan(self.property_id)
        stay = self.env['tk.resort.reservation'].sudo().create({
            'property_id': self.property_id.id, 'partner_id': self.owner_id.id, 'rate_plan_id': plan.id,
            'tk_owner_contract_id': self.id, 'override_restrictions': True, 'guest_note': note or False,
            'line_ids': [(0, 0, {'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': date_from, 'date_to': date_to, 'adults': adults,
                                 'children': children})]})
        stay.action_confirm()
        self.message_post(body=self.env._("Owner stay %(stay)s: %(unit)s, %(start)s → %(end)s.", stay=stay.name,
                                          unit=unit.name, start=date_from, end=date_to))
        return stay


class TkResortRatePlan(models.Model):
    _inherit = 'tk.resort.rate.plan'

    tk_owner_plan = fields.Boolean(string='Owner Stays', readonly=True, copy=False,
                                   help="The plan owners stay on: no price.")

    @api.model
    def _tk_owner_plan(self, prop):
        """The property's owner-stay plan (no price), made when first needed."""
        Plan = self.sudo().with_context(active_test=False)
        plan = Plan.search([('property_id', '=', prop.id), ('tk_owner_plan', '=', True)], limit=1)
        if not plan:
            plan = Plan.create({'name': self.env._("Owner Stay"), 'code': 'OWNER', 'property_id': prop.id,
                                'tk_owner_plan': True, 'tk_internal': True, 'sequence': 999})
        missing = prop.unit_type_ids - plan.price_ids.unit_type_id
        if missing:
            plan.write({'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 0.0}) for unit_type in missing]})
        if not plan.active:
            plan.active = True
        return plan


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_owner_contract_id = fields.Many2one('tk.resort.owner.contract', string='Owner Stay Of', readonly=True,
                                           index='btree_not_null', copy=False,
                                           help="An owner staying in their own unit: no price, no revenue.")

    def action_confirm(self):
        """Booked from Reservations on the Owner Stay plan: it becomes the owner's stay under their contract (listed
        in Owners, counted in their nights), with the checks of Book an Owner Stay."""
        for reservation in self.filtered(lambda r: not r.tk_owner_contract_id
                                         and (r.rate_plan_id | r.line_ids.rate_plan_id).filtered('tk_owner_plan')):
            reservation._tk_link_owner_contract()
        return super().action_confirm()

    def _tk_link_owner_contract(self):
        self.ensure_one()
        units = self.line_ids.unit_id
        if not self.line_ids or len(units) != len(self.line_ids):
            raise UserError(self.env._("An owner stay is in the owner's own unit: choose it on each line of %(stay)s.",
                                       stay=self.name))
        owners = self.partner_id | self.partner_id.commercial_partner_id
        contracts = self.env['tk.resort.owner.contract'].sudo().search([
            ('owner_id', 'in', owners.ids), ('property_id', '=', self.property_id.id), ('state', '=', 'active')])
        contract = contracts.filtered(lambda c: units <= c._tk_all_units())[:1]
        if not contract:
            raise UserError(self.env._(
                "The Owner Stay plan is for an owner in their own units: %(guest)s has no running contract for "
                "%(units)s. Book it from the owner's contract (Book an Owner Stay), or choose another rate plan.",
                guest=self.partner_id.name, units=', '.join(units.mapped('name'))))
        for line in self.line_ids:
            contract._tk_check_owner_stay(line.unit_id, line.date_from, line.date_to, exclude=self)
        self.tk_owner_contract_id = contract
        contract.message_post(body=self.env._("Owner stay %(stay)s booked from Reservations.", stay=self.name))


class TkResortOwnerExpense(models.Model):
    _name = 'tk.resort.owner.expense'
    _description = "Owner's Expense"
    _order = 'date desc, id desc'

    contract_id = fields.Many2one('tk.resort.owner.contract', required=True, index=True, ondelete='cascade')
    owner_id = fields.Many2one(related='contract_id.owner_id', store=True)
    property_id = fields.Many2one(related='contract_id.property_id', store=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True)
    currency_id = fields.Many2one(related='contract_id.currency_id')
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', domain="[('id', 'in', allowed_unit_ids)]")
    allowed_unit_ids = fields.Many2many(related='contract_id.unit_ids')
    date = fields.Date(required=True, default=fields.Date.context_today)
    name = fields.Char(string='Description', required=True)
    amount = fields.Monetary(required=True)
    maintenance_request_id = fields.Many2one('maintenance.request', string='Repair', readonly=True,
                                             index='btree_not_null')
    statement_id = fields.Many2one('tk.resort.owner.statement', string='On Statement', readonly=True,
                                   index='btree_not_null', ondelete='set null')

    _positive = models.Constraint('CHECK(amount > 0)', 'An expense is more than nothing.')

    @api.constrains('date', 'contract_id')
    def _check_date_in_contract(self):
        """An owner pays for what happened while the contract ran: not before it started, not after it ended."""
        for expense in self:
            contract = expense.contract_id
            if contract.date_start and expense.date < contract.date_start:
                raise ValidationError(self.env._(
                    "%(expense)s is dated %(date)s, before the contract %(contract)s starts (%(start)s).",
                    expense=expense.name, date=expense.date, contract=contract.name, start=contract.date_start))
            if contract.date_end and expense.date > contract.date_end:
                raise ValidationError(self.env._(
                    "%(expense)s is dated %(date)s, after the contract %(contract)s ends (%(end)s).",
                    expense=expense.name, date=expense.date, contract=contract.name, end=contract.date_end))

    def unlink(self):
        if self.filtered('statement_id'):
            raise UserError(self.env._("This expense is on a statement: reset the statement to draft first."))
        return super().unlink()


class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'

    tk_owner_charge = fields.Monetary(string="Charge to the Owner", currency_field='tk_owner_currency_id',
                                      help="What the owner of the unit pays for this repair: on their next "
                                           "statement once the repair is done.")
    tk_owner_currency_id = fields.Many2one(related='tk_property_id.currency_id', string='Owner Currency')
    tk_owner_expense_id = fields.Many2one('tk.resort.owner.expense', string="Owner's Expense", readonly=True,
                                          copy=False)
