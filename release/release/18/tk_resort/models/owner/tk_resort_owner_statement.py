# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The owner's monthly statement: what their units earned, the commissions, the resort's share, the expenses,
what is paid to them. Its lines add up to the payout. Posted, it becomes a vendor bill (the resort pays the owner)
or an invoice (the expenses were more than the owner's part)."""
from collections import defaultdict
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

LINE_KINDS = [('revenue', 'Room Revenue'), ('commission', 'Commissions'), ('split', "Resort's Share"),
              ('pool', 'Rental Pool'), ('fixed', 'Rent'), ('minimum', 'Guaranteed Minimum'), ('expense', 'Expense'),
              ('adjust', 'Adjustment')]
EARNED = ('checked_in', 'checked_out')


class TkResortOwnerStatement(models.Model):
    _name = 'tk.resort.owner.statement'
    _description = 'Owner Statement'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'portal.mixin']
    _order = 'date_from desc, id desc'
    _check_company_auto = True

    name = fields.Char(string='Reference', required=True, readonly=True, copy=False, default='/')
    contract_id = fields.Many2one('tk.resort.owner.contract', required=True, index=True, ondelete='restrict')
    owner_id = fields.Many2one(related='contract_id.owner_id', store=True, index=True)
    property_id = fields.Many2one(related='contract_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='contract_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='contract_id.currency_id')
    scheme = fields.Selection(related='contract_id.scheme')
    date_from = fields.Date(string='From', required=True)
    date_to = fields.Date(string='To', required=True, help="Last day of the period.")
    period = fields.Char(compute='_compute_period')
    state = fields.Selection([('draft', 'Draft'), ('sent', 'Sent'), ('posted', 'Posted'), ('cancel', 'Cancelled')],
                             default='draft', required=True, tracking=True, index=True)
    line_ids = fields.One2many('tk.resort.owner.statement.line', 'statement_id', string='Lines', copy=False)
    nights_sold = fields.Integer(readonly=True)
    nights_available = fields.Integer(readonly=True, help="Nights of the units not used by the owner nor out of order.")
    revenue = fields.Monetary(compute='_compute_totals', store=True, string='Income',
                              help="Room revenue of the units, the share of the pool, the rent or the guaranteed "
                                   "top-up: what the contract earns before deductions.")
    deductions = fields.Monetary(compute='_compute_totals', store=True, help="Commissions and the resort's share.")
    expenses = fields.Monetary(compute='_compute_totals', store=True)
    payout = fields.Monetary(compute='_compute_totals', store=True, string='To the Owner', tracking=True)
    move_id = fields.Many2one('account.move', string='Bill', readonly=True, copy=False, check_company=True)
    payment_state = fields.Selection(related='move_id.payment_state', string='Payment')
    note = fields.Text(string='Note to the Owner')

    _sql_constraints = [
        ('period', 'CHECK(date_to >= date_from)', 'The period ends before it starts.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('tk.resort.owner.statement') or '/'
        return super().create(vals_list)

    @api.depends('date_from', 'date_to')
    def _compute_period(self):
        for statement in self:
            statement.period = f"{statement.date_from} → {statement.date_to}" if statement.date_from else False

    @api.depends('line_ids.amount', 'line_ids.kind')
    def _compute_totals(self):
        for statement in self:
            lines = statement.line_ids
            statement.revenue = sum(lines.filtered(lambda l: l.kind in ('revenue', 'pool', 'fixed', 'minimum')).mapped('amount'))
            statement.deductions = -sum(lines.filtered(lambda l: l.kind in ('commission', 'split')).mapped('amount'))
            statement.expenses = -sum(lines.filtered(lambda l: l.kind == 'expense').mapped('amount'))
            statement.payout = sum(lines.mapped('amount'))

    def _get_report_base_filename(self):
        self.ensure_one()
        return self.env._("Statement %(name)s", name=self.name)

    def _compute_access_url(self):
        super()._compute_access_url()
        for statement in self:
            statement.access_url = f'/my/owner/statement/{statement.id}'

    # ------------------------------------------------------------------ figures

    @api.model
    def _tk_unit_nights(self, units, date_from, date_to):
        """[(reservation, unit, nights, room revenue)] of the stays (not the owners') in these units in the period
        (date_to included), nights stayed only."""
        nights = self.env['tk.resort.reservation.night'].sudo().search([
            ('line_id.unit_id', 'in', units.ids), ('date', '>=', date_from), ('date', '<=', date_to),
            ('line_id.state', 'in', EARNED), ('reservation_id.tk_owner_contract_id', '=', False)])
        grouped = defaultdict(lambda: [0, 0.0])
        for night in nights:
            key = (night.reservation_id, night.line_id.unit_id)
            grouped[key][0] += 1
            grouped[key][1] += night._tk_room_share()
        return [(stay, unit, count, amount) for (stay, unit), (count, amount) in
                sorted(grouped.items(), key=lambda item: (item[0][0].date_from, item[0][0].id))]

    @api.model
    def _tk_commission(self, stay, amount):
        """The stay's commission on this part of its room revenue."""
        total = stay.amount_room
        return stay._tk_commission_amount() * amount / total if total else 0.0

    @api.model
    def _tk_available_nights(self, unit, contract, date_from, date_to):
        """Nights of the unit in the period while the contract runs, not used by an owner, not out of order."""
        days = [date_from + timedelta(days=i) for i in range((date_to - date_from).days + 1)]
        days = {day for day in days if contract._tk_active_on(day)}
        if not days:
            return 0
        owner = self.env['tk.resort.reservation.night'].sudo().search([
            ('line_id.unit_id', '=', unit.id), ('date', 'in', list(days)),
            ('reservation_id.tk_owner_contract_id', '!=', False), ('line_id.state', 'not in', ('cancelled', 'no_show'))])
        days -= set(owner.mapped('date'))
        blocks = self.env['tk.resort.unit.block'].sudo().search([
            ('unit_id', '=', unit.id), ('tk_holding', '=', True), ('date_from', '<=', date_to),
            ('date_to', '>', date_from)])
        for block in blocks:
            days -= {day for day in days if block.date_from <= day < block.date_to}
        return len(days)

    def _tk_compute(self):
        """Rebuild the lines of draft statements from the bookings, the pool and the expenses."""
        for statement in self:
            if statement.state != 'draft':
                raise UserError(self.env._("%(name)s is %(state)s: reset it to draft to compute it again.",
                                           name=statement.name, state=statement.state))
            statement.line_ids.unlink()
            self.env['tk.resort.owner.expense'].sudo().search([('statement_id', '=', statement.id)]).statement_id = False
            lines = statement._tk_lines()
            statement.write({'line_ids': [Command.create(dict(line, sequence=index))
                                          for index, line in enumerate(lines, start=1)]})
        return True

    def _tk_lines(self):
        self.ensure_one()
        contract, start, end = self.contract_id, self.date_from, self.date_to
        currency = self.currency_id
        lines = []
        units = contract._tk_all_units()
        own = self._tk_unit_nights(units, start, end)
        self.nights_sold = sum(count for _stay, _unit, count, _amount in own)
        self.nights_available = sum(self._tk_available_nights(unit, contract, start, end) for unit in contract.unit_ids)
        owner_part = 0.0
        if contract.scheme == 'share':
            commission = 0.0
            for stay, unit, count, amount in own:
                lines.append({'kind': 'revenue', 'reservation_id': stay.id, 'unit_id': unit.id, 'nights': count,
                              'amount': currency.round(amount),
                              'name': self.env._("%(stay)s · %(unit)s · %(nights)s nights", stay=stay.name,
                                                 unit=unit.name, nights=count)})
                if contract.deduct_commission:
                    commission += self._tk_commission(stay, amount)
            revenue = sum(line['amount'] for line in lines)
            if commission:
                lines.append({'kind': 'commission', 'amount': -currency.round(commission),
                              'name': self.env._("Agent and channel commissions")})
            net = revenue - currency.round(commission)
            resort = currency.round(net * (100.0 - contract.owner_percent) / 100.0)
            if resort:
                lines.append({'kind': 'split', 'amount': -resort,
                              'name': self.env._("Resort's share: %(percent)s%% of %(net)s", net=currency.format(net),
                                                 percent=round(100.0 - contract.owner_percent, 2))})
            owner_part = net - resort
        elif contract.scheme == 'pool':
            owner_part, text = self._tk_pool_part()
            for stay, unit, count, amount in own:  # the owner's units, for their information (in the pool's pot)
                lines.append({'kind': 'revenue', 'reservation_id': stay.id, 'unit_id': unit.id, 'nights': count,
                              'amount': 0.0, 'info_amount': currency.round(amount),
                              'name': self.env._("%(stay)s · %(unit)s · %(nights)s nights (in the pool)",
                                                 stay=stay.name, unit=unit.name, nights=count)})
            lines.append({'kind': 'pool', 'amount': currency.round(owner_part), 'name': text})
            owner_part = currency.round(owner_part)
        else:
            days = (end - start).days + 1
            active = sum(1 for i in range(days) if contract._tk_active_on(start + timedelta(days=i)))
            month_days = ((start + relativedelta(months=1)).replace(day=1) - start.replace(day=1)).days
            owner_part = currency.round(contract.fixed_amount * active / month_days)
            lines.append({'kind': 'fixed', 'amount': owner_part,
                          'name': self.env._("Rent: %(days)s days of %(month)s", days=active, month=month_days)})
        if contract.scheme != 'fixed' and contract.minimum_amount and owner_part < contract.minimum_amount:
            lines.append({'kind': 'minimum', 'amount': currency.round(contract.minimum_amount - owner_part),
                          'name': self.env._("Guaranteed minimum: %(amount)s", amount=currency.format(contract.minimum_amount))})
        for expense in self._tk_expenses():
            lines.append({'kind': 'expense', 'amount': -expense.amount, 'unit_id': expense.unit_id.id,
                          'expense_id': expense.id, 'date': expense.date, 'name': expense.name})
        return lines

    def _tk_pool_part(self):
        """(the owner's part of the pool, how it was found): the pool's net revenue × the owners' share × the
        weight of the owner's units (points × nights available) in the pool's."""
        self.ensure_one()
        contract, start, end = self.contract_id, self.date_from, self.date_to
        pool, currency = contract.pool_id, self.currency_id
        members = pool.contract_ids.filtered(lambda c: c.state in ('active', 'ended') and c._tk_overlaps(start, end))
        units = self.env['tk.resort.unit'].browse([u.id for c in members for u in c._tk_all_units()])
        stays = self._tk_unit_nights(units, start, end)
        revenue = sum(amount for _stay, _unit, _count, amount in stays)
        commission = sum(self._tk_commission(stay, amount) for stay, _unit, _count, amount in stays) \
            if pool.deduct_commission else 0.0
        net = currency.round(revenue - commission)
        owners = net * pool.owner_percent / 100.0
        weights = {}
        for member in members:
            for unit in member.unit_ids:
                weights[unit.id] = unit.tk_pool_points * self._tk_available_nights(unit, member, start, end)
        total = sum(weights.values())
        mine = sum(weights.get(unit.id, 0.0) for unit in contract.unit_ids)
        share = mine / total if total else 0.0
        text = self.env._(
            "%(pool)s: net room revenue %(net)s × owners %(percent)s%% × your units %(share)s%% "
            "(%(mine)s of %(total)s point-nights)", pool=pool.name, net=currency.format(net),
            percent=round(pool.owner_percent, 2), share=round(100 * share, 2), mine=round(mine, 2), total=round(total, 2))
        return owners * share, text

    def _tk_expenses(self):
        """The contract's expenses of the period not on another statement, repairs charged to the owner included."""
        self.ensure_one()
        contract = self.contract_id
        Expense = self.env['tk.resort.owner.expense'].sudo()
        repairs = self.env['maintenance.request'].sudo().search([
            ('tk_unit_id', 'in', contract._tk_all_units().ids), ('tk_owner_charge', '>', 0),
            ('tk_owner_expense_id', '=', False), ('stage_id.done', '=', True), ('close_date', '>=', self.date_from),
            ('close_date', '<=', self.date_to)])
        for repair in repairs:
            unit = repair.tk_unit_id.parent_id or repair.tk_unit_id
            repair.tk_owner_expense_id = Expense.create({
                'contract_id': contract.id, 'unit_id': unit.id, 'date': repair.close_date,
                'amount': repair.tk_owner_charge, 'maintenance_request_id': repair.id,
                'name': self.env._("Repair: %(what)s", what=repair.name)})
        expenses = Expense.search([('contract_id', '=', contract.id), ('statement_id', '=', False),
                                   ('date', '>=', self.date_from), ('date', '<=', self.date_to)], order='date, id')
        expenses.statement_id = self
        return expenses

    # ------------------------------------------------------------------ decisions

    def action_compute(self):
        self._tk_compute()
        return True

    def action_send(self):
        """The owner sees it on their portal and gets it by e-mail."""
        template = self.env.ref('tk_resort.mail_template_owner_statement', raise_if_not_found=False)
        for statement in self:
            if statement.state != 'draft':
                continue
            statement.state = 'sent'
            statement._portal_ensure_token()
            if template:
                statement.message_post_with_source(template, message_type='comment', subtype_xmlid='mail.mt_comment',
                                                   partner_ids=statement.owner_id.ids)
        return True

    def action_post(self):
        """A vendor bill for the payout (an invoice when the owner owes the resort)."""
        for statement in self.filtered(lambda s: s.state in ('draft', 'sent')):
            if statement.currency_id.is_zero(statement.payout):
                statement.state = 'posted'
                continue
            company = statement.company_id
            product = statement._tk_owner_product(company)
            pays = statement.payout > 0
            statement.move_id = self.env['account.move'].with_company(company).create({
                'move_type': 'in_invoice' if pays else 'out_invoice', 'partner_id': statement.owner_id.id,
                'invoice_date': fields.Date.context_today(self), 'invoice_origin': statement.name,
                'ref': statement.name,
                'invoice_line_ids': [Command.create({
                    'product_id': product.id, 'quantity': 1, 'price_unit': abs(statement.payout), 'tax_ids': False,
                    'name': self.env._("Owner statement %(name)s, %(start)s → %(end)s", name=statement.name,
                                       start=statement.date_from, end=statement.date_to)})],
            })
            statement.state = 'posted'
        return True

    def action_cancel(self):
        for statement in self:
            if statement.move_id and statement.move_id.state == 'posted':
                raise UserError(self.env._("%(bill)s is posted: reset it to draft or reverse it first.",
                                           bill=statement.move_id.name))
            statement.move_id.filtered(lambda m: m.state == 'draft').button_cancel()
        self.write({'state': 'cancel'})
        self.env['tk.resort.owner.expense'].sudo().search([('statement_id', 'in', self.ids)]).statement_id = False
        return True

    def action_draft(self):
        for statement in self:
            if statement.move_id and statement.move_id.state != 'cancel':
                raise UserError(self.env._("%(bill)s exists: cancel it first.", bill=statement.move_id.name))
        self.write({'state': 'draft', 'move_id': False})
        return True

    def action_open_move(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_window', 'res_model': 'account.move', 'res_id': self.move_id.id,
                'view_mode': 'form'}

    def _tk_owner_product(self, company):
        if not company.tk_resort_owner_product_id:
            company.sudo().tk_resort_owner_product_id = self.env['product.product'].sudo().create({
                'name': self.env._("Owner Payout"), 'type': 'service', 'sale_ok': True, 'purchase_ok': True,
                'company_id': company.id, 'supplier_taxes_id': False, 'taxes_id': False,
            })
        return company.tk_resort_owner_product_id

    # ------------------------------------------------------------------ every month

    @api.model
    def _tk_make(self, contract, date_from, date_to):
        """The statement of the contract for the period, computed (one per period)."""
        statement = self.search([('contract_id', '=', contract.id), ('date_from', '=', date_from),
                                 ('state', '!=', 'cancel')], limit=1)
        if not statement:
            statement = self.create({'contract_id': contract.id, 'date_from': date_from, 'date_to': date_to})
            statement._tk_compute()
        return statement

    @api.model
    def _tk_cron_statements(self):
        """At the start of each month: the drafts of last month for every contract that ran in it."""
        today = fields.Date.context_today(self)
        end = today.replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
        contracts = self.env['tk.resort.owner.contract'].sudo().search([
            ('state', 'in', ('active', 'ended')), ('date_start', '<=', end), '|', ('date_end', '=', False),
            ('date_end', '>=', start)])
        for contract in contracts:
            self.sudo()._tk_make(contract, start, end)
        return True

    def _tk_month_label(self):
        self.ensure_one()
        return self.date_from.strftime('%B %Y') if self.date_from.day == 1 and \
            self.date_to == self.date_from + relativedelta(months=1, days=-1) else self.period


class TkResortOwnerStatementLine(models.Model):
    _name = 'tk.resort.owner.statement.line'
    _description = 'Owner Statement Line'
    _order = 'statement_id, sequence, id'

    statement_id = fields.Many2one('tk.resort.owner.statement', required=True, index=True, ondelete='cascade')
    currency_id = fields.Many2one(related='statement_id.currency_id')
    sequence = fields.Integer()
    kind = fields.Selection(LINE_KINDS, required=True)
    date = fields.Date()
    name = fields.Char(string='Description', required=True)
    unit_id = fields.Many2one('tk.resort.unit', string='Unit')
    reservation_id = fields.Many2one('tk.resort.reservation', string='Booking')
    nights = fields.Integer()
    info_amount = fields.Monetary(string='Revenue', help="For information: in the pool's pot.")
    amount = fields.Monetary()
    expense_id = fields.Many2one('tk.resort.owner.expense', string='Expense')


class ResCompany(models.Model):
    _inherit = 'res.company'

    tk_resort_owner_product_id = fields.Many2one('product.product', string='Owner Payout Product',
                                                 help="Used on the bills that pay owners their statement.")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    group_tk_resort_feature_owners = fields.Boolean(
        string='Owners', implied_group='tk_resort.group_tk_resort_feature_owners',
        help="Units owned by others: contracts, rental pools, monthly statements, the owners' portal.")
