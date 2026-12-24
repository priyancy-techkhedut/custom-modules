# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime
from unittest.mock import patch

import pytz

from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestEntitlements(TkResortFolioCase):
    """All inclusive on the Best Available rate: drinks without limit, one dinner per guest per day, cocktails up
    to 20 a guest a day, beer for adults only and only at the pool bar."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Category = cls.env['product.category']
        cls.drinks = Category.create({'name': 'Drinks'})
        cls.cocktails = Category.create({'name': 'Cocktails', 'parent_id': cls.drinks.id})
        cls.food = Category.create({'name': 'Food'})
        Product = cls.env['product.product']
        cls.juice = Product.create({'name': 'Juice', 'categ_id': cls.drinks.id, 'list_price': 4})
        cls.mojito = Product.create({'name': 'Mojito', 'categ_id': cls.cocktails.id, 'list_price': 12})
        cls.beer = Product.create({'name': 'Beer', 'categ_id': cls.drinks.id, 'list_price': 5})
        cls.dinner = Product.create({'name': 'Dinner buffet', 'categ_id': cls.food.id, 'list_price': 35})
        cls.steak = Product.create({'name': 'Steak', 'categ_id': cls.food.id, 'list_price': 30})
        cls.pool_bar, cls.restaurant = cls.env['pos.config'].create([
            {'name': name, 'payment_method_ids': [(6, 0, [])]} for name in ('Pool Bar', 'Restaurant')])
        cls.package = cls.env['tk.resort.package'].create({
            'name': 'All Inclusive', 'meal_plan_id': cls.env.ref('tk_resort.meal_plan_ai').id,
            'entitlement_ids': [
                (0, 0, {'name': 'Beer at the pool', 'product_ids': [(6, 0, cls.beer.ids)],
                        'outlet_ids': [(6, 0, cls.pool_bar.ids)], 'quantity': 3, 'adults_only': True}),
                (0, 0, {'name': 'Cocktails', 'categ_ids': [(6, 0, cls.cocktails.ids)], 'max_amount': 20}),
                (0, 0, {'name': 'Soft drinks', 'product_ids': [(6, 0, cls.juice.ids)]}),
                (0, 0, {'name': 'Dinner', 'product_ids': [(6, 0, cls.dinner.ids)], 'quantity': 1}),
            ]})
        cls.bar.package_id = cls.package

    def items(self, *pairs):
        return [{'product': product, 'quantity': quantity, 'price_unit': product.lst_price}
                for product, quantity in pairs]

    def at(self, hour, minute=0):
        local = pytz.timezone(self.property.tz).localize(datetime(2027, 3, 1, hour, minute))
        return patch.object(type(self.property), '_tk_local_now', lambda _self: local)

    def test_what_a_stay_covers(self):
        stay = self.in_house(nights=2, adults=2)
        self.assertEqual(stay.tk_meal_plan_codes, 'AI')
        covered = stay._tk_cover(self.items((self.juice, 10), (self.steak, 1), (self.dinner, 3), (self.mojito, 4)))
        self.assertEqual(covered, [10, 0, 2, 3], "soft drinks free, no steak, a dinner each, 40 of cocktails")
        self.assertEqual(stay._tk_cover(self.items((self.beer, 4)), outlet=self.restaurant), [0])
        self.assertEqual(stay._tk_cover(self.items((self.beer, 8)), outlet=self.pool_bar), [6])

    def test_products_named_narrow_the_categories(self):
        """Owner's choice (2026-10-23): a line with categories and products covers only the products named."""
        self.package.entitlement_ids.filtered(lambda e: e.name == 'Cocktails').product_ids = self.juice
        stay = self.in_house(nights=1, adults=2)
        self.assertEqual(stay._tk_cover(self.items((self.mojito, 1))), [0], "a cocktail not named is paid")

    def test_children_count_except_for_adults_only(self):
        stay = self.in_house(nights=1, adults=1, children=1)
        self.assertEqual(stay._tk_cover(self.items((self.beer, 9)), outlet=self.pool_bar), [3])
        self.assertEqual(stay._tk_cover(self.items((self.dinner, 9))), [2])

    def test_consumption_uses_up_the_day(self):
        stay = self.in_house(nights=2, adults=2)
        redemptions = stay._tk_consume(self.items((self.dinner, 2), (self.juice, 3)), 'Order 1', outlet=self.restaurant)
        self.assertEqual(sorted(redemptions.mapped(lambda r: (r.product_id.name, r.quantity, r.amount))),
                         [('Dinner buffet', 2.0, 70.0), ('Juice', 3.0, 12.0)])
        self.assertEqual(redemptions.outlet_id, self.restaurant)
        self.assertEqual(stay._tk_cover(self.items((self.dinner, 1))), [0], "both dinners had today")
        # two outlets at once: served anyway, recorded beyond the allowance
        late = stay._tk_consume(self.items((self.dinner, 1)), 'Order 2')
        self.assertTrue(late.over_allowance)
        self.audit()
        self.assertEqual(stay._tk_cover(self.items((self.dinner, 1))), [1], "a new business day")

    def test_hours(self):
        stay = self.in_house(nights=1)
        self.package.entitlement_ids.filtered(lambda e: e.name == 'Soft drinks').write(
            {'hour_from': 18, 'hour_to': 2})
        with self.at(17, 30):
            self.assertEqual(stay._tk_cover(self.items((self.juice, 1))), [0])
        with self.at(23, 0):
            self.assertEqual(stay._tk_cover(self.items((self.juice, 1))), [1])
        with self.at(1, 15):
            self.assertEqual(stay._tk_cover(self.items((self.juice, 1))), [1], "after midnight")

    def test_only_stays_in_house(self):
        stay = self.book(start=0, nights=2)
        self.assertEqual(stay._tk_cover(self.items((self.juice, 1))), [0])
        self.assertFalse(stay._tk_consume(self.items((self.juice, 1)), 'X').filtered('entitlement_id'))

    def test_guest_pass(self):
        stay = self.in_house(nights=1, unit=self.room_2)
        token = stay.tk_pass_token
        self.assertTrue(token.startswith('TKR'))
        Reservation = self.env['tk.resort.reservation']
        self.assertEqual(Reservation._tk_find_stays(token.lower()), stay)
        self.assertEqual(Reservation._tk_find_stays('r-2'), stay)
        self.assertIn(stay, Reservation._tk_find_stays('duarte'))
        stay.action_new_pass()
        self.assertNotEqual(stay.tk_pass_token, token)
        self.assertFalse(Reservation._tk_find_stays(token), "a lost wristband stops working")
        html = self.env['ir.actions.report']._render_qweb_html(
            'tk_resort.action_report_tk_resort_wristbands', stay.ids)[0].decode()
        self.assertEqual(html.count('alt="Guest pass"'), 2, "one band per guest")
        self.assertIn(stay.tk_pass_token, html)
        self.assertIn('data:image/png;base64,', html)
        self.audit()
        stay._tk_check_out()
        self.assertFalse(Reservation._tk_find_stays(stay.tk_pass_token), "only stays in house")

    def test_no_two_wristbands_read_the_same(self):
        stay = self.in_house(nights=1, unit=self.room_2)
        bands = stay._tk_wristbands()
        self.assertEqual([(b['number'], b['count'], b['name']) for b in bands],
                         [(1, 2, self.guest.name), (2, 2, False)], "the booker, then a numbered guest")
        friend = self.env['res.partner'].create({'name': 'Rui Duarte'})
        self.env['tk.resort.registration'].create({'reservation_id': stay.id, 'partner_id': friend.id})
        self.assertEqual([b['name'] for b in stay._tk_wristbands()], [self.guest.name, 'Rui Duarte'],
                         "a registered companion gets their own band")
        html = self.env['ir.actions.report']._render_qweb_html(
            'tk_resort.action_report_tk_resort_wristbands', stay.ids)[0].decode()
        self.assertIn('Rui Duarte', html)
        self.assertIn('2 / 2', ' '.join(html.split()))
