# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestReservationSummary(TkResortFolioCase):
    """The panel at the top of a reservation: the moment of the stay, the next step, the money, the guest's notes."""

    def summary(self, reservation):
        return reservation.with_user(self.user_front_desk).tk_summary()

    def test_the_stay_through_its_life(self):
        quote = self.book(start=5, state='draft')
        data = self.summary(quote)
        self.assertEqual((data['moment'], data['days'], data['step']), ('later', 5, 'action_confirm'))
        self.assertEqual(data['unassigned'], 1)

        coming = self.book(start=0, nights=3)
        self.assertEqual(self.summary(coming)['step'], 'action_assign_units', "arriving today, no unit yet")
        coming.line_ids.unit_id = self.room_1
        data = self.summary(coming)
        self.assertEqual((data['moment'], data['step'], data['unassigned']), ('arriving', 'action_check_in', 0))

        coming.action_check_in()
        data = self.summary(coming)
        self.assertEqual((data['moment'], data['days'], data['nights'], data['step']), ('in_house', 1, 3, False))
        self.property.business_date = self.today + timedelta(days=3)
        data = self.summary(coming)
        self.assertEqual((data['moment'], data['step']), ('leaving', 'action_check_out'))
        quote.state = 'cancelled'
        data = self.summary(quote)
        self.assertEqual((data['moment'], data['step']), ('over', False), "cancelled: nothing more to do")

    def test_what_the_team_must_know(self):
        self.guest.write({'tk_allergies': 'Peanuts', 'tk_preferences': 'High floor',
                          'tk_vip_level_id': self.env.ref('tk_resort.vip_level_vip').id})
        stay = self.in_house(unit=self.room_1, nights=2, guest_note='Anniversary')
        data = self.summary(stay)
        self.assertEqual((data['guest']['allergies'], data['guest']['preferences'], data['guest_note']),
                         ('Peanuts', 'High floor', 'Anniversary'))
        self.assertTrue(data['guest']['vip'])
        money = data['money']
        self.assertEqual(money['total'], stay.amount_total)
        self.assertEqual(money['balance'], stay.balance)
        self.assertEqual(money['paid'], max(stay.amount_posted - stay.balance, 0))
        self.env['tk.resort.guest.request'].create({
            'reservation_id': stay.id, 'type_id': self.env.ref('tk_resort.request_type_towels').id})
        self.assertEqual(self.summary(stay)['requests']['open'], 1)
