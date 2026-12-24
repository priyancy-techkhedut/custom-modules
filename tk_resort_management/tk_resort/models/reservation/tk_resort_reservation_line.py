# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .tk_resort_reservation import BLOCKING_STATES

# a change of these moves availability
LEDGER_FIELDS = {'unit_type_id', 'unit_id', 'date_from', 'date_to', 'block_id', 'tk_released_on'}
# a change of these changes the price and must still be sellable
PRICE_FIELDS = {'unit_type_id', 'rate_plan_id', 'date_from', 'date_to', 'adults', 'children'}


class TkResortReservationLine(models.Model):
    _name = 'tk.resort.reservation.line'
    _description = 'Reserved Unit'
    _order = 'reservation_id, sequence, date_from, id'
    _check_company_auto = True

    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    property_id = fields.Many2one(related='reservation_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='reservation_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='reservation_id.currency_id')
    partner_id = fields.Many2one(related='reservation_id.partner_id')
    state = fields.Selection(related='reservation_id.state', store=True, index=True)
    tk_blocking = fields.Boolean(compute='_compute_tk_blocking', store=True, index=True,
                                 help="Takes units from the availability (holds, confirmed and in-house stays).")
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', required=True, index=True,
                                   ondelete='restrict', check_company=True,
                                   domain="[('property_id', '=', property_id)]")
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', index=True, ondelete='restrict', check_company=True,
                              domain="[('unit_type_id', '=', unit_type_id)]",
                              help="Leave empty to assign a unit later; the type's availability is taken now.")
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Rate Plan', required=True, ondelete='restrict',
                                   check_company=True, domain="[('property_id', '=', property_id)]")
    date_from = fields.Date(string='Arrival', required=True, index=True)
    date_to = fields.Date(string='Departure', required=True, index=True)
    nights = fields.Integer(compute='_compute_nights', store=True)
    adults = fields.Integer(default=2, required=True)
    children = fields.Integer(default=0, required=True)
    block_id = fields.Many2one('tk.resort.group.block', string='Group Block', index=True, ondelete='set null',
                               readonly=True, help="The group block this unit is picked up from.")
    free_unit_ids = fields.Many2many('tk.resort.unit', compute='_compute_free_unit_ids', string='Free Units',
                                     help="Units of the type free for the line's dates (its own unit included).")
    tk_released_on = fields.Date(
        string='Unit Free From', readonly=True, copy=False,
        help="Checked out on this business date: from this night on, the unit can be sold again (a guest leaving on "
             "the day they arrived still pays a night, but the room is free).")
    night_ids = fields.One2many('tk.resort.reservation.night', 'line_id', string='Night Prices')
    amount_room = fields.Monetary(string='Accommodation', compute='_compute_amount_room', store=True)
    tourist_tax_amount = fields.Monetary(string='Tourist Tax', readonly=True)
    amount_total = fields.Monetary(string='Total', compute='_compute_amount_room', store=True)

    _sql_constraints = [
        ('guests', 'CHECK(adults >= 0 AND children >= 0)', 'Guests cannot be negative.'),
        ('dates', 'CHECK(date_to > date_from)', 'The departure must be after the arrival.'),
    ]

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE INDEX IF NOT EXISTS "%s_type_dates_idx_idx" ON "%s" ' % (self._table, self._table)
            + '(unit_type_id, date_from, date_to) WHERE tk_blocking')

    @api.depends('unit_type_id', 'date_from', 'date_to')
    def _compute_free_unit_ids(self):
        """For choosing the unit: the ones free on every night of the line (ignoring the line itself)."""
        Availability = self.env['tk.resort.availability']
        for line in self:
            if line.unit_type_id and line.date_from and line.date_to and line.date_to > line.date_from:
                line.free_unit_ids = Availability._tk_free_units(line.unit_type_id, line.date_from, line.date_to,
                                                                 exclude_lines=line._origin) | line.unit_id
            else:
                line.free_unit_ids = False

    @api.depends('state')
    def _compute_tk_blocking(self):
        for line in self:
            line.tk_blocking = line.state in BLOCKING_STATES

    @api.depends('date_from', 'date_to')
    def _compute_nights(self):
        for line in self:
            line.nights = (line.date_to - line.date_from).days if line.date_from and line.date_to else 0

    @api.depends('night_ids.amount', 'tourist_tax_amount')
    def _compute_amount_room(self):
        for line in self:
            line.amount_room = sum(line.night_ids.mapped('amount'))
            line.amount_total = line.amount_room + line.tourist_tax_amount

    @api.constrains('unit_id', 'unit_type_id', 'rate_plan_id', 'date_from', 'date_to')
    def _check_consistency(self):
        for line in self:
            if line.unit_id and line.unit_id.unit_type_id != line.unit_type_id:
                raise ValidationError(self.env._("%(unit)s is a %(unit_type)s, not a %(type)s.", unit=line.unit_id.name,
                                                 unit_type=line.unit_id.unit_type_id.name, type=line.unit_type_id.name))
            for record in (line.unit_type_id, line.rate_plan_id):
                if record.property_id != line.property_id:
                    raise ValidationError(self.env._("%(name)s does not belong to %(property)s.",
                                                     name=record.display_name, property=line.property_id.name))
            if line.unit_type_id.booking_mode == 'day' and line.nights != 1:
                raise ValidationError(self.env._("%(type)s is booked one day at a time: the departure is the next day.",
                                                 type=line.unit_type_id.name))

    @api.onchange('unit_type_id')
    def _onchange_unit_type_id(self):
        if self.unit_id and self.unit_id.unit_type_id != self.unit_type_id:
            self.unit_id = False

    @api.onchange('date_from', 'unit_type_id')
    def _onchange_day_use(self):
        if self.unit_type_id.booking_mode == 'day' and self.date_from:
            self.date_to = fields.Date.add(self.date_from, days=1)

    # ------------------------------------------------------------------ ORM

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('rate_plan_id') and vals.get('reservation_id'):
                reservation = self.env['tk.resort.reservation'].browse(vals['reservation_id'])
                vals['rate_plan_id'] = reservation.rate_plan_id.id
        lines = super().create(vals_list)
        lines._tk_after_change(reprice=not self.env.context.get('tk_resort_keep_prices'))
        self.env['tk.resort.availability']._tk_sync(lines)
        return lines

    def write(self, vals):
        if self.env.context.get('tk_resort_internal'):
            return super().write(vals)
        Availability = self.env['tk.resort.availability']
        before = Availability._tk_footprint(self) if LEDGER_FIELDS & vals.keys() else None
        res = super().write(vals)
        if PRICE_FIELDS & vals.keys():
            self._tk_after_change(reprice=not self.env.context.get('tk_resort_keep_prices'))
        if before is not None:
            Availability._tk_sync(self, *before)
        return res

    def unlink(self):
        Availability = self.env['tk.resort.availability']
        keys, units = Availability._tk_footprint(self)
        res = super().unlink()
        Availability._tk_sync(None, keys, units)
        return res

    # ------------------------------------------------------------------ booking rules

    def _tk_after_change(self, reprice=True):
        self._tk_auto_assign()
        self._tk_assign_blocks()
        self._tk_check_bookable()
        if reprice:
            self._tk_reprice()

    def _tk_auto_assign(self):
        """Units of multi-key villas are always assigned: pick the first free one."""
        Availability = self.env['tk.resort.availability']
        for line in self.filtered(lambda line: not line.unit_id and line.unit_type_id._tk_assign_on_booking()):
            free = Availability._tk_free_units(line.unit_type_id, line.date_from, line.date_to, exclude_lines=line)
            if not free:
                raise UserError(self.env._("No %(type)s is free from %(start)s to %(end)s.", type=line.unit_type_id.name,
                                           start=line.date_from, end=line.date_to))
            line.with_context(tk_resort_internal=True).unit_id = free[0]

    def _tk_assign_blocks(self):
        """Lines of a group reservation pick up from the group's block of their type and dates."""
        for line in self:
            group = line.reservation_id.group_id
            block = group.block_ids.filtered(
                lambda block: block.unit_type_id == line.unit_type_id
                and block.date_from <= line.date_from and block.date_to >= line.date_to)[:1] if group else False
            if line.block_id != (block or self.env['tk.resort.group.block']):
                line.with_context(tk_resort_internal=True).block_id = block

    def _tk_check_bookable(self):
        if self.env.context.get('tk_resort_skip_checks'):
            return
        Pricing = self.env['tk.resort.pricing']
        for line in self:
            quote = Pricing._tk_quote(line.rate_plan_id, line.unit_type_id, line.date_from, line.date_to,
                                      line.adults, line.children)
            reasons = quote['hard_reasons'] if line.reservation_id.sudo().override_restrictions else quote['reasons']
            if reasons:
                raise UserError(self.env._("%(type)s from %(start)s to %(end)s cannot be booked on %(plan)s:\n%(reasons)s",
                                           type=line.unit_type_id.name, start=line.date_from, end=line.date_to,
                                           plan=line.rate_plan_id.name,
                                           reasons='\n'.join(f"• {reason}" for reason in reasons)))

    def _tk_reprice(self):
        """Freeze the price of each night as the rate plan gives it today."""
        Pricing = self.env['tk.resort.pricing']
        for line in self:
            quote = Pricing._tk_quote(line.rate_plan_id, line.unit_type_id, line.date_from, line.date_to,
                                      line.adults, line.children)
            line.with_context(tk_resort_internal=True).write({
                'night_ids': [Command.delete(night.id) for night in line.night_ids] + [
                    Command.create(self._tk_night_vals(night)) for night in quote['nights']],
                'tourist_tax_amount': quote['tourist_tax'],
            })

    @api.model
    def _tk_night_vals(self, night):
        """Values of a frozen night from a night of a quote."""
        return {'date': night['date'], 'base_amount': night['base_amount'], 'extra_amount': night['extra_amount'],
                'amount': night['amount'], 'services_amount': night.get('services_amount', 0.0)}

    def _tk_recompute_tourist_tax(self):
        Tax = self.env['tk.resort.tourist.tax']
        for line in self:
            nights = [(night.date, night._tk_room_share()) for night in line.night_ids.sorted('date')]
            line.with_context(tk_resort_internal=True).tourist_tax_amount = Tax._tk_compute(
                line.unit_type_id, nights, line.adults, line.children)

    def action_open_nights(self):
        """The frozen price of each night; the front desk can adjust a night (tourist tax follows)."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Nights of %(type)s", type=self.unit_type_id.name),
            'res_model': 'tk.resort.reservation.night',
            'view_mode': 'list',
            'views': [(self.env.ref('tk_resort.tk_resort_reservation_night_view_list').id, 'list')],
            'domain': [('line_id', '=', self.id)],
            'target': 'new',
        }

    def action_reprice(self):
        """Price again with today's rates (after a rate change, or to undo manual edits)."""
        self._tk_reprice()
        return True


class TkResortReservationNight(models.Model):
    _name = 'tk.resort.reservation.night'
    _description = 'Reserved Night'
    _order = 'line_id, date'

    line_id = fields.Many2one('tk.resort.reservation.line', required=True, ondelete='cascade', index=True)
    reservation_id = fields.Many2one(related='line_id.reservation_id', store=True, index=True)
    property_id = fields.Many2one(related='line_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='line_id.company_id', store=True)
    currency_id = fields.Many2one(related='line_id.currency_id')
    date = fields.Date(required=True)
    base_amount = fields.Monetary(string='Rate', readonly=True)
    extra_amount = fields.Monetary(string='Extra Guests', readonly=True)
    amount = fields.Monetary(string='Price', required=True)
    services_amount = fields.Monetary(
        string='Services', readonly=True,
        help="Part of the price that pays for services sold with the night (board, package), not for the "
             "accommodation: posted to their own products and kept out of the tourist tax base.")

    _sql_constraints = [
        ('positive', 'CHECK(amount >= 0)', 'A night cannot cost less than nothing.'),
        ('services_within_price', 'CHECK(services_amount >= 0 AND services_amount <= amount)', 'A night cannot cost less than the services sold with it (board, package).'),
        ('one_per_date', 'UNIQUE(line_id, date)', 'A unit has one price per night.'),
    ]

    def _tk_room_share(self):
        """The accommodation part of the night price."""
        self.ensure_one()
        return self.amount - self.services_amount

    def write(self, vals):
        res = super().write(vals)
        if 'amount' in vals and not self.env.context.get('tk_resort_internal'):
            self.line_id._tk_recompute_tourist_tax()
        return res
