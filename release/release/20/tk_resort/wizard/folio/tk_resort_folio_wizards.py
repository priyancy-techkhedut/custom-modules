# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import UserError


class TkResortDepositWizard(models.TransientModel):
    """A deposit: an invoice on the folio, paid now at the desk or later online through its link."""
    _name = 'tk.resort.deposit.wizard'
    _description = 'Deposit'

    folio_id = fields.Many2one('tk.resort.folio', required=True, ondelete='cascade')
    currency_id = fields.Many2one(related='folio_id.currency_id')
    company_id = fields.Many2one(related='folio_id.company_id')
    amount = fields.Monetary(required=True)
    pay_now = fields.Boolean(string='Paid Now', default=True,
                             help="Off: the guest pays online with the invoice's payment link.")
    journal_id = fields.Many2one('account.journal', string='Paid With',
                                 domain="[('type', 'in', ('bank', 'cash', 'credit')), ('company_id', '=', company_id)]")
    amount_open = fields.Monetary(string='Open Invoices', compute='_compute_amount_open',
                                  help="Invoices of the folio waiting for payment: paid too when paid now.")

    @api.depends('folio_id')
    def _compute_amount_open(self):
        for wizard in self:
            wizard.amount_open = sum(wizard.folio_id._tk_open_invoices().mapped('amount_residual'))

    @api.onchange('folio_id')
    def _onchange_folio_id(self):
        """Before anything is posted, the usual deposit: 30 % of the stay."""
        reservation = self.folio_id.reservation_id
        if reservation and not self.amount and not self.folio_id.line_ids:
            self.amount = reservation.amount_total * 0.3

    def action_confirm(self):
        self.ensure_one()
        if self.pay_now and not self.journal_id:
            raise UserError(self.env._("Choose how the deposit is paid."))
        move = self.folio_id._tk_create_deposit_invoice(self.amount)
        if self.pay_now:
            self.folio_id._tk_register_payment(self.journal_id)
            return {'type': 'ir.actions.act_window_close'}
        return {'type': 'ir.actions.act_window', 'res_model': 'account.move', 'res_id': move.id, 'view_mode': 'form',
                'target': 'current'}


class TkResortChargeWizard(models.TransientModel):
    """An extra posted at the desk: minibar, laundry, transfer… (the outlets post through the POS later)."""
    _name = 'tk.resort.charge.wizard'
    _description = 'Post a Charge'

    folio_id = fields.Many2one('tk.resort.folio', required=True, ondelete='cascade')
    currency_id = fields.Many2one(related='folio_id.currency_id')
    company_id = fields.Many2one(related='folio_id.company_id')
    product_id = fields.Many2one('product.product', required=True,
                                 domain="[('sale_ok', '=', True), ('company_id', 'in', (company_id, False))]")
    name = fields.Char(string='Description')
    quantity = fields.Float(default=1.0, required=True)
    price_unit = fields.Monetary(string='Unit Price', required=True)
    route = fields.Boolean(string='Follow Routing', default=True,
                           help="Post to the folio that pays extras (if any) instead of this one.")

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self.name = self.product_id.display_name
            self.price_unit = self.product_id.lst_price

    def action_confirm(self):
        self.ensure_one()
        folio = self.folio_id.reservation_id._tk_folio_for('extra') if self.route else self.folio_id
        folio.reservation_id._tk_assert_open_folio(folio)
        self.env['tk.resort.folio.line'].create({
            'folio_id': folio.id, 'source': 'extra', 'product_id': self.product_id.id,
            'name': self.name or self.product_id.display_name, 'quantity': self.quantity,
            'price_unit': self.price_unit,
        })
        return {'type': 'ir.actions.act_window_close'}


# what the move dialog can pick at once: the kinds of postings a second payer usually takes
PICKS = {
    'room': ('room', 'package'),
    'tourist_tax': ('tourist_tax',),
    'extras': ('outlet', 'extra', 'fee'),
}


class TkResortFolioMoveWizard(models.TransientModel):
    """Move postings to another open folio of the same stay (the company pays this, the guest that). From a
    posting's row: that posting; from the folio's Move button: the postings chosen in the dialog."""
    _name = 'tk.resort.folio.move.wizard'
    _description = 'Move Postings to Another Folio'

    source_folio_id = fields.Many2one('tk.resort.folio', string='From', readonly=True)
    pick = fields.Selection([
        ('chosen', 'Postings I choose'),
        ('room', 'Accommodation and its services'),
        ('tourist_tax', 'Tourist tax'),
        ('extras', 'Extras, outlets and fees'),
        ('all', 'Everything not invoiced'),
    ], string='Move', default='chosen')
    line_ids = fields.Many2many('tk.resort.folio.line', string='Postings', required=True,
                                domain="[('folio_id', '=', source_folio_id), ('invoiced', '=', False)]")
    reservation_id = fields.Many2one('tk.resort.reservation', compute='_compute_reservation_id')
    folio_id = fields.Many2one('tk.resort.folio', string='Move To', required=True,
                               domain="[('reservation_id', '=', reservation_id), ('state', '=', 'open'), "
                                      "('id', 'not in', from_folio_ids)]")
    from_folio_ids = fields.Many2many('tk.resort.folio', compute='_compute_reservation_id')
    target_count = fields.Integer(compute='_compute_reservation_id')

    @api.depends('line_ids', 'source_folio_id')
    def _compute_reservation_id(self):
        for wizard in self:
            folios = wizard.line_ids.folio_id | wizard.source_folio_id
            wizard.reservation_id = folios.reservation_id[:1]
            wizard.from_folio_ids = folios
            wizard.target_count = len(wizard.reservation_id.folio_ids.filtered(
                lambda folio: folio.state == 'open') - folios)

    @api.onchange('pick')
    def _onchange_pick(self):
        if not self.source_folio_id or self.pick == 'chosen':
            return
        lines = self.source_folio_id.line_ids.filtered(lambda line: not line.invoiced)
        if self.pick != 'all':
            lines = lines.filtered(lambda line: line.source in PICKS[self.pick] or (
                # a correction goes with what it corrects
                line.source == 'adjustment' and line.corrected_id.source in PICKS[self.pick]))
        self.line_ids = lines

    def action_move(self):
        self.ensure_one()
        if self.line_ids.filtered('invoiced'):
            raise UserError(self.env._("Invoiced postings stay on their folio: issue a credit note instead."))
        self.line_ids.write({'folio_id': self.folio_id.id})
        return {'type': 'ir.actions.act_window_close'}


class TkResortFolioCorrectWizard(models.TransientModel):
    """Correct several postings of a folio at once: each gets a correction posting cancelling it."""
    _name = 'tk.resort.folio.correct.wizard'
    _description = 'Correct Postings'

    folio_id = fields.Many2one('tk.resort.folio', required=True, readonly=True, ondelete='cascade')
    line_ids = fields.Many2many('tk.resort.folio.line', string='Postings', required=True,
                                domain="[('folio_id', '=', folio_id), ('invoiced', '=', False), "
                                       "('source', '!=', 'adjustment'), ('is_corrected', '=', False)]")
    currency_id = fields.Many2one(related='folio_id.currency_id')
    amount = fields.Monetary(string='Taken Off', compute='_compute_amount',
                             help="What the corrections take off the folio, taxes included.")

    @api.depends('line_ids')
    def _compute_amount(self):
        for wizard in self:
            wizard.amount = sum(wizard.line_ids.mapped('price_total'))

    def action_confirm(self):
        self.ensure_one()
        if self.line_ids.folio_id != self.folio_id:
            raise UserError(self.env._("Correct postings of this folio only."))
        self.line_ids.action_correct()
        return {'type': 'ir.actions.act_window_close'}
