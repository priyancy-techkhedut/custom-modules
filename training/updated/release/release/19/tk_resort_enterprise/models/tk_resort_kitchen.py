# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Room service on the kitchen display (plan 15.2, item 11, Odoo's preparation display).

An order from a unit's QR code (the resort app's "Room Service" floor: one table per unit) reaches the kitchen named
after the unit, not "T12", with a line saying it is delivered to the room. Only the unit shows: the guest's name stays
off the kitchen screen."""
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


class PosPrepOrder(models.Model):
    _inherit = 'pos.prep.order'

    @api.depends('pos_order_id.tk_room_delivery')
    def _compute_order_name(self):
        super()._compute_order_name()
        for prep_order in self.filtered(lambda prep_order: prep_order.pos_order_id.tk_room_delivery):
            prep_order.order_name = prep_order.pos_order_id.tk_room_delivery
