# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Staffing from the forecast and the bookings, on Odoo Planning."""
from datetime import datetime, timedelta

from psycopg2 import IntegrityError

from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.tk_resort.tests.common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestStaffing(TkResortFolioCase):
    """Housekeeping: one shift per 60 minutes of cleaning (8:00-16:00); front desk: one shift per 2 arrivals and
    departures, 2 at most (7:00-15:00). The property is in Dubai (UTC+4)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Rule = cls.env['tk.resort.staffing.rule']
        role = lambda name: cls.env.ref(f'tk_resort_enterprise.planning_role_{name}').id
        cls.housekeeping = Rule.create({
            'property_id': cls.property.id, 'role_id': role('housekeeping'),
            'basis': 'cleaning', 'per_shift': 60, 'minimum': 1, 'hour_from': 8, 'hour_to': 16})
        cls.front_desk = Rule.create({
            'property_id': cls.property.id, 'role_id': role('front_desk'),
            'basis': 'movements', 'per_shift': 2, 'minimum': 1, 'maximum': 2, 'hour_from': 7, 'hour_to': 15})
        cls.Slot = cls.env['planning.slot']

    def plan(self, days=4):
        return self.Slot._tk_plan_property(self.property, date_from=self.day(0), days=days)

    def shifts(self, rule, offset):
        start, _end = rule._tk_shift(self.day(offset))
        return self.Slot.search([('tk_rule_id', '=', rule.id), ('start_datetime', '=', start)])

    def test_the_shift_hours_are_the_property_hours(self):
        start, end = self.housekeeping._tk_shift(self.day(0))
        self.assertEqual((start, end), (datetime(2027, 3, 1, 4, 0), datetime(2027, 3, 1, 12, 0)), "8-16 in Dubai")

    def test_open_shifts_follow_the_demand(self):
        for unit in (self.room_1, self.room_2, self.room_3):
            self.book(start=0, nights=2, unit=unit)
        self.plan()
        # day 0: 3 arrivals; day 1: nothing moves; day 2: 3 departures, 105 minutes of cleaning
        self.assertEqual([len(self.shifts(self.front_desk, day)) for day in range(3)], [2, 1, 2],
                         "3 movements: 2 shifts (the maximum); none: the minimum")
        self.assertEqual([len(self.shifts(self.housekeeping, day)) for day in range(3)], [1, 1, 2])
        shift = self.shifts(self.housekeeping, 2)[:1]
        self.assertFalse(shift.resource_id, "open: the manager gives it to someone")
        self.assertEqual(shift.role_id, self.housekeeping.role_id)
        self.assertIn('105 minutes of cleaning', shift.name)
        self.assertFalse(self.plan(), "planned again: nothing new")

    def test_given_shifts_stay_when_the_demand_drops(self):
        stays = [self.book(start=0, nights=2, unit=unit) for unit in (self.room_1, self.room_2, self.room_3)]
        self.plan()
        maya = self.env['hr.employee'].create({'name': 'Maya'})
        given, still_open = self.shifts(self.housekeeping, 2)
        given.resource_id = maya.resource_id
        for stay in stays[:2]:
            stay._tk_cancel()
        self.plan()
        self.assertEqual(self.shifts(self.housekeeping, 2), given, "one departure left: the open shift goes")
        self.assertFalse(still_open.exists())

    def test_therapists_get_their_bookings(self):
        ana = self.env['hr.employee'].create({'name': 'Ana', 'resource_calendar_id': False})
        room = self.env['tk.resort.spa.room'].create({'name': 'Lotus', 'property_id': self.property.id})
        treatment = self.env['tk.resort.spa.treatment'].create({
            'name': 'Balinese Massage', 'property_id': self.property.id, 'duration': 60,
            'product_id': self.minibar.id, 'therapist_ids': [(6, 0, ana.ids)]})
        booking = self.env['tk.resort.spa.booking'].create({
            'treatment_id': treatment.id, 'partner_id': self.guest.id, 'start': datetime(2027, 3, 2, 8, 0),
            'therapist_id': ana.id, 'room_id': room.id})
        self.plan()
        shift = self.Slot.search([('tk_spa_booking_id', '=', booking.id)])
        self.assertEqual((shift.resource_id, shift.start_datetime, shift.end_datetime),
                         (ana.resource_id, booking.start, booking.end))
        self.assertEqual(shift.role_id, self.env.ref('tk_resort_enterprise.planning_role_therapist'))
        booking.action_cancel()
        self.plan()
        self.assertFalse(shift.exists(), "cancelled: the shift goes")

    def test_new_properties_get_starting_rules(self):
        self.assertFalse(self.property_b.tk_staffing_rule_ids)
        self.env['tk.resort.property']._tk_default_staffing()
        self.assertEqual(len(self.property_b.tk_staffing_rule_ids), 4)
        self.assertEqual(self.property.tk_staffing_rule_ids, self.housekeeping | self.front_desk,
                         "a property with rules keeps its own")

    def test_a_shift_added_on_staff_shifts_stays_there(self):
        """Front Desk > Team > Staff Shifts lists resort shifts: one added there takes the property."""
        Slot = self.env['planning.slot'].with_context(tk_staff_shifts=True)
        self.assertTrue(Slot.default_get(['tk_property_id'])['tk_property_id'])
        self.assertFalse(self.env['planning.slot'].default_get(['tk_property_id']).get('tk_property_id'),
                         "Odoo's own Planning is left alone")

    def test_a_shift_ends_after_it_starts(self):
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError):
            self.housekeeping.write({'hour_from': 16, 'hour_to': 8})
            self.env.flush_all()

    def test_planned_every_night(self):
        self.book(start=0, nights=2, unit=self.room_1)
        self.env['tk.resort.forecast']._tk_nightly(self.property)
        start, _end = self.housekeeping._tk_shift(self.property.business_date + timedelta(days=13))
        self.assertTrue(self.Slot.search_count([('tk_rule_id', '=', self.housekeeping.id),
                                                ('start_datetime', '=', start)]), "14 days ahead")
