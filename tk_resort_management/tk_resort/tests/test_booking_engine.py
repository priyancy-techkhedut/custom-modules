# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re
from datetime import datetime, timedelta
from urllib.parse import urlencode

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

from .common import TkResortFolioCase

PIXEL = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='


@tagged('post_install', '-at_install', 'tk_resort')
class TestBookingEngine(TkResortFolioCase):
    """Test Lagoon on its website: rooms and villas on the Best Available rate (not the Half Board one)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.property.write({'tk_web_published': True, 'tk_web_deposit_percent': 30})
        cls.bar.tk_web_published = True
        cls.Engine = cls.env['tk.resort.booking.engine']
        cls.web_guest = {'name': 'Mia Tanaka', 'email': 'Mia@Example.com', 'phone': '+81 90 0000 0000'}

    def provider(self):
        return self.env['payment.provider'].create({'name': 'Card', 'code': 'none', 'state': 'test',
                                                    'company_id': self.env.company.id})

    def test_a_gallery_starts_with_the_cover(self):
        self.assertEqual(self.type_room._tk_gallery(), [], "no picture yet: the page shows its placeholder")
        self.type_room.image_1920 = PIXEL
        photo = self.env['tk.resort.photo'].create({'unit_type_id': self.type_room.id, 'image_1920': PIXEL})
        self.assertEqual(self.type_room._tk_gallery(), [
            (f'/resort/media/type/{self.type_room.id}', self.type_room.name),
            (f'/resort/media/photo/{photo.id}', self.type_room.name)])
        photo.name = 'The terrace'
        self.assertEqual(self.type_room._tk_gallery()[1][1], 'The terrace')
        self.assertEqual(photo.company_id, self.type_room.company_id)

    def test_a_photo_has_one_parent(self):
        for parents in ({}, {'property_id': self.property.id, 'unit_type_id': self.type_room.id}):
            with self.assertRaises(IntegrityError), mute_logger('odoo.sql_db'), self.env.cr.savepoint():
                self.env['tk.resort.photo'].create({'image_1920': PIXEL, **parents})

    def no_filter(self, **filters):
        return {'category': [], 'zone': [], 'amenity': [], 'meal': [], 'min_area': 0, 'max_price': 0,
                'free_cancel': False, 'sort': 'price', **filters}

    def test_the_filters_of_the_site(self):
        Category = self.env['tk.resort.unit.category']
        room_kind, villa_kind = Category.create([{'name': 'Rooms'}, {'name': 'Villas'}])
        pool, view = self.env['tk.resort.amenity'].create([{'name': 'Pool'}, {'name': 'View', 'is_highlight': True}])
        wifi = self.env['tk.resort.amenity'].create({'name': 'Wi-Fi'})
        self.type_room.write({'category_id': room_kind.id, 'area': 40, 'amenity_ids': [(6, 0, wifi.ids)]})
        self.type_villa.write({'category_id': villa_kind.id, 'area': 200, 'amenity_ids': [(6, 0, (pool | view | wifi).ids)]})
        results = [result for result in self.Engine._tk_search(self.property, self.day(10), self.day(12), 2, 0)
                   if result['unit_type'] in self.type_room | self.type_villa]
        found = lambda **filters: [result['unit_type'] for result in
                                   self.Engine._tk_filter(results, self.no_filter(**filters), 2)]

        options = self.Engine._tk_filter_options(results, 2)
        self.assertEqual([chip['name'] for chip in options['amenities']], ['View', 'Pool'],
                         "highlights first, and Wi-Fi filters nothing: every stay has it")
        self.assertEqual([chip['name'] for chip in options['categories']], ['Rooms', 'Villas'])
        self.assertEqual(options['areas'], [50, 100, 150])
        self.assertLess(options['price_min'], options['price_max'])

        self.assertEqual(found(category=[villa_kind.id]), [self.type_villa])
        self.assertEqual(found(category=[room_kind.id, villa_kind.id]), [self.type_room, self.type_villa], "any of them")
        self.assertEqual(found(zone=[self.zone_island.id]), [self.type_room])
        self.assertEqual(found(amenity=[pool.id, view.id]), [self.type_villa], "all of them")
        self.assertEqual(found(amenity=[pool.id, view.id], category=[room_kind.id]), [])
        self.assertEqual(found(min_area=100), [self.type_villa])
        cheapest = self.Engine._tk_night_price(results[0], 2)
        self.assertEqual(found(max_price=int(cheapest)), [self.type_room])
        self.assertEqual(found(sort='price_desc'), [self.type_villa, self.type_room])
        self.assertEqual(found(sort='area'), [self.type_villa, self.type_room])
        self.assertEqual(self.Engine._tk_filter_options([results[0]], 2)['categories'], [], "one stay: nothing to filter")

    def test_search(self):
        results = self.Engine._tk_search(self.property, self.day(10), self.day(12), 2, 0)
        types = [r['unit_type'] for r in results]
        self.assertIn(self.type_room, types)
        room = next(r for r in results if r['unit_type'] == self.type_room)
        self.assertEqual(room['free'], 3)
        self.assertEqual([o['plan'] for o in room['offers']], [self.bar], "only what is sold online")
        self.assertEqual(room['offers'][0]['quote']['total'], 200.0)
        self.assertEqual(room['offers'][0]['free_until'], self.policy._tk_free_until(self.day(10)))
        self.assertEqual(room['offers'][0]['cancel'], 'until')

        def first_offer(start):
            results = self.Engine._tk_search(self.property, self.day(start), self.day(start + 2), 2, 0)
            return next(r for r in results if r['unit_type'] == self.type_room)['offers'][0]

        self.assertEqual((first_offer(1)['cancel'], first_offer(1)['free_until']), ('fee', False),
                         "free until two days before arrival: over for tomorrow")
        self.bar.cancel_policy_id = False
        self.assertEqual(first_offer(10)['cancel'], 'free', "no policy: always free")
        self.bar.cancel_policy_id = self.policy
        three = self.Engine._tk_search(self.property, self.day(10), self.day(12), 3, 0)
        self.assertNotIn(self.type_room, [r['unit_type'] for r in three], "rooms take two adults")
        for unit in (self.room_1, self.room_2, self.room_3):
            self.book(start=10, nights=1, unit=unit)
        self.assertNotIn(self.type_room, [r['unit_type'] for r in self.Engine._tk_search(
            self.property, self.day(10), self.day(12), 2, 0)], "sold out")
        with self.assertRaises(ValidationError):
            self.Engine._tk_search(self.property, self.day(-1), self.day(2), 2, 0)
        self.property.tk_web_published = False
        with self.assertUserError('not taking bookings online'):
            self.Engine._tk_search(self.property, self.day(10), self.day(12), 2, 0)

    def test_without_a_payment_provider_it_is_confirmed(self):
        self.assertEqual(self.Engine._tk_deposit_percent(self.property), 0.0, "nothing to pay online: the page says so")
        reservation, url = self.Engine._tk_book(self.property, self.type_room, self.bar, self.day(10), self.day(12),
                                                2, 0, self.web_guest, request_note='Late arrival')
        self.assertFalse(url)
        self.assertEqual((reservation.state, reservation.source_id), ('confirmed', self.env.ref(
            'tk_resort.booking_source_website')))
        self.assertEqual((reservation.partner_id.email, reservation.guest_note), ('mia@example.com', 'Late arrival'))
        again, _url = self.Engine._tk_book(self.property, self.type_room, self.bar, self.day(20), self.day(21), 1, 0,
                                           dict(self.web_guest, email='mia@example.com'))
        self.assertEqual(again.partner_id, reservation.partner_id, "the same guest")
        self.assertTrue(reservation.get_portal_url().startswith(f'/resort/booking/{reservation.id}?access_token='))

    def test_the_deposit_paid_online_confirms_the_stay(self):
        self.provider()
        self.assertEqual(self.Engine._tk_deposit_percent(self.property), 30)
        reservation, url = self.Engine._tk_book(self.property, self.type_room, self.bar, self.day(10), self.day(12),
                                                2, 0, self.web_guest)
        self.assertEqual(reservation.state, 'hold')
        self.assertLessEqual(reservation.hold_until, fields.Datetime.now() + timedelta(minutes=61))
        deposit = reservation.folio_ids.invoice_ids
        self.assertEqual((deposit.tk_is_deposit, deposit.amount_total), (True, 60.0))
        self.assertIn('/my/invoices/', url)
        self.env['account.payment.register'].with_context(active_model='account.move', active_ids=deposit.ids).create(
            {'journal_id': self.bank.id})._create_payments()
        self.assertEqual(deposit.payment_state, 'paid')
        self.assertEqual(reservation.state, 'confirmed')

    def test_an_unpaid_hold_gives_back_its_extras(self):
        self.provider()
        product = self.env['product.product'].create({'name': 'Snorkel', 'type': 'service', 'list_price': 30})
        activity = self.env['tk.resort.activity'].create({'name': 'Snorkel', 'property_id': self.property.id,
                                                          'product_id': product.id, 'capacity': 4})
        session = self.env['tk.resort.activity.session'].create({'activity_id': activity.id,
                                                                  'start': datetime.combine(self.day(11), datetime.min.time()) + timedelta(hours=6)})
        reservation, _url = self.Engine._tk_book(self.property, self.type_room, self.bar, self.day(10), self.day(12),
                                                 2, 0, self.web_guest, sessions=[(session, 2)])
        self.assertEqual(session.seats_left, 2)
        reservation.hold_until = fields.Datetime.now() - timedelta(minutes=1)
        self.env['tk.resort.reservation']._tk_cron_expire_holds()
        self.assertEqual(reservation.state, 'draft')
        self.assertEqual(reservation.tk_activity_booking_ids.state, 'cancelled')
        self.assertEqual(session.seats_left, 4)

    def test_two_guests_for_the_last_unit(self):
        self.book(start=10, nights=2, unit=self.room_1)
        self.book(start=10, nights=2, unit=self.room_2)
        self.Engine._tk_book(self.property, self.type_room, self.bar, self.day(10), self.day(12), 2, 0, self.web_guest)
        with self.assertUserError('No Room left'):
            self.Engine._tk_book(self.property, self.type_room, self.bar, self.day(10), self.day(12), 2, 0,
                                 dict(self.web_guest, email='other@example.com'))
        with self.assertUserError('not sold online'):
            self.Engine._tk_book(self.property, self.type_room, self.hb, self.day(20), self.day(21), 2, 0, self.web_guest)


@tagged('post_install', '-at_install', 'tk_resort')
class TestBookingSite(HttpCase):
    """Phase 6 exit, first half: a guest books on the website; the stay is on the tape chart."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['payment.provider'].search([('company_id', '=', cls.env.company.id)]).write({'state': 'disabled'})
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Website Lagoon', 'code': 'WEBL', 'sequence': -2,
                                                         'tk_web_published': True, 'tk_web_deposit_percent': 30,
                                                         'company_id': cls.env.company.id})
        cls.unit_type = cls.env['tk.resort.unit.type'].create({
            'name': 'Lagoon Suite', 'code': 'LGS', 'property_id': cls.prop.id,
            'short_description': 'A suite on the water.', 'image_1920': PIXEL})
        cls.photo = cls.env['tk.resort.photo'].create({'unit_type_id': cls.unit_type.id, 'image_1920': PIXEL})
        cls.studio = cls.env['tk.resort.unit.type'].create({
            'name': 'Garden Studio', 'code': 'GRS', 'property_id': cls.prop.id,
            'category_id': cls.env['tk.resort.unit.category'].create({'name': 'Studios'}).id})
        cls.unit_type.category_id = cls.env['tk.resort.unit.category'].create({'name': 'Suites'})
        cls.env['tk.resort.unit'].create([{'name': 'LS-1', 'unit_type_id': cls.unit_type.id},
                                          {'name': 'GS-1', 'unit_type_id': cls.studio.id}])
        cls.plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Best Rate Online', 'code': 'WEB', 'property_id': cls.prop.id, 'tk_web_published': True,
            'price_ids': [(0, 0, {'unit_type_id': cls.unit_type.id, 'price': 240}),
                          (0, 0, {'unit_type_id': cls.studio.id, 'price': 100})]})

    def stay(self, adults=2):
        day = self.prop.business_date + timedelta(days=5)
        return f"checkin={day}&checkout={day + timedelta(days=2)}&adults={adults}&children=0"

    def test_the_page_of_a_room(self):
        url = f"/resort/{self.prop.id}/room/{self.unit_type.id}"
        page = self.url_open(f"{url}?{self.stay()}")
        self.assertEqual(page.status_code, 200)
        self.assertIn('Best Rate Online', page.text)
        self.assertIn('480.00', page.text)
        self.assertIn('o_tk_checkout', page.text)
        self.assertNotIn('o_tk_checkout', self.url_open(f"{url}?{self.stay(adults=8)}").text, "too many guests")
        other = self.env['tk.resort.property'].sudo().create({'name': 'Elsewhere', 'code': 'ELS',
                                                              'tk_web_published': True})
        self.assertEqual(self.url_open(f"/resort/{other.id}/room/{self.unit_type.id}").status_code, 404)
        self.unit_type.tk_web_published = False
        self.assertEqual(self.url_open(url).status_code, 404, "not sold online")

    def test_every_room_shows_before_a_search(self):
        day = self.prop.business_date + timedelta(days=1)
        self.env['tk.resort.reservation'].create({
            'property_id': self.prop.id, 'partner_id': self.env['res.partner'].create({'name': 'Full House'}).id,
            'rate_plan_id': self.plan.id,
            'line_ids': [(0, 0, {'unit_type_id': self.unit_type.id, 'rate_plan_id': self.plan.id, 'date_from': day,
                                 'date_to': day + timedelta(days=2), 'adults': 2})]}).action_confirm()
        self.assertIn('Lagoon Suite', self.url_open(f"/resort/{self.prop.id}").text, "full tomorrow, shown all the same")
        searched = self.url_open(f"/resort/{self.prop.id}?checkin={day}&checkout={day + timedelta(days=2)}&adults=2")
        self.assertNotIn('Lagoon Suite', searched.text, "these dates are full")

    def test_filters_stay_in_the_links_and_clear(self):
        category = self.studio.category_id.id
        page = self.url_open(f"/resort/{self.prop.id}?{self.stay()}&category={category}").text
        self.assertIn('Garden Studio', page)
        self.assertNotIn('Lagoon Suite', page)
        self.assertIn('o_tk_clear', page)
        self.assertIn(f"/room/{self.studio.id}?", page)
        self.assertIn(f"category={category}", page.split(f"/room/{self.studio.id}?")[1][:90], "back to the same list")
        self.assertNotIn('o_tk_clear', self.url_open(f"/resort/{self.prop.id}?{self.stay()}").text)

    def test_no_stay_matches_the_filters(self):
        day = f"{self.stay()}&category={self.studio.category_id.id}&min_area=9999"
        page = self.url_open(f"/resort/{self.prop.id}?{day}").text
        self.assertIn('No stay matches these filters', page)

    def test_pictures_only_of_what_is_sold_online(self):
        urls = [f"/resort/media/photo/{self.photo.id}", f"/resort/media/type/{self.unit_type.id}?size=512"]
        for url in urls:
            self.assertEqual(self.url_open(url).status_code, 200, url)
        self.prop.tk_web_published = False
        for url in urls:
            self.assertEqual(self.url_open(url).status_code, 404, url)

    def test_the_guest_says_when_they_arrive(self):
        """The booking form offers the expected arrival (every half hour, empty for the check-in time): posted, it is
        kept on the reservation; left empty, the stay keeps the check-in time."""
        def stay(offset):
            day = self.prop.business_date + timedelta(days=offset)
            return {'type': self.unit_type.id, 'plan': self.plan.id, 'checkin': str(day),
                    'checkout': str(day + timedelta(days=2)), 'adults': 2, 'children': 0}
        page = self.url_open(f"/resort/{self.prop.id}/book?" + urlencode(stay(5)), timeout=60)
        self.assertEqual(page.status_code, 200)
        self.assertIn('name="expected_arrival"', page.text)
        self.assertIn('<option value="15:30">15:30</option>', page.text)
        self.assertIn(f'At the check-in time ({self.prop.check_in_label})', page.text)
        csrf = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
        Reservation = self.env['tk.resort.reservation']

        def post(offset, email, arrival):
            self.url_open(f"/resort/{self.prop.id}/book", data={
                **stay(offset), 'csrf_token': csrf, 'name': 'Noor Arrives', 'email': email,
                'expected_arrival': arrival}, allow_redirects=False)
            return Reservation.search([('property_id', '=', self.prop.id), ('partner_id.email', '=', email)])
        late = post(5, 'late@example.com', '15:30')
        self.assertEqual((late.state, late.tk_expected_arrival), ('confirmed', '15:30'))
        unknown = post(8, 'unknown@example.com', '')
        self.assertEqual(unknown.state, 'confirmed')
        self.assertFalse(unknown.tk_expected_arrival, "empty: the property's check-in time")
        odd = post(11, 'odd@example.com', '25:61')
        self.assertEqual(odd.state, 'confirmed')
        self.assertFalse(odd.tk_expected_arrival, "not a time of the list: the check-in time")

    def test_a_guest_books_on_the_website(self):
        day = self.prop.business_date + timedelta(days=5)
        self.start_tour(f"/resort/{self.prop.id}?checkin={day}&checkout={day + timedelta(days=2)}&adults=2",
                        'tk_resort_website_booking_tour', timeout=120)
        reservation = self.env['tk.resort.reservation'].search([('property_id', '=', self.prop.id)])
        self.assertEqual((reservation.state, reservation.partner_id.email, reservation.amount_room, reservation.adults),
                         ('confirmed', 'noor@example.com', 480.0, 1))
        data = self.env['tk.resort.tape.chart'].tk_load(self.prop.id, fields.Date.to_string(day - timedelta(days=1)), 14)
        self.assertIn(reservation.id, [booking[1] for booking in data['bookings']], "on the tape chart")
