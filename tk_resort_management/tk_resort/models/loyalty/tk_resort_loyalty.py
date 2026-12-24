# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Loyalty on Odoo's own programs and cards: a property joins a loyalty program and its guests earn points when
they leave, by the program's rules (per stay, per night, per amount spent); the same card collects and spends
points in the resort's outlets (Point of Sale). eWallets pay folios.

eWallet accounting: Odoo sells a top-up on its top-up product; a folio paid from the wallet is a payment in the
program's clearing journal, whose incoming account is that product's income account (give it an eWallet
liability account): the top-up credits it, the payment debits it."""
from odoo import api, fields, models
from odoo.exceptions import UserError

ORDER_MODEL = 'tk.resort.reservation'


class LoyaltyProgram(models.Model):
    _inherit = 'loyalty.program'

    tk_journal_id = fields.Many2one('account.journal', string='Folio Payments Journal', copy=False,
                                    help="eWallet: the journal of the folios paid from the wallet.")

    def _tk_wallet_journal(self):
        """The clearing journal of this eWallet program (created the first time)."""
        self.ensure_one()
        if self.tk_journal_id:
            return self.tk_journal_id
        company = self.company_id or self.env.company
        product = self.trigger_product_ids[:1].with_company(company)
        account = product.product_tmpl_id._get_product_accounts()['income'] if product else False
        if not account:
            raise UserError(self.env._("Give %(program)s a top-up product with an income account first.",
                                       program=self.name))
        Journal = self.env['account.journal'].sudo().with_company(company)
        code = next(c for c in ('WLT', 'WLT2', 'WLT3', 'WLT4', 'WLT5', 'WLT9') if not Journal.search_count(
            [('code', '=', c), ('company_id', '=', company.id)]))
        journal = Journal.create({'name': self.env._("eWallet: %(program)s", program=self.name), 'code': code,
                                  'type': 'bank', 'company_id': company.id, 'tk_resort_clearing': True})
        journal.inbound_payment_method_line_ids.write({'payment_account_id': account.id})
        self.sudo().tk_journal_id = journal
        return journal


class LoyaltyHistory(models.Model):
    _inherit = 'loyalty.history'

    @api.depends('card_id', 'description')
    def _compute_display_name(self):
        """A move of points reads as whose card and what for (Odoo shows "loyalty.history,12" otherwise): the
        Control Room opens a week of them."""
        for move in self:
            card = move.card_id
            what = (move.description or '').strip().split('\n')[0]
            move.display_name = ' · '.join(filter(None, [card.partner_id.name or card.code, what])) or \
                self.env._("Loyalty points")


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_loyalty_program_id = fields.Many2one(
        'loyalty.program', string='Loyalty Program', domain="[('program_type', '=', 'loyalty')]",
        help="Guests earn its points when they leave, by its rules: per stay (per order), per night (per unit) or "
             "per amount spent (per money).")


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_loyalty_card_id = fields.Many2one('loyalty.card', string='Loyalty Card', readonly=True, copy=False)
    tk_loyalty_points = fields.Float(string='Points Earned', readonly=True, copy=False)

    def _tk_check_out(self, settlements=None):
        res = super()._tk_check_out(settlements)
        self._tk_award_points()
        return res

    def _tk_loyalty_amount(self, tax_included=True):
        """What the stay spent: the charges of its folios."""
        self.ensure_one()
        return sum(self.folio_ids.mapped('amount_total' if tax_included else 'amount_untaxed'))

    def _tk_points_for(self, program):
        """Points of this stay under the program's rules (Odoo's: per order, per unit, per money)."""
        self.ensure_one()
        points = 0.0
        nights = sum(self.line_ids.mapped('nights'))
        for rule in program.rule_ids.filtered('active'):
            amount = self._tk_loyalty_amount(rule.minimum_amount_tax_mode == 'incl')
            if nights < rule.minimum_qty or self.currency_id.compare_amounts(amount, rule.minimum_amount) < 0:
                continue
            if rule.reward_point_mode == 'order':
                points += rule.reward_point_amount
            elif rule.reward_point_mode == 'unit':
                points += rule.reward_point_amount * nights
            elif rule.reward_point_mode == 'money':
                points += rule.reward_point_amount * self._tk_loyalty_amount()
        return round(points, 2)

    def _tk_award_points(self):
        for reservation in self.filtered(lambda r: not r.tk_loyalty_card_id and r.property_id.tk_loyalty_program_id):
            program = reservation.property_id.tk_loyalty_program_id.sudo()
            day = reservation.property_id.business_date
            if not program.active or (program.date_from and day < program.date_from) or \
                    (program.date_to and day > program.date_to):
                continue
            points = reservation._tk_points_for(program)
            if not points:
                continue
            partner = reservation.partner_id
            Card = self.env['loyalty.card'].sudo()
            card = Card.search([('program_id', '=', program.id), ('partner_id', '=', partner.id)], limit=1) \
                or Card.create({'program_id': program.id, 'partner_id': partner.id, 'points': 0})
            self.env['loyalty.history'].sudo().create({
                'card_id': card.id, 'issued': points, 'used': 0, 'order_model': ORDER_MODEL,
                'order_id': reservation.id,
                'description': self.env._("Stay %(stay)s, %(nights)s night(s)", stay=reservation.name,
                                          nights=sum(reservation.line_ids.mapped('nights'))),
            })
            card.points += points
            reservation.write({'tk_loyalty_card_id': card.id, 'tk_loyalty_points': points})
            reservation.message_post(body=self.env._("%(points)s earned on %(card)s.",
                                                     points=card._format_points(points), card=card.code))


class TkResortFolio(models.Model):
    _inherit = 'tk.resort.folio'

    tk_wallet_count = fields.Integer(compute='_compute_tk_wallet_count')

    def _tk_wallets(self):
        """The payer's eWallet cards with money on them."""
        self.ensure_one()
        return self.env['loyalty.card'].sudo().search([
            ('program_type', '=', 'ewallet'), ('points', '>', 0),
            ('partner_id', 'child_of', self.partner_id.commercial_partner_id.id),
            ('company_id', 'in', [self.company_id.id, False])])

    def _compute_tk_wallet_count(self):
        for folio in self:
            folio.tk_wallet_count = len(folio._tk_wallets()) if folio.partner_id else 0

    def _tk_amount_due(self):
        self.ensure_one()
        return sum(move.amount_residual for move in self.invoice_ids
                   if move.state == 'posted' and move.payment_state not in ('paid', 'in_payment', 'reversed'))

    def _tk_pay_with_wallet(self, card, amount=None):
        """Pay the folio's open invoices from the eWallet card (at most its balance); returns what was paid."""
        self.ensure_one()
        card = card.sudo()
        if card.program_type != 'ewallet' or card not in self._tk_wallets():
            raise UserError(self.env._("%(card)s is not an eWallet of %(payer)s with money on it.",
                                       card=card.code, payer=self.partner_id.name))
        due = self._tk_amount_due()
        pay = self.currency_id.round(min(card.points, due, amount if amount is not None else due))
        if self.currency_id.compare_amounts(pay, 0) <= 0:
            raise UserError(self.env._("%(folio)s has no invoice to pay: invoice it first (at check-out).",
                                       folio=self.name))
        self._tk_register_payment(card.program_id._tk_wallet_journal(), pay)
        self.env['loyalty.history'].sudo().create({
            'card_id': card.id, 'issued': 0, 'used': pay, 'order_model': self._name, 'order_id': self.id,
            'description': self.env._("Folio %(folio)s", folio=self.name)})
        card.points -= pay
        self.message_post(body=self.env._("%(amount)s paid from eWallet %(card)s.",
                                          amount=card._format_points(pay), card=card.code))
        return pay

    def action_pay_wallet(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Pay from eWallet"),
            'res_model': 'tk.resort.wallet.wizard', 'view_mode': 'form', 'target': 'new',
            'context': {'default_folio_id': self.id},
        }
