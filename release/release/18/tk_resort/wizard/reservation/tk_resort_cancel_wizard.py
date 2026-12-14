# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class TkResortCancelWizard(models.TransientModel):
    _name = 'tk.resort.cancel.wizard'
    _description = 'Cancel Reservation'

    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade')
    currency_id = fields.Many2one(related='reservation_id.currency_id')
    cancel_policy_id = fields.Many2one(related='reservation_id.cancel_policy_id')
    free_cancel_until = fields.Date(related='reservation_id.free_cancel_until')
    fee = fields.Monetary(string='Cancellation Fee', compute='_compute_fee',
                          help="What the cancellation policy charges today. It is posted to the guest's folio.")
    waive_fee = fields.Boolean(groups='tk_resort.group_tk_resort_manager',
                               help="Cancel without charging the fee (a goodwill gesture).")
    reason = fields.Text(required=True)

    @api.depends('reservation_id')
    def _compute_fee(self):
        for wizard in self:
            wizard.fee = wizard.reservation_id._tk_cancel_fee()

    def action_confirm(self):
        self.ensure_one()
        waive = self.env.user.has_group('tk_resort.group_tk_resort_manager') and self.sudo().waive_fee
        self.reservation_id._tk_cancel(reason=self.reason, fee=0.0 if waive else self.fee)
        return {'type': 'ir.actions.act_window_close'}
