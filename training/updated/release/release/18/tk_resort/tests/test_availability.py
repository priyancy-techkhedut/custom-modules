# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import random

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import TkResortBookingCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestAvailability(TkResortBookingCase):
    """The ledger (ADR-003): units taken, recounted after every change, never more than the type has."""

    def test_unassigned_and_assigned_stays_count_once(self):
        self.assertEqual(self.free(self.type_room, 5, 2), [3, 3])
        self.book(start=5, nights=2)
        self.book(start=6, nights=2, unit=self.room_1)
        self.assertEqual(self.free(self.type_room, 5, 3), [2, 1, 2])
        reservation = self.book(start=5, nights=1)
        reservation.line_ids.unit_id = self.room_2          # assigning a counted stay changes nothing
        self.assertEqual(self.free(self.type_room, 5, 1), [1])
        self.assertLedgerConsistent()

    def test_overbooking_is_refused(self):
        for _i in range(3):
            self.book(start=5, nights=3)
        with self.assertUserError("No Room left"):
            self.book(start=6, nights=1)
        self.book(start=8, nights=1)                         # the day after is free again
        self.assertLedgerConsistent()

    def test_same_unit_twice_is_refused_with_the_other_booking(self):
        first = self.book(start=5, nights=3, unit=self.room_1)
        with self.assertUserError(first.name):
            self.book(start=7, nights=2, unit=self.room_1)
        self.book(start=8, nights=2, unit=self.room_1)      # back-to-back is fine

    def test_states_that_take_units(self):
        quote = self.book(start=5, nights=2, state='draft')
        self.assertEqual(self.free(self.type_room, 5, 2), [3, 3], "a quotation takes nothing")
        quote.action_hold()
        self.assertEqual(self.free(self.type_room, 5, 1), [2])
        self.assertTrue(quote.hold_until)
        quote.action_confirm()
        self.assertEqual(self.free(self.type_room, 5, 1), [2])
        quote._tk_cancel(reason='Changed plans')
        self.assertEqual(self.free(self.type_room, 5, 2), [3, 3])
        quote.action_draft()
        self.assertEqual(self.free(self.type_room, 5, 1), [3])
        self.assertLedgerConsistent()

    def test_changes_move_the_units(self):
        reservation = self.book(start=5, nights=2, unit=self.room_1)
        line = reservation.line_ids
        line.write({'date_from': self.day(9), 'date_to': self.day(11)})
        self.assertEqual(self.free(self.type_room, 5, 2), [3, 3])
        self.assertEqual(self.free(self.type_room, 9, 2), [2, 2])
        line.write({'unit_type_id': self.type_villa.id, 'unit_id': self.villa.id})
        self.assertEqual(self.free(self.type_room, 9, 1), [3])
        self.assertEqual(self.free(self.type_villa, 9, 1), [1])
        line.unlink()
        self.assertEqual(self.free(self.type_villa, 9, 1), [2])
        self.assertLedgerConsistent()

    def test_multi_key_villa(self):
        """A key booked blocks its villa; the villa booked blocks its keys; both are always assigned."""
        key_stay = self.book(unit_type=self.type_villa_key, start=5, nights=3)
        self.assertIn(key_stay.line_ids.unit_id, self.key_a | self.key_b, "keys are assigned at booking")
        self.assertEqual(self.free(self.type_villa_key, 5, 1), [1])
        self.assertEqual(self.free(self.type_villa, 5, 1), [1], "V-2 is blocked by its key; V-1 is free")
        with self.assertUserError("not free"):
            self.book(start=6, nights=1, unit=self.villa_2)
        self.book(unit_type=self.type_villa_key, start=5, nights=3)   # the other key
        self.assertEqual(self.free(self.type_villa_key, 5, 1), [0])
        self.assertEqual(self.free(self.type_villa, 5, 1), [1], "two keys block their villa once")
        villa = self.book(unit_type=self.type_villa, start=10, nights=2)
        self.assertEqual(villa.line_ids.unit_id, self.villa, "V-1 is free, V-2's keys are not involved")
        whole = self.book(start=12, nights=2, unit=self.villa_2)
        self.assertEqual(self.free(self.type_villa_key, 12, 2), [0, 0])
        with self.assertRaises(UserError):
            self.book(unit_type=self.type_villa_key, start=13, nights=1)
        whole._tk_cancel(reason='No longer needed')
        self.book(unit_type=self.type_villa_key, start=13, nights=1)
        self.assertLedgerConsistent()

    def test_units_and_totals(self):
        Unit = self.env['tk.resort.unit']
        stays = [self.book(start=5, nights=2) for _i in range(3)]
        self.assertEqual(self.free(self.type_room, 5, 1), [0])
        extra = Unit.create({'name': 'R-4', 'unit_type_id': self.type_room.id})
        self.assertEqual(self.free(self.type_room, 5, 1), [1], "a new unit adds to the total")
        extra.active = False
        self.assertEqual(self.free(self.type_room, 5, 1), [0])
        with self.assertUserError("move those bookings first"):
            self.room_3.active = False                       # 3 sold for 3 units
        assigned = self.book(start=20, nights=2, unit=self.room_2)
        with self.assertUserError("R-2 has bookings"):
            self.room_2.unit_type_id = self.type_villa       # its own future nights
        assigned._tk_cancel(reason='Test')
        with self.assertUserError("move those bookings first"):
            self.room_2.unit_type_id = self.type_villa       # the rooms would be overbooked on day 5
        stays[0]._tk_cancel(reason='Test')
        self.room_2.unit_type_id = self.type_villa
        self.assertEqual(self.free(self.type_room, 5, 1), [0])
        self.assertEqual(self.free(self.type_villa, 5, 1), [3])
        self.assertLedgerConsistent()

    def test_group_blocks(self):
        group = self.env['tk.resort.group'].create({
            'name': 'Wedding', 'property_id': self.property.id, 'partner_id': self.guest.id,
            'cut_off_date': self.day(3),
            'block_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'date_from': self.day(10),
                                  'date_to': self.day(12), 'quantity': 2})]})
        self.assertEqual(self.free(self.type_room, 10, 1), [3], "a tentative group holds nothing")
        group.action_confirm()
        self.assertEqual(self.free(self.type_room, 10, 2), [1, 1])
        guest_stay = self.book(start=10, nights=2, group_id=group.id)
        self.assertEqual(guest_stay.line_ids.block_id, group.block_ids)
        self.assertEqual(self.free(self.type_room, 10, 1), [1], "picked up from the block, not from what is left")
        self.assertEqual(group.picked_nights, 2)
        self.book(start=10, nights=2)                        # the last free room, outside the group
        with self.assertRaises(UserError):
            self.book(start=10, nights=1)
        # after the cut-off the unpicked unit goes back on sale
        self.property.business_date = self.day(4)
        self.assertEqual(self.env['tk.resort.group']._tk_cron_release_blocks(), 1)
        self.assertEqual(self.free(self.type_room, 10, 1), [1])
        self.assertLedgerConsistent()

    def test_random_operations_keep_the_ledger_exact(self):
        """Many bookings, moves and cancellations in random order: the stored counts always match a recount."""
        rnd = random.Random(7)
        units = self.room_1 | self.room_2 | self.room_3 | self.villa
        reservations = self.env['tk.resort.reservation']
        for _step in range(60):
            action = rnd.random()
            start, nights = rnd.randint(0, 20), rnd.randint(1, 4)
            try:
                with self.env.cr.savepoint():
                    if action < 0.5 or not reservations:
                        unit = rnd.choice([False] + list(units))
                        unit_type = unit.unit_type_id if unit else rnd.choice([self.type_room, self.type_villa])
                        reservations |= self.book(unit_type=unit_type, unit=unit or None, start=start, nights=nights,
                                                  state=rnd.choice(['confirmed', 'hold', 'draft']))
                    elif action < 0.75:
                        line = rnd.choice(reservations).line_ids[:1]
                        line.write({'date_from': self.day(start), 'date_to': self.day(start + nights)})
                    else:
                        reservation = rnd.choice(reservations)
                        if reservation.state in ('draft', 'hold', 'confirmed'):
                            reservation._tk_cancel(reason='Random')
            except UserError:
                pass                                         # refused: full, or the unit is taken
            self.assertLedgerConsistent()
