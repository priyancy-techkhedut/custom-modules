# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Front desk: rooms ready when guests are due (projected with the day's cleaning pace), online
check-in, what today's departures owe, guest requests against their promise and what guests ask for, the rows the
desk must act on, what a click on each figure opens, the empty states and who sees the branch; then the screen in a
browser (light and dark)."""
from datetime import date, datetime, timedelta

from odoo.tests import freeze_time, new_test_user, tagged
from odoo.tools import SQL

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec
from .test_kiosk import CARD

NBSP = '\N{NO-BREAK SPACE}'
# Test Lagoon is in Dubai (UTC+4): 06:00 UTC is 10:00 at the resort
NOW = '2027-03-11 06:00:00'


def utc(day, hour, minute=0):
    """A UTC time of `day` given in Dubai's time."""
    return datetime(day.year, day.month, day.day, hour, minute) - timedelta(hours=4)


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomFrontDesk(TkResortFolioCase):
    """Test Lagoon on 11 March 2027, 10:00 at the resort."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date(2027, 3, 11)
        cls.property.write({'business_date': cls.today, 'check_in_time': 14.0})
        cls.property_b.business_date = cls.today
        cls.vip = cls.env['res.partner'].create({'name': 'Victor Vip', 'tk_is_guest': True,
                                                 'tk_vip_level_id': cls.env.ref('tk_resort.vip_level_vip').id})
        cls.mia = cls.env['res.partner'].create({'name': 'Mia Later', 'tk_is_guest': True})
        cls.ole = cls.env['res.partner'].create({'name': 'Ole Unassigned', 'tk_is_guest': True})
        Type = cls.env['tk.resort.request.type']
        cls.towels = Type.create({'name': 'Extra towels', 'team': 'housekeeping', 'response_minutes': 30})
        cls.lamp = Type.create({'name': 'Broken lamp', 'team': 'maintenance', 'response_minutes': 60})

    def front_desk(self, data):
        return next(branch for branch in data['branches'] if branch['key'] == 'front_desk')

    def signal(self, data, key):
        return next(signal for signal in self.front_desk(data)['signals'] if signal['key'] == key)

    def tile(self, data, key):
        return next(tile for tile in data['payload']['tiles'] if tile['key'] == key)

    def make_arrivals(self):
        """R-1 in house since 10:00; R-2 ready for Ines at 12:00; R-3 dirty for Victor (VIP) at 11:00; the villa
        dirty for Mia at 18:00; Ole's villa still to assign (the check-in time)."""
        self.here = self.in_house(unit=self.room_1, nights=2)
        self.ready = self.book(start=0, unit=self.room_2, tk_expected_arrival='12:00')
        self.dirty = self.book(start=0, unit=self.room_3, partner=self.vip, nights=4, tk_expected_arrival='11:00')
        self.later = self.book(start=0, unit=self.villa, partner=self.mia, tk_expected_arrival='18:00')
        self.unassigned = self.book(start=0, unit_type=self.type_villa, partner=self.ole)
        self.unassigned.line_ids.unit_id = False        # confirmed with the last free villa: taken off again
        (self.room_3 | self.villa).hk_state = 'dirty'

    def timed_cleans(self):
        """Two cleans finished today between 08:00 and 10:00 at the resort: one room an hour."""
        Task = self.env['tk.resort.hk.task']
        for unit, start in ((self.villa_2, 8), (self.key_a, 9)):
            task = Task.create({'unit_id': unit.id, 'date': self.today, 'kind': 'departure'})
            task.write({'state': 'done', 'started_at': utc(self.today, start),
                        'finished_at': utc(self.today, start, 40)})

    # ------------------------------------------------------------------ rooms ready when due

    @freeze_time(NOW)
    def test_rooms_ready_when_due(self):
        self.make_arrivals()
        data = console(self.env, 'front_desk', self.property)
        # 4 arrival units with a unit: in house and R-2 ready; R-3 and the villa dirty, no clean timed to project
        self.assertFalse(self.unassigned.line_ids.unit_id)
        ready = self.signal(data, 'ready')
        self.assertEqual((ready['value'], ready['text'], ready['state']), (50.0, '50%', 'bad'))
        self.assertEqual(ready['label'], 'Rooms ready when due')
        tile = self.tile(data, 'ready')
        self.assertEqual(tile['sub'], '5 arrivals today · 1 unit still to assign')
        self.assertEqual(tile['chip'], {'state': 'bad', 'text': 'act now'})
        chart = data['payload']['ready']
        self.assertEqual(chart['labels'][0], '08:00')
        self.assertEqual(len(chart['labels']), 13, "08:00 to 20:00")
        self.assertEqual(chart['now'], 2, "10:00")
        self.assertEqual(chart['arrivals'], [0, 0, 0, 1, 1, 0, 1, 0, 0, 0, 1, 0, 0])
        self.assertEqual(chart['due'], [0, 0, 0, 1, 2, 2, 3, 3, 3, 3, 4, 4, 4])
        self.assertEqual(chart['ready'], [1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2],
                         "R-2 ready all day, R-1's guest in at 10:00")
        self.assertEqual(chart['actual'][:3], [1, 1, 2])
        self.assertIsNone(chart['actual'][3], "after now: projected")
        self.assertEqual(chart['projected'][2:4], [2, 2])
        self.assertEqual(chart['insight']['state'], 'warn')
        self.assertIn('At **18:00** 4 guests are due and 2 rooms will be ready: **2 rooms short**',
                      chart['insight']['text'])
        self.assertIn('No clean has been timed yet', chart['insight']['text'])
        # the rows: Victor first (due in an hour), then Mia, then Ole's unit to assign
        rows = [row for row in data['queue'] if row['kind'] == 'arrivals']
        self.assertEqual([row['sev'] for row in rows], ['bad', 'warn', 'note'])
        victor = rows[0]
        self.assertEqual(victor['title'], 'Victor Vip · VIP')
        self.assertEqual(victor['sub'], 'R-3 not ready')
        self.assertEqual(victor['clock'], f'arrives 11:00 · in 1{NBSP}h')
        money = self.env['tk.resort.control.room']._tk_cr_ctx(self.property).money(self.dirty.amount_total)
        self.assertEqual(victor['impact'], f"4{NBSP}nights · {money}")
        self.assertEqual(victor['why'], 'Unit dirty, cleaning not started')
        self.assertEqual(victor['open'], {'res_model': 'tk.resort.reservation', 'res_id': self.dirty.id})
        self.assertEqual(rows[2]['sub'], f'1{NBSP}unit to assign')
        self.assertEqual(rows[2]['why'], 'No unit assigned yet')
        # cleans timed today: one room an hour from now; R-3 ready at 11:00 (no margin), the villa at 12:00
        self.timed_cleans()
        data = console(self.env, 'front_desk', self.property)
        self.assertEqual(self.signal(data, 'ready')['value'], 100.0)
        rows = [row for row in data['queue'] if row['kind'] == 'arrivals']
        self.assertEqual([(row['title'], row['sev']) for row in rows],
                         [('Victor Vip · VIP', 'warn'), ('Ole Unassigned', 'note')])
        self.assertEqual(rows[0]['why'], 'Ready projected 11:00, little margin')
        chart = data['payload']['ready']
        self.assertEqual(chart['ready'][3:5], [3, 4], "R-3 by 11:00, the villa by 12:00")
        self.assertEqual(chart['insight'], {'state': 'good',
                                            'text': 'Every arrival has a ready room before its time today.'})
        # a cleaning started on R-3 shows in the reason when it would still be late
        self.dirty.tk_expected_arrival = '10:30'
        self.env['tk.resort.hk.task'].create({'unit_id': self.room_3.id, 'date': self.today, 'kind': 'departure',
                                              'state': 'in_progress'})
        row = next(row for row in console(self.env, 'front_desk', self.property)['queue']
                   if row['title'] == 'Victor Vip · VIP')
        self.assertEqual((row['sev'], row['why']), ('bad', 'Cleaning in progress, ready projected 11:00'))

    @freeze_time(NOW)
    def test_what_departures_owe(self):
        data = console(self.env, 'front_desk', self.property)
        self.assertEqual(self.tile(data, 'departures_owed')['value'], '—')
        self.assertEqual(self.tile(data, 'departures_owed')['sub'], 'No departures today.')
        leaving = self.book(start=-1, nights=1, unit=self.room_1)
        leaving.write({'state': 'checked_in'})
        leaving._tk_post('extra', self.minibar, 'Minibar', 50)
        gone = self.book(start=-2, nights=2, unit=self.room_2)
        gone.write({'state': 'checked_out'})
        tile = self.tile(console(self.env, 'front_desk', self.property), 'departures_owed')
        owed = leaving._tk_main_folio().balance
        self.assertGreater(owed, 0)
        self.assertEqual(tile['number'], owed)
        self.assertEqual(tile['sub'], '1 of 2 still to check out')
        self.assertEqual(tile['state'], 'good', "under the 500 limit")
        # a click opens the folios it adds up: the stay still in house (the one gone has nothing left to pay)
        folios = self.env['tk.resort.folio'].search([('reservation_id', '=', leaving.id)])
        self.assertEqual(tile['open']['ids'], folios.ids)
        self.assertEqual(sum(folios.mapped('balance')), owed)
        action = open_spec(self.env, tile['open'])
        self.assertEqual(action['res_model'], 'tk.resort.folio')
        self.assertEqual(action['res_id'] if len(folios) == 1 else action['domain'][0][2],
                         folios.id if len(folios) == 1 else folios.ids)

    # ------------------------------------------------------------------ online check-in

    @freeze_time(NOW)
    def test_online_check_in(self):
        no_show = self.book(start=-10, nights=1, unit=self.villa)
        online = self.book(start=-3, nights=2, unit=self.villa)
        kiosk = self.book(start=0, nights=2, unit=self.room_2)
        self.book(start=-40, nights=1, unit=self.room_3)          # before the 30 days
        online._tk_checkin_register(dict(CARD), 'online')
        kiosk._tk_checkin_register(dict(CARD), 'kiosk')
        self.assertEqual(online.registration_ids.signed_via, 'online')
        data = console(self.env, 'front_desk', self.property)
        signal = self.signal(data, 'online')
        self.assertEqual((round(signal['value'], 1), signal['text'], signal['state']), (33.3, '33%', 'warn'))
        self.assertEqual(self.tile(data, 'online')['sub'], '1 online, 1 at the kiosk, of 3 arrivals in 30 days')
        self.assertTrue(no_show)
        # a click opens the registration cards signed online (the kiosk's left out): the form of the one card
        tile_open = self.tile(data, 'online')['open']
        card = online.registration_ids
        self.assertEqual((tile_open['model'], tile_open['ids']), ('tk.resort.registration', card.ids))
        action = open_spec(self.env, tile_open)
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.registration', card.id))
        self.assertEqual(card.display_name, f'Ines Duarte · {online.name}',
                         "the card's name on screen, never its technical reference")
        # signed again at the desk: no longer an online check-in
        online.registration_ids.signature = online._tk_checkin_image(CARD['signature'])
        self.assertFalse(online.registration_ids.signed_via)
        data = console(self.env, 'front_desk', self.property)
        signal = self.signal(data, 'online')
        self.assertEqual((signal['value'], signal['state']), (0.0, 'bad'))
        self.assertFalse(self.tile(data, 'online')['open'], "0%: nothing to open")

    # ------------------------------------------------------------------ requests against their promise

    def request(self, kind, created, deadline, done=None, state=None, stay=None):
        """A request of `kind`, its times written as they happened (UTC)."""
        request = self.env['tk.resort.guest.request'].create({'reservation_id': (stay or self.stay).id,
                                                              'type_id': kind.id})
        self.env.flush_all()
        self.env.cr.execute(SQL(
            "UPDATE tk_resort_guest_request SET create_date = %s, deadline = %s, done_at = %s, state = %s "
            "WHERE id = %s", created, deadline, done, state or ('done' if done else 'new'), request.id))
        self.env.invalidate_all()
        return request

    @freeze_time(NOW)
    def test_requests_against_their_promise(self):
        self.stay = self.in_house(unit=self.room_1, nights=3)
        now = datetime(2027, 3, 11, 6, 0)
        self.request(self.towels, now - timedelta(days=1, minutes=60), now - timedelta(days=1, minutes=30),
                     done=now - timedelta(days=1, minutes=40))                                   # on time, 20 min
        late_done = self.request(self.towels, now - timedelta(hours=10), now - timedelta(hours=9, minutes=30),
                                 done=now - timedelta(hours=9))                                  # late, 60 min
        late = self.request(self.towels, now - timedelta(hours=1), now - timedelta(minutes=30))   # open, late
        soon = self.request(self.towels, now - timedelta(minutes=20), now + timedelta(minutes=10))  # due in 10 min
        self.request(self.lamp, now - timedelta(days=2), now - timedelta(days=2) + timedelta(hours=1),
                     done=now - timedelta(days=2) + timedelta(minutes=40))                       # on time
        self.request(self.lamp, now - timedelta(hours=3), now - timedelta(hours=2), state='cancelled')
        self.request(self.lamp, now - timedelta(days=40), now - timedelta(days=40), done=now - timedelta(days=40))
        data = console(self.env, 'front_desk', self.property)
        signal = self.signal(data, 'sla')
        self.assertEqual((signal['label'], round(signal['value'], 1), signal['state']),
                         ('Requests late, Housekeeping', 66.7, 'bad'))
        sla = data['payload']['sla']
        self.assertEqual([row['name'] for row in sla['rows']], ['Housekeeping', 'Maintenance'])
        housekeeping = sla['rows'][0]
        self.assertEqual(housekeeping['chip'], {'state': 'bad', 'text': '67% late'})
        self.assertEqual(housekeeping['meta'], f'median 40{NBSP}min · promise 30{NBSP}min')
        self.assertEqual(housekeeping['tick'], 14.3, "the 10% limit on a 0–70% scale (the highest share, rounded up)")
        self.assertEqual(housekeeping['open']['xmlid'], 'tk_resort.tk_resort_guest_request_action')
        self.assertEqual(sla['rows'][1]['chip'], {'state': 'good', 'text': '0% late'})
        # a team opens its late requests of the week: done late or still open past their promise; none late, no click
        self.assertEqual(housekeeping['open']['ids'], [late_done.id, late.id])
        self.assertFalse(sla['rows'][1]['open'], "Maintenance has nothing late")
        self.assertEqual(sla['insight']['text'], f'**Housekeeping** answered 67% of requests late this week '
                                                 f'(median 40{NBSP}min against a 30{NBSP}min promise).')
        tile = self.tile(data, 'sla')
        self.assertEqual((tile['value'], tile['chip']['text']), ('67%', 'Housekeeping'))
        self.assertEqual(len(tile['series']), 14)
        self.assertEqual(tile['open'], housekeeping['open'], "the tile: the slowest team's late requests")
        action = open_spec(self.env, tile['open'])
        self.assertEqual((action['res_model'], action['domain']),
                         ('tk.resort.guest.request', [('id', 'in', [late_done.id, late.id])]))
        # the rows: the late one (act now), the one due in 10 minutes (watch)
        rows = [row for row in data['queue'] if row['kind'] == 'guests']
        self.assertEqual([(row['sev'], row['open']['res_id']) for row in rows], [('bad', late.id), ('warn', soon.id)])
        self.assertEqual(rows[0]['title'], 'Extra towels · R-1')
        self.assertEqual(rows[0]['clock'], f'late by 30{NBSP}min')
        self.assertEqual(rows[0]['why'], f'Housekeeping promise 30{NBSP}min')
        self.assertEqual(rows[0]['sub'], 'Asked 09:00 by Ines Duarte')
        self.assertEqual(rows[1]['clock'], f'due in 10{NBSP}min')
        # what guests ask for, the last 30 days: 4 towels and 1 lamp (the cancelled one left out); none before
        asks = data['payload']['asks']
        self.assertEqual([(row['name'], row['meta']) for row in asks['rows']],
                         [('Extra towels', '80%'), ('Broken lamp', '20%')])
        self.assertEqual([row['tick'] for row in asks['rows']], [0.0, 100.0],
                         "the 30 days before: no towels, the lamp alone (shown at the end of the bar)")
        # a kind opens exactly its requests of the 30 days (the cancelled one and the one of 40 days ago left out)
        Request = self.env['tk.resort.guest.request']
        self.assertEqual([len(row['open']['ids']) for row in asks['rows']], [4, 1])
        self.assertEqual(set(asks['rows'][0]['open']['ids']),
                         set(Request.search([('type_id', '=', self.towels.id)]).ids))
        lamp = Request.search([('type_id', '=', self.lamp.id), ('state', '=', 'done'),
                               ('create_date', '>', now - timedelta(days=30))])
        self.assertEqual(asks['rows'][1]['open']['ids'], lamp.ids)
        self.assertIn('**Extra towels** is 80% of all requests (0% the 30 days before)', asks['insight']['text'])

    # ------------------------------------------------------------------ what a click opens

    @freeze_time(NOW)
    def test_a_click_opens_the_records_behind_each_figure(self):
        """Every tile with a value opens the records it is made of, each hour of the arrivals chart its arrivals,
        each team its late requests: exactly those records, in the views of their own menu."""
        self.make_arrivals()
        leaving = self.book(start=-1, nights=1, unit=self.room_2)          # due out today, still in house
        leaving.write({'state': 'checked_in'})
        leaving._tk_post('extra', self.minibar, 'Minibar', 50)
        online = self.book(start=-3, nights=2, unit=self.villa)
        online._tk_checkin_register(dict(CARD), 'online')
        self.stay = self.here
        now = datetime(2027, 3, 11, 6, 0)
        late = self.request(self.towels, now - timedelta(hours=1), now - timedelta(minutes=30))
        self.request(self.lamp, now - timedelta(hours=3), now - timedelta(hours=2),
                     done=now - timedelta(hours=2, minutes=20))
        data = console(self.env, 'front_desk', self.property)
        tiles = {tile['key']: tile for tile in data['payload']['tiles']}
        for key, tile in tiles.items():
            self.assertNotEqual(tile['value'], '—', key)
            self.assertTrue(tile['open'], f"{key}: a tile with a value opens its records")
        # rooms ready when due: the arrivals it counts, their room ready or not (Ole's, no unit yet, is not counted)
        ready = tiles['ready']['open']
        self.assertEqual(sorted(ready['ids']), sorted((self.here | self.ready | self.dirty | self.later).ids))
        action = open_spec(self.env, ready)
        self.assertEqual((action['res_model'], action['domain']),
                         ('tk.resort.reservation', [('id', 'in', ready['ids'])]))
        self.assertEqual(action['views'], self.env['ir.actions.actions']._for_xml_id(
            'tk_resort.tk_resort_reservation_action')['views'], "the bookings' own views")
        self.assertEqual(action['name'], 'Arrivals today and their rooms')
        # the others: the card signed online, the folio still owed, the late request
        self.assertEqual(tiles['online']['open']['ids'], online.registration_ids.ids)
        self.assertEqual(tiles['departures_owed']['open']['ids'],
                         self.env['tk.resort.folio'].search([('reservation_id', '=', leaving.id)]).ids)
        self.assertEqual(tiles['sla']['open']['ids'], late.ids)
        # the chart: one open per hour; an hour opens the stays expected in it, an hour without arrivals nothing
        chart = data['payload']['ready']
        self.assertEqual(len(chart['opens']), len(chart['labels']))
        self.assertEqual([bool(found) for found in chart['opens']], [bool(count) for count in chart['arrivals']])
        hours = dict(zip(chart['labels'], chart['opens']))
        self.assertEqual({hour: found['ids'] for hour, found in hours.items() if found},
                         {'11:00': self.dirty.ids, '12:00': self.ready.ids, '14:00': self.here.ids,
                          '18:00': self.later.ids})
        self.assertEqual(hours['11:00']['name'], 'Arrivals due 11:00 to 12:00')
        action = open_spec(self.env, hours['11:00'])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.reservation', self.dirty.id),
                         "one stay: its form")
        # a team with a late request opens it, a team on time opens nothing
        teams = {row['name']: row['open'] for row in data['payload']['sla']['rows']}
        self.assertEqual(teams['Housekeeping']['ids'], late.ids)
        self.assertFalse(teams['Maintenance'])
        # a role that reads less is offered only what it may open
        booking = new_test_user(self.env, login='tkr_cr_click_booking', groups='tk_resort.group_tk_resort_booking')
        for tile in console(self.env(user=booking), 'front_desk', self.property)['payload']['tiles']:
            if tile['open']:
                self.assertTrue(open_spec(self.env(user=booking), tile['open'])['res_model'])

    # ------------------------------------------------------------------ empty states, roles, the book

    @freeze_time(NOW)
    def test_empty_states_and_roles(self):
        prop = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI'})
        prop.business_date = self.today
        data = console(self.env, 'front_desk', prop)
        branch = self.front_desk(data)
        self.assertEqual(branch['state'], 'none', "nothing measured yet")
        self.assertEqual([signal['value'] for signal in branch['signals']], [None, None, None])
        payload = data['payload']
        self.assertEqual([tile['value'] for tile in payload['tiles']], ['—'] * 4)
        self.assertEqual([tile['open'] for tile in payload['tiles']], [False] * 4, "nothing behind them: no click")
        self.assertIn('No arrivals today', payload['ready']['empty'])
        self.assertTrue(payload['sla']['empty'])
        self.assertTrue(payload['asks']['empty'])
        self.assertEqual(data['queue'], [])
        # who sees the branch: the front desk and the bookings team, not housekeeping
        booking = new_test_user(self.env, login='tkr_cr_booking', groups='tk_resort.group_tk_resort_booking')
        for user in (self.user_front_desk, booking, self.user_manager):
            data = console(self.env(user=user), 'front_desk', self.property)
            self.assertEqual(data['branch'], 'front_desk', user.login)
            self.assertTrue(data['payload']['tiles'])
        desk = console(self.env(user=self.user_front_desk), 'front_desk', self.property)
        self.assertEqual(desk['actions'][0]['label'], 'New booking')
        housekeeper = console(self.env(user=self.user_housekeeping), 'front_desk', self.property)
        self.assertNotIn('front_desk', [branch['key'] for branch in housekeeper['branches']])
        # how each figure is made, with its limits
        book = {entry['key']: entry for entry in console(self.env, 'front_desk', self.property, book=True)['book']
                if entry['branch'] == 'front_desk'}
        self.assertEqual(set(book), {'ready', 'online', 'departures_owed', 'sla', 'asks'})
        self.assertEqual(book['ready']['threshold'], 'ready')
        self.assertIn('the time given on the booking', book['ready']['source'])
        for entry in book.values():
            for text in (entry['name'], entry['formula'], entry['source'], entry['opens']):
                for technical in ('`', 'tk.resort', 'tk_', '_id', 'res.partner', 'rating.rating', 'loyalty.'):
                    self.assertNotIn(technical, text, f"{entry['key']}: plain words only")
            self.assertTrue(entry['opens'], f"{entry['key']} says what a click opens")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomFrontDeskUi(ControlRoomUiCase):
    """The Front desk in a browser: the VIP's room dirty, a request late."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.units[1].hk_state = 'dirty'
        kind = cls.env['tk.resort.request.type'].create({'name': 'Extra pillows', 'team': 'housekeeping',
                                                         'response_minutes': 30})
        request = cls.env['tk.resort.guest.request'].create({'reservation_id': cls.in_house.id, 'type_id': kind.id})
        request.deadline = request.deadline - timedelta(hours=2)

    READY = "!!document.querySelector('.o_tk_cr .cr-fd-sla .cr-fd-rank-btn')"

    def test_front_desk_accessibility(self):
        self.audit_console('front_desk', 'light', ready=self.READY)

    def test_front_desk_dark_accessibility(self):
        self.audit_console('front_desk', 'dark', ready=self.READY)
