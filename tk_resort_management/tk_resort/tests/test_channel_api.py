# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch

import requests

from odoo.tests import HttpCase, tagged

from odoo.addons.tk_resort.models.distribution.tk_resort_channel_api import API_SCOPE, ChannelApiError

from .common import TkResortBookingCase


class FakeResponse:
    def __init__(self, status=200):
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")


@tagged('post_install', '-at_install', 'tk_resort')
class TestChannelApi(TkResortBookingCase):
    """A channel manager on Test Lagoon: it sells rooms on the Best Available and Non-refundable rates."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.channel = cls.env['tk.resort.channel'].create({
            'name': 'Hub Manager', 'kind': 'api', 'property_ids': [(6, 0, cls.property.ids)],
            'rate_plan_ids': [(6, 0, (cls.bar | cls.nr).ids)], 'webhook_url': 'https://hub.example.com/hook'})

    def payload(self, ref='HUB-1', start=10, nights=2, unit_type=None, plan=None, **room):
        return {'channel_ref': ref, 'property_id': self.property.id,
                'guest': {'name': 'Lea Martin', 'email': 'Lea@Example.com', 'country': 'fr'},
                'rooms': [dict({'unit_type_id': (unit_type or self.type_room).id, 'rate_plan_id': (plan or self.bar).id,
                                'date_from': str(self.day(start)), 'date_to': str(self.day(start + nights)),
                                'adults': 2}, **room)],
                'note': 'Sea view please'}

    def assertApiError(self, status, code, call, *args):
        with self.assertRaises(ChannelApiError) as caught:
            call(*args)
        self.assertEqual((caught.exception.status, caught.exception.code), (status, code))
        return caught.exception

    def test_a_key_for_this_api_only(self):
        key = self.channel.action_new_api_key()['context']['default_key']
        user = self.channel.api_user_id
        self.assertTrue(user.share, "no backend, no password")
        Keys = self.env['res.users.apikeys']
        self.assertEqual(Keys._check_credentials(scope=API_SCOPE, key=key), user.id)
        self.assertFalse(Keys._check_credentials(scope='rpc', key=key), "it does not open Odoo's RPC")
        self.assertEqual(self.env['tk.resort.channel']._tk_api_channel(user.id), self.channel)
        new_key = self.channel.action_new_api_key()['context']['default_key']
        self.assertEqual(self.channel.api_user_id, user, "the same integration user")
        self.assertFalse(Keys._check_credentials(scope=API_SCOPE, key=key), "the old key stops")
        self.assertEqual(Keys._check_credentials(scope=API_SCOPE, key=new_key), user.id)
        self.channel.action_revoke_api_key()
        self.assertFalse(Keys._check_credentials(scope=API_SCOPE, key=new_key))

    def test_what_it_sells(self):
        [described] = self.channel._tk_api_describe()
        self.assertEqual(described['id'], self.property.id)
        self.assertEqual({plan['id'] for plan in described['rate_plans']}, {self.bar.id, self.nr.id}, "not Half Board")
        self.assertIn(self.type_room.id, [unit_type['id'] for unit_type in described['unit_types']])
        self.assertApiError(404, 'not_found', self.channel._tk_api_property, self.property_b.id)

    def test_ari(self):
        self.type_room.tk_channel_buffer = 1
        self.book(start=10, nights=1, unit=self.room_1)
        self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'unit_type_id': self.type_room.id,
                                                  'date': self.day(11), 'min_stay': 3, 'closed_arrival': True})
        self.env['tk.resort.rate'].create({'rate_plan_id': self.bar.id, 'unit_type_id': self.type_room.id,
                                           'date': self.day(11), 'price': 150})
        ari = self.channel._tk_api_ari(self.property, self.day(10), self.day(12))
        room = next(t for t in ari['unit_types'] if t['unit_type_id'] == self.type_room.id)
        first, second = room['nights']
        self.assertEqual((first['available'], second['available']), (1, 2), "3 rooms, 1 booked, 1 kept back")
        bar = {night['date']: next(r for r in night['rates'] if r['rate_plan_id'] == self.bar.id)
               for night in room['nights']}
        nr = next(r for r in second['rates'] if r['rate_plan_id'] == self.nr.id)
        self.assertEqual((bar[str(self.day(10))]['price'], bar[str(self.day(11))]['price'], nr['price']), (100, 150, 135))
        self.assertEqual((bar[str(self.day(11))]['min_stay'], bar[str(self.day(11))]['closed_arrival']), (3, True))
        self.assertEqual((nr['min_stay'], nr['stop_sell']), (3, False), "restrictions of every plan apply")
        self.assertFalse(bar[str(self.day(10))]['closed_arrival'])
        self.assertApiError(422, 'invalid', self.channel._tk_api_ari, self.property, self.day(12), self.day(10))

    def test_booking_twice_is_one_booking(self):
        reservation, created = self.channel._tk_api_book(self.payload(total=180))
        self.assertTrue(created)
        self.assertEqual((reservation.state, reservation.channel_id, reservation.external_ref), ('confirmed', self.channel, 'HUB-1'))
        self.assertEqual((reservation.partner_id.email, reservation.partner_id.country_id.code), ('lea@example.com', 'FR'))
        self.assertEqual(reservation.line_ids.night_ids.mapped('amount'), [90, 90], "the channel's price")
        self.assertEqual(reservation.guest_note, 'Sea view please')
        again, created = self.channel._tk_api_book(self.payload())
        self.assertEqual((again, created), (reservation, False))
        answer = self.channel._tk_api_reservation(reservation)
        self.assertEqual((answer['channel_ref'], answer['rooms'][0]['date_from'], answer['state']),
                         ('HUB-1', str(self.day(10)), 'confirmed'))

    def test_an_overbooking_is_refused_and_is_a_conflict(self):
        for unit in (self.room_1, self.room_2, self.room_3):
            self.book(start=10, nights=1, unit=unit)
        try:  # not assertRaises: it would roll the conflict back with the attempt
            self.channel._tk_api_book(self.payload())
        except ChannelApiError as caught:
            error = caught
        self.assertEqual((error.status, error.code), (409, 'not_available'))
        self.assertFalse(self.env['tk.resort.reservation'].search([('external_ref', '=', 'HUB-1')]), "nothing booked")
        conflict = self.env['tk.resort.channel.conflict'].browse(error.extra['conflict_id'])
        self.assertEqual((conflict.channel_id, conflict.unit_type_id, conflict.uid, conflict.state),
                         (self.channel, self.type_room, 'HUB-1', 'open'))
        self.assertEqual(conflict.activity_ids.user_id, self.env.ref('base.user_admin'),
                         "no one set on the channel, no general manager: the administrator")
        self.assertLedgerConsistent()

    def test_restrictions_do_not_refuse_a_sold_stay(self):
        self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'date': self.day(10),
                                                  'min_stay': 5})
        reservation, _created = self.channel._tk_api_book(self.payload())
        self.assertEqual(reservation.state, 'confirmed', "the channel sold it already")

    def test_change_and_cancel(self):
        reservation, _created = self.channel._tk_api_book(self.payload())
        reservation.line_ids.unit_id = self.room_1
        self.book(start=13, nights=1, unit=self.room_1)
        moved = self.channel._tk_api_modify('HUB-1', self.payload(start=12, nights=2))
        self.assertEqual(moved, reservation)
        line = reservation.line_ids
        self.assertEqual((line.date_from, line.date_to), (self.day(12), self.day(14)))
        self.assertNotEqual(line.unit_id, self.room_1, "R-1 is taken on the 13th: another room")
        payload = self.payload(start=12, nights=2)
        payload['rooms'].append(dict(payload['rooms'][0], adults=1))
        self.channel._tk_api_modify('HUB-1', payload)
        self.assertEqual(len(reservation.line_ids), 2)
        for unit in (self.room_1, self.room_2, self.room_3):
            self.book(start=20, nights=1, unit=unit)
        self.assertApiError(409, 'not_available', self.channel._tk_api_modify, 'HUB-1', self.payload(start=20, nights=1))
        self.assertEqual((len(reservation.line_ids), reservation.line_ids[0].date_from), (2, self.day(12)), "unchanged")
        self.channel._tk_api_cancel('HUB-1', 'Guest changed plans')
        self.assertEqual((reservation.state, reservation.cancel_fee), ('cancelled', 0.0))
        self.assertEqual(self.channel._tk_api_cancel('HUB-1'), reservation, "cancelling twice is fine")
        self.assertApiError(409, 'not_modifiable', self.channel._tk_api_modify, 'HUB-1', self.payload())
        self.assertApiError(404, 'not_found', self.channel._tk_api_find, 'HUB-404')

    def test_webhooks(self):
        Event = self.env['tk.resort.channel.event']
        self.env.cr.flush()
        Event.search([]).unlink()
        reservation, _created = self.channel._tk_api_book(self.payload())
        self.book(start=30, nights=2, unit=self.room_2)
        self.env.cr.flush()  # the webhooks are made when the transaction commits
        events = Event.search([('channel_id', '=', self.channel.id)])
        self.assertEqual(set(events.mapped('event')), {'ari.changed'})
        self.assertEqual((min(events.mapped('date_from')), max(events.mapped('date_to'))), (self.day(10), self.day(32)))
        self.assertFalse(Event.search([('event', '=', 'reservation.changed')]), "the channel's own changes")
        reservation._tk_cancel(reason='Hurricane', fee=0.0)
        told = Event.search([('event', '=', 'reservation.changed')])
        self.assertEqual(told.reservation_id, reservation, "the resort cancelled it: the channel is told")
        self.env.cr.flush()
        with patch('requests.post', return_value=FakeResponse(200)) as post:
            Event._tk_cron_send()
        self.assertEqual(post.call_count, 2, "ari.changed merged into one, and the booking")
        sent = [call.kwargs for call in post.call_args_list]
        ari = next(kwargs for kwargs in sent if kwargs['headers']['X-Tk-Event'] == 'ari.changed')
        body = json.loads(ari['data'])
        self.assertEqual((body['property_id'], body['date_from']), (self.property.id, str(self.day(10))))
        secret = self.channel.sudo().webhook_secret.encode()
        self.assertEqual(ari['headers']['X-Tk-Signature'],
                         'sha256=' + hmac.new(secret, ari['data'], hashlib.sha256).hexdigest())
        self.assertEqual(set(Event.search([('channel_id', '=', self.channel.id)]).mapped('state')), {'sent'})
        self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'date': self.day(40), 'stop_sell': True})
        self.env.cr.flush()
        with patch('requests.post', return_value=FakeResponse(503)):
            Event._tk_cron_send()
        failing = Event.search([('state', '=', 'pending'), ('channel_id', '=', self.channel.id)])
        self.assertEqual((failing.attempts, failing.date_from), (1, self.day(40)))
        self.assertIn('503', failing.last_error)


@tagged('post_install', '-at_install', 'tk_resort')
class TestChannelApiHttp(HttpCase):
    """The API over HTTP, as a channel manager calls it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Api Bay', 'code': 'APIB',
                                                         'company_id': cls.env.company.id})
        cls.unit_type = cls.env['tk.resort.unit.type'].create({'name': 'Api Room', 'code': 'APR',
                                                               'property_id': cls.prop.id})
        cls.env['tk.resort.unit'].create({'name': 'AR-1', 'unit_type_id': cls.unit_type.id})
        cls.plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Api Rate', 'code': 'API', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.unit_type.id, 'price': 120})]})
        cls.channel = cls.env['tk.resort.channel'].create({'name': 'Api Hub', 'kind': 'api',
                                                           'property_ids': [(6, 0, cls.prop.ids)]})
        cls.key = cls.channel.action_new_api_key()['context']['default_key']

    def call(self, method, path, body=None, key=None):
        headers = {'Authorization': f'Bearer {key or self.key}'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        return self.url_open(f'/tk_resort/api/v1{path}', data=json.dumps(body) if body is not None else None,
                             headers=headers, method=method)

    def test_a_channel_manager_books(self):
        self.assertEqual(self.url_open('/tk_resort/api/v1/properties').status_code, 401)
        self.assertEqual(self.call('GET', '/properties', key='0' * 40).status_code, 401)
        self.assertEqual(self.call('GET', '/channel').json()['name'], 'Api Hub')
        [described] = self.call('GET', '/properties').json()['properties']
        self.assertEqual(described['rate_plans'][0]['id'], self.plan.id)
        day = self.prop.business_date
        arrival, departure = str(day + timedelta(days=3)), str(day + timedelta(days=5))
        ari = self.call('GET', f'/properties/{self.prop.id}/ari?date_from={arrival}&date_to={departure}').json()
        self.assertEqual(ari['unit_types'][0]['nights'][0]['available'], 1)
        booking = {'channel_ref': 'OTA-77', 'property_id': self.prop.id, 'guest': {'name': 'Sam Okafor'},
                   'rooms': [{'unit_type_id': self.unit_type.id, 'rate_plan_id': self.plan.id, 'date_from': arrival,
                              'date_to': departure, 'adults': 2}]}
        created = self.call('POST', '/reservations', booking)
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual((created.json()['state'], created.json()['total']), ('confirmed', 240.0))
        self.assertEqual(self.call('POST', '/reservations', booking).status_code, 200, "the same booking")
        clash = self.call('POST', '/reservations', dict(booking, channel_ref='OTA-78'))
        self.assertEqual((clash.status_code, clash.json()['error']['code']), (409, 'not_available'))
        self.assertTrue(self.env['tk.resort.channel.conflict'].browse(clash.json()['error']['conflict_id']).exists(),
                        "the conflict is kept although the booking is refused")
        self.assertEqual(self.call('GET', '/reservations/OTA-77').json()['guest']['name'], 'Sam Okafor')
        bad = self.call('POST', '/reservations', {'channel_ref': 'OTA-79', 'property_id': self.prop.id})
        self.assertEqual((bad.status_code, bad.json()['error']['code']), (422, 'invalid'))
        cancelled = self.call('POST', '/reservations/OTA-77/cancel', {'reason': 'Guest cancelled'})
        self.assertEqual((cancelled.status_code, cancelled.json()['state']), (200, 'cancelled'))
        self.channel.active = False
        self.assertEqual(self.call('GET', '/channel').status_code, 403)

    def test_the_description(self):
        spec = self.url_open('/tk_resort/api/v1/openapi.json').json()
        self.assertEqual(spec['openapi'], '3.0.3')
        self.assertIn('/reservations/{ref}', spec['paths'])
