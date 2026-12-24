# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Guests: the review score against the target, the low scores and the answers within 48 hours,
the guests who came back, the upgrades taken, loyalty points earned and used, the reviews to answer, what a click on
each figure opens, the empty states and who sees what; then the screen in a browser (light and dark)."""
from datetime import date, datetime, timedelta

from odoo.tests import freeze_time, tagged
from odoo.tools import SQL

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec

NBSP = '\N{NO-BREAK SPACE}'
NOW = datetime(2027, 3, 11, 6, 0)          # 10:00 at Test Lagoon (Dubai)


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomGuests(TkResortFolioCase):
    """Test Lagoon on 11 March 2027, 10:00 at the resort."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date(2027, 3, 11)
        cls.property.business_date = cls.today
        cls.property_b.business_date = cls.today
        Partner = cls.env['res.partner']
        cls.bob = Partner.create({'name': 'Bob Vip', 'tk_is_guest': True,
                                  'tk_vip_level_id': cls.env.ref('tk_resort.vip_level_vip').id})
        cls.cleo = Partner.create({'name': 'Cleo New', 'tk_is_guest': True})

    def guests(self, data):
        return next(branch for branch in data['branches'] if branch['key'] == 'guests')

    def signals(self, data):
        return {signal['key']: signal for signal in self.guests(data)['signals']}

    def tile(self, data, key):
        return next(tile for tile in data['payload']['tiles'] if tile['key'] == key)

    def set_created(self, records, when):
        self.env.flush_all()
        self.env.cr.execute(SQL("UPDATE %s SET create_date = %s WHERE id IN %s", SQL.identifier(records._table), when,
                                tuple(records.ids)))
        self.env.invalidate_all()

    def make_in_house(self):
        """Ines came before (a stay checked out in February) and is back; Bob (VIP) and Cleo are new."""
        before = self.book(start=-20, nights=2, unit=self.villa)
        before.write({'state': 'checked_out'})
        self.ines = self.in_house(unit=self.room_1)
        self.bob_stay = self.in_house(unit=self.room_2, partner=self.bob)
        self.cleo_stay = self.in_house(unit=self.room_3, partner=self.cleo)

    def review(self, stay, stars, hours_ago, replied_after=None, feedback=''):
        rated = NOW - timedelta(hours=hours_ago)
        rating = self.env['rating.rating'].create({'tk_reservation_id': stay.id, 'rating': stars, 'feedback': feedback})
        rating.rated_on = rated         # Odoo stamps a rating with the time it is given: back to when it was
        if replied_after is not None:
            rating.tk_replied_on = rated + timedelta(hours=replied_after)
        return rating

    # ------------------------------------------------------------------ reviews

    @freeze_time(NOW)
    def test_reviews_against_the_target(self):
        stay = self.book(start=-5, nights=2, unit=self.villa)
        self.review(stay, 5, 24, replied_after=10)                    # this week, answered in time
        low = self.review(stay, 2, 72, feedback='Noisy at night')     # this week, low, not answered after 3 days
        self.review(stay, 4, 240, replied_after=60)                   # last week, answered too late
        fresh = self.review(stay, 1, 5)                               # low, 5 hours old: still in time
        quiet = self.review(stay, 4, 72)                              # not answered after 3 days
        self.review(stay, 3, 960, replied_after=2)                    # 40 days ago, answered
        self.review(stay, 5, 1680)                                    # 70 days ago: out of the 8 weeks
        data = console(self.env, 'guests', self.property)
        signals = self.signals(data)
        # the last 4 weeks: 5, 2, 4, 1, 4 → 3.20; low: 2 of the 6 reviews of 8 weeks; answered in 48 h: 2 of 5
        self.assertEqual((signals['rating']['value'], signals['rating']['text'], signals['rating']['state']),
                         (3.2, '3.20', 'bad'))
        self.assertEqual(signals['rating']['label'], 'Review score, 4 weeks')
        self.assertEqual((signals['low_share']['text'], signals['low_share']['state']), ('33.3%', 'bad'))
        self.assertEqual((signals['reply']['value'], signals['reply']['state']), (40.0, 'bad'))
        self.assertEqual(signals['reply']['label'], f'Reviews answered in 48{NBSP}h')
        tile = self.tile(data, 'rating')
        self.assertEqual(tile['chip'], {'state': 'bad', 'text': 'target 4.50'})
        self.assertEqual(tile['sub'], '6 reviews in 8 weeks · 33.3% at 1–2 stars')
        self.assertEqual(tile['series'], [None, None, 3.0, None, None, None, 4.0, 3.0])
        self.assertEqual(self.tile(data, 'reply')['sub'], '2 of 5 reviews in 8 weeks')
        mood = data['payload']['mood']
        self.assertEqual(len(mood['labels']), 8)
        self.assertEqual(mood['labels'][-1], '2027-03-05', "the last week: 5 to 11 March")
        self.assertEqual(mood['low'], [0, 0, 0, 0, 0, 0, 0, 2])
        self.assertEqual(mood['target'], 4.5)
        self.assertEqual(mood['insight']['state'], 'bad')
        self.assertEqual(mood['insight']['text'],
                         f"Last 4 weeks **3.20 / 5** against a 4.50 target. The weakest week had **2 low scores**. "
                         f"40% of reviews were answered within 48{NBSP}h.")
        # the reviews to answer: the low one past 48 hours, the fresh low one, the quiet one
        rows = data['queue']
        self.assertEqual([row['sev'] for row in rows], ['bad', 'warn', 'note'])
        self.assertEqual([row['open']['domain'] for row in rows],
                         [[('id', '=', low.id)], [('id', '=', fresh.id)], [('id', '=', quiet.id)]])
        self.assertEqual(rows[0]['open']['xmlid'], 'tk_resort.tk_resort_review_action')
        self.assertEqual(rows[0]['title'], f'Ines Duarte · 2{NBSP}/{NBSP}5')
        self.assertEqual(rows[0]['sub'], '“Noisy at night”')
        self.assertEqual(rows[0]['clock'], f'rated 3{NBSP}d ago')
        self.assertEqual(rows[0]['why'], 'Low score, no answer yet')
        self.assertEqual(rows[2]['why'], f'No answer after 48{NBSP}h')
        # answered: off the list, and the reply counts
        low.tk_replied_on = NOW
        self.assertNotIn(low.id, [row['open']['domain'][0][2] for row in console(self.env, 'guests',
                                                                                    self.property)['queue']])

    # ------------------------------------------------------------------ who comes back, upgrades

    @freeze_time(NOW)
    def test_repeat_guests_and_upgrades(self):
        self.make_in_house()
        data = console(self.env, 'guests', self.property)
        tile = self.tile(data, 'repeat')
        self.assertEqual((tile['value'], tile['chip']), ('33%', {'state': 'note', 'text': '1 VIP in house'}))
        self.assertEqual(tile['sub'], '1 of 3 stays in house by guests who stayed before')
        self.assertEqual(len(tile['series']), 14)
        self.assertEqual(tile['series'][-1], 33.3, "tonight: Ines of the three")
        self.assertIsNone(tile['series'][0], "nobody in house 13 nights ago")
        upsell = self.tile(data, 'upsell')
        self.assertEqual(upsell['value'], '—')
        self.assertIn('once guests answer them', upsell['sub'])
        # offers: this month one accepted (2 nights at 50), one declined, one expired, one still open; February's
        Offer = self.env['tk.resort.upsell.offer']
        line = self.ines.line_ids

        def offer(state, created, price=50.0):
            record = Offer.create({'reservation_id': self.ines.id, 'line_id': line.id,
                                   'from_type_id': self.type_room.id, 'to_type_id': self.type_villa.id, 'date_from': self.today,
                                   'date_to': self.day(2), 'nights': 2, 'price': price, 'state': state})
            self.set_created(record, created)
            return record
        offer('accepted', datetime(2027, 3, 5, 12))
        offer('declined', datetime(2027, 3, 6, 12))
        offer('expired', datetime(2027, 3, 7, 12))
        offer('offered', datetime(2027, 3, 8, 12))
        offer('accepted', datetime(2027, 2, 20, 12), price=80.0)
        upsell = self.tile(console(self.env, 'guests', self.property), 'upsell')
        ctx = self.env['tk.resort.control.room']._tk_cr_ctx(self.property)
        self.assertEqual((upsell['value'], upsell['sub']), ('33%', '1 of 3 offers this month'))
        self.assertEqual(upsell['chip'], {'state': 'note', 'text': ctx.money(100.0)})
        self.assertEqual(upsell['series'][-1], 33.3)
        self.assertEqual(upsell['series'][5], 100.0, "the week of 20 February")

    # ------------------------------------------------------------------ loyalty

    @freeze_time(NOW)
    def test_loyalty(self):
        self.make_in_house()
        loyalty = console(self.env, 'guests', self.property)['payload']['loyalty']
        self.assertIn('once the property has a loyalty program', loyalty['empty'])
        program = self.env['loyalty.program'].create({'name': 'Lagoon Club', 'program_type': 'loyalty'})
        self.property.tk_loyalty_program_id = program
        Card = self.env['loyalty.card']
        cards = Card.create([{'program_id': program.id, 'partner_id': partner.id, 'points': 0}
                             for partner in (self.guest, self.cleo)])
        History = self.env['loyalty.history']
        for issued, used, when in ((300, 100, datetime(2027, 3, 10, 12)), (100, 0, datetime(2027, 3, 2, 12)),
                                   (0, 50, datetime(2027, 2, 19, 12)), (999, 0, datetime(2027, 1, 20, 12))):
            self.set_created(History.create({'card_id': cards[0].id, 'issued': issued, 'used': used,
                                             'description': 'Stay'}), when)
        loyalty = console(self.env, 'guests', self.property)['payload']['loyalty']
        self.assertEqual((loyalty['members'], loyalty['in_house']), (2, 3))
        self.assertEqual(loyalty['earned'], [0.0, 0.0, 100.0, 300.0])
        self.assertEqual(loyalty['used'], [0.0, 50.0, 0.0, 100.0])
        self.assertEqual(loyalty['mean'], 100.0)
        self.assertEqual(loyalty['insight']['text'], "**2 of 3** stays in house are members of Lagoon Club; members "
                                                     "used 38% of the points they earned in these 4 weeks.")
        # the front desk reads the cards, not their history: the members, no chart
        desk = console(self.env(user=self.user_front_desk), 'guests', self.property)['payload']['loyalty']
        self.assertFalse(desk['chart'])
        self.assertEqual(desk['members'], 2)
        self.assertIn("resort's managers", desk['note'])

    # ------------------------------------------------------------------ what a click opens

    def offer(self, state, created, price=50.0):
        """An upgrade offer of Ines's stay, made at `created`."""
        record = self.env['tk.resort.upsell.offer'].create({
            'reservation_id': self.ines.id, 'line_id': self.ines.line_ids.id, 'from_type_id': self.type_room.id,
            'to_type_id': self.type_villa.id, 'date_from': self.today, 'date_to': self.day(2), 'nights': 2,
            'price': price, 'state': state})
        self.set_created(record, created)
        return record

    @freeze_time(NOW)
    def test_a_click_opens_the_records_behind_each_figure(self):
        """Every tile with a value opens the records it is made of, each week of the reviews chart its reviews,
        each week of the loyalty chart its point moves: exactly those records, in the views of their own menu."""
        self.make_in_house()
        stay = self.book(start=-5, nights=2, unit=self.villa)
        this_week = self.review(stay, 5, 24, replied_after=10)            # answered in time
        last_week = self.review(stay, 2, 240, replied_after=60)           # answered too late
        weeks_ago = self.review(stay, 4, 960, replied_after=2)            # 40 days ago, answered in time
        accepted = self.offer('accepted', datetime(2027, 3, 5, 12))
        self.offer('declined', datetime(2027, 3, 6, 12))
        program = self.env['loyalty.program'].create({'name': 'Lagoon Club', 'program_type': 'loyalty'})
        self.property.tk_loyalty_program_id = program
        card = self.env['loyalty.card'].create({'program_id': program.id, 'partner_id': self.guest.id, 'points': 0})
        History = self.env['loyalty.history']
        earned = History.create({'card_id': card.id, 'issued': 300, 'used': 0, 'description': 'Stay'})
        spent = History.create({'card_id': card.id, 'issued': 0, 'used': 50, 'description': 'Spa'})
        self.set_created(earned, datetime(2027, 3, 10, 12))                # this week
        self.set_created(spent, datetime(2027, 3, 2, 12))                  # last week
        data = console(self.env, 'guests', self.property)
        tiles = {tile['key']: tile for tile in data['payload']['tiles']}
        for key, tile in tiles.items():
            self.assertNotEqual(tile['value'], '—', key)
            self.assertTrue(tile['open'], f"{key}: a tile with a value opens its records")
        # the score: the reviews of the last 4 weeks it averages; answered in 48 h: the ones answered in time
        self.assertEqual(sorted(tiles['rating']['open']['ids']), sorted((this_week | last_week).ids))
        self.assertEqual(tiles['rating']['value'], '3.50')
        self.assertEqual(tiles['reply']['sub'], '2 of 3 reviews in 8 weeks')
        self.assertEqual(sorted(tiles['reply']['open']['ids']), sorted((this_week | weeks_ago).ids))
        action = open_spec(self.env, tiles['rating']['open'])
        self.assertEqual((action['res_model'], action['domain']),
                         ('rating.rating', [('id', 'in', tiles['rating']['open']['ids'])]))
        self.assertEqual(action['views'], self.env['ir.actions.actions']._for_xml_id(
            'tk_resort.tk_resort_review_action')['views'], "the resort's own review views")
        # the guests who came back: Ines's stay; the upgrades: the one accepted this month (of the two answered)
        self.assertEqual(tiles['repeat']['open']['ids'], self.ines.ids)
        self.assertEqual(tiles['upsell']['sub'], '1 of 2 offers this month')
        self.assertEqual(tiles['upsell']['open']['ids'], accepted.ids)
        action = open_spec(self.env, tiles['upsell']['open'])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.upsell.offer', accepted.id))
        self.assertNotIn('search_default_open', action['context'], "an accepted offer is not filtered away")
        # the reviews chart: a week opens its reviews, a week without any nothing
        mood = data['payload']['mood']
        self.assertEqual(len(mood['opens']), len(mood['labels']))
        self.assertEqual([found and found['ids'] for found in mood['opens']],
                         [False, False, weeks_ago.ids, False, False, False, last_week.ids, this_week.ids])
        self.assertEqual(mood['opens'][7]['name'], 'Reviews of the week from 5 Mar to 11 Mar')
        action = open_spec(self.env, mood['opens'][6])
        self.assertEqual((action['res_model'], action['res_id']), ('rating.rating', last_week.id))
        # the loyalty chart: a week opens the points earned and used that week
        loyalty = data['payload']['loyalty']
        self.assertEqual(len(loyalty['opens']), len(loyalty['labels']))
        self.assertEqual([found and found['ids'] for found in loyalty['opens']],
                         [False, False, spent.ids, earned.ids])
        action = open_spec(self.env, loyalty['opens'][3])
        self.assertEqual((action['res_model'], action['res_id']), ('loyalty.history', earned.id))
        self.assertEqual(earned.display_name, 'Ines Duarte · Stay', "never loyalty.history,<id>")
        # the front desk reads no point moves: no chart, nothing to open
        desk = console(self.env(user=self.user_front_desk), 'guests', self.property)['payload']
        self.assertFalse(desk['loyalty'].get('opens'))
        for tile in desk['tiles']:
            if tile['open']:
                self.assertTrue(open_spec(self.env(user=self.user_front_desk), tile['open'])['res_model'])

    # ------------------------------------------------------------------ empty states, roles, the book

    @freeze_time(NOW)
    def test_empty_states_and_roles(self):
        prop = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI'})
        prop.business_date = self.today
        data = console(self.env, 'guests', prop)
        self.assertEqual(self.guests(data)['state'], 'none')
        payload = data['payload']
        self.assertEqual([tile['value'] for tile in payload['tiles']], ['—'] * 4)
        self.assertEqual([tile['open'] for tile in payload['tiles']], [False] * 4, "nothing behind them: no click")
        self.assertIn('first guest rates a stay', payload['mood']['empty'])
        self.assertIn('loyalty program', payload['loyalty']['empty'])
        self.assertEqual(data['queue'], [])
        for user in (self.user_front_desk, self.user_manager):
            self.assertEqual(console(self.env(user=user), 'guests', self.property)['branch'], 'guests', user.login)
        housekeeper = console(self.env(user=self.user_housekeeping), 'guests', self.property)
        self.assertNotIn('guests', [branch['key'] for branch in housekeeper['branches']])
        actions = console(self.env, 'guests', self.property)['actions']
        self.assertEqual([action['label'] for action in actions],
                         ['Guests', 'Guest reviews', 'Loyalty', 'Upgrade offers'])
        self.assertTrue(actions[0]['primary'])
        for action in actions:
            self.assertTrue(self.env.ref(action['xmlid']))
        book = {entry['key']: entry for entry in console(self.env, 'guests', self.property, book=True)['book']
                if entry['branch'] == 'guests'}
        self.assertEqual(set(book), {'rating', 'low_share', 'reply', 'repeat', 'upsell', 'loyalty'})
        self.assertEqual(book['reply']['threshold'], 'reply')
        for entry in book.values():
            for text in (entry['name'], entry['formula'], entry['source'], entry['opens']):
                for technical in ('`', 'tk.resort', 'tk_', '_id', 'res.partner', 'rating.rating', 'loyalty.'):
                    self.assertNotIn(technical, text, f"{entry['key']}: plain words only")
            self.assertTrue(entry['opens'], f"{entry['key']} says what a click opens")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomGuestsUi(ControlRoomUiCase):
    """The Guests branch in a browser: two reviews of the stay in house, one low and not answered yet."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Rating = cls.env['rating.rating']
        Rating.create({'tk_reservation_id': cls.in_house.id, 'rating': 5, 'feedback': 'A lovely lagoon.'})
        Rating.create({'tk_reservation_id': cls.in_house.id, 'rating': 2, 'feedback': 'The bar was noisy.'})

    def test_guests_accessibility(self):
        self.audit_console('guests', 'light', ready="!!document.querySelector('.o_tk_cr .cr-gu-mood canvas')")

    def test_guests_dark_accessibility(self):
        self.audit_console('guests', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-gu-mood canvas')")
