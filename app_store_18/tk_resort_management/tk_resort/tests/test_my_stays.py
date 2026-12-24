# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re
import time
from datetime import timedelta

from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install', 'tk_resort')
class TestMyStays(HttpCase):
    """My Stays: a guest's bookings on one page, from a link e-mailed on request (no account)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Stay Bay', 'code': 'STB', 'tk_rating_request': True})
        unit_type = cls.env['tk.resort.unit.type'].create({'name': 'Bay Suite', 'code': 'BYS', 'property_id': cls.prop.id})
        cls.unit = cls.env['tk.resort.unit'].create({'name': 'SB-1', 'unit_type_id': unit_type.id})
        cls.plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Bay Rate', 'code': 'SBR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 100})]})
        Partner = cls.env['res.partner']
        cls.guest = Partner.create({'name': 'Nia Stays', 'email': 'nia@example.com', 'tk_is_guest': True})
        # the desk made a second guest with the same address: the same person
        cls.twin = Partner.create({'name': 'Nia Stays', 'email': 'NIA@example.com', 'tk_is_guest': True})
        cls.other = Partner.create({'name': 'Omar Other', 'email': 'omar@example.com', 'tk_is_guest': True})
        day = cls.prop.business_date
        cls.past = cls.stay(cls.guest, day - timedelta(days=20))
        cls.past.state = 'checked_out'
        cls.coming = cls.stay(cls.twin, day + timedelta(days=10))
        cls.omar = cls.stay(cls.other, day + timedelta(days=12))

    @classmethod
    def stay(cls, partner, start):
        stay = cls.env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': partner.id, 'rate_plan_id': cls.plan.id,
            'line_ids': [(0, 0, {'unit_type_id': cls.unit.unit_type_id.id, 'rate_plan_id': cls.plan.id,
                                 'date_from': start, 'date_to': start + timedelta(days=2), 'adults': 2})]})
        stay.action_confirm()
        return stay

    def test_the_link_shows_the_guests_stays(self):
        url = self.guest._tk_my_stays_url()
        self.assertIn('/resort/my-stays/', url)
        page = self.url_open(url[url.index('/resort'):], timeout=60).text
        self.assertIn('Hello Nia Stays', page)
        self.assertIn(self.past.name, page)
        self.assertIn(self.coming.name, page, "also the stays of their other record with the same address")
        self.assertNotIn(self.omar.name, page, "never another guest's")
        self.assertIn(self.coming._tk_guest_app_path().replace('&', '&amp;'), page, "the coming stay opens in the guest app")
        rating = self.past.rating_ids
        self.assertIn(f'/resort/review/{rating.access_token}/5', page, "a past stay not rated yet: the faces")
        self.assertIn('Coming up', page)
        self.assertIn('Past stays', page)

    def test_a_link_that_is_not_genuine_or_too_old(self):
        token = self.guest._tk_my_stays_url().rsplit('/', 1)[1]
        partner_id, until, signature = token.split('-', 2)
        tampered = f'{self.other.id}-{until}-{signature}'
        old = int(time.time()) - 60
        expired = f'{self.guest.id}-{old}-{self.guest._tk_my_stays_signature(old)}'
        for bad in (tampered, expired, 'nonsense'):
            page = self.url_open(f'/resort/my-stays/{bad}').text
            self.assertIn('That link has expired or is not valid', page, bad)
            self.assertNotIn(self.past.name, page)
        self.guest.email = 'nia.new@example.com'
        self.assertIn('That link has expired', self.url_open(f'/resort/my-stays/{token}').text,
                      "a new e-mail address: the old links stop")

    def test_asking_for_the_link(self):
        page = self.url_open('/resort/my-stays').text
        csrf = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        Mail = self.env['mail.mail']
        answer = self.url_open('/resort/my-stays', data={'csrf_token': csrf, 'email': ' Nia@Example.com '})
        self.assertIn('Check your inbox', answer.text)
        mail = Mail.search([('subject', '=', 'Your stays with us')])
        self.assertEqual(len(mail), 1)
        self.assertIn('/resort/my-stays/', mail.body_html)
        self.assertNotIn('Powered by', mail.body_html, "in the resort's e-mail layout")
        self.url_open('/resort/my-stays', data={'csrf_token': csrf, 'email': 'nia@example.com'})
        self.assertEqual(Mail.search_count([('subject', '=', 'Your stays with us')]), 1, "not twice in a row")
        answer = self.url_open('/resort/my-stays', data={'csrf_token': csrf, 'email': 'nobody@example.com'})
        self.assertIn('Check your inbox', answer.text, "the same answer: nobody learns who stays here")
        self.assertEqual(Mail.search_count([('subject', '=', 'Your stays with us')]), 1)

    def test_where_guests_find_it(self):
        self.assertEqual(self.env.ref('tk_resort.website_menu_my_stays').url, '/resort/my-stays')
        template = self.env.ref('tk_resort.mail_template_reservation_confirmation')
        body = template._render_field('body_html', self.coming.ids)[self.coming.id]
        self.assertIn('/resort/my-stays/', body, "the confirmation e-mail links to all the guest's stays")
