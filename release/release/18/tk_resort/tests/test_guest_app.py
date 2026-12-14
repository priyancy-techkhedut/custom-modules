# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
import re
from datetime import datetime, time, timedelta

from odoo import fields
from odoo.tests import HttpCase, tagged

from .common import TkResortFolioCase
from .test_kiosk import CARD

PIXEL = b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='

SUBSCRIPTION = {'endpoint': 'https://push.example.com/send/abc123',
                'keys': {'p256dh': 'BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM',
                         'auth': 'tBHItJI5svbpez7KI4CCXg'}}


@tagged('post_install', '-at_install', 'tk_resort')
class TestGuestApp(TkResortFolioCase):
    """Ines on her phone: the online check-in link, notifications, a message from the desk."""

    def pushes(self, stay):
        devices = self.env['mail.push.device'].search([('partner_id', '=', stay.partner_id.id)])
        return [json.loads(push.payload) for push in self.env['mail.push'].search([('mail_push_device_id', 'in', devices.ids)])]

    def test_the_online_check_in_link(self):
        self.property.tk_online_checkin_days = 3
        soon = self.book(start=2, nights=2, unit=self.room_1)
        later = self.book(start=10, nights=2, unit=self.room_2)
        Reservation = self.env['tk.resort.reservation']
        Reservation._tk_cron_online_checkin()
        message = soon.message_ids.filtered(lambda m: 'check in online' in (m.subject or ''))
        self.assertEqual(len(message), 1)
        self.assertIn(f'/resort/stay/{soon.id}?access_token={soon.access_token}', message.body)
        self.assertIn(f'/resort/stay/{soon.id}/checkin?access_token={soon.access_token}', message.body,
                      "its button goes straight to the online check-in")
        mail = self.env['mail.mail'].search([('mail_message_id', '=', message.id)])
        self.assertIn(soon.property_id.name, mail.body_html)
        self.assertNotIn('Powered by', mail.body_html, "in the resort's e-mail layout, not Odoo's")
        self.assertTrue(soon.tk_online_checkin_sent)
        self.assertFalse(later.tk_online_checkin_sent, "too early")
        Reservation._tk_cron_online_checkin()
        self.assertEqual(len(soon.message_ids.filtered(lambda m: 'check in online' in (m.subject or ''))), 1, "once")
        signed = self.book(start=1, nights=1, unit=self.room_3)
        signed._tk_checkin_register(CARD, 'online')
        Reservation._tk_cron_online_checkin()
        self.assertFalse(signed.tk_online_checkin_sent, "already registered")

    def test_notifications(self):
        stay = self.book(start=0, nights=2, unit=self.room_1)
        stay._tk_push('Nobody listens')
        self.assertFalse(self.env['mail.push'].search([]), "no phone registered")
        device = self.env['mail.push.device']._tk_register_guest_device(self.guest, SUBSCRIPTION)
        self.assertEqual(device.partner_id, self.guest)
        self.assertFalse(self.env['mail.push.device']._tk_register_guest_device(self.guest, {'endpoint': 'x'}))
        stay.action_check_in()
        self.assertIn('Welcome! Your room: R-1.', [push['options']['body'] for push in self.pushes(stay)])
        request = self.env['tk.resort.guest.request'].create({
            'reservation_id': stay.id, 'type_id': self.env.ref('tk_resort.request_type_late_checkout').id})
        request.action_done()
        last = self.pushes(stay)[-1]
        self.assertEqual((last['title'], last['options']['body']), ('Test Lagoon', 'Done: Late check-out.'))
        self.assertTrue(last['options']['data']['url'].endswith('#requests'))
        count = len(self.pushes(stay))
        stay.with_user(self.user_front_desk).message_post(body='Your taxi is booked', message_type='comment',
                                                         subtype_xmlid='mail.mt_comment')
        self.assertEqual(len(self.pushes(stay)), count + 1, "the desk writes: the phone rings")
        stay.message_post(body='Internal', message_type='comment', subtype_xmlid='mail.mt_note')
        stay.message_post(body='From the guest', message_type='comment', subtype_xmlid='mail.mt_comment',
                          author_id=self.guest.id)
        self.assertEqual(len(self.pushes(stay)), count + 1, "not for notes or the guest's own messages")
        self.assertFalse(stay._tk_room_service_url(), "no room-service table for R-1")

    def test_the_programme_on_a_business_date_behind_the_calendar(self):
        """A database whose business date is days behind (the demo, a test): the stay's sessions show, as on that
        day; on a business date that is today, the clock decides as before (owner, 2026-10-27)."""
        prop = self.property
        local_today = prop._tk_local_now().date()
        prop.business_date = local_today - timedelta(days=12)
        stay = self.book(start=(prop.business_date - self.today).days, nights=3)
        product = self.env['product.product'].create({'name': 'Reef walk', 'type': 'service', 'list_price': 30})
        activity = self.env['tk.resort.activity'].create({'name': 'Reef Walk', 'property_id': prop.id,
                                                          'product_id': product.id})
        Session = self.env['tk.resort.activity.session']
        before, first, last, after = Session.create([
            {'activity_id': activity.id, 'start': datetime.combine(stay.date_from - timedelta(days=1), time(8))},
            {'activity_id': activity.id, 'start': datetime.combine(stay.date_from + timedelta(days=1), time(8))},
            {'activity_id': activity.id, 'start': datetime.combine(stay.date_to, time(6))},
            {'activity_id': activity.id, 'start': datetime.combine(stay.date_to + timedelta(days=2), time(8))}])
        self.assertEqual(prop._tk_now().date(), prop.business_date)
        Engine = self.env['tk.resort.booking.engine']
        sessions = Engine._tk_extras(prop, stay.date_from, stay.date_to, full=True)['sessions']
        self.assertEqual(sessions & (before | first | last | after), first | last)
        prop.business_date = local_today
        self.assertLess(abs((prop._tk_now() - fields.Datetime.now()).total_seconds()), 60, "the clock, as before")


@tagged('post_install', '-at_install', 'tk_resort')
class TestGuestAppPages(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        prop = cls.env['tk.resort.property'].create({'name': 'Phone Bay', 'code': 'PHB', 'tk_wifi_name': 'BayGuests',
                                                     'tk_wifi_password': 'sunshine'})
        unit_type = cls.env['tk.resort.unit.type'].create({'name': 'Bay Room', 'code': 'BYR', 'property_id': prop.id})
        unit = cls.env['tk.resort.unit'].create({'name': 'BY-1', 'unit_type_id': unit_type.id})
        plan = cls.env['tk.resort.rate.plan'].create({'name': 'Bay Rate', 'code': 'BAY', 'property_id': prop.id,
                                                      'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 120})]})
        guest = cls.env['res.partner'].create({'name': 'Lena Phone', 'email': 'lena@example.com', 'tk_is_guest': True})
        day = prop.business_date
        cls.stay = cls.env['tk.resort.reservation'].create({
            'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2), 'adults': 2})]})
        cls.stay.action_confirm()
        cls.path = cls.stay._tk_guest_app_path()

    def test_the_link_is_the_key(self):
        self.assertEqual(self.url_open(f'/resort/stay/{self.stay.id}?access_token=wrong').status_code, 404)
        page = self.url_open(self.path)
        self.assertEqual(page.status_code, 200)
        self.assertIn('Hello Lena Phone', page.text)
        self.assertIn('Check in online', page.text)
        self.assertIn('<span class="o_tk_ga_logo o_tk_ga_initials" aria-hidden="true">PB</span>', page.text,
                      "no logo for Phone Bay (Odoo's placeholder is not one): its initials")
        self.assertEqual(self.url_open(f'/resort/stay/{self.stay.id}/manifest.webmanifest?access_token={self.stay.access_token}')
                         .json()['start_url'], self.path)
        self.assertEqual(self.url_open('/resort/stay/sw.js').headers['Service-Worker-Allowed'], '/resort/stay/')

    def test_check_in_online_and_turn_on_notifications(self):
        def call(route, params):
            response = self.url_open(f'/resort/stay/{self.stay.id}/{route}', data=json.dumps({'params': params}),
                                     headers={'Content-Type': 'application/json'})
            return response.json()
        page = self.url_open(f'/resort/stay/{self.stay.id}/checkin?access_token={self.stay.access_token}')
        self.assertEqual(page.status_code, 200)
        self.assertIn('"initials": "PB"', page.text, "the resort at the top of the online check-in")
        answer = call('checkin/register', {'stay_id': self.stay.id, 'key': 'wrong', 'card': CARD})
        self.assertIn('error', answer)
        answer = call('checkin/register', {'stay_id': self.stay.id, 'key': self.stay.access_token, 'card': CARD})
        self.assertEqual(answer['result'], {'ok': True})
        self.assertTrue(self.stay.registration_complete)
        self.assertEqual(call('push', {'access_token': self.stay.access_token, 'subscription': SUBSCRIPTION})['result'],
                         {'ok': True})
        self.assertTrue(self.env['mail.push.device'].search([('partner_id', '=', self.stay.partner_id.id)]))

    def test_check_in_online_with_the_arrival_time(self):
        """Online check-in asks when the guest arrives (optional): sent, it is kept on the stay; sent empty, the
        stay keeps the check-in time; not sent (an older page), it is left as it was."""
        def register(**params):
            response = self.url_open(f'/resort/stay/{self.stay.id}/checkin/register', data=json.dumps({'params': {
                'stay_id': self.stay.id, 'key': self.stay.access_token, 'card': CARD, **params}}),
                headers={'Content-Type': 'application/json'})
            self.assertEqual(response.json().get('result'), {'ok': True})
            self.stay.invalidate_recordset(['tk_expected_arrival'])
            return self.stay.tk_expected_arrival
        page = self.url_open(f'/resort/stay/{self.stay.id}/checkin?access_token={self.stay.access_token}')
        self.assertIn('"arrival": {"value": ""', page.text, "the choice is offered, empty at first")
        self.assertIn('["15:30", "15:30"]', page.text)
        self.assertEqual(register(arrival='15:30'), '15:30')
        self.assertEqual(register(), '15:30', "not sent: left as it was")
        page = self.url_open(f'/resort/stay/{self.stay.id}/checkin?access_token={self.stay.access_token}')
        self.assertIn('"arrival": {"value": "15:30"', page.text, "the time chosen before is shown again")
        self.assertFalse(register(arrival=''), "left empty: the check-in time")
        self.assertFalse(register(arrival='9 pm'), "not a time of the list: the check-in time")
        self.assertEqual(self.stay.registration_ids.signed_via, 'online', "the card says it was signed online")

    def test_a_request_from_the_phone(self):
        self.stay.action_check_in()
        self.start_tour(self.path, 'tk_resort_guest_app_tour', timeout=60)
        request = self.stay.request_ids
        self.assertEqual((request.source, request.description, request.team), ('guest_app', 'Two bath towels', 'housekeeping'))

    def test_book_an_activity_from_the_phone(self):
        """The Book section: the day of the activity, one adult more, the total, booked."""
        prop, day = self.stay.property_id, self.stay.date_from
        walk, yoga = self.env['product.product'].create([
            {'name': 'Reef walk', 'type': 'service', 'list_price': 30},
            {'name': 'Yoga', 'type': 'service', 'list_price': 20}])
        Activity, Session = self.env['tk.resort.activity'], self.env['tk.resort.activity.session']
        reef = Activity.create({'name': 'Reef Walk', 'property_id': prop.id, 'product_id': walk.id, 'capacity': 6})
        sunrise = Activity.create({'name': 'Sunrise Yoga', 'property_id': prop.id, 'product_id': yoga.id})
        Session.create([{'activity_id': sunrise.id, 'start': datetime.combine(day + timedelta(days=1), time(9))},
                        {'activity_id': reef.id, 'start': datetime.combine(day + timedelta(days=2), time(9))}])
        self.start_tour(self.path, 'tk_resort_guest_app_book_tour', timeout=60)
        booking = self.stay.tk_activity_booking_ids
        self.assertEqual((booking.activity_id, booking.adults, booking.children, booking.amount), (reef, 2, 0, 60))

    def test_the_pictures_of_the_app(self):
        """The resort's, its room types' and activities' pictures: with the stay's key, of the stay's resort only."""
        prop = self.stay.property_id
        product = self.env['product.product'].create({'name': 'Reef walk', 'type': 'service', 'list_price': 30})
        reef = self.env['tk.resort.activity'].create({'name': 'Reef Walk', 'property_id': prop.id,
                                                      'product_id': product.id, 'image_1920': PIXEL})
        self.env['tk.resort.activity.session'].create({
            'activity_id': reef.id, 'start': datetime.combine(self.stay.date_from + timedelta(days=1), time(9))})
        other = self.env['tk.resort.property'].create({'name': 'Other Bay', 'code': 'OTB', 'image_1920': PIXEL})
        prop.image_1920 = PIXEL
        path = self.stay._tk_guest_media_path(reef)
        page = self.url_open(self.path, timeout=60).text
        self.assertIn(path.replace('&', '&amp;'), page, "the activity shows its picture")
        self.assertIn(self.stay._tk_guest_media_path(prop).replace('&', '&amp;'), page, "the resort's, at the top")
        self.assertEqual(self.url_open(path).headers['Content-Type'], 'image/png')
        base = f'/resort/stay/{self.stay.id}/media'
        for url in (f'{base}/activity/{reef.id}?access_token=wrong', f'{base}/property/{other.id}?access_token='
                    f'{self.stay.access_token}', f'{base}/partner/{self.stay.partner_id.id}?access_token={self.stay.access_token}'):
            self.assertEqual(self.url_open(url).status_code, 404, url)
        reef.image_1920 = False
        self.assertEqual(self.url_open(path).status_code, 404, "no picture: none")
        # the logo of the e-mails, for anyone (e-mail apps load it by its address)
        self.assertEqual(self.url_open(f'/resort/media/logo/{prop.id}').status_code, 404, "no logo yet")
        prop.logo = PIXEL
        self.assertEqual(self.url_open(f'/resort/media/logo/{prop.id}').headers['Content-Type'], 'image/png')

    def test_the_review_page(self):
        """How was your stay? Opening the e-mail's link shows the choice and rates nothing (e-mail scanners open
        links); sending rates, with the guest's words. Other ratings than a stay's are not for this page."""
        token = self.stay._rating_get_access_token()
        rating = self.stay.rating_ids
        page = self.url_open(f'/resort/review/{token}/3', timeout=60)
        self.assertEqual(page.status_code, 200)
        self.assertIn('How was your stay?', page.text)
        self.assertRegex(page.text, r'name="rate" value="3" checked')
        self.assertFalse(rating.consumed, "opening the link rates nothing")
        csrf = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
        answer = self.url_open(f'/resort/review/{token}', data={'csrf_token': csrf, 'rate': 1, 'feedback': 'Too noisy'})
        self.assertIn('Thank you!', answer.text)
        rating.invalidate_recordset()
        self.assertEqual((rating.rating, rating.feedback, rating.consumed), (1, 'Too noisy', True))
        self.assertEqual(self.url_open('/resort/review/not-a-token/5').status_code, 404)
        other = self.env['rating.rating'].create({'res_model_id': self.env['ir.model']._get_id('res.partner'),
                                                  'res_id': self.stay.partner_id.id})
        self.assertEqual(self.url_open(f'/resort/review/{other.access_token}/5').status_code, 404, "not a stay")

    def test_book_seeing_the_prices_and_choosing_the_therapist(self):
        """The Book tab shows the prices; a therapist who does not give the treatment is refused, nothing booked."""
        prop, day = self.stay.property_id, self.stay.date_from
        kayak, facial = self.env['product.product'].create([
            {'name': 'Kayak tour', 'type': 'service', 'list_price': 50},
            {'name': 'Facial', 'type': 'service', 'list_price': 70}])
        activity = self.env['tk.resort.activity'].create({'name': 'Kayak Tour', 'property_id': prop.id,
                                                          'product_id': kayak.id, 'child_price': 20, 'capacity': 6})
        self.env['tk.resort.activity.session'].create({
            'activity_id': activity.id, 'start': datetime.combine(day + timedelta(days=1), time(10))})
        ana, ben = self.env['hr.employee'].create([{'name': 'Ana Spa', 'resource_calendar_id': False},
                                                   {'name': 'Ben Spa', 'resource_calendar_id': False}])
        Treatment = self.env['tk.resort.spa.treatment']
        Treatment.create([
            {'name': 'Coconut Facial', 'property_id': prop.id, 'product_id': facial.id,
             'therapist_ids': [(6, 0, ana.ids)]},
            {'name': 'Foot Massage', 'property_id': prop.id, 'product_id': facial.id,
             'therapist_ids': [(6, 0, ben.ids)]}])
        lotus = self.env['tk.resort.spa.room'].create({'name': 'Lotus', 'property_id': prop.id, 'capacity': 1})
        page = self.url_open(self.path, timeout=60).text      # the first page may build the website's routes
        self.assertIn('per adult', page)
        self.assertIn('per child', page)
        self.assertIn('Any therapist', page)
        self.assertIn('Ben Spa', page)
        self.assertIn('Any spa room', page)
        sheet = re.search(r'<dialog[^>]*>(?:(?!</dialog>).)*Coconut Facial</h2>(?:(?!</dialog>).)*</dialog>', page, re.S).group(0)
        self.assertNotIn('Ben Spa', sheet, "the facial's sheet offers those who give it")
        slot = re.search(r'name="slot"[^>]*value="(\d+\|[^"]+)"', sheet).group(1)
        data = {'csrf_token': re.search(r'name="csrf_token" value="([^"]+)"', page).group(1),
                'access_token': self.stay.access_token, 'slot': slot, 'room_id': ''}
        url = f'/resort/stay/{self.stay.id}/spa'
        response = self.url_open(url, data={**data, 'therapist_id': ben.id}, allow_redirects=False)
        self.assertIn('error=spa_choice', response.headers['Location'], "Ben does not give facials")
        self.assertFalse(self.stay.tk_spa_booking_ids)
        response = self.url_open(url, data={**data, 'therapist_id': ''}, allow_redirects=False)
        self.assertIn('message=booked', response.headers['Location'])
        self.assertEqual((self.stay.tk_spa_booking_ids.therapist_id, self.stay.tk_spa_booking_ids.room_id), (ana, lotus))
