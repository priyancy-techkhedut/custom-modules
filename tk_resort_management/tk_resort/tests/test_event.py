# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, timedelta

from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestEvents(TkResortFolioCase):
    """The Coral Ballroom (1,000 a day; 120 at a banquet, 200 in theatre); a dinner menu at 55 a guest, wine at 30
    a bottle; 10 % tax on all."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Product = cls.env['product.product']
        rental, cls.menu, cls.wine = Product.create([
            {'name': name, 'type': 'service', 'list_price': price, 'taxes_id': [(6, 0, cls.vat.ids)]}
            for name, price in (('Ballroom rental', 1000), ('Gala dinner menu', 55), ('House wine', 30))])
        cls.banquet = cls.env.ref('tk_resort.event_layout_banquet')
        cls.ballroom, cls.terrace = cls.env['tk.resort.venue'].create([
            {'name': 'Coral Ballroom', 'property_id': cls.property.id, 'product_id': rental.id,
             'layout_ids': [(0, 0, {'layout_id': cls.banquet.id, 'capacity': 120}),
                            (0, 0, {'layout_id': cls.env.ref('tk_resort.event_layout_theatre').id, 'capacity': 200})]},
            {'name': 'Sunset Terrace', 'property_id': cls.property.id}])
        cls.organiser = cls.env['res.partner'].create({'name': 'Atoll Pharma', 'is_company': True,
                                                       'email': 'events@atoll.example'})
        cls.evening = datetime(2027, 3, 10, 14, 0)

    def event(self, venue=None, start=None, hours=5, attendees=100, **values):
        start = start or self.evening
        return self.env['tk.resort.event'].create({
            'name': 'Gala Dinner', 'partner_id': self.organiser.id, 'property_id': self.property.id,
            'venue_id': (venue or self.ballroom).id, 'layout_id': self.banquet.id, 'start': start,
            'end': start + timedelta(hours=hours), 'attendees': attendees, **values})

    def beo(self, event):
        event.action_add_venue_rental()
        event.line_ids = [
            (0, 0, {'department': 'food', 'product_id': self.menu.id, 'name': 'Gala dinner menu', 'per_guest': True,
                    'price_unit': 55, 'time': 19.5, 'note': '12 vegetarian'}),
            (0, 0, {'department': 'beverage', 'product_id': self.wine.id, 'name': 'House wine', 'quantity': 20,
                    'price_unit': 30, 'time': 19.0}),
            (0, 0, {'department': 'setup', 'name': 'Round tables of 10', 'quantity': 1, 'time': 16.0}),
        ]
        return event

    def test_quotation(self):
        event = self.beo(self.event())
        self.assertTrue(event.reference.startswith('EVT/'))
        self.assertEqual((event.amount_untaxed, event.amount_tax, event.amount_total), (7100.0, 710.0, 7810.0))
        event.attendees = 110
        self.assertEqual(event.line_ids.filtered('per_guest').quantity, 110, "per guest follows the count")
        action = event.action_send_quote()
        self.assertEqual(action['context']['default_template_id'],
                         self.env.ref('tk_resort.mail_template_tk_resort_event_quote').id)

    def test_a_venue_is_never_double_booked(self):
        first = self.event()
        first.action_confirm()
        second = self.event(start=self.evening + timedelta(hours=3))
        with self.assertUserError('Coral Ballroom is taken'):
            second.action_confirm()
        self.event(venue=self.terrace, start=self.evening + timedelta(hours=3)).action_confirm()
        first.action_cancel()
        second.action_confirm()
        self.assertEqual(second.state, 'confirmed')

    def test_area_in_the_property_unit(self):
        self.property.area_uom = 'ft2'
        self.assertEqual(self.ballroom.area_uom, 'ft2')

    def test_capacity_of_the_layout(self):
        with self.assertUserError('seats 120 in Banquet, not 150'):
            self.event(attendees=150).action_confirm()

    def test_billed_to_the_organiser(self):
        event = self.beo(self.event())
        event.action_confirm()
        event.action_done()
        invoice = event.invoice_id
        self.assertEqual((invoice.state, invoice.partner_id, invoice.amount_total), ('posted', self.organiser, 7810.0))
        self.assertEqual(invoice.invoice_origin, event.reference)

    def test_billed_to_a_stay(self):
        stay = self.in_house(nights=2)
        event = self.beo(self.event(reservation_id=stay.id))
        event.action_confirm()
        event.action_done()
        self.assertFalse(event.invoice_id)
        postings = stay.folio_ids.line_ids.filtered(lambda p: p.origin == event.reference)
        self.assertEqual(sum(postings.mapped('price_total')), 7810.0)

    def test_documents(self):
        event = self.beo(self.event(kitchen_notes='Nut-free kitchen'))
        Report = self.env['ir.actions.report']
        quote = Report._render_qweb_html('tk_resort.report_event_quote', event.ids)[0].decode()
        self.assertIn('7,810.00', quote)
        beo = Report._render_qweb_html('tk_resort.report_event_beo', event.ids)[0].decode()
        self.assertIn('Nut-free kitchen', beo)
        self.assertNotIn('7,810.00', beo, "no prices for the teams")
        self.assertLess(beo.index('Round tables of 10'), beo.index('House wine'))
        self.assertLess(beo.index('House wine'), beo.index('Gala dinner menu'), "in running order")
