# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class TkResortCheckoutWizard(models.TransientModel):
    _name = 'tk.resort.checkout.wizard'
    _description = 'Check Out'

    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade')
    currency_id = fields.Many2one(related='reservation_id.currency_id')
    partner_id = fields.Many2one(related='reservation_id.partner_id', string='Guest')
    unit_names = fields.Char(related='reservation_id.unit_names', string='Units')
    date_from = fields.Date(related='reservation_id.date_from')
    business_date = fields.Date(related='reservation_id.property_id.business_date')
    date_to = fields.Date(related='reservation_id.date_to')
    nights = fields.Integer(related='reservation_id.nights')
    early_departure = fields.Boolean(compute='_compute_early_departure')
    nights_to_post = fields.Boolean(compute='_compute_nights_to_post',
                                    help="Nights of the stay the night audit has not posted yet: they are posted, "
                                         "and so added to the folios, when the guest checks out.")
    settlement_ids = fields.One2many('tk.resort.checkout.wizard.folio', 'wizard_id', string='Folios',
                                     compute='_compute_settlement_ids', store=True, readonly=False)
    amount_to_collect = fields.Monetary(string='To Collect Now', compute='_compute_amount_to_collect',
                                        help="What the desk takes now: the folios paid now.")

    @api.depends('reservation_id')
    def _compute_early_departure(self):
        for wizard in self:
            wizard.early_departure = wizard.business_date and wizard.date_to and wizard.business_date < wizard.date_to

    @api.depends('reservation_id')
    def _compute_nights_to_post(self):
        """As the check-out will: the stay ends today at the latest (one night at least), and every night of it is
        posted."""
        FolioLine = self.env['tk.resort.folio.line']
        for wizard in self:
            day, missing = wizard.business_date, False
            for line in wizard.reservation_id.line_ids if day else ():
                end = min(line.date_to, max(day, fields.Date.add(line.date_from, days=1)))
                nights = (end - line.date_from).days
                posted = FolioLine.search_count([('reservation_line_id', '=', line.id), ('source', '=', 'room'),
                                                 ('night_date', '>=', line.date_from), ('night_date', '<', end)])
                missing = missing or posted < nights
            wizard.nights_to_post = missing

    def _tk_default_journal(self):
        """The desk's own cash (or bank) journal: what Pay Now proposes."""
        return self.env['account.journal'].search([
            ('type', 'in', ('cash', 'bank')), ('tk_resort_clearing', '=', False),
            ('company_id', '=', self.env.company.id)], limit=1)

    @api.depends('reservation_id')
    def _compute_settlement_ids(self):
        cash = self._tk_default_journal()
        for wizard in self:
            commands = [Command.clear()]
            for folio in wizard.reservation_id.folio_ids.filtered(lambda folio: folio.state == 'open'):
                ledger = folio.partner_id.commercial_partner_id.tk_city_ledger
                commands.append(Command.create({
                    'folio_id': folio.id, 'how': 'ledger' if ledger else 'pay',
                    'journal_id': False if ledger else cash.id,
                }))
            wizard.settlement_ids = commands

    @api.depends('settlement_ids.how', 'settlement_ids.balance')
    def _compute_amount_to_collect(self):
        for wizard in self:
            wizard.amount_to_collect = sum(line.balance for line in wizard.settlement_ids if line.how == 'pay')

    def action_confirm(self):
        self.ensure_one()
        settlements = {}
        for line in self.settlement_ids:
            if line.how == 'pay' and not line.journal_id and not line.folio_id.currency_id.is_zero(line.balance):
                raise UserError(self.env._("Choose how %(folio)s is paid.", folio=line.folio_id.name))
            settlements[line.folio_id.id] = (line.how, line.journal_id)
        self.reservation_id._tk_check_out(settlements)
        return {'type': 'ir.actions.act_window_close'}


class TkResortCheckoutWizardFolio(models.TransientModel):
    _name = 'tk.resort.checkout.wizard.folio'
    _description = 'Check-out Settlement'

    wizard_id = fields.Many2one('tk.resort.checkout.wizard', required=True, ondelete='cascade')
    folio_id = fields.Many2one('tk.resort.folio', required=True, readonly=True)
    partner_id = fields.Many2one(related='folio_id.partner_id', string='Payer')
    is_main = fields.Boolean(related='folio_id.is_main')
    currency_id = fields.Many2one(related='folio_id.currency_id')
    amount_total = fields.Monetary(related='folio_id.amount_total', string='Charges')
    amount_paid = fields.Monetary(compute='_compute_amount_paid', string='Already Paid',
                                  help="Deposits and invoices paid so far.")
    balance = fields.Monetary(related='folio_id.balance', string='To Pay Now')
    how = fields.Selection([('pay', 'Pay Now'), ('ledger', 'City Ledger'), ('open', 'Leave Open')],
                           string='Settle', required=True, default='pay')
    how_available = fields.Char(compute='_compute_how_available',
                                help="The settle choices this payer has, comma-separated: City Ledger only for a "
                                     "payer allowed direct billing.")
    journal_id = fields.Many2one('account.journal', string='Paid With',
                                 domain="[('type', 'in', ('bank', 'cash', 'credit')), ('tk_resort_clearing', '=', False)]")

    @api.depends('folio_id.amount_deposit_paid', 'folio_id.amount_invoice_paid')
    def _compute_amount_paid(self):
        for line in self:
            line.amount_paid = line.folio_id.amount_deposit_paid + line.folio_id.amount_invoice_paid

    @api.depends('folio_id')
    def _compute_how_available(self):
        for line in self:
            line.how_available = ','.join(line._tk_how_available())

    def _tk_how_available(self):
        """The settle choices of this folio's payer, in the selection's order (extended by the eWallet)."""
        self.ensure_one()
        ledger = self.folio_id.partner_id.commercial_partner_id.tk_city_ledger
        return [how for how in ('pay', 'ledger', 'open') if how != 'ledger' or ledger]

    @api.onchange('how')
    def _onchange_how_journal(self):
        """Pay Now proposes the desk's cash journal."""
        if self.how == 'pay' and not self.journal_id:
            self.journal_id = self.env['tk.resort.checkout.wizard']._tk_default_journal()


class TkResortRoomMoveWizard(models.TransientModel):
    _name = 'tk.resort.room.move.wizard'
    _description = 'Move to Another Unit'

    line_id = fields.Many2one('tk.resort.reservation.line', required=True, ondelete='cascade')
    property_id = fields.Many2one(related='line_id.property_id')
    current_unit_id = fields.Many2one(related='line_id.unit_id', string='From')
    move_date = fields.Date(string='From Night', required=True, compute='_compute_move_date', store=True,
                            readonly=False, precompute=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', compute='_compute_unit_type_id',
                                   store=True, readonly=False, precompute=True,
                                   domain="[('property_id', '=', property_id)]")
    free_unit_ids = fields.Many2many('tk.resort.unit', compute='_compute_free_unit_ids')
    unit_id = fields.Many2one('tk.resort.unit', string='To', required=True, domain="[('id', 'in', free_unit_ids)]")
    keep_price = fields.Boolean(default=True, help="The nights keep their price. Off: priced again for the new unit "
                                                   "type with today's rates.")
    reason = fields.Char()

    @api.depends('line_id')
    def _compute_move_date(self):
        for wizard in self:
            line = wizard.line_id
            wizard.move_date = max(line.date_from, line.property_id.business_date) if line else False

    @api.depends('line_id')
    def _compute_unit_type_id(self):
        for wizard in self:
            wizard.unit_type_id = wizard.line_id.unit_type_id

    @api.depends('unit_type_id', 'move_date', 'line_id')
    def _compute_free_unit_ids(self):
        Availability = self.env['tk.resort.availability']
        for wizard in self:
            if wizard.unit_type_id and wizard.move_date and wizard.line_id:
                wizard.free_unit_ids = Availability._tk_free_units(
                    wizard.unit_type_id, wizard.move_date, wizard.line_id.date_to, exclude_lines=wizard.line_id
                ) - wizard.line_id.unit_id
            else:
                wizard.free_unit_ids = False

    def action_confirm(self):
        self.ensure_one()
        self.line_id._tk_move(self.unit_id, self.move_date, keep_price=self.keep_price)
        if self.reason:
            self.line_id.reservation_id.message_post(body=self.env._("Move reason: %(reason)s", reason=self.reason))
        return {'type': 'ir.actions.act_window_close'}
