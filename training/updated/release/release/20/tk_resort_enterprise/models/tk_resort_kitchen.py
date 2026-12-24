# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Room service on the kitchen display (plan 15.2, item 11, Odoo's preparation display).

An order from a unit's QR code (the resort app's "Room Service" floor: one table per unit) reaches the kitchen named
after the unit, not "T12", with a line saying it is delivered to the room. Only the unit shows: the guest's name stays
off the kitchen screen. 20.0: the screen names the ticket itself (static/src/prep_display/order.js)."""
from odoo import api, fields, models


class PosOrder(models.Model):
    _inherit = 'pos.order'

    tk_room_delivery = fields.Char(string='Deliver to Room', compute='_compute_tk_room_delivery', store=True,
                                   help="The unit the order is delivered to (room service).")

    @api.depends('table_id.tk_unit_id', 'self_ordering_table_id.tk_unit_id')
    def _compute_tk_room_delivery(self):
        for order in self:
            order.tk_room_delivery = (order.self_ordering_table_id or order.table_id).tk_unit_id.name or False

    @api.model
    def _load_pos_preparation_data_fields(self):
        return super()._load_pos_preparation_data_fields() + ['tk_room_delivery']

