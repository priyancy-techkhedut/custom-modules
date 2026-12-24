# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import TkResortBookingCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestPricing(TkResortBookingCase):

    def quote(self, plan, unit_type, start, nights, adults=2, children=0):
        return self.env['tk.resort.pricing']._tk_quote(plan, unit_type, self.day(start), self.day(start + nights),
                                                      adults, children)

    def test_seven_nights_derived_restriction_tourist_tax(self):
        """Phase 2 exit case, computed by hand.

        Garden room, 2 adults + 1 child, 7 nights from 10 March 2027 on Non-refundable (BAR −10 %, rounded to 1).
        BAR: 100 a night, extra child 10; dated BAR price of 150 (extra child 12) on the 3rd and 4th nights.
        Included guests 2 → the child is an extra child.
          5 nights × (90 + 9)            = 495
          2 nights × (135 + round(10.8)) = 2 × 146 = 292           → accommodation 787
        Tourist taxes: 2.50 per adult per night, children exempt, at most 5 nights → 2 × 5 × 2.50 = 25.00
                       4 % of the room                                         → 787 × 4 %   = 31.48
        Total 787 + 56.48 = 843.48. A minimum stay of 5 on the arrival date is met by 7 nights.
        """
        Rate = self.env['tk.resort.rate']
        for offset in (11, 12):
            Rate.create({'rate_plan_id': self.bar.id, 'unit_type_id': self.type_room.id, 'date': self.day(offset),
                         'price': 150, 'extra_adult_price': 30, 'extra_child_price': 12})
        self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'date': self.day(9),
                                                  'min_stay': 5})
        Tax = self.env['tk.resort.tourist.tax']
        Tax.create({'name': 'City tax', 'property_id': self.property.id, 'basis': 'person_night', 'amount': 2.5,
                    'children_exempt': True, 'max_nights': 5})
        Tax.create({'name': 'Tourism levy', 'property_id': self.property.id, 'basis': 'percent', 'percent': 4})

        quote = self.quote(self.nr, self.type_room, 9, 7, adults=2, children=1)
        self.assertTrue(quote['bookable'], quote['reasons'])
        self.assertEqual([night['amount'] for night in quote['nights']], [99, 99, 146, 146, 99, 99, 99])
        self.assertEqual(quote['room_total'], 787.0)
        self.assertAlmostEqual(quote['tourist_tax'], 56.48)
        self.assertAlmostEqual(quote['total'], 843.48)

        # the same stay booked keeps these prices, night by night
        reservation = self.book(plan=self.nr, start=9, nights=7, children=1)
        self.assertEqual(reservation.amount_room, 787.0)
        self.assertAlmostEqual(reservation.amount_tourist_tax, 56.48)
        self.assertAlmostEqual(reservation.amount_total, 843.48)
        self.assertEqual(len(reservation.line_ids.night_ids), 7)
        # 4 nights from the same date break the minimum stay
        short = self.quote(self.nr, self.type_room, 9, 4)
        self.assertFalse(short['bookable'])
        self.assertTrue(any('at least 5 nights' in reason for reason in short['reasons']))

    def test_derived_by_amount_and_chains(self):
        # amount: +20 on the night price, extras unchanged
        quote = self.quote(self.hb, self.type_room, 5, 1, adults=3 - 1, children=1)
        self.assertEqual(quote['nights'][0]['base_amount'], 120)
        self.assertEqual(quote['nights'][0]['extra_amount'], 10)
        # derived from a derived plan: Half Board NR = (BAR + 20) − 10 %
        hb_nr = self.env['tk.resort.rate.plan'].create({
            'name': 'HB NR', 'code': 'HBNR', 'property_id': self.property.id, 'plan_type': 'derived',
            'parent_id': self.hb.id, 'adjustment_value': -10})
        self.assertEqual(self.quote(hb_nr, self.type_room, 5, 1)['room_total'], 108.0)
        self.assertEqual(hb_nr._tk_base_plan(), self.bar)
        with self.assertRaises(ValidationError):
            self.bar.write({'plan_type': 'derived', 'parent_id': hb_nr.id})   # loop, and BAR has own prices

    def test_guests_fill_the_included_places_adults_first(self):
        Pricing = self.env['tk.resort.pricing']
        self.type_villa.write({'standard_occupancy': 4, 'max_adults': 4, 'max_children': 3, 'max_occupancy': 6})
        self.assertEqual(Pricing._tk_guest_split(self.type_villa, 4, 2), (0, 2))
        self.assertEqual(Pricing._tk_guest_split(self.type_villa, 2, 3), (0, 1))
        self.assertEqual(Pricing._tk_guest_split(self.type_villa, 3, 0), (0, 0))
        quote = self.quote(self.bar, self.type_villa, 3, 2, adults=4, children=2)
        self.assertEqual(quote['room_total'], 2 * (500 + 2 * 25))

    def test_hard_reasons(self):
        too_many = self.quote(self.bar, self.type_room, 3, 2, adults=2, children=2)
        self.assertIn("at most 1 children", ' '.join(too_many['hard_reasons']))
        no_price = self.quote(self.bar, self.type_b, 3, 2)
        self.assertFalse(no_price['bookable'])
        cabana = self.env['tk.resort.unit.type'].create({'name': 'Cabana', 'code': 'CB', 'property_id': self.property.id,
                                                         'booking_mode': 'day'})
        self.bar.price_ids = [(0, 0, {'unit_type_id': cabana.id, 'price': 60})]
        self.assertTrue(self.quote(self.bar, cabana, 3, 1)['bookable'])
        self.assertIn("one day at a time", ' '.join(self.quote(self.bar, cabana, 3, 2)['hard_reasons']))

    def test_tourist_tax_bases(self):
        Tax = self.env['tk.resort.tourist.tax']
        nights = [(self.day(i), 100.0) for i in range(4)]
        Tax.create({'name': 'Per unit', 'property_id': self.property.id, 'basis': 'unit_night', 'amount': 3})
        self.assertEqual(Tax._tk_compute(self.type_room, nights, 2, 1), 12.0)
        Tax.create({'name': 'Per stay', 'property_id': self.property.id, 'basis': 'person_stay', 'amount': 5,
                    'children_exempt': False})
        self.assertEqual(Tax._tk_compute(self.type_room, nights, 2, 1), 12.0 + 15.0)
        Tax.create({'name': 'Summer only', 'property_id': self.property.id, 'basis': 'person_night', 'amount': 1,
                    'date_start': self.day(2), 'unit_type_ids': [(4, self.type_room.id)]})
        self.assertEqual(Tax._tk_compute(self.type_room, nights, 2, 1), 27.0 + 2 * 2 * 1)
        self.assertEqual(Tax._tk_compute(self.type_villa, nights, 2, 1), 27.0, "the summer tax is for rooms only")

    def test_reprice_and_manual_night_price(self):
        Tax = self.env['tk.resort.tourist.tax']
        Tax.create({'name': 'Levy', 'property_id': self.property.id, 'basis': 'percent', 'percent': 10})
        reservation = self.book(start=4, nights=2)
        line = reservation.line_ids
        self.assertEqual((line.amount_room, line.tourist_tax_amount), (200.0, 20.0))
        line.night_ids[0].amount = 50
        self.assertEqual((line.amount_room, line.tourist_tax_amount), (150.0, 15.0))
        line.action_reprice()
        self.assertEqual(line.amount_room, 200.0)
        line.adults = 1
        self.assertEqual(line.amount_room, 200.0, "fewer guests than included: same price")
        line.date_to = self.day(7)
        self.assertEqual((line.nights, line.amount_room), (3, 300.0))
        self.assertEqual(reservation.amount_total, 330.0)
