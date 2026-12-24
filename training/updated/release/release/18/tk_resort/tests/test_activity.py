# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
from datetime import datetime, timedelta
from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import TkResortFolioCase

WEATHER = 'odoo.addons.tk_resort.models.activity.tk_resort_weather.requests.get'


class FakeResponse:
    def __init__(self, status, body=None, headers=None):
        self.status_code = status
        self.text = json.dumps(body) if body is not None else ''
        self.headers = headers or {}


def forecast(start, wind, rain=0.0, symbol='clearsky_day'):
    """MET Norway's compact format: one step at the session's start."""
    return {'properties': {'timeseries': [
        {'time': (start - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),
         'data': {'instant': {'details': {'wind_speed': 2.0}},
                  'next_1_hours': {'summary': {'symbol_code': 'clearsky_day'}, 'details': {'precipitation_amount': 0}}}},
        {'time': start.strftime('%Y-%m-%dT%H:%M:%SZ'),
         'data': {'instant': {'details': {'wind_speed': wind}},
                  'next_1_hours': {'summary': {'symbol_code': symbol}, 'details': {'precipitation_amount': rain}}}},
    ]}}


@tagged('post_install', '-at_install', 'tk_resort')
class TestActivities(TkResortFolioCase):
    """Snorkelling at the reef: 2 hours, 6 places, a mask each (4 masks), a waiver, 40 an adult and 20 a child."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Employee = cls.env['hr.employee']
        cls.guide_a, cls.guide_b = Employee.create([{'name': 'Kai'}, {'name': 'Lena'}])
        cls.masks = cls.env['tk.resort.equipment'].create({'name': 'Mask', 'property_id': cls.property.id,
                                                          'quantity': 4})
        cls.snorkel_product = cls.env['product.product'].create({
            'name': 'Snorkelling', 'type': 'service', 'list_price': 40, 'taxes_id': [(6, 0, cls.vat.ids)]})
        cls.snorkel = cls.env['tk.resort.activity'].create({
            'name': 'Snorkelling at the Reef', 'property_id': cls.property.id, 'product_id': cls.snorkel_product.id,
            'child_price': 20, 'duration': 2, 'capacity': 6, 'outdoor': True, 'waiver_required': True,
            'waiver_text': '<p>I can swim.</p>',
            'equipment_ids': [(0, 0, {'equipment_id': cls.masks.id, 'quantity': 1})]})
        cls.start = datetime(2027, 3, 1, 9, 0)
        cls.session = cls.env['tk.resort.activity.session'].create({
            'activity_id': cls.snorkel.id, 'start': cls.start, 'guide_ids': [(6, 0, cls.guide_a.ids)]})

    def seat(self, adults=1, children=0, session=None, stay=None, **values):
        return self.env['tk.resort.activity.booking'].create({
            'session_id': (session or self.session).id, 'partner_id': self.guest.id,
            'reservation_id': stay.id if stay else False, 'adults': adults, 'children': children, **values})

    def test_session(self):
        self.assertEqual(self.session.end, self.start + timedelta(hours=2))
        self.assertEqual(self.session.capacity, 6)
        self.assertEqual(self.session.name, 'Snorkelling at the Reef 2027-03-01 13:00')

    def test_seats(self):
        first = self.seat(adults=2, children=1)
        self.assertEqual((self.session.seats_taken, self.session.seats_left), (3, 3))
        with self.assertUserError('3 seats left'):
            self.seat(adults=4)
        first.action_cancel()
        self.assertEqual(self.session.seats_left, 6)

    def test_equipment_is_shared_by_sessions_at_the_same_time(self):
        later = self.env['tk.resort.activity.session'].create({'activity_id': self.snorkel.id,
                                                                'start': self.start + timedelta(hours=1)})
        self.seat(adults=3)
        with self.assertUserError('Not enough Mask'):
            self.seat(adults=2, session=later)
        self.seat(adults=1, session=later)
        apart = self.env['tk.resort.activity.session'].create({'activity_id': self.snorkel.id,
                                                                'start': self.start + timedelta(hours=4)})
        self.seat(adults=4, session=apart)

    def test_a_guide_in_one_place_at_a_time(self):
        with self.assertRaises(ValidationError):
            self.env['tk.resort.activity.session'].create({
                'activity_id': self.snorkel.id, 'start': self.start + timedelta(minutes=30),
                'guide_ids': [(6, 0, self.guide_a.ids)]})
        self.env['tk.resort.activity.session'].create({
            'activity_id': self.snorkel.id, 'start': self.start + timedelta(minutes=30),
            'guide_ids': [(6, 0, self.guide_b.ids)]})

    def test_waiver_then_charged_to_the_room(self):
        stay = self.in_house(nights=2)
        booking = self.seat(adults=2, children=1, stay=stay)
        self.assertEqual(booking.amount, 100.0)
        with self.assertUserError('not signed the waiver'):
            booking.action_attended()
        booking.write({'waiver_signature': 'iVBORw0KGgo=', 'waiver_signed_by': 'Ines Duarte'})
        self.assertTrue(booking.waiver_signed_on)
        booking.action_attended()
        posting = booking.folio_line_id
        self.assertEqual((posting.source, posting.price_unit, posting.product_id), ('extra', 100.0, self.snorkel_product))
        self.assertEqual(posting.tax_ids, self.vat)
        self.assertIn('(3)', posting.name)
        booking.action_attended()
        self.assertEqual(len(stay.folio_ids.line_ids.filtered(lambda p: p.product_id == self.snorkel_product)), 1)

    def test_closing_a_session(self):
        stay = self.in_house(nights=2)
        signed = self.seat(stay=stay, waiver_signature='iVBORw0KGgo=', waiver_signed_by='Ines')
        unsigned = self.seat(stay=stay)
        self.session.action_done()
        self.assertEqual((signed.state, unsigned.state, self.session.state), ('attended', 'no_show', 'done'))
        self.assertTrue(signed.folio_line_id)
        self.assertFalse(unsigned.folio_line_id)
        with self.assertUserError('not open for bookings'):
            self.seat()


@tagged('post_install', '-at_install', 'tk_resort')
class TestWeather(TkResortFolioCase):
    """MET Norway: fetched by the server, cached as the headers say, identified, alerts on outdoor sessions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.property.write({'latitude': 4.172512345, 'longitude': 73.510898765, 'email': 'desk@lagoon.example',
                            'tk_weather_enabled': True})
        product = cls.env['product.product'].create({'name': 'Kayak tour', 'type': 'service', 'list_price': 30})
        cls.kayak = cls.env['tk.resort.activity'].create({'name': 'Kayak Tour', 'property_id': cls.property.id,
                                                         'product_id': product.id, 'outdoor': True})
        cls.Weather = cls.env['tk.resort.weather']

    def session(self, hours):
        start = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=hours)
        return self.env['tk.resort.activity.session'].create({'activity_id': self.kayak.id, 'start': start})

    def test_alert_on_wind_and_identification(self):
        session = self.session(5)
        calm = self.session(30)
        body = forecast(session.start, wind=14.2)
        body['properties']['timeseries'].append(forecast(calm.start, wind=3.0)['properties']['timeseries'][1])
        with patch(WEATHER, return_value=FakeResponse(200, body, {'Expires': 'Tue, 01 Jan 2030 10:00:00 GMT',
                                                                  'Last-Modified': 'Mon, 31 Dec 2029 10:00:00 GMT'})) as get:
            alerted = self.Weather._tk_check_sessions(self.property)
        self.assertEqual(alerted, session)
        self.assertTrue(session.weather_alert)
        self.assertIn('wind 14.2 m/s', session.weather_summary)
        self.assertFalse(calm.weather_alert)
        self.assertIn('MET Norway', session.message_ids[0].body)
        kwargs = get.call_args.kwargs
        self.assertEqual(kwargs['params'], {'lat': 4.1725, 'lon': 73.5109}, "4 decimals")
        self.assertTrue(kwargs['headers']['User-Agent'].startswith('tk_resort/19.0.'))
        self.assertIn('desk@lagoon.example', kwargs['headers']['User-Agent'])

    def test_cache_and_not_modified(self):
        session = self.session(3)
        body = forecast(session.start, wind=4.0, rain=6.0)
        with patch(WEATHER, return_value=FakeResponse(200, body, {'Expires': 'Tue, 01 Jan 2030 10:00:00 GMT',
                                                                  'Last-Modified': 'Mon, 31 Dec 2029 10:00:00 GMT'})):
            self.Weather._tk_check_sessions(self.property)
        self.assertIn('rain 6.0 mm/h', session.weather_summary)
        with patch(WEATHER) as get:
            self.Weather._tk_fetch(self.property)
        get.assert_not_called()
        self.property.tk_weather_expires = datetime(2020, 1, 1)
        with patch(WEATHER, return_value=FakeResponse(304, headers={'Expires': 'Tue, 01 Jan 2030 11:00:00 GMT'})) as get:
            data = self.Weather._tk_fetch(self.property)
        self.assertEqual(get.call_args.kwargs['headers']['If-Modified-Since'], 'Mon, 31 Dec 2029 10:00:00 GMT')
        self.assertEqual(data, body, "the cached forecast is still good")
        self.assertEqual(self.property.tk_weather_expires, datetime(2030, 1, 1, 11, 0))

    def test_off_by_default_and_failures_keep_the_cache(self):
        self.property.tk_weather_enabled = False
        with patch(WEATHER) as get:
            self.assertFalse(self.Weather._tk_fetch(self.property))
        get.assert_not_called()
        self.property.tk_weather_enabled = True
        with patch(WEATHER, return_value=FakeResponse(429)), mute_logger(WEATHER.rsplit('.', 2)[0]):
            self.assertFalse(self.Weather._tk_fetch(self.property))
        thunder = self.session(4)
        with patch(WEATHER, return_value=FakeResponse(200, forecast(thunder.start, wind=3, symbol='rainandthunder'))):
            self.Weather._tk_check_sessions(self.property)
        self.assertTrue(thunder.weather_alert)
