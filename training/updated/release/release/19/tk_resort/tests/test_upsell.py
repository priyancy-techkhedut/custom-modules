# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re
from datetime import date, timedelta

from odoo.exceptions import UserError
from odoo.tests import HttpCase, TransactionCase, tagged


class UpsellCase:

    @classmethod
    def _setup_isle(cls):
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Upgrade Isle', 'code': 'UPI'})
        cls.prop.business_date = date(2026, 10, 12)
        Type = cls.env['tk.resort.unit.type']
        cls.garden = Type.create({'name': 'Garden Room', 'code': 'UGR', 'property_id': cls.prop.id, 'max_adults': 2,
                                  'max_children': 2, 'max_occupancy': 4})
        cls.ocean = Type.create({'name': 'Ocean Room', 'code': 'UOR', 'property_id': cls.prop.id, 'max_adults': 2,
                                 'max_children': 0, 'max_occupancy': 2,
                                 'short_description': 'The sea from your bed.'})
        cls.villa = Type.create({'name': 'Pool Villa', 'code': 'UPV', 'property_id': cls.prop.id, 'max_adults': 4,
                                 'max_children': 2, 'max_occupancy': 6})
        Unit = cls.env['tk.resort.unit']
        cls.garden_units = Unit.create([{'name': f'UG-{i}', 'unit_type_id': cls.garden.id} for i in range(4)])
        cls.ocean_units = Unit.create([{'name': f'UO-{i}', 'unit_type_id': cls.ocean.id} for i in range(2)])
        cls.villa_units = Unit.create([{'name': f'UV-{i}', 'unit_type_id': cls.villa.id} for i in range(1)])
        cls.plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Isle Rate', 'code': 'UIR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.garden.id, 'price': 100}),
                          (0, 0, {'unit_type_id': cls.ocean.id, 'price': 180}),
                          (0, 0, {'unit_type_id': cls.villa.id, 'price': 400})]})
        cls.guest = cls.env['res.partner'].create({'name': 'Mara Upgrade', 'email': 'mara@example.com',
                                                   'tk_is_guest': True})

    def book(self, start=0, nights=3, unit_type=None, adults=2, children=0, partner=None):
        day = self.prop.business_date
        stay = self.env['tk.resort.reservation'].create({
            'property_id': self.prop.id, 'partner_id': (partner or self.guest).id, 'rate_plan_id': self.plan.id,
            'line_ids': [(0, 0, {'unit_type_id': (unit_type or self.garden).id, 'rate_plan_id': self.plan.id,
                                 'date_from': day + timedelta(days=start),
                                 'date_to': day + timedelta(days=start + nights),
                                 'adults': adults, 'children': children})]})
        stay.action_confirm()
        return stay


@tagged('post_install', '-at_install', 'tk_resort')
class TestUpsell(UpsellCase, TransactionCase):
    """Mara booked a garden room: which upgrade to offer her, at what price, and what happens when she says yes."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_isle()
        cls.Offer = cls.env['tk.resort.upsell.offer']

    def ranked(self, stay):
        return {offer['to_type']: offer for offer in self.Offer._tk_rank(stay)}

    def test_ranked_by_what_they_are_worth(self):
        stay = self.book(nights=3)
        ranked = self.Offer._tk_rank(stay)
        self.assertEqual([offer['to_type'] for offer in ranked], [self.villa, self.ocean],
                         "a bigger step is a less likely yes, but worth more")
        ocean = self.ranked(stay)[self.ocean]
        self.assertEqual((ocean['difference'], ocean['price'], ocean['nights'], ocean['discount']), (80, 80, 3, 0))
        # no offer made yet: 15% say yes; +80% of the price: x0.4
        self.assertEqual(ocean['chance'], 6)
        self.assertAlmostEqual(ocean['score'], 0.06 * 80 * 3, places=2)

    def test_the_forecast_sets_the_price(self):
        stay = self.book(nights=3)
        Forecast = self.env['tk.resort.forecast']
        for offset in range(3):
            for unit_type, occupancy in ((self.ocean, 40.0), (self.villa, 96.0)):
                Forecast.create({'property_id': self.prop.id, 'unit_type_id': unit_type.id,
                                 'date': self.prop.business_date + timedelta(days=offset), 'capacity': 2,
                                 'occupancy': occupancy})
        ranked = self.ranked(stay)
        self.assertNotIn(self.villa, ranked, "about to sell out: kept for a full-price guest")
        # 45 points under the 85% target: 21% off the difference
        self.assertEqual((ranked[self.ocean]['discount'], ranked[self.ocean]['price']), (21, 63.06))
        self.assertIn('21% off', ranked[self.ocean]['reason'])

    def test_what_is_known_of_the_guest(self):
        stay = self.book(nights=3)
        base = self.ranked(stay)[self.ocean]['chance']
        honeymoon = self.env.ref('tk_resort.guest_tag_honeymoon')
        honeymoon.tk_celebration = True  # as shipped
        self.guest.tk_guest_tag_ids = honeymoon
        self.guest.tk_vip_level_id = self.env['tk.resort.vip.level'].create({'name': 'Gold'})
        offer = self.ranked(stay)[self.ocean]
        self.assertGreater(offer['chance'], base * 1.6)
        self.assertIn('Honeymoon', offer['reason'])
        self.assertIn('Gold', offer['reason'])

    def test_it_learns_from_the_offers_made(self):
        stay = self.book(nights=3)
        for index in range(10):
            self.Offer.create({'reservation_id': stay.id, 'line_id': stay.line_ids.id,
                               'from_type_id': self.garden.id, 'to_type_id': self.ocean.id,
                               'date_from': stay.date_from, 'date_to': stay.date_to,
                               'state': 'accepted' if index < 8 else 'declined'})
        # 8 yes of 10: (8 + 1.5) / (10 + 10) = 47.5%; x0.4 for the step
        self.assertEqual(self.ranked(stay)[self.ocean]['chance'], 19)

    def test_the_family_needs_room(self):
        stay = self.book(nights=2, children=2)
        ranked = self.ranked(stay)
        self.assertNotIn(self.ocean, ranked, "the ocean room takes no children")
        self.assertIn('more room for the family', ranked[self.villa]['reason'])

    def test_nothing_to_offer_when_full(self):
        stay = self.book(nights=2)
        self.book(nights=2, unit_type=self.villa)
        for _index in range(2):
            self.book(start=1, nights=1, unit_type=self.ocean)
        self.assertFalse(self.ranked(stay), "the villa is taken, the ocean rooms are full on the second night")

    def test_the_guest_asks_the_desk_gives(self):
        stay = self.book(nights=3)
        shown = stay._tk_guest_offers()
        self.assertEqual([offer['title'] for offer in shown], ['Pool Villa', 'Ocean Room'])
        self.assertEqual(stay._tk_guest_offers(), shown, "the same offers all day")
        ocean = next(offer for offer in shown if offer['title'] == 'Ocean Room')
        self.assertEqual(ocean['text'], 'The sea from your bed.')
        request = stay._tk_guest_take_offer(ocean['id'])
        self.assertEqual(request.type_id, self.env.ref('tk_resort.request_type_upgrade'))
        self.assertIn('Upgrade to Ocean Room', request.description)
        self.assertEqual(stay._tk_guest_offers(), [], "waiting for the desk: nothing else to offer")
        offer = self.Offer.browse(ocean['id'])
        self.assertEqual(offer.state, 'requested')
        self.assertEqual(stay.tk_upsell_offer_ids.filtered(lambda o: o.to_type_id == self.villa).state, 'expired')
        self.assertFalse(stay._tk_guest_take_offer(ocean['id']), "once")
        request.action_tk_accept_upgrade()
        line = stay.line_ids
        self.assertEqual(line.unit_type_id, self.ocean)
        self.assertIn(line.unit_id, self.ocean_units)
        self.assertEqual(line.night_ids.mapped('amount'), [180.0] * 3, "the garden price + the offer, each night")
        self.assertEqual((offer.state, request.state), ("accepted", "done"))
        self.assertTrue(stay.message_ids.filtered(lambda m: 'Upgraded to Ocean Room' in m.body))

    def test_upgrade_in_the_middle_of_the_stay(self):
        stay = self.book(nights=4)
        self.prop.business_date += timedelta(days=2)
        offers = self.Offer._tk_refresh_offers(stay)
        ocean = offers.filtered(lambda o: o.to_type_id == self.ocean)
        self.assertEqual((ocean.nights, ocean.date_from), (2, self.prop.business_date))
        ocean.action_accept()
        lines = stay.line_ids.sorted('date_from')
        self.assertEqual(lines.mapped('unit_type_id'), self.garden | self.ocean, "the nights spent stay in the garden")
        self.assertEqual(lines[1].night_ids.mapped('amount'), [180.0, 180.0])
        self.assertEqual(sum(stay.line_ids.night_ids.mapped('amount')), 2 * 100 + 2 * 180)

    def test_declined_and_closed(self):
        stay = self.book(nights=2)
        offers = self.Offer._tk_refresh_offers(stay)
        offers[0].action_decline()
        self.assertEqual(offers[0].state, 'declined')
        with self.assertRaises(UserError):
            offers[0].action_accept()
        stay._tk_cancel()
        self.Offer._tk_cron_expire()
        self.assertEqual(offers[1].state, 'expired')

    def test_the_front_desk_can_give_it(self):
        desk = self.env['res.users'].create({
            'name': 'Upgrade Desk', 'login': 'upgrade_desk',
            'group_ids': [(6, 0, [self.env.ref('tk_resort.group_tk_resort_front_desk').id])]})
        stay = self.book(nights=2)
        data = self.env['res.partner'].with_user(desk).tk_guest360(self.guest.id)
        self.assertEqual([u['type'] for u in data['upgrades']], ['Pool Villa', 'Ocean Room'])
        self.env['tk.resort.upsell.offer'].with_user(desk).browse(data['upgrades'][1]['id']).action_accept()
        self.assertEqual(stay.line_ids.unit_type_id, self.ocean)


@tagged('post_install', '-at_install', 'tk_resort')
class TestUpsellGuestApp(UpsellCase, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_isle()

    def test_upgrade_me(self):
        self.ocean.image_1920 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
        stay = self.book(nights=2)
        page = self.url_open(stay._tk_guest_app_path())
        self.assertIn('Treat yourself', page.text)
        self.assertIn('Upgrade me', page.text)
        picture = stay._tk_guest_media_path(self.ocean)
        self.assertIn(picture.replace('&', '&amp;'), page.text, "the room's picture, which the guest may see")
        self.assertEqual(self.url_open(picture).status_code, 200)
        csrf = re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)
        offer = stay.tk_upsell_offer_ids.filtered(lambda o: o.to_type_id == self.ocean)
        answer = self.url_open(f'/resort/stay/{stay.id}/upgrade', data={
            'csrf_token': csrf, 'access_token': stay.access_token, 'offer_id': offer.id})
        self.assertIn('message=upgrade', answer.url)
        stay.invalidate_recordset()
        offer.invalidate_recordset()
        self.assertEqual(offer.state, 'requested')
        self.assertNotIn('Upgrade me', self.url_open(stay._tk_guest_app_path()).text)
        answer = self.url_open(f'/resort/stay/{stay.id}/upgrade', data={
            'csrf_token': csrf, 'access_token': 'wrong', 'offer_id': offer.id})
        self.assertEqual(answer.status_code, 404)
