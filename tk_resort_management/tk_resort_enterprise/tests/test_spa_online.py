# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Spa treatments booked online with Odoo Appointment: the spa's rules decide what is free."""
from datetime import datetime, timedelta

import pytz
from freezegun import freeze_time

from odoo.exceptions import AccessError, UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestSpaOnline(TkResortFolioCase):
    """A 60-minute massage by Ana or Ben, in the single room or the couples' room; the spa (Dubai) opens 9:00 to
    20:00. Times in UTC: 8:00 is noon in Dubai."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ana, cls.ben = cls.env['hr.employee'].create([
            {'name': 'Ana', 'tk_therapist_gender': 'female', 'resource_calendar_id': False},
            {'name': 'Ben', 'tk_therapist_gender': 'male', 'resource_calendar_id': False}])
        Room = cls.env['tk.resort.spa.room']
        cls.single = Room.create({'name': 'Lotus', 'property_id': cls.property.id, 'capacity': 1})
        cls.couples = Room.create({'name': 'Orchid', 'property_id': cls.property.id, 'capacity': 2})
        product = cls.env['product.product'].create({'name': 'Balinese massage', 'type': 'service', 'list_price': 90})
        cls.massage = cls.env['tk.resort.spa.treatment'].create({
            'name': 'Balinese Massage', 'property_id': cls.property.id, 'product_id': product.id, 'duration': 60,
            'buffer': 15, 'therapist_ids': [(6, 0, (cls.ana | cls.ben).ids)]})
        cls.massage.action_tk_book_online()
        cls.page = cls.massage.tk_appointment_type_id
        cls.at = datetime(2027, 3, 1, 8, 0)

    def desk(self, therapist, room, start=None):
        return self.env['tk.resort.spa.booking'].create({
            'treatment_id': self.massage.id, 'partner_id': self.agent.id, 'start': start or self.at,
            'therapist_id': therapist.id, 'room_id': room.id})

    def online(self, room=None, start=None, guest=None):
        """What Appointment creates when someone books on the website."""
        start = start or self.at
        guest = guest or self.guest
        return self.env['calendar.event'].sudo().create({
            'name': self.page.name, 'appointment_type_id': self.page.id, 'start': start,
            'stop': start + timedelta(hours=1), 'appointment_booker_id': guest.id,
            'partner_ids': [Command.set(guest.ids)],
            'booking_line_ids': [Command.create({
                'appointment_resource_id': (room or self.single).tk_appointment_resource_id.id,
                'capacity_reserved': 1})],
        })

    @freeze_time('2027-02-27 06:00:00')
    def offered(self, start=None, room=None):
        resources = (room or self.single).tk_appointment_resource_id
        return self.page._check_appointment_is_valid_slot(
            False, resources, 1, 'Asia/Dubai', pytz.utc.localize(start or self.at), 1.0, False)

    def test_a_treatment_published_online(self):
        self.assertEqual(self.page.schedule_based_on, 'resources')
        self.assertEqual(self.page.appointment_duration, 1.0)
        self.assertEqual(self.page.resource_ids.tk_spa_room_id, self.single | self.couples)
        self.assertEqual(self.page.slot_ids.mapped('start_hour'), [9.0] * 7, "the spa's hours, every day")
        self.assertEqual(self.page.slot_ids.mapped('end_hour'), [20.0] * 7)
        self.assertTrue(self.massage.tk_online)
        self.single.capacity = 1
        self.single.name = 'Lotus Suite'
        self.assertEqual(self.single.tk_appointment_resource_id.name, 'Lotus Suite')
        self.massage.action_tk_stop_online()
        self.assertFalse(self.massage.tk_online)

    def test_only_the_spa_team_publishes(self):
        with self.assertRaises(AccessError):
            self.massage.with_user(self.user_resort).action_tk_book_online()

    def test_the_spa_rules_decide_what_is_free(self):
        self.assertTrue(self.offered())
        self.desk(self.ana, self.single)
        self.assertFalse(self.offered(), "the single room is taken at the desk: Appointment does not see it")
        self.assertTrue(self.offered(room=self.couples), "the couples' room is free, and Ben is")
        self.desk(self.ben, self.couples)
        self.assertFalse(self.offered(room=self.couples), "no therapist left")
        self.assertTrue(self.offered(start=self.at + timedelta(minutes=90)), "the next half hour after the cleaning")
        self.assertFalse(self.offered(start=datetime(2027, 3, 1, 4, 0)), "8:00 in Dubai: closed")

    def test_an_online_booking_is_a_spa_booking(self):
        stay = self.in_house()
        event = self.online()
        booking = event.tk_spa_booking_id
        self.assertEqual((booking.treatment_id, booking.partner_id, booking.start, booking.room_id),
                         (self.massage, self.guest, self.at, self.single))
        self.assertIn(booking.therapist_id, self.ana | self.ben)
        self.assertEqual(booking.reservation_id, stay, "the guest stays: charged to their folio")
        booking.action_done()
        self.assertTrue(booking.folio_line_id)
        self.assertEqual(event.appointment_status, 'attended')

    def test_another_room_when_the_chosen_one_is_taken(self):
        self.desk(self.ben, self.single)
        event = self.online(room=self.single)
        self.assertEqual(event.tk_spa_booking_id.room_id, self.couples)
        self.assertEqual(event.tk_spa_booking_id.therapist_id, self.ana)
        self.assertEqual(event.appointment_resource_ids, self.couples.tk_appointment_resource_id)

    def test_nothing_free(self):
        self.desk(self.ana, self.single)
        self.desk(self.ben, self.couples)
        with self.assertRaises(UserError):
            self.online()

    def test_cancelled_either_side(self):
        event = self.online()
        booking = event.tk_spa_booking_id
        event.action_archive()
        self.assertEqual(booking.state, 'cancelled', "cancelled online: cancelled at the spa")
        event = self.online()
        booking = event.tk_spa_booking_id
        booking.action_cancel()
        self.assertFalse(event.active)
        self.assertEqual(event.appointment_status, 'cancelled', "cancelled at the spa: the slot is free online")
        event = self.online()
        event.tk_spa_booking_id.action_no_show()
        self.assertEqual(event.appointment_status, 'no_show')

    def test_moved_at_the_desk(self):
        event = self.online()
        event.tk_spa_booking_id.start = self.at + timedelta(hours=2)
        self.assertEqual((event.start, event.stop), (self.at + timedelta(hours=2), self.at + timedelta(hours=3)))
