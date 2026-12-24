# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Services: the spa's hours booked against its therapists' hours, today's activity seats and
weather alerts, outlet spend per occupied night against last month, package leakage, the events of the next 30
days, against data made here, and what a click on each figure opens (exactly the records it is made of); a part
switched off said so calmly; what the activities team and food and beverage each see, and that they open every row
and figure shown, nothing of a part they do not see; then the screen in a browser (accessibility, light and
dark)."""
from datetime import date, datetime, time, timedelta

from freezegun import freeze_time

from odoo import Command
from odoo.tests import new_test_user, tagged

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec

NOW = '2027-03-11 06:00:00'      # Thursday, 10:00 in Dubai, the property's time
FEATURES = 'tk_resort.group_tk_resort_feature_spa,tk_resort.group_tk_resort_feature_activities,' \
           'tk_resort.group_tk_resort_feature_events'
TECHNICAL = r"`|tk\.resort\.|res\.partner|pos\.config|hr\.employee|\b[a-z]+_[a-z_]+\b"   # a model or a field name


def rows_of(data):
    return [row for row in data['queue'] if row['branch'] == 'services']


def figure_opens(payload):
    """Every open of the screen's figures: the tiles, the weekdays of the spa, the activities, the outlets' bars,
    the events and their figures."""
    found = [tile['open'] for tile in payload['tiles']]
    spa = payload['spa'] or {}
    for key in ('opens', 'opens_past', 'opens_ahead'):
        found += spa.get(key) or []
    found += [row['open'] for row in (payload['activities'] or {}).get('rows', [])]
    for bar in (payload['outlets'] or {}).get('bars', []):
        found += [bar['open_now'], bar['open_before']]
    events = payload['events'] or {}
    found += [row['open'] for row in events.get('rows', [])] + [mini['open'] for mini in events.get('minis', [])]
    found.append(events.get('more_open'))
    return [spec for spec in found if spec]


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomServices(TkResortFolioCase):
    """Test Lagoon (Asia/Dubai) on Thursday 11 March 2027 at 10:00."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date(2027, 3, 11)
        cls.property.business_date = cls.today
        cls.property_b.business_date = cls.today
        cls.boss = new_test_user(cls.env, login='tkr_cr_svc_boss',
                                 groups=f'tk_resort.group_tk_resort_manager,{FEATURES}')
        cls.user_activities = new_test_user(cls.env, login='tkr_cr_svc_act',
                                            groups=f'tk_resort.group_tk_resort_activities,{FEATURES}')
        cls.user_fnb = new_test_user(cls.env, login='tkr_cr_svc_fnb',
                                     groups=f'tk_resort.group_tk_resort_fnb,{FEATURES}')
        cls.guest_b = cls.env['res.partner'].create({'name': 'Amara Okafor', 'tk_is_guest': True})

    # ------------------------------------------------------------------ helpers

    def at(self, hour, offset=0):
        """The property's local time `hour` on the business date + `offset` days, in UTC (Dubai: UTC+4)."""
        return datetime.combine(self.day(offset), time()) + timedelta(minutes=round(hour * 60)) - timedelta(hours=4)

    def services(self, user=None, prop=None):
        data = console(self.env(user=user or self.boss), 'services', prop or self.property)
        return data, next(b for b in data['branches'] if b['key'] == 'services')

    def signal(self, branch, key):
        return next((s for s in branch['signals'] if s['key'] == key), None)

    def tile(self, data, key):
        return next((tile for tile in data['payload']['tiles'] if tile['key'] == key), None)

    def assertRecords(self, spec, records, what=''):
        """A click on the figure opens exactly `records`, in the views of their list (or the form of the one)."""
        self.assertTrue(spec, f"{what}: not clickable")
        action = open_spec(self.env, spec)
        self.assertEqual(action['res_model'], records._name, what)
        self.assertEqual(self.env[records._name].search(action['domain']), records.sorted('id'), what)
        if len(records) == 1 and spec.get('ids') is not None:
            self.assertEqual((action['res_id'], [view[1] for view in action['views']]), (records.id, ['form']),
                             what)  # one record: its form (the action's own when given)

    def make_spa(self):
        """One therapist, Monday to Friday 09:00–17:00: 8 hours a weekday, 160 in 4 weeks. Two hours booked each
        of the last four Mondays, a no-show on Tuesday, a cancellation; tomorrow (Friday) one hour."""
        calendar = self.env['resource.calendar'].create({
            'name': 'Spa days', 'tz': 'Asia/Dubai', 'attendance_ids': [Command.clear()] + [
                Command.create({'name': f'Day {day}', 'dayofweek': str(day), 'hour_from': 9, 'hour_to': 17,
                                'day_period': 'full_day'}) for day in range(5)]})
        product = self.env['product.product'].create({'name': 'Massage', 'type': 'service', 'list_price': 90})
        self.therapist = self.env['hr.employee'].create({'name': 'Nadia Latif', 'resource_calendar_id': calendar.id,
                                                         'tz': 'Asia/Dubai'})
        self.treatment = self.env['tk.resort.spa.treatment'].create({
            'name': 'Deep tissue', 'property_id': self.property.id, 'product_id': product.id, 'duration': 60,
            'buffer': 0, 'therapist_ids': [Command.link(self.therapist.id)]})
        self.spa_room = self.env['tk.resort.spa.room'].create({'name': 'Lotus', 'property_id': self.property.id})
        Booking = self.env['tk.resort.spa.booking']

        def book(offset, hour, state):
            return Booking.create({'treatment_id': self.treatment.id, 'partner_id': self.guest.id,
                                   'therapist_id': self.therapist.id, 'room_id': self.spa_room.id,
                                   'start': self.at(hour, offset), 'state': state})
        for monday in (-3, -10, -17, -24):          # 8 March, 1 March, 22 and 15 February
            book(monday, 10, 'done')
            book(monday, 11, 'done')
        book(-2, 10, 'no_show')                      # Tuesday 9 March: the time was held
        book(-2, 14, 'cancelled')
        book(1, 10, 'confirmed')                     # tomorrow, Friday

    # ------------------------------------------------------------------ the spa

    @freeze_time(NOW)
    def test_spa_hours_booked(self):
        self.make_spa()
        data, branch = self.services()
        signal = self.signal(branch, 'spa_util')
        self.assertAlmostEqual(signal['value'], 100 * 540 / 9600, msg="9 hours of 160 in 4 weeks")
        self.assertEqual((signal['state'], signal['text']), ('bad', '6%'))
        spa = data['payload']['spa']
        self.assertEqual(spa['labels'], ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])
        self.assertEqual(spa['past'], [25.0, 3.1, 0.0, 0.0, 0.0, None, None], "no hours at the weekend")
        self.assertEqual(spa['ahead'], [0.0, 0.0, 0.0, 0.0, 12.5, None, None], "tomorrow, Friday: 1 hour of 8")
        self.assertEqual((spa['limit'], spa['therapists']), (55, 1))
        self.assertEqual(spa['insight']['state'], 'bad')
        self.assertIn('**Wed** sells 0%', spa['insight']['text'])
        self.assertIn('**Mon** 25%', spa['insight']['text'])
        tile = self.tile(data, 'spa')
        self.assertEqual((tile['value'], tile['chip']), ('6%', {'state': 'bad', 'text': 'act now'}))
        self.assertEqual(tile['series'], [5.0, 5.0, 5.0, 7.5], "2 hours of 40 each week, the last with the no-show")
        # a click: the tile opens the bookings of the last 4 weeks (the hours booked), no cancellation
        Booking = self.env['tk.resort.spa.booking']
        mondays = Booking.search([('treatment_id', '=', self.treatment.id), ('state', '=', 'done')])
        no_show = Booking.search([('treatment_id', '=', self.treatment.id), ('state', '=', 'no_show')])
        tomorrow = Booking.search([('treatment_id', '=', self.treatment.id), ('state', '=', 'confirmed')])
        self.assertEqual((len(mondays), len(no_show), len(tomorrow)), (8, 1, 1))
        self.assertRecords(tile['open'], mondays | no_show, "the hours booked, the last 4 weeks")
        self.assertEqual(open_spec(self.env, tile['open'])['views'], [[False, 'list'], [False, 'form']],
                         "in their list: the spa's day board shows one day only")
        # a weekday: one open per label, for the bar (its 4 weeks), the point (its day ahead) and the column
        for key in ('opens', 'opens_past', 'opens_ahead'):
            self.assertEqual(len(spa[key]), len(spa['labels']), key)
        self.assertRecords(spa['opens_past'][0], mondays, "the bar of Monday")
        self.assertRecords(spa['opens_past'][1], no_show, "the bar of Tuesday: the no-show held the time")
        self.assertFalse(spa['opens_past'][2], "nothing booked on Wednesdays")
        self.assertRecords(spa['opens_ahead'][4], tomorrow, "the point of Friday: tomorrow")
        self.assertFalse(spa['opens_ahead'][0])
        self.assertRecords(spa['opens'][4], tomorrow, "Friday's column")
        self.assertEqual(open_spec(self.env, spa['opens_ahead'][4])['name'], 'Spa bookings on Fri 12 Mar')
        # a therapist without working hours: the spa's opening hours, every day
        self.env['hr.employee'].create({'name': 'Free Hand', 'resource_calendar_id': False,
                                        'tk_spa_treatment_ids': [Command.link(self.treatment.id)]})
        spa = self.services()[0]['payload']['spa']
        self.assertEqual(spa['therapists'], 2)
        self.assertEqual(spa['past'][5], 0.0, "Saturday has hours now: 9:00 to 20:00")

    # ------------------------------------------------------------------ activities

    @freeze_time(NOW)
    def test_activities_today(self):
        product = self.env['product.product'].create({'name': 'Reef walk', 'type': 'service', 'list_price': 40})
        Activity = self.env['tk.resort.activity']
        reef, kayak = Activity.create([
            {'name': 'Reef Walk', 'property_id': self.property.id, 'product_id': product.id, 'capacity': 10},
            {'name': 'Sunset Kayak', 'property_id': self.property.id, 'product_id': product.id, 'capacity': 8,
             'outdoor': True}])
        Session = self.env['tk.resort.activity.session']
        morning = Session.create({'activity_id': reef.id, 'start': self.at(9)})
        evening = Session.create({'activity_id': kayak.id, 'start': self.at(15)})
        Session.create({'activity_id': kayak.id, 'start': self.at(17), 'state': 'cancelled'})
        yesterday = Session.create({'activity_id': reef.id, 'start': self.at(9, -1)})
        Booking = self.env['tk.resort.activity.booking']
        reef_today, kayak_today, _reef_before = (
            Booking.create({'session_id': session.id, 'partner_id': self.guest.id, 'adults': adults})
            for session, adults in ((morning, 6), (evening, 2), (yesterday, 10)))
        Booking.create({'session_id': morning.id, 'partner_id': self.guest_b.id, 'state': 'cancelled'})
        evening.write({'weather_alert': True, 'weather_summary': 'wind 32 km/h at the start'})
        data, branch = self.services()
        signal = self.signal(branch, 'act_fill')
        self.assertAlmostEqual(signal['value'], 100 * 8 / 18)
        self.assertEqual((signal['state'], signal['text']), ('warn', '44%'))
        activities = data['payload']['activities']
        self.assertEqual([(r['name'], r['meta'], r['state'], bool(r['chip'])) for r in activities['rows']],
                         [('Reef Walk', '6/10 seats', 'warn', False), ('Sunset Kayak', '2/8 seats', 'bad', True)],
                         "60% is at the watch limit, 25% under the act-now one")
        self.assertEqual(activities['rows'][0]['tick'], 60)
        self.assertIn('**Sunset Kayak**, wind 32 km/h', activities['insight']['text'])
        tile = self.tile(data, 'activities')
        self.assertEqual((tile['value'], tile['chip']['text'], tile['sub']), ('44%', 'watch', '2 activities today'))
        self.assertEqual(tile['series'][-2:], [100.0, 44.4])
        # a click: the tile opens the bookings taking today's seats, an activity its sessions' bookings
        self.assertRecords(tile['open'], reef_today | kayak_today, "today's seats taken")
        self.assertRecords(activities['rows'][0]['open'], reef_today, "Reef Walk: its booking, not the cancelled one")
        self.assertRecords(activities['rows'][1]['open'], kayak_today, "Sunset Kayak")
        row = next(row for row in rows_of(data) if row['kind'] == 'services')
        self.assertEqual((row['sev'], row['title'], row['clock']), ('warn', 'Sunset Kayak · 15:00', 'today 15:00'))
        self.assertEqual(row['impact'], '2 guests booked')
        self.assertEqual(row['open'], {'res_model': 'tk.resort.activity.session', 'res_id': evening.id})

    # ------------------------------------------------------------------ outlets, packages

    def make_outlets(self):
        """A stay on R-1 the whole month so far (11 nights to tonight), one on R-2 for 5 nights in February; the
        pool bar charged 165 this month and 50 the same days of February, the restaurant 220 this month."""
        Config = self.env['pos.config']
        self.pool_bar, self.restaurant = Config.create([
            {'name': name, 'payment_method_ids': [Command.set([])], 'tk_property_id': self.property.id}
            for name in ('Pool Bar', 'Restaurant')])
        self.property.business_date = date(2027, 2, 2)
        february = self.book(start=-37, nights=5, unit=self.room_2)            # 2 to 7 February
        self.property.business_date = date(2027, 3, 1)
        march = self.book(start=-10, nights=11, unit=self.room_1)              # 1 to 12 March
        self.property.business_date = self.today
        product = self.minibar
        folios = []
        for stay, outlet, amount, day in ((march, self.pool_bar, 165, date(2027, 3, 5)),
                                          (march, self.restaurant, 220, date(2027, 3, 8)),
                                          (february, self.pool_bar, 50, date(2027, 2, 3))):
            posting = stay._tk_post('outlet', product, outlet.name, amount, outlet=outlet)
            posting.date = day
            folios.append(posting.folio_id)
        self.march_folio, _same, self.february_folio = folios

    @freeze_time(NOW)
    def test_outlets_and_package_leakage(self):
        self.make_outlets()
        data, branch = self.services()
        outlets = data['payload']['outlets']
        self.assertEqual([(bar['name'], bar['now'], bar['before']) for bar in outlets['bars']],
                         [('Restaurant', 20.0, 0.0), ('Pool Bar', 15.0, 10.0)],
                         "385 over 11 occupied nights; February: 50 over 5")
        self.assertTrue(outlets['has_before'])
        self.assertIn('**Pool Bar** grew most', outlets['insight']['text'])
        tile = self.tile(data, 'outlets')
        self.assertIn('35', tile['value'])
        self.assertEqual(tile['chip'], {'state': 'good', 'text': '↗ +250.0%'}, "35 a night against 10")
        # a click: the tile opens the folios the outlets charged this month; a bar its outlet's, this month or last
        self.assertRecords(tile['open'], self.march_folio, "the outlets' folios this month")
        bars = {bar['name']: bar for bar in outlets['bars']}
        self.assertRecords(bars['Restaurant']['open_now'], self.march_folio, "the restaurant, this month")
        self.assertFalse(bars['Restaurant']['open_before'], "nothing charged last month")
        self.assertRecords(bars['Pool Bar']['open_before'], self.february_folio, "the pool bar, last month")
        self.assertIsNone(self.signal(branch, 'leakage'), "no package gives allowances yet")
        self.assertIn('No package of this property gives allowances', ' '.join(data['payload']['off']))
        # a package with allowances: 180 served under it, 20 beyond, for a guest in house
        product = self.minibar
        package = self.env['tk.resort.package'].create({
            'name': 'All Inclusive', 'entitlement_ids': [Command.create({'name': 'Drinks',
                                                                         'product_ids': [Command.link(product.id)]})]})
        self.bar.package_id = package
        stay = self.in_house(unit=self.room_3, partner=self.guest_b)
        Redemption = self.env['tk.resort.redemption']
        Redemption.create([
            {'reservation_id': stay.id, 'date': self.today, 'product_id': product.id, 'quantity': 10,
             'price_unit': 18, 'outlet_id': self.pool_bar.id},
            {'reservation_id': stay.id, 'date': self.today, 'product_id': product.id, 'quantity': 1,
             'price_unit': 20, 'outlet_id': self.pool_bar.id, 'over_allowance': True}])
        data, branch = self.services()
        signal = self.signal(branch, 'leakage')
        self.assertEqual((signal['value'], signal['state'], signal['text']), (10.0, 'bad', '10.0%'))
        tile = self.tile(data, 'leakage')
        self.assertEqual((tile['value'], tile['state']), ('10.0%', 'bad'))
        beyond = Redemption.search([('property_id', '=', self.property.id), ('over_allowance', '=', True)])
        self.assertRecords(tile['open'], beyond, "what was served beyond the allowance")
        self.assertEqual(open_spec(self.env, tile['open'])['views'], self.env['ir.actions.actions']._for_xml_id(
            'tk_resort.tk_resort_redemption_action')['views'], "the views of the package leakage report")
        self.assertIn('Package leakage is **10.0%**', data['payload']['outlets']['insight']['text'])
        row = next(row for row in rows_of(data) if row['kind'] == 'packages')
        self.assertEqual((row['sev'], row['title'], row['sub']), ('note', 'Amara Okafor · All Inclusive', 'Pool Bar'))
        self.assertIn('20', row['impact'])
        self.assertEqual(row['open']['xmlid'], 'tk_resort.tk_resort_redemption_action')
        action = open_spec(self.env, row['open'])
        self.assertEqual(self.env['tk.resort.redemption'].search(action['domain']).mapped('amount'), [20.0])

    # ------------------------------------------------------------------ events

    @freeze_time(NOW)
    def test_events_ahead(self):
        venue = self.env['tk.resort.venue'].create({'name': 'Coral Ballroom', 'property_id': self.property.id})
        organiser = self.env['res.partner'].create({'name': 'Atoll Pharma', 'is_company': True})
        group = self.env['tk.resort.group'].create({
            'name': 'Summit block', 'property_id': self.property.id, 'partner_id': organiser.id,
            'block_ids': [Command.create({'unit_type_id': self.type_room.id, 'date_from': self.day(20),
                                          'date_to': self.day(22), 'quantity': 2})]})

        def event(name, offset, state='quote', amount=1000, **values):
            return self.env['tk.resort.event'].create({
                'name': name, 'partner_id': organiser.id, 'property_id': self.property.id, 'venue_id': venue.id,
                'start': self.at(18, offset), 'end': self.at(23, offset), 'state': state,
                'line_ids': [Command.create({'name': 'Package', 'quantity': 1, 'price_unit': amount})], **values})
        wedding = event('Sandbank wedding', 5, amount=9800)
        offsite = event('Leadership offsite', 20, state='confirmed', amount=6400, group_id=group.id)
        event('Far away gala', 40, amount=5000)
        event('Called off', 3, state='cancelled', amount=700)
        data, branch = self.services()
        events = data['payload']['events']
        self.assertEqual([row['label'] for row in events['rows']], ['Sandbank wedding', 'Leadership offsite'])
        self.assertIn('2 rooms', events['rows'][1]['sub'])
        self.assertEqual([mini['value'] for mini in events['minis']][0::2], ['2', '2'], "2 events, 2 rooms")
        self.assertIn('16,200', events['minis'][1]['value'])
        # a click: the events count opens the events counted, their value the same events, their rooms the group
        count, value, rooms = events['minis']
        self.assertEqual(len(count['open']['ids']), count['number'])
        self.assertRecords(count['open'], wedding | offsite, "the events of the next 30 days")
        self.assertEqual(value['open'], count['open'])
        self.assertRecords(rooms['open'], group, "the group holding the room block")
        self.assertEqual(events['rows'][0]['open'], {'res_model': 'tk.resort.event', 'res_id': wedding.id})
        row = next(row for row in rows_of(data) if row['title'] == 'Sandbank wedding')
        self.assertEqual((row['sev'], row['why']), ('warn', 'Still a quotation, less than two weeks before'))
        self.assertIn('in 5 days', row['clock'])
        self.assertEqual(row['open'], {'res_model': 'tk.resort.event', 'res_id': wedding.id})
        self.assertNotIn('Leadership offsite', [row['title'] for row in rows_of(data)], "confirmed")

    # ------------------------------------------------------------------ switched off, roles

    @freeze_time(NOW)
    def test_features_switched_off_are_said_calmly(self):
        user_group = self.env.ref('base.group_user')
        features = self.env['res.groups'].browse([self.env.ref(xmlid).id for xmlid in FEATURES.split(',')])
        user_group.implied_ids = [Command.unlink(group.id) for group in features]
        plain = new_test_user(self.env, login='tkr_cr_svc_plain', groups='tk_resort.group_tk_resort_manager')
        data, branch = self.services(plain, prop=self.property_b)
        payload = data['payload']
        self.assertFalse(payload['spa'] or payload['activities'] or payload['events'] or payload['outlets'])
        self.assertEqual(payload['tiles'], [])
        self.assertTrue(payload['nothing'])
        self.assertIn('Switched off in the Resort settings: Spa, Activities, Events.', payload['off'][0])
        self.assertIn('No outlet is linked to this property', payload['off'][1])
        self.assertEqual(branch['signals'], [], "nothing measured: the branch stays out of the health")
        self.assertEqual(branch['state'], 'none')
        self.assertEqual(rows_of(data), [])
        # on: what has no data yet says what will show
        data, branch = self.services(prop=self.property_b)
        payload = data['payload']
        self.assertIn('No therapist', payload['spa']['empty'])
        self.assertIn('No activity session today', payload['activities']['empty'])
        self.assertIn('No event in the next 30 days', payload['events']['empty'])
        self.assertEqual([s['state'] for s in branch['signals']], ['none', 'none'])
        self.assertEqual(figure_opens(payload), [], "nothing behind a figure: nothing to click")
        book = [entry for entry in console(self.env, 'services', self.property_b, book=True)['book']
                if entry['branch'] == 'services']
        self.assertEqual({entry['key'] for entry in book},
                         {'spa_util', 'act_fill', 'outlet_por', 'leakage', 'events', 'queue'})
        for entry in book:
            for text in (entry['name'], entry['formula'], entry['source'], entry['opens']):
                self.assertNotRegex(text, TECHNICAL, f"{entry['key']}: in plain words, no technical name")

    @freeze_time(NOW)
    def test_each_role_sees_its_part_and_opens_every_row(self):
        self.make_spa()
        self.make_outlets()
        Session = self.env['tk.resort.activity.session']
        product = self.env['product.product'].create({'name': 'Kayak', 'type': 'service', 'list_price': 40})
        kayak = self.env['tk.resort.activity'].create({'name': 'Kayak', 'property_id': self.property.id,
                                                       'product_id': product.id, 'capacity': 8})
        session = Session.create({'activity_id': kayak.id, 'start': self.at(15)})
        self.env['tk.resort.activity.booking'].create({'session_id': session.id, 'partner_id': self.guest.id,
                                                       'adults': 2})
        session.weather_alert = True
        venue = self.env['tk.resort.venue'].create({'name': 'Lawn', 'property_id': self.property.id})
        self.env['tk.resort.event'].create({
            'name': 'Garden party', 'partner_id': self.guest.id, 'property_id': self.property.id,
            'venue_id': venue.id, 'start': self.at(18, 4), 'end': self.at(22, 4)})
        package = self.env['tk.resort.package'].create({'name': 'All Inclusive', 'entitlement_ids': [
            Command.create({'name': 'Drinks', 'product_ids': [Command.link(self.minibar.id)]})]})
        self.bar.package_id = package
        stay = self.in_house(unit=self.room_3, partner=self.guest_b)
        self.env['tk.resort.redemption'].create({
            'reservation_id': stay.id, 'date': self.today, 'product_id': self.minibar.id, 'quantity': 1,
            'price_unit': 20, 'outlet_id': self.pool_bar.id, 'over_allowance': True})
        UNSEEN = {   # the records of the parts each role does not see
            self.user_activities.login: ('tk.resort.folio', 'tk.resort.redemption', 'tk.resort.event'),
            self.user_fnb.login: ('tk.resort.spa.booking', 'tk.resort.activity.booking'),
            self.boss.login: (),
        }
        expected = {
            self.user_activities: ({'spa', 'activities'}, {'act_fill', 'spa_util'}),
            self.user_fnb: ({'outlets', 'events', 'leakage'}, {'leakage'}),
            self.boss: ({'spa', 'activities', 'outlets', 'events', 'leakage'}, {'spa_util', 'act_fill', 'leakage'}),
        }
        for user, (parts, signals) in expected.items():
            with self.subTest(user=user.login):
                data, branch = self.services(user)
                payload = data['payload']
                self.assertEqual({key for key in ('spa', 'activities', 'outlets', 'events', 'leakage')
                                  if payload[key]}, parts)
                self.assertEqual(payload['off'], [], "nothing of theirs is switched off")
                self.assertEqual({s['key'] for s in branch['signals']}, signals)
                rows = rows_of(data)
                self.assertTrue(rows)
                for row in rows:
                    self.assertOpens(user, row['open'], row['title'])
                for tile in payload['tiles']:
                    self.assertEqual(bool(tile['open']), tile['value'] != '—', f"{tile['key']} opens its records")
                opened = figure_opens(payload)
                for spec in opened:
                    self.assertOpens(user, spec, spec.get('name', ''))
                models = {spec.get('model') or spec.get('res_model') for spec in opened}
                self.assertEqual(models & set(UNSEEN[user.login]), set(), "nothing of a part this role does not see")
                for action in data['actions']:
                    self.assertOpens(user, {'xmlid': action['xmlid']}, action['label'])
                self.assertTrue(data['actions'][0].get('primary'), "the first button is the primary one")
        self.assertEqual(self.services(self.user_fnb)[0]['actions'][0]['label'], 'Events')
        housekeeper = new_test_user(self.env, login='tkr_cr_svc_hk', groups='tk_resort.group_tk_resort_hk_supervisor')
        branches = console(self.env(user=housekeeper), prop=self.property)['branches']
        self.assertNotIn('services', [b['key'] for b in branches])

    def assertOpens(self, user, spec, what=''):
        """`user` opens what a row, a figure or a button points at: a form, an action's list, or a figure's
        records, every one of them."""
        self.assertTrue(spec, f"nothing to open: {what}")
        Console = self.env['tk.resort.control.room'].with_user(user)
        if spec.get('model'):
            action = open_spec(Console.env, spec)
            found = self.env[action['res_model']].with_user(user).search(action['domain'])
            self.assertTrue(found, f"{what}: nothing to show")
            if spec.get('ids') is not None:
                self.assertEqual(sorted(found.ids), sorted(spec['ids']), f"{what}: {user.login} sees every record")
        elif spec.get('res_model'):
            record = self.env[spec['res_model']].with_user(user).browse(spec['res_id'])
            record.check_access('read')
            views = record.get_views([(False, 'form')])
            model = views['models'][spec['res_model']]
            names = model['fields'] if 'fields' in model else model
            record.web_read({name: {} for name in names})
        else:
            self.assertTrue(Console._tk_cr_can_open(spec['xmlid']), f"{user.login} cannot open {spec['xmlid']}")
            action = open_spec(Console.env, spec)
            if spec.get('domain') is not None:
                self.assertTrue(self.env[action['res_model']].with_user(user).search(action['domain']),
                                f"{what}: nothing to show")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomServicesUi(ControlRoomUiCase):
    """Services in a browser: the features on, an activity session today with guests and a weather alert."""

    def setUp(self):
        super().setUp()
        admin = self.env.ref('base.user_admin')
        admin.groups_id = [Command.link(self.env.ref(xmlid).id) for xmlid in FEATURES.split(',')]
        product = self.env['product.product'].create({'name': 'Snorkel', 'type': 'service', 'list_price': 30})
        activity = self.env['tk.resort.activity'].create({'name': 'House Reef', 'property_id': self.prop.id,
                                                          'product_id': product.id, 'capacity': 10, 'outdoor': True})
        start = datetime.combine(self.prop.business_date, time(23, 0))  # late that day, still ahead (UTC)
        session = self.env['tk.resort.activity.session'].create({'activity_id': activity.id, 'start': start})
        self.env['tk.resort.activity.booking'].create({'session_id': session.id, 'partner_id': self.guest.id,
                                                       'adults': 3})
        session.write({'weather_alert': True, 'weather_summary': 'wind 30 km/h'})

    def test_services_accessibility(self):
        self.audit_console('services', 'light', ready="!!document.querySelector('.o_tk_cr .cr-services-queue')")

    def test_services_dark_accessibility(self):
        self.audit_console('services', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-services-queue')")
