# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import io
from datetime import date, timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

from ..models.distribution import ical
from .common import TkResortBookingCase

GET = 'odoo.addons.tk_resort.models.distribution.tk_resort_channel.requests.get'


class FakeResponse:
    def __init__(self, status=200, text='', headers=None):
        self.status_code = status
        self.headers = headers or {}
        self.encoding = 'utf-8'
        self.raw = io.BytesIO(text.encode())
        self.raw.read = (lambda read: lambda size=-1, decode_content=True: read(size))(self.raw.read)

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code}")


def calendar(*events):
    return ical.build([{'uid': uid, 'start': start, 'end': end, 'summary': 'Reserved'} for uid, start, end in events],
                      prodid='-//Airbnb Inc//Hosting Calendar//EN')


@tagged('post_install', '-at_install', 'tk_resort')
class TestIcal(TkResortBookingCase):

    def test_reading_and_writing(self):
        text = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:abc-1@airbnb.com\r\n"
                "DTSTART;VALUE=DATE:20270310\r\nDTEND;VALUE=DATE:20270313\r\nSUMMARY:Airbnb (Not a\r\n vailable)\r\n"
                "END:VEVENT\r\nBEGIN:VEVENT\r\nUID:x2\r\nDTSTART:20270320T140000Z\r\nEND:VEVENT\r\n"
                "BEGIN:VEVENT\r\nUID:x3\r\nDTSTART;VALUE=DATE:20270401\r\nDTEND;VALUE=DATE:20270402\r\n"
                "STATUS:CANCELLED\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
        events = ical.parse(text)
        self.assertEqual([(e['uid'], e['start'], e['end'], e['status']) for e in events], [
            ('abc-1@airbnb.com', date(2027, 3, 10), date(2027, 3, 13), 'CONFIRMED'),
            ('x2', date(2027, 3, 20), date(2027, 3, 21), 'CONFIRMED'),
            ('x3', date(2027, 4, 1), date(2027, 4, 2), 'CANCELLED')])
        self.assertEqual(events[0]['summary'], 'Airbnb (Not available)', "folded lines are unfolded")
        built = ical.build([{'uid': 'u;1', 'start': date(2027, 3, 1), 'end': date(2027, 3, 3), 'summary': 'A, B' * 40}],
                           prodid='-//x//y//EN')
        self.assertTrue(all(len(line.encode()) <= 75 for line in built.split('\r\n')), "folded at 75 octets")
        self.assertEqual(ical.parse(built)[0]['uid'], 'u;1')
        self.assertEqual(ical.runs([date(2027, 3, 1), date(2027, 3, 2), date(2027, 3, 5)]),
                         [(date(2027, 3, 1), date(2027, 3, 3)), (date(2027, 3, 5), date(2027, 3, 6))])


@tagged('post_install', '-at_install', 'tk_resort')
class TestChannelCalendars(TkResortBookingCase):
    """Room R-1 listed on Airbnb: its calendar out, Airbnb's calendar of it in."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.airbnb = cls.env.ref('tk_resort.channel_airbnb')
        cls.feed = cls.env['tk.resort.ical.feed'].create({
            'channel_id': cls.airbnb.id, 'unit_id': cls.room_1.id, 'rate_plan_id': cls.bar.id,
            'import_url': 'https://www.airbnb.com/calendar/ical/123.ics?s=secret'})

    def read(self, *events, status=200, headers=None):
        with patch(GET, return_value=FakeResponse(status, calendar(*events), headers)) as get:
            result = self.feed._tk_import()
        return result, get

    def exported(self):
        return {(e['start'], e['end']) for e in ical.parse(self.feed._tk_export_text())}

    def test_our_calendar(self):
        self.book(start=3, nights=2, unit=self.room_1)
        self.env['tk.resort.unit.block'].create({'unit_id': self.room_1.id, 'date_from': self.day(10),
                                                 'date_to': self.day(11), 'reason': 'Paint'})
        self.assertEqual(self.exported(), {(self.day(3), self.day(5)), (self.day(10), self.day(11))})
        text = self.feed._tk_export_text()
        self.assertNotIn('Ines', text, "no guest data")
        # Airbnb's own booking is not sent back to Airbnb
        self.read(('air-1', self.day(20), self.day(22)))
        self.assertNotIn((self.day(20), self.day(22)), self.exported())
        other = self.env['tk.resort.ical.feed'].create({'channel_id': self.env.ref('tk_resort.channel_vrbo').id,
                                                        'unit_id': self.room_1.id})
        self.assertIn((self.day(20), self.day(22)), {(e['start'], e['end']) for e in ical.parse(other._tk_export_text())})

    def test_the_last_units_are_kept_for_direct_bookings(self):
        self.type_room.tk_channel_buffer = 1
        self.book(start=5, nights=1, unit=self.room_2)
        self.assertNotIn((self.day(5), self.day(6)), self.exported(), "two rooms left that night")
        self.book(start=5, nights=1, unit=self.room_3)
        self.assertIn((self.day(5), self.day(6)), self.exported(), "one room left: kept for direct bookings")

    def test_a_channel_booking_arrives(self):
        result, get = self.read(('air-1', self.day(2), self.day(5)), ('air-2', self.day(8), self.day(9)))
        self.assertEqual((result, self.feed.last_status), ('ok', 'ok'))
        bookings = self.feed.reservation_ids.sorted('date_from')
        self.assertEqual([(b.date_from, b.date_to, b.state) for b in bookings],
                         [(self.day(2), self.day(5), 'confirmed'), (self.day(8), self.day(9), 'confirmed')])
        self.assertEqual((bookings.channel_id, bookings.source_id, bookings.line_ids.unit_id),
                         (self.airbnb, self.env.ref('tk_resort.booking_source_ota'), self.room_1))
        self.assertEqual(bookings[0].partner_id.name, 'Airbnb guest')
        self.assertEqual(self.free(self.type_room, 2, 1), [2])
        # on the tape chart
        data = self.env['tk.resort.tape.chart'].tk_load(self.property.id, fields.Date.to_string(self.day(0)), 14)
        self.assertIn(bookings[0].id, [booking[1] for booking in data['bookings']])
        # read again: nothing doubles
        self.read(('air-1', self.day(2), self.day(5)), ('air-2', self.day(8), self.day(9)))
        self.assertEqual(len(self.feed.reservation_ids), 2)
        self.assertEqual(get.call_args.kwargs['timeout'], 20)

    def test_moved_and_gone(self):
        self.read(('air-1', self.day(2), self.day(5)), ('air-2', self.day(8), self.day(9)))
        first, second = self.feed.reservation_ids.sorted('date_from')
        self.read(('air-1', self.day(3), self.day(6)))
        self.assertEqual((first.date_from, first.date_to), (self.day(3), self.day(6)))
        self.assertEqual((second.state, second.cancel_fee), ('cancelled', 0.0), "gone from the calendar")

    def test_an_overbooking_is_a_conflict_not_a_double_booking(self):
        self.airbnb.user_id = self.user_manager
        before = self.airbnb.conflict_count  # the demo has one of its own
        direct = self.book(start=4, nights=3, unit=self.room_1)
        self.read(('air-9', self.day(5), self.day(7)))
        self.assertFalse(self.feed.reservation_ids)
        conflict = self.env['tk.resort.channel.conflict'].search([('feed_id', '=', self.feed.id)])
        self.assertEqual((conflict.state, conflict.date_from, conflict.date_to), ('open', self.day(5), self.day(7)))
        self.assertIn(direct.name, conflict.reason)
        self.assertEqual(conflict.activity_ids.user_id, self.user_manager)
        self.assertEqual(self.airbnb.conflict_count, before + 1)
        self.read(('air-9', self.day(5), self.day(7)))
        self.assertEqual(self.env['tk.resort.channel.conflict'].search_count([('feed_id', '=', self.feed.id)]), 1,
                         "one alert, not one per reading")
        conflict.action_resolve()
        self.assertFalse(conflict.activity_ids)

    def test_reading_quietly(self):
        self.read(('air-1', self.day(2), self.day(5)), headers={'ETag': '"v1"', 'Last-Modified': 'Mon, 01 Mar 2027'})
        result, get = self.read(status=304)
        self.assertEqual(result, 'not_modified')
        self.assertEqual(get.call_args.kwargs['headers']['If-None-Match'], '"v1"')
        self.assertEqual(len(self.feed.reservation_ids), 1, "unchanged, kept")
        with mute_logger('odoo.addons.tk_resort.models.distribution.tk_resort_channel'):
            result, _get = self.read(status=500)
        self.assertEqual((result, self.feed.last_status), ('error', 'error'))
        self.assertEqual(len(self.feed.reservation_ids), 1, "an error keeps what we have")

    def test_the_cron_reads_calendars_when_due(self):
        Feed = self.env['tk.resort.ical.feed']
        with patch(GET, return_value=FakeResponse(200, calendar())) as get:
            Feed._tk_cron_import()
            Feed._tk_cron_import()
        self.assertEqual(get.call_count, 1, "read again after its interval only")
        self.feed.last_import = fields.Datetime.now() - timedelta(minutes=31)
        with patch(GET, return_value=FakeResponse(200, calendar())) as get:
            Feed._tk_cron_import()
        self.assertEqual(get.call_count, 1)


@tagged('post_install', '-at_install', 'tk_resort')
class TestCalendarAddress(HttpCase):

    def test_the_channel_reads_our_calendar(self):
        prop = self.env['tk.resort.property'].create({'name': 'Feed Bay', 'code': 'FEED'})
        unit_type = self.env['tk.resort.unit.type'].create({'name': 'Feed Villa', 'code': 'FDV', 'property_id': prop.id})
        unit = self.env['tk.resort.unit'].create({'name': 'FV-1', 'unit_type_id': unit_type.id})
        feed = self.env['tk.resort.ical.feed'].create({'channel_id': self.env.ref('tk_resort.channel_airbnb').id,
                                                       'unit_id': unit.id})
        response = self.url_open(f'/tk_resort/ical/{feed.export_token}.ics')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers['Content-Type'].startswith('text/calendar'))
        self.assertIn('BEGIN:VCALENDAR', response.text)
        again = self.url_open(f'/tk_resort/ical/{feed.export_token}.ics', headers={'If-None-Match': response.headers['ETag']})
        self.assertEqual(again.status_code, 304)
        self.assertEqual(self.url_open('/tk_resort/ical/not-a-token.ics').status_code, 404)
