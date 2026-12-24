# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Activities booked online with Odoo Appointment: the sessions are the times offered, their seats the limit."""
from datetime import datetime, timedelta

import pytz
from freezegun import freeze_time

from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestActivityOnline(TkResortFolioCase):
    """Snorkelling, 2 hours, 6 seats; a session at 9:00 UTC (13:00 in Dubai)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        product = cls.env['product.product'].create({'name': 'Snorkelling', 'type': 'service', 'list_price': 40})
        cls.snorkel = cls.env['tk.resort.activity'].create({
            'name': 'Snorkelling at the Reef', 'property_id': cls.property.id, 'product_id': product.id,
            'duration': 2, 'capacity': 6})
        cls.at = datetime(2027, 3, 1, 9, 0)
        cls.session = cls.env['tk.resort.activity.session'].create({'activity_id': cls.snorkel.id, 'start': cls.at})
        cls.snorkel.action_tk_book_online()
        cls.page = cls.snorkel.tk_appointment_type_id
        cls.resource = cls.page.resource_ids

    def desk(self, adults, session=None):
        return self.env['tk.resort.activity.booking'].create({
            'session_id': (session or self.session).id, 'partner_id': self.agent.id, 'adults': adults})

    def online(self, people, start=None):
        start = start or self.at
        return self.env['calendar.event'].sudo().create({
            'name': self.page.name, 'appointment_type_id': self.page.id, 'start': start,
            'stop': start + timedelta(hours=2), 'appointment_booker_id': self.guest.id,
            'partner_ids': [Command.set(self.guest.ids)],
            'booking_line_ids': [Command.create({'appointment_resource_id': self.resource.id,
                                                 'capacity_reserved': people})],
        })

    @freeze_time('2027-02-27 06:00:00')
    def offered(self, people, start=None):
        return self.page._check_appointment_is_valid_slot(
            False, self.resource, people, 'Asia/Dubai', pytz.utc.localize(start or self.at), 2.0, False)

    def test_an_activity_published_online(self):
        self.assertEqual((self.page.category, self.page.schedule_based_on, self.page.manage_capacity),
                         ('custom', 'resources', True))
        slot = self.page.slot_ids
        self.assertEqual((slot.slot_type, slot.start_datetime, slot.end_datetime, slot.tk_session_id),
                         ('unique', self.at, self.at + timedelta(hours=2), self.session))
        self.assertEqual(self.resource.capacity, 6)
        self.assertTrue(self.resource.shareable)

    def test_the_slots_follow_the_sessions(self):
        later = self.env['tk.resort.activity.session'].create({
            'activity_id': self.snorkel.id, 'start': self.at + timedelta(days=1), 'capacity': 8})
        self.assertEqual(self.page.slot_ids.tk_session_id, self.session | later)
        self.assertEqual(self.resource.capacity, 8, "the largest session")
        later.start = self.at + timedelta(days=2)
        self.assertEqual(self.page.slot_ids.filtered(lambda s: s.tk_session_id == later).start_datetime,
                         self.at + timedelta(days=2))
        later.action_cancel()
        self.assertEqual(self.page.slot_ids.tk_session_id, self.session, "cancelled: no longer offered")

    def test_the_seats_left_decide(self):
        self.assertTrue(self.offered(6))
        self.desk(4)
        self.assertTrue(self.offered(2))
        self.assertFalse(self.offered(3), "4 of 6 seats taken at the desk")
        self.assertFalse(self.offered(1, start=self.at + timedelta(hours=1)), "no session then")

    def test_an_online_booking_is_an_activity_booking(self):
        stay = self.in_house()
        event = self.online(3)
        booking = event.tk_activity_booking_id
        self.assertEqual((booking.session_id, booking.partner_id, booking.participants, booking.reservation_id),
                         (self.session, self.guest, 3, stay))
        self.assertEqual(self.session.seats_left, 3)
        self.assertTrue(self.offered(3))
        self.assertFalse(self.offered(4), "online bookings count once: in the session")
        self.session.action_done()
        self.assertEqual(booking.state, 'attended')
        self.assertEqual(event.appointment_status, 'attended')
        self.assertTrue(booking.folio_line_id, "charged to the stay")

    def test_booked_by_staff_from_the_calendar(self):
        """Back office (no website booker): a time inside the session books it, moved to the session's hours;
        what is missing is said plainly (it was "this session is no longer open" for everything)."""
        Event = self.env['calendar.event'].sudo()

        def staff(start, partners):
            return Event.create({
                'name': self.page.name, 'appointment_type_id': self.page.id, 'start': start,
                'stop': start + timedelta(hours=1), 'partner_ids': [Command.set(partners.ids)],
                'booking_line_ids': [Command.create({'appointment_resource_id': self.resource.id,
                                                     'capacity_reserved': 2})]})
        with self.assertRaisesRegex(UserError, "Add the guest to the attendees"):
            staff(self.at + timedelta(minutes=30), self.env['res.partner'])
        with self.assertRaisesRegex(UserError, "No session of Snorkelling at the Reef at that time"):
            staff(self.at + timedelta(hours=5), self.guest)
        event = staff(self.at + timedelta(minutes=30), self.guest)
        self.assertEqual(event.tk_activity_booking_id.session_id, self.session)
        self.assertEqual((event.start, event.stop), (self.at, self.at + timedelta(hours=2)))

    def test_full(self):
        self.desk(5)
        with self.assertRaises(UserError):
            self.online(2)

    def test_cancelled_either_side(self):
        event = self.online(2)
        event.action_archive()
        self.assertEqual(event.tk_activity_booking_id.state, 'cancelled')
        event = self.online(2)
        self.session.action_cancel()
        self.assertFalse(event.active, "the session is cancelled: so is the appointment")
        self.assertEqual(event.appointment_status, 'cancelled')
