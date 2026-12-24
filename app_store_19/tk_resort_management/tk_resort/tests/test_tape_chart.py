# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields
from odoo.tests import tagged

from .common import TkResortFolioCase

LINE, RESERVATION, ROW, START, NIGHTS, STATE = range(6)


@tagged('post_install', '-at_install', 'tk_resort')
class TestTapeChart(TkResortFolioCase):

    def load(self, **kwargs):
        return self.env['tk.resort.tape.chart'].tk_load(self.property.id, fields.Date.to_string(self.day(0)), 14,
                                                        **kwargs)

    def test_payload(self):
        assigned = self.book(start=1, nights=2, unit=self.room_2)
        first = self.book(start=1, nights=3)
        second = self.book(start=2, nights=2)                   # overlaps the first: a second lane
        third = self.book(start=5, nights=1)                    # fits after the first, in lane one
        data = self.load()
        self.assertEqual(len(data['dates']), 14)
        kinds = [row['kind'] for row in data['rows']]
        self.assertEqual(kinds.count('type'), 3)
        self.assertEqual(kinds.count('unassigned'), 2)
        by_line = {booking[LINE]: booking for booking in data['bookings']}
        unit_rows = {row['name']: index for index, row in enumerate(data['rows']) if row['kind'] == 'unit'}
        self.assertEqual(by_line[assigned.line_ids.id][ROW], unit_rows['R-2'])
        self.assertEqual(by_line[first.line_ids.id][ROW], by_line[third.line_ids.id][ROW])
        self.assertNotEqual(by_line[first.line_ids.id][ROW], by_line[second.line_ids.id][ROW])
        self.assertEqual((by_line[first.line_ids.id][START], by_line[first.line_ids.id][NIGHTS]), (1, 3))
        self.assertEqual(data['reservations'][first.id], first.name)
        self.assertGreater(data['occupancy'][2], 0)
        self.assertTrue(data['can_edit'])

    def test_move_a_booking(self):
        reservation = self.book(start=3, nights=2, unit=self.room_1)
        line = reservation.line_ids
        Chart = self.env['tk.resort.tape.chart']
        Chart.tk_move(line.id, self.room_2.id, fields.Date.to_string(self.day(5)), fields.Date.to_string(self.day(8)))
        self.assertEqual((line.unit_id, line.date_from, line.date_to), (self.room_2, self.day(5), self.day(8)))
        self.assertEqual(line.amount_room, 300.0)
        with self.assertUserError("confirm the price change"):
            Chart.tk_move(line.id, self.villa.id)
        Chart.tk_move(line.id, self.villa.id, reprice=True)
        self.assertEqual((line.unit_type_id, line.amount_room), (self.type_villa, 1500.0))
        self.book(start=10, nights=2, unit=self.room_1)
        with self.assertUserError("already booked"):
            Chart.tk_move(line.id, self.room_1.id, fields.Date.to_string(self.day(10)),
                          fields.Date.to_string(self.day(11)), reprice=True)
        self.assertLedgerConsistent()

    def test_in_house_stays(self):
        reservation = self.in_house(nights=2, unit=self.room_1)
        line = reservation.line_ids
        Chart = self.env['tk.resort.tape.chart']
        with self.assertUserError("does not change"):
            Chart.tk_move(line.id, False, fields.Date.to_string(self.day(1)), fields.Date.to_string(self.day(3)))
        # extend by a night: the frozen nights keep their price, the new one is priced
        line.night_ids[0].amount = 90
        Chart.tk_move(line.id, False, fields.Date.to_string(self.day(0)), fields.Date.to_string(self.day(3)))
        self.assertEqual(line.night_ids.sorted('date').mapped('amount'), [90.0, 100.0, 100.0])
        # dropped on another unit: moved from today, nights already spent stay with the first unit
        self.audit()
        Chart.tk_move(line.id, self.room_3.id)
        self.assertEqual(reservation.line_ids.sorted('date_from').mapped('unit_id'), self.room_1 | self.room_3)
        with self.assertUserError("check the guest out"):
            Chart.tk_move(reservation.line_ids.sorted('date_from')[-1].id, False,
                          fields.Date.to_string(self.day(1)), fields.Date.to_string(self.day(1)))
        self.assertLedgerConsistent()

    def test_rights(self):
        reservation = self.book(start=3, nights=2)
        with self.assertUserError("Only the front desk"):
            self.env['tk.resort.tape.chart'].with_user(self.user_resort).tk_move(reservation.line_ids.id)
        data = self.env['tk.resort.tape.chart'].with_user(self.user_resort).tk_load(self.property.id)
        self.assertFalse(data['can_edit'])
        reservation._tk_cancel(reason='Test')
        with self.assertUserError("does not exist"):
            self.env['tk.resort.tape.chart'].tk_move(reservation.line_ids.id + 10 ** 6)
