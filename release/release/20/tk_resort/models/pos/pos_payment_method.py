# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Charge to Room, accounted once.

The payment method's journal is a dedicated "Room Charges" journal whose incoming payments go to a *Room Charges
to Folios* account. At session closing, Odoo books the outlet's sales and taxes against that account; the folio
gets the items, booked to the same account without taxes; the guest's invoice at check-out clears it."""
from odoo import api, fields, models
from odoo.exceptions import UserError


class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    tk_charge_to_room = fields.Boolean(
        string='Charge to Room', help="The amount goes to the folio of a guest in house, chosen at the till.")

    @api.model
    def _load_pos_data_fields(self, config):
        return super()._load_pos_data_fields(config) + ['tk_charge_to_room']

    def _tk_room_charge_account(self):
        """The transfer account between the outlet's sales and the folios: the journal's incoming payments
        account."""
        self.ensure_one()
        account = self.journal_id.inbound_payment_method_line_ids.payment_account_id[:1]
        if not account:
            raise UserError(self.env._(
                "%(method)s needs its own journal whose incoming payments go to a Room Charges account. Use "
                "“Set Up Charge to Room” on the Point of Sale.", method=self.name))
        return account


class PosConfig(models.Model):
    _inherit = 'pos.config'

    tk_property_id = fields.Many2one('tk.resort.property', string='Resort Property', ondelete='set null',
                                     help="Guests of this property can charge to their room here. Empty: any "
                                          "property of the company.")
    tk_room_charge_enabled = fields.Boolean(compute='_compute_tk_room_charge_enabled')

    @api.depends('payment_method_ids.tk_charge_to_room')
    def _compute_tk_room_charge_enabled(self):
        for config in self:
            config.tk_room_charge_enabled = any(config.payment_method_ids.mapped('tk_charge_to_room'))

    def _tk_properties(self):
        self.ensure_one()
        return self.tk_property_id or self.env['tk.resort.property'].sudo().search(
            [('company_id', '=', self.company_id.id)])

    def action_tk_setup_room_charge(self):
        """Create (once per company) the Room Charges account, journal and payment method; add the method here."""
        for config in self:
            config.payment_method_ids |= config._tk_room_charge_method()
        return True

    def _tk_room_charge_method(self):
        self.ensure_one()
        company = self.company_id
        Method = self.env['pos.payment.method'].sudo().with_company(company)
        method = Method.search([('tk_charge_to_room', '=', True), ('company_id', '=', company.id)], limit=1)
        if method:
            return method
        Account = self.env['account.account'].sudo().with_company(company)
        start = Account.search([('account_type', '=', 'asset_current')], order='code', limit=1).code or '1000'
        account = Account.create({
            'name': self.env._("Room Charges to Folios"), 'code': Account._search_new_account_code(start),
            'account_type': 'asset_current', 'reconcile': True,
        })
        Journal = self.env['account.journal'].sudo().with_company(company)
        code = next(c for c in ('RCHG', 'RCHG2', 'RCHG3', 'RCH9') if not Journal.search_count(
            [('code', '=', c), ('company_id', '=', company.id)]))
        journal = Journal.create({'name': self.env._("Room Charges"), 'code': code, 'type': 'bank',
                                  'company_id': company.id, 'tk_resort_clearing': True})
        journal.inbound_payment_method_line_ids.write({'payment_account_id': account.id})
        return Method.create({'name': self.env._("Charge to Room"), 'journal_id': journal.id, 'type': 'bank',
                              'tk_charge_to_room': True, 'company_id': company.id})
