# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Room service on the kitchen display: the ticket is named after the unit and says it goes to the room."""
from odoo.tests import HttpCase, tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase
from odoo.addons.tk_resort.tests.test_pos import setup_outlet


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestKitchenDisplay(TkResortFolioCase):

    def test_room_service_ticket(self):
        setup_outlet(self.env, self.property, self.vat)
        stay = self.in_house(nights=2, unit=self.room_1)
        admin = self.env.ref('base.user_admin')
        service = self.env['pos.config'].create({'name': 'In-Room Dining', 'payment_method_ids': [(6, 0, [])],
                                                 'tk_property_id': self.property.id})
        service.with_user(admin).action_tk_room_service()
        service.action_tk_setup_room_charge()
        # this outlet's kitchen, made before its session opens (Odoo refuses changes while one is open)
        display = self.env['pos.prep.display'].create({'name': 'Kitchen', 'pos_config_ids': [(6, 0, service.ids)]})
        service.open_ui()
        floor = self.env['restaurant.floor'].search([('tk_room_service', '=', True),
                                                     ('pos_config_ids', 'in', service.id)])
        table = floor.table_ids.filtered(lambda t: t.tk_unit_id == self.room_1)
        order = self.env['pos.order'].create({
            'session_id': service.current_session_id.id, 'self_ordering_table_id': table.id, 'amount_tax': 0,
            'amount_total': 0, 'amount_paid': 0, 'amount_return': 0})
        self.assertEqual(order.tk_room_delivery, 'R-1')
        self.assertEqual(order.tk_stay_ref, stay.id)
        ticket = self.env['pos.prep.order'].create({'pos_order_id': order.id})
        self.assertEqual(ticket.order_name, 'R-1', "named after the unit, not the table number")
        sent = display._get_preparation_display_order_additional_info(
            self.env['pos.prep.state'], self.env['pos.prep.line'], ticket)
        self.assertEqual(sent['pos.order'][0]['tk_room_delivery'], 'R-1', "what the display receives")
        self.assertNotIn('partner_id', sent['pos.order'][0], "no guest name on the kitchen screen")
        walk_in = self.env['pos.order'].create({
            'session_id': service.current_session_id.id, 'amount_tax': 0, 'amount_total': 0, 'amount_paid': 0,
            'amount_return': 0})
        self.assertFalse(walk_in.tk_room_delivery)


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestKitchenDisplayScreen(TkResortFolioCase, HttpCase):
    """The ticket on the kitchen screen itself (Chrome)."""

    def test_the_ticket_says_deliver_to_the_room(self):
        setup_outlet(self.env, self.property, self.vat)
        self.in_house(nights=2, unit=self.room_1)
        admin = self.env.ref('base.user_admin')
        service = self.env['pos.config'].create({'name': 'In-Room Dining', 'payment_method_ids': [(6, 0, [])],
                                                 'tk_property_id': self.property.id})
        service.with_user(admin).action_tk_room_service()
        service.action_tk_setup_room_charge()
        display = self.env['pos.prep.display'].create({'name': 'Kitchen', 'pos_config_ids': [(6, 0, service.ids)]})
        service.open_ui()
        table = self.env['restaurant.table'].search([('floor_id.pos_config_ids', 'in', service.id),
                                                     ('tk_unit_id', '=', self.room_1.id)])
        club = self.env['product.product'].create({'name': 'Club sandwich', 'type': 'consu', 'list_price': 14,
                                                   'available_in_pos': True})
        order = self.env['pos.order'].create({
            'session_id': service.current_session_id.id, 'self_ordering_table_id': table.id, 'amount_tax': 0,
            'amount_total': 14, 'amount_paid': 0, 'amount_return': 0,
            'lines': [(0, 0, {'product_id': club.id, 'qty': 1, 'price_unit': 14, 'price_subtotal': 14,
                              'price_subtotal_incl': 14, 'full_product_name': 'Club sandwich'})]})
        self.env['pos.prep.order'].process_order(order.id)
        self.browser_js(f'/pos_preparation_display/web?display_id={display.id}', """
            const started = Date.now();
            const look = () => {
                const line = document.querySelector('.o_tk_room_delivery');
                if (line && line.textContent.includes('R-1')) {
                    console.log('test successful');
                } else if (Date.now() - started > 20000) {
                    console.error('no room service line on the ticket: ' + document.body.innerText.slice(0, 300));
                } else {
                    setTimeout(look, 200);
                }
            };
            look();
        """, login='admin', timeout=90)
