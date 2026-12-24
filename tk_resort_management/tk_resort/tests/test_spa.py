# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, timedelta

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestSpa(TkResortFolioCase):
    """A 60-minute massage (90, 15 minutes of cleaning after) by Ana or Ben, a couples' massage (2 guests) in the
    couples' room only; a single room and a couples' room. Times in UTC; the spa (Dubai) opens 9:00 to 20:00."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Employee = cls.env['hr.employee']
        cls.ana, cls.ben = Employee.create([
            {'name': 'Ana', 'tk_therapist_gender': 'female', 'resource_calendar_id': False},
            {'name': 'Ben', 'tk_therapist_gender': 'male', 'resource_calendar_id': False}])
        Room = cls.env['tk.resort.spa.room']
        cls.single = Room.create({'name': 'Lotus', 'property_id': cls.property.id, 'capacity': 1})
        cls.couples = Room.create({'name': 'Orchid', 'property_id': cls.property.id, 'capacity': 2})
        Product = cls.env['product.product']
        massage, couples = Product.create([
            {'name': 'Balinese massage', 'type': 'service', 'list_price': 90, 'taxes_id': [(6, 0, cls.vat.ids)]},
            {'name': 'Couples massage', 'type': 'service', 'list_price': 80}])
        Treatment = cls.env['tk.resort.spa.treatment']
        cls.massage = Treatment.create({'name': 'Balinese Massage', 'property_id': cls.property.id,
                                        'product_id': massage.id, 'duration': 60, 'buffer': 15,
                                        'therapist_ids': [(6, 0, (cls.ana | cls.ben).ids)]})
        cls.duo = Treatment.create({'name': 'Couples Massage', 'property_id': cls.property.id,
                                    'product_id': couples.id, 'duration': 90, 'buffer': 15, 'persons': 2,
                                    'therapist_ids': [(6, 0, cls.ana.ids)]})
        cls.at = datetime(2027, 3, 1, 8, 0)      # 12:00 in Dubai

    def spa(self, treatment=None, start=None, therapist=None, room=None, **values):
        return self.env['tk.resort.spa.booking'].create({
            'treatment_id': (treatment or self.massage).id, 'partner_id': self.guest.id,
            'start': start or self.at, 'therapist_id': (therapist or self.ana).id,
            'room_id': (room or self.single).id, **values})

    def test_a_booking(self):
        booking = self.spa()
        self.assertEqual((booking.end, booking.busy_until), (self.at + timedelta(minutes=60),
                                                           self.at + timedelta(minutes=75)))
        self.assertEqual(booking.amount, 90.0)
        self.assertEqual(booking.name, 'Balinese Massage · Ines Duarte')
        self.assertEqual(self.spa(self.duo, start=self.at + timedelta(hours=3), room=self.couples).amount, 160.0)

    def test_the_guest_chooses_who_and_where(self):
        Spa = self.env['tk.resort.spa.booking']
        self.assertEqual(Spa._tk_pick(self.massage, self.at, therapist=self.ben), (self.ben, self.single))
        self.assertEqual(Spa._tk_pick(self.massage, self.at, room=self.couples)[1], self.couples)
        self.spa(therapist=self.ben)                          # Ben is taken at 12:00
        self.assertIsNone(Spa._tk_pick(self.massage, self.at, therapist=self.ben))
        self.assertEqual(Spa._tk_pick(self.massage, self.at)[0], self.ana, "any therapist: the free one")
        self.assertIsNone(Spa._tk_pick(self.duo, self.at, therapist=self.ben), "Ben does not give it")

    def test_a_therapist_is_never_double_booked(self):
        self.spa()
        with self.assertUserError('Ana is busy'):
            self.spa(start=self.at + timedelta(minutes=70), room=self.couples)    # in the cleaning time
        self.spa(start=self.at + timedelta(minutes=75), room=self.couples)

    def test_rooms(self):
        self.spa(room=self.couples)
        self.spa(therapist=self.ben, room=self.couples)
        with self.assertUserError('Orchid is taken'):
            self.spa(self.duo, start=self.at + timedelta(minutes=30), room=self.couples,
                     therapist=self.env['hr.employee'].create({'name': 'Cleo', 'resource_calendar_id': False,
                                                               'tk_spa_treatment_ids': [(4, self.duo.id)]}))
        with self.assertUserError('Lotus is too small'):
            self.spa(self.duo, start=self.at + timedelta(hours=4))

    def test_who_gives_what_and_when(self):
        with self.assertUserError('Ben does not give Couples Massage'):
            self.spa(self.duo, therapist=self.ben, room=self.couples)
        calendar = self.env['resource.calendar'].create({
            'name': 'Mornings', 'tz': 'UTC', 'attendance_ids': [(5, 0, 0)] + [
                (0, 0, {'name': f'Day {d}', 'dayofweek': str(d), 'hour_from': 6, 'hour_to': 10}) for d in range(7)]})
        self.ana.resource_calendar_id = calendar
        self.spa(start=self.at)                                               # 8:00 to 9:00 UTC
        with self.assertUserError('Ana does not work then'):
            self.spa(start=self.at + timedelta(hours=1, minutes=30))          # ends 10:30

    def test_free_slots_and_preferences(self):
        self.guest.tk_spa_therapist_gender = 'male'
        self.spa(therapist=self.ben, room=self.couples)                       # Ben busy 12:00-13:15 Dubai
        slots = self.env['tk.resort.spa.booking']._tk_free_slots(self.massage, self.day(0), partner=self.guest)
        self.assertEqual({therapist for _start, therapist, _room in slots}, {self.ben}, "a male therapist asked")
        starts = [start for start, _therapist, _room in slots]
        self.assertEqual(starts[0], datetime(2027, 3, 1, 5, 0), "9:00 in Dubai")
        self.assertNotIn(self.at, starts)
        self.assertNotIn(self.at + timedelta(minutes=60), starts, "cleaning")
        self.assertIn(self.at + timedelta(minutes=90), starts)
        self.assertEqual(starts[-1], datetime(2027, 3, 1, 15, 0), "the last one ends at closing, 20:00")
        self.assertEqual(self.spa(therapist=self.ben, start=starts[0]).pressure, False)

    def test_charged_to_the_room(self):
        stay = self.in_house(nights=1)
        booking = self.spa(reservation_id=stay.id)
        booking.action_done()
        booking.action_done()
        posting = booking.folio_line_id
        self.assertEqual((posting.source, posting.price_unit, posting.name),
                         ('extra', 90.0, 'Balinese Massage with Ana'))
        self.assertEqual(len(stay.folio_ids.line_ids.filtered(lambda p: p.product_id == posting.product_id)), 1)

    def test_health_notes_stay_with_the_spa(self):
        self.guest.tk_spa_notes = 'Pregnant, 5 months'
        with self.assertRaises(AccessError):
            self.guest.with_user(self.user_front_desk).read(['tk_spa_notes'])
        self.guest.with_user(self.user_front_desk).read(['tk_spa_pressure'])
