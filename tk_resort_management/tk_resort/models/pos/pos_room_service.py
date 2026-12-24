# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Room service ordered from the unit, with Odoo's self-order (QR menu + ordering): each unit is a table of a
"Room Service" floor, its QR code card lies in the unit. An order from that table arrives at the till already
linked to the guest staying in the unit; staff deliver it and charge it to the room."""
import base64

from odoo import Command, api, fields, models
from odoo.exceptions import UserError


class RestaurantFloor(models.Model):
    _inherit = 'restaurant.floor'

    tk_room_service = fields.Boolean(string='Room Service', help="One table per resort unit, for in-room ordering.")

    def _tk_qr(self, value, size=220):
        png = self.env['ir.actions.report'].barcode('QR', value, width=size, height=size)
        return 'data:image/png;base64,' + base64.b64encode(png).decode()


class RestaurantTable(models.Model):
    _inherit = 'restaurant.table'

    tk_unit_id = fields.Many2one('tk.resort.unit', string='Resort Unit', ondelete='cascade', index='btree_not_null',
                                 help="Orders from this table's QR code are for the guest staying in this unit.")


class PosOrder(models.Model):
    _inherit = 'pos.order'

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        orders._tk_link_room_service()
        return orders

    def _tk_link_room_service(self):
        """An order from a unit's table is for the guest in that unit (if any)."""
        Reservation = self.env['tk.resort.reservation'].sudo()
        for order in self.filtered(lambda order: not order.tk_stay_ref):
            unit = (order.self_ordering_table_id or order.table_id).tk_unit_id
            if not unit:
                continue
            stay = Reservation.search([('state', '=', 'checked_in'), ('line_ids.unit_id', '=', unit.id)], limit=1)
            if stay:
                order.write({'tk_stay_ref': stay.id, 'tk_stay_label': stay._tk_summary()})


class PosConfig(models.Model):
    _inherit = 'pos.config'

    def action_tk_room_service(self):
        """A "Room Service" floor with one table per unit, QR ordering switched on, the QR cards to print."""
        self.ensure_one()
        units = self.env['tk.resort.unit'].search([('property_id', 'in', self._tk_properties().ids),
                                                   ('booking_mode', '=', 'night')], order='property_id, sequence, name')
        Floor = self.env['restaurant.floor'].sudo()
        floor = Floor.search([('tk_room_service', '=', True), ('pos_config_ids', 'in', self.id)], limit=1)
        if not floor:
            floor = Floor.create({'name': self.env._("Room Service"), 'tk_room_service': True,
                                  'pos_config_ids': [(4, self.id)]})
        number = max(floor.table_ids.mapped('table_number') or [0])
        Table = self.env['restaurant.table'].sudo()
        for index, unit in enumerate(units - floor.table_ids.tk_unit_id):
            number += 1
            Table.create({'floor_id': floor.id, 'table_number': number, 'tk_unit_id': unit.id,
                          'seats': unit.unit_type_id.max_occupancy or 2,
                          'floor_plan_layout': {'left': 20 + (number - 1) % 8 * 110, 'top': 20 + (number - 1) // 8 * 110,
                                                'width': 100, 'height': 100, 'shape': 'square'}})
        vals = {'self_ordering_mode': 'mobile', 'self_ordering_service_mode': 'table',
                'self_ordering_pay_after': 'meal'}
        if not self.module_pos_restaurant:
            if self.current_session_id:
                raise UserError(self.env._("Close the session of %(outlet)s first: it becomes a restaurant (tables).",
                                           outlet=self.name))
            vals['module_pos_restaurant'] = True
        if not self.self_ordering_default_user_id:
            if not self.env.user.has_group('point_of_sale.group_pos_user'):
                raise UserError(self.env._("Set the self-order user of %(outlet)s (a point of sale user) first.",
                                           outlet=self.name))
            vals['self_ordering_default_user_id'] = self.env.user.id
        self.sudo().write(vals)
        self._tk_room_service_look()
        return self.env.ref('tk_resort.action_report_tk_resort_room_service_qr').report_action(floor)

    def _tk_room_service_look(self):
        """The guests' menu looks like the resort, not like Odoo's samples: the resort's photo on its welcome screen
        (in place of Odoo's sample pictures only, never of the resort's own), its logo and name."""
        self.ensure_one()
        prop = self._tk_properties()[:1].sudo()
        if not prop:
            return
        config = self.sudo()
        homes = config.self_ordering_image_home_ids
        samples = homes.filtered(lambda image: (image.url or '').startswith('/pos_self_order/static/img/'))
        vals = {}
        if prop.image_1024 and samples and samples == homes:
            vals['self_ordering_image_home_ids'] = [Command.set([]), Command.create(
                {'name': prop.name, 'raw': prop.image_1024.content, 'res_model': 'pos.config'})]
        if prop.logo and not config.self_ordering_image_brand:
            vals['self_ordering_image_brand'] = prop.logo
        if not config.self_ordering_image_brand_name:
            vals['self_ordering_image_brand_name'] = prop.name
        if vals:
            config.write(vals)
            if 'self_ordering_image_home_ids' in vals:
                samples.unlink()

    def _tk_room_service_cards(self, floor):
        """[{'unit', 'url'}] of the floor's tables, in unit order."""
        self.ensure_one()
        base = self.get_base_url()
        return [{'unit': table.tk_unit_id.name, 'url': base + self._get_self_order_route(table.id)}
                for table in floor.table_ids.filtered('tk_unit_id').sorted('table_number')]

