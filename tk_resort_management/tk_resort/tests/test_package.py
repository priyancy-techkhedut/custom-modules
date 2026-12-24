# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestPackages(TkResortFolioCase):
    """Half board on the Best Available rate: breakfast included in the price (15 per adult, 8 per child),
    dinner added on top (30 per adult, 15 per child). The room is 100 a night for two, +10 a child."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Product = cls.env['product.product']
        cls.breakfast, cls.dinner, cls.transfer = Product.create([
            {'name': name, 'type': 'service', 'taxes_id': [(6, 0, cls.vat.ids)]}
            for name in ('Breakfast', 'Dinner', 'Airport transfer')])
        cls.package = cls.env['tk.resort.package'].create({
            'name': 'Half Board', 'meal_plan_id': cls.env.ref('tk_resort.meal_plan_hb').id,
            'component_ids': [
                (0, 0, {'name': 'Breakfast', 'product_id': cls.breakfast.id, 'basis': 'person_night',
                        'amount': 15, 'child_amount': 8, 'included': True}),
                (0, 0, {'name': 'Dinner', 'product_id': cls.dinner.id, 'basis': 'person_night',
                        'amount': 30, 'child_amount': 15, 'included': False}),
            ]})
        cls.bar.package_id = cls.package
        cls.Pricing = cls.env['tk.resort.pricing']

    def postings(self, reservation, source):
        return reservation.folio_ids.line_ids.filtered(lambda posting: posting.source == source)

    def test_included_and_added_services(self):
        quote = self.Pricing._tk_quote(self.bar, self.type_room, self.day(10), self.day(12), 2, 0)
        self.assertEqual([(n['amount'], n['services_amount']) for n in quote['nights']], [(160, 90), (160, 90)])
        self.assertEqual((quote['room_total'], quote['services_total']), (320, 180))
        quote = self.Pricing._tk_quote(self.bar, self.type_room, self.day(10), self.day(11), 2, 1)
        self.assertEqual((quote['nights'][0]['amount'], quote['nights'][0]['services_amount']), (185, 113))
        self.assertEqual(self.bar.meal_plan_id, self.env.ref('tk_resort.meal_plan_hb'))

    def test_services_stay_out_of_the_tourist_tax(self):
        self.env['tk.resort.tourist.tax'].create({'name': 'Levy', 'property_id': self.property.id,
                                                  'basis': 'percent', 'percent': 10})
        quote = self.Pricing._tk_quote(self.bar, self.type_room, self.day(10), self.day(12), 2, 0)
        self.assertEqual(quote['tourist_tax'], 14.0, "10 % of the room share, 70 a night")
        reservation = self.book(start=10, nights=2)
        self.assertEqual(reservation.line_ids.tourist_tax_amount, 14.0)
        night = reservation.line_ids.night_ids[0]
        night.amount = 180          # the front desk adds 20 to the room: the tax follows the room share
        self.assertEqual(reservation.line_ids.tourist_tax_amount, 16.0)

    def test_a_posted_night_is_split_by_product(self):
        reservation = self.in_house(nights=2)
        self.audit()
        room = self.postings(reservation, 'room')
        services = self.postings(reservation, 'package')
        self.assertEqual(room.price_unit, 70.0)
        self.assertEqual(sorted(services.mapped(lambda p: (p.product_id.name, p.price_unit))),
                         [('Breakfast', 30.0), ('Dinner', 60.0)])
        self.assertEqual(services.mapped('tax_ids'), self.vat)
        self.assertEqual(sum((room | services).mapped('price_subtotal')), 160.0)
        self.assertEqual(self.Audit.search([], limit=1, order='id desc').room_amount, 77.0, "rooms only, taxed")
        self.assertFalse(reservation._tk_post_night(reservation.line_ids, self.day(0)), "posted once")

    def test_services_go_with_the_room(self):
        reservation = self.in_house(nights=1)
        agent_folio = self.env['tk.resort.folio'].create({
            'reservation_id': reservation.id, 'partner_id': self.agent.id, 'pays_room': True})
        self.audit()
        self.assertEqual(set(self.postings(reservation, 'package').folio_id.ids), {agent_folio.id})

    def test_per_stay_services_fall_on_the_arrival_night(self):
        self.package.component_ids = [(0, 0, {'name': 'Transfer', 'product_id': self.transfer.id,
                                              'basis': 'unit_stay', 'amount': 50, 'included': False})]
        quote = self.Pricing._tk_quote(self.bar, self.type_room, self.day(10), self.day(13), 2, 0)
        self.assertEqual([n['amount'] for n in quote['nights']], [210, 160, 160])
        reservation = self.in_house(nights=3, unit=self.room_1)
        self.audit()
        # mid-stay move to another unit keeping the prices: the moved nights hold no transfer
        reservation.line_ids._tk_move(self.room_2, move_date=self.day(1), keep_price=True)
        self.audit()
        self.audit()
        transfers = self.postings(reservation, 'package').filtered(lambda p: p.product_id == self.transfer)
        self.assertEqual((len(transfers), transfers.night_date), (1, self.day(0)))
        self.assertEqual(len(self.postings(reservation, 'room')), 3)

    def test_included_services_cannot_cost_more_than_the_night(self):
        cheap = self.env['tk.resort.rate.plan'].create({
            'name': 'Cheap', 'code': 'CHP', 'property_id': self.property.id, 'package_id': self.package.id,
            'price_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'price': 20})]})
        quote = self.Pricing._tk_quote(cheap, self.type_room, self.day(10), self.day(11), 2, 0)
        self.assertIn('more than the night', ' '.join(quote['hard_reasons']))
        with self.assertUserError('more than the night'):
            self.book(start=10, nights=1, plan=cheap)

    def test_a_derived_plan_sells_its_parents_package(self):
        self.assertEqual(self.nr._tk_package(), self.package)
        quote = self.Pricing._tk_quote(self.nr, self.type_room, self.day(10), self.day(11), 2, 0)
        self.assertEqual((quote['nights'][0]['amount'], quote['nights'][0]['services_amount']), (150, 90))

    def test_prices_frozen_at_booking(self):
        reservation = self.in_house(nights=1)
        self.package.component_ids.filtered(lambda c: c.product_id == self.breakfast).amount = 20
        self.audit()
        services = {p.product_id: p.price_unit for p in self.postings(reservation, 'package')}
        self.assertEqual(sum(services.values()), 90.0, "the frozen services amount")
        self.assertEqual(services, {self.breakfast: 36.0, self.dinner: 54.0}, "split as the package says today")
        self.assertEqual(self.postings(reservation, 'room').price_unit, 70.0)

    def test_package_gone_after_booking(self):
        reservation = self.in_house(nights=1)
        self.bar.package_id = False
        self.audit()
        services = self.postings(reservation, 'package')
        self.assertEqual((services.product_id.default_code, services.price_unit), ('TK-RESORT-PACKAGE', 90.0))

    def test_a_night_cannot_cost_less_than_its_services(self):
        reservation = self.book(start=10, nights=1)
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            reservation.line_ids.night_ids.amount = 50
            self.env.flush_all()
