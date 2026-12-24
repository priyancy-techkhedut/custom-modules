# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import UserError


class TkResortWalletWizard(models.TransientModel):
    _name = 'tk.resort.wallet.wizard'
    _description = 'Pay from eWallet'

    folio_id = fields.Many2one('tk.resort.folio', required=True, ondelete='cascade')
    currency_id = fields.Many2one(related='folio_id.currency_id')
    card_ids = fields.Many2many('loyalty.card', compute='_compute_card_ids')
    card_id = fields.Many2one('loyalty.card', string='eWallet', domain="[('id', 'in', card_ids)]",
                              compute='_compute_card_id', store=True, readonly=False)
    wallet_balance = fields.Float(related='card_id.points', string='Balance')
    amount_due = fields.Monetary(compute='_compute_amount_due', string='Invoices Due')
    amount = fields.Monetary(compute='_compute_amount', store=True, readonly=False)

    @api.depends('folio_id')
    def _compute_card_ids(self):
        for wizard in self:
            wizard.card_ids = wizard.folio_id._tk_wallets() if wizard.folio_id else False

    @api.depends('card_ids')
    def _compute_card_id(self):
        for wizard in self:
            wizard.card_id = wizard.card_ids[:1]

    @api.depends('folio_id')
    def _compute_amount_due(self):
        for wizard in self:
            wizard.amount_due = wizard.folio_id._tk_amount_due() if wizard.folio_id else 0.0

    @api.depends('card_id', 'amount_due')
    def _compute_amount(self):
        for wizard in self:
            wizard.amount = min(wizard.card_id.points, wizard.amount_due) if wizard.card_id else 0.0

    def action_confirm(self):
        self.ensure_one()
        if not self.card_id:
            raise UserError(self.env._("%(payer)s has no eWallet with money on it.", payer=self.folio_id.partner_id.name))
        self.folio_id._tk_pay_with_wallet(self.card_id, self.amount)
        return {'type': 'ir.actions.act_window_close'}


class TkResortCheckoutWizard(models.TransientModel):
    _inherit = 'tk.resort.checkout.wizard'

    def action_confirm(self):
        """Folios settled from an eWallet are invoiced at check-out, then paid from the wallet."""
        self.ensure_one()
        wallets = [(line.folio_id, line.card_id) for line in self.settlement_ids if line.how == 'ewallet']
        for folio, card in wallets:
            if not card:
                raise UserError(self.env._("Choose the eWallet that pays %(folio)s.", folio=folio.name))
        res = super().action_confirm()
        for folio, card in wallets:
            folio._tk_pay_with_wallet(card)
        return res


class TkResortCheckoutWizardFolio(models.TransientModel):
    _inherit = 'tk.resort.checkout.wizard.folio'

    how = fields.Selection(selection_add=[('ewallet', 'eWallet')], ondelete={'ewallet': 'set default'})
    card_ids = fields.Many2many('loyalty.card', compute='_compute_card_ids')
    card_id = fields.Many2one('loyalty.card', string='eWallet', domain="[('id', 'in', card_ids)]")

    @api.depends('folio_id')
    def _compute_card_ids(self):
        for line in self:
            line.card_ids = line.folio_id._tk_wallets() if line.folio_id else False

    def _tk_how_available(self):
        """eWallet: only for a payer with money on an eWallet card."""
        available = super()._tk_how_available()
        return available + ['ewallet'] if self.card_ids else available

    @api.onchange('how')
    def _onchange_how_wallet(self):
        if self.how == 'ewallet' and not self.card_id:
            self.card_id = self.card_ids[:1]
