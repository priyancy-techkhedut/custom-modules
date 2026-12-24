# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The desk's stays (Arrivals, Departures, In House): the strip of the day, its flags and their filters, and
what each card shows."""
from datetime import timedelta

from lxml import etree

from odoo import fields
from odoo.tests import tagged
from odoo.tools.safe_eval import safe_eval

from odoo.addons.tk_resort.models.frontdesk.tk_resort_stays_board import STAY_FLAGS

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestStaysBoard(TkResortFolioCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Stay = cls.env['tk.resort.reservation']
        cls.here = [('property_id', '=', cls.property.id)]

    def summary(self, domain=None):
        return self.Stay.tk_stays_summary(domain)

    def delta(self, before, after):
        """The day's counts that changed (the demo stays of the database stay out of the comparison)."""
        return {f'{key}.{name}': after[key][name] - before[key][name]
                for key in before for name in before[key] if after[key][name] != before[key][name]}

    def test_the_day_at_the_desk(self):
        before = self.summary()['day']
        waiting = self.book(start=0, nights=2)
        arrived = self.in_house(nights=1, children=1)
        self.in_house(nights=3)
        self.book(start=1, nights=2)  # tomorrow: not today's work
        self.assertEqual(self.delta(before, self.summary()['day']), {
            'arrivals.pending': 1, 'arrivals.done': 2, 'in_house.stays': 2, 'in_house.guests': 5})

        # the next day: the one-night stay leaves, the arrival still waits (late), the others are in house
        self.property.business_date = self.day(1)
        self.assertEqual(self.delta(before, self.summary()['day']), {
            'arrivals.pending': 2, 'departures.pending': 1, 'in_house.stays': 2, 'in_house.guests': 5})
        self.assertTrue(waiting.tk_arrival_due and arrived.tk_departure_due)
        self.guest.tk_city_ledger = True
        arrived._tk_check_out({folio.id: ('ledger', None) for folio in arrived.folio_ids})
        self.assertEqual(self.delta(before, self.summary()['day']), {
            'arrivals.pending': 2, 'departures.done': 1, 'in_house.stays': 1, 'in_house.guests': 2})

    def test_flags_of_the_screen_shown(self):
        vip = self.env['tk.resort.vip.level'].create({'name': 'Gold'})
        star = self.env['res.partner'].create({'name': 'Stella Star', 'tk_vip_level_id': vip.id,
                                               'tk_allergies': 'Peanuts'})
        unassigned = self.book(start=0, nights=2, partner=star)
        staying = self.in_house(nights=2)
        staying._tk_post('extra', self.minibar, 'Minibar', 18)
        self.env['tk.resort.guest.request'].create({
            'reservation_id': staying.id, 'type_id': self.env.ref('tk_resort.request_type_towels').id,
            'deadline': fields.Datetime.now() - timedelta(minutes=5)})

        arrivals = self.here + [('state', '=', 'confirmed'), ('tk_arrival_due', '=', True)]
        here = self.summary(arrivals)['here']
        self.assertEqual((here['to_assign'], here['vip'], here['owing'], here['late']), (1, 1, 0, 0))

        in_house = self.here + [('state', '=', 'checked_in')]
        here = self.summary(in_house)['here']
        self.assertEqual((here['to_assign'], here['vip'], here['owing'], here['late']), (0, 0, 1, 1))
        self.assertEqual((here['owing_amount'], here['currency_id']), (staying.balance, staying.currency_id.id))
        self.assertGreater(staying.balance, 0)

        # the cards
        self.assertEqual((unassigned.tk_vip_level_id, unassigned.tk_allergies, unassigned.tk_unassigned),
                         (vip, 'Peanuts', True))
        self.assertEqual(staying.tk_late_requests, 1)
        self.assertFalse(unassigned.tk_units_ready, "no unit yet")

    def test_flags_are_the_search_filters(self):
        """A flag clicked on the strip turns on the search filter of the same name: both find the same stays."""
        vip = self.env['tk.resort.vip.level'].create({'name': 'Silver'})
        stays = self.book(start=0, nights=1, partner=self.env['res.partner'].create(
            {'name': 'Vera VIP', 'tk_vip_level_id': vip.id}))
        stays |= self.book(start=0, nights=2, unit=self.room_2)
        late = self.in_house(nights=2)
        late._tk_post('extra', self.minibar, 'Minibar', 18)
        self.env['tk.resort.guest.request'].create({
            'reservation_id': late.id, 'type_id': self.env.ref('tk_resort.request_type_towels').id,
            'deadline': fields.Datetime.now() - timedelta(minutes=5)})
        stays |= late
        arch = etree.fromstring(self.Stay.get_views([(False, 'search')])['views']['search']['arch'])
        for flag, domain in STAY_FLAGS.items():
            with self.subTest(flag=flag):
                node = arch.find(f".//filter[@name='tk_{flag}']")
                self.assertIsNotNone(node, "the strip toggles this filter")
                filtered = self.Stay.search(self.here + safe_eval(node.get('domain')))
                self.assertEqual(filtered, self.Stay.search(self.here + domain))
                self.assertTrue(filtered & stays, "one stay at least has the flag")

    def test_what_a_card_says(self):
        stay = self.book(start=0, nights=3, unit=self.room_1, adults=2, children=1)
        self.assertEqual(stay.tk_stay_label, "3 nights · 2 adults · 1 child")
        single = self.book(start=4, nights=1, adults=1)
        self.assertEqual(single.tk_stay_label, "1 night · 1 adult")
        self.room_1.hk_state = 'dirty'
        self.assertFalse(stay.tk_units_ready)
        self.room_1.hk_state = 'inspected'
        self.assertTrue(stay.tk_units_ready, "assigned and inspected: the guests can go up")

    def test_the_screens_open_on_the_cards(self):
        for xmlid in ('tk_resort_arrivals_action', 'tk_resort_departures_action', 'tk_resort_in_house_action'):
            with self.subTest(action=xmlid):
                action = self.env.ref(f'tk_resort.{xmlid}')
                self.assertEqual(action.view_mode, 'kanban,list,form')
                self.assertEqual(action.view_ids.mapped('view_id'),
                                 self.env.ref('tk_resort.tk_resort_reservation_view_kanban_stays')
                                 | self.env.ref('tk_resort.tk_resort_reservation_view_list_stays'))
        # the card's buttons are the desk's: a housekeeper sees the cards without them
        arch = self.Stay.with_user(self.user_housekeeping).get_views(
            [(self.env.ref('tk_resort.tk_resort_reservation_view_kanban_stays').id, 'kanban')])['views']['kanban']['arch']
        self.assertNotIn('action_check_in', arch)
        arch = self.Stay.with_user(self.user_front_desk).get_views(
            [(self.env.ref('tk_resort.tk_resort_reservation_view_kanban_stays').id, 'kanban')])['views']['kanban']['arch']
        self.assertIn('action_check_in', arch)
        self.Stay.with_user(self.user_housekeeping).tk_stays_summary([('state', '=', 'checked_in')])
