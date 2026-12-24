# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    tk_folio_id = fields.Many2one('tk.resort.folio', string='Folio', index='btree_not_null', copy=False,
                                  readonly=True, ondelete='restrict')
    tk_reservation_id = fields.Many2one(related='tk_folio_id.reservation_id', string='Reservation')
    tk_is_deposit = fields.Boolean(string='Resort Deposit', copy=False, readonly=True)
    tk_deducted_by_id = fields.Many2one('account.move', string='Deducted On', copy=False, readonly=True,
                                        help="The final invoice that deducts this deposit.")

    def _invoice_paid_hook(self):
        """A deposit paid (at the desk or online) confirms the reservation it holds."""
        res = super()._invoice_paid_hook()
        for move in self.filtered(lambda move: move.tk_is_deposit and move.tk_folio_id):
            reservation = move.tk_folio_id.reservation_id.sudo()
            if reservation.state == 'hold':
                reservation.action_confirm()
                reservation.message_post(body=self.env._("Deposit %(invoice)s paid: confirmed.", invoice=move.name))
        return res


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    tk_resort_clearing = fields.Boolean(
        string='Resort Clearing Journal', copy=False,
        help="Moves money between the resort's own books (room charges from the outlets, guests' eWallets): it "
             "is not offered at the desk to pay a folio.")
