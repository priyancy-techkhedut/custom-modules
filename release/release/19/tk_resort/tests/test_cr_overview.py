# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's frame and its Overview: the console's answer (the property, the menu by role, the health,
the rows needing attention), the Overview's figures against data made here, its empty states, the search, the
home screen of managers; then the screen in a browser (a tour and accessibility audits in light and dark)."""
import json
from datetime import date, timedelta

from odoo.exceptions import AccessError
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from odoo.addons.tk_resort.models.insight.tk_resort_forecast import _nearest_lead

from .common import TkResortFolioCase
from .control_room_common import (
    ControlRoomUiCase, add_branch, add_tour_branch, console, only_made_up_branches, open_spec, search,
)

PIXEL = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomConsole(TkResortFolioCase):
    """Test Lagoon on 11 March 2027: R-1 in house, R-2 arriving, R-3 out of order tonight, the villa V-1 free,
    V-2 a multi-key villa (its keys are not units for sale of their own)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date(2027, 3, 11)
        cls.property.business_date = cls.today
        cls.property_b.business_date = cls.today
        cls.user_revenue = new_test_user(cls.env, login='tkr_cr_revenue', groups='tk_resort.group_tk_resort_revenue')

    def setUp(self):
        super().setUp()
        only_made_up_branches(self)  # the frame is tested with made-up branches only

    def tile(self, data, key):
        return next(tile for tile in data['payload']['tiles'] if tile['key'] == key)

    def make_tonight(self):
        """R-1 in house (2 nights), R-2 arriving (2 nights), R-3 out of order tonight: 2 of 4 units sold."""
        self.here = self.in_house(unit=self.room_1, nights=2)
        self.coming = self.book(start=0, nights=2, unit=self.room_2)
        self.env['tk.resort.unit.block'].create({'unit_id': self.room_3.id, 'kind': 'out_of_order', 'reason': 'Leak',
                                                 'date_from': self.today, 'date_to': self.day(1)})

    # ------------------------------------------------------------------ the frame

    def test_header(self):
        data = console(self.env, prop=self.property)
        head = data['property']
        self.assertEqual((head['name'], head['business_date']), ('Test Lagoon', '2027-03-11'))
        self.assertEqual(head['units'], 5, "R-1, R-2, R-3, V-1 and V-2 (its two keys are part of it)")
        self.assertEqual((head['sellable'], head['out_of_order']), (5, 0))
        self.assertFalse(head['photo'], "no photo: the screen draws a calm gradient")
        self.assertFalse(head['weather'])
        self.assertEqual(head['currency']['id'], self.property.currency_id.id)
        self.assertIn('by hand', head['audit'])
        self.assertLessEqual(set((self.property | self.property_b).ids), {p['id'] for p in data['properties']})
        # a photo, the automatic audit, the weather the activities fetched (read from its cache, never fetched)
        now = data['now'].replace(' ', 'T') + 'Z'
        self.property.write({'image_1920': PIXEL, 'tk_night_audit_auto': True, 'tk_night_audit_hour': 2.5,
                             'tk_weather_enabled': True, 'latitude': 4.2, 'longitude': 73.5})
        self.property.sudo().tk_weather_data = json.dumps({'properties': {'timeseries': [{'time': now, 'data': {
            'instant': {'details': {'air_temperature': 29.4, 'wind_speed': 4}},
            'next_1_hours': {'summary': {'symbol_code': 'clearsky_day'}}}}]}})
        head = console(self.env, prop=self.property)['property']
        self.assertIn('/web/image/tk.resort.property/', head['photo'])
        self.assertIn('02:30', head['audit'])
        self.assertEqual(head['weather']['text'], '29° · clear sky · wind 14 km/h')
        self.assertIn('MET Norway', head['weather']['credit'])

    def test_no_property(self):
        self.env['tk.resort.property'].search([]).active = False
        data = console(self.env)
        self.assertFalse(data['property'])
        self.assertEqual(data['branches'], [])

    def test_branches_follow_the_roles(self):
        add_branch(self, 'money_test', label='Money test', groups='tk_resort.group_tk_resort_revenue',
                   signals=lambda prop, ctx: [ctx.signal('commission', 'Commission', 9.0, '9%')])
        add_branch(self, 'desk_test', label='Desk test', sequence=5,
                   signals=lambda prop, ctx: [ctx.signal('ready', 'Rooms ready', 50.0, '50%')])
        add_branch(self, 'hidden_test', visible=lambda prop, ctx: False)

        def keys(user):
            return [b['key'] for b in console(self.env(user=user), prop=self.property)['branches']]
        self.assertEqual(keys(self.user_front_desk), ['desk_test'], "the revenue branch is the revenue team's")
        self.assertEqual(keys(self.user_revenue), ['desk_test', 'money_test'], "by sequence")
        self.assertEqual(keys(self.user_manager), ['desk_test', 'money_test'])
        # a branch asked for and not shown to this user: the Overview instead
        desk = self.env(user=self.user_front_desk)
        self.assertEqual(console(desk, 'money_test', self.property)['branch'], 'overview')
        self.assertEqual(console(desk, 'no_such_branch', self.property)['branch'], 'overview',
                         "an unknown branch degrades to the Overview")
        with self.assertRaises(AccessError):
            console(self.env(user=self.user_internal))

    def test_health_badges_and_rows(self):
        def rows(prop, ctx):
            stay = self.env['tk.resort.reservation'].search([], limit=1)
            balances = ctx.action('tk_resort.tk_resort_folio_action', domain=[('balance', '>', 0)])
            return [ctx.row('note', 'guests', 'A note', sort=1),
                    ctx.row('bad', 'arrivals', 'Late arrival', open=ctx.record(stay), sort=2),
                    ctx.row('warn', 'money', 'A balance', open=balances)]
        add_branch(self, 'alpha', sequence=1, queue=rows, payload=lambda prop, ctx: {'answer': 42},
                   book=[{'key': 'ready', 'name': 'Rooms ready', 'formula': 'f', 'source': '`tk.resort.unit`',
                          'threshold': 'ready', 'opens': 'x'}],
                   actions=[{'label': 'Board', 'icon': 'broom', 'xmlid': 'tk_resort.tk_resort_hk_board_server_action'},
                            {'label': 'Nowhere', 'icon': 'x', 'xmlid': 'tk_resort.no_such_action'}],
                   signals=lambda prop, ctx: [ctx.signal('ready', 'Rooms ready', 60.0, '60%'),     # bad
                                              ctx.signal('online', 'Online', 30.0, '30%')])     # warn
        add_branch(self, 'beta', sequence=2,
                   signals=lambda prop, ctx: [ctx.signal('sla', 'Late requests', 2.0, '2%'),       # good
                                              ctx.signal('cancel', 'Cancelled', None, '—')])    # no data yet
        add_branch(self, 'gamma', sequence=3, signals=lambda prop, ctx: [ctx.signal('dso', 'Days', 50, '50')])
        self.make_tonight()
        data = console(self.env, prop=self.property, book=True)
        alpha, beta, gamma = data['branches']
        self.assertEqual((alpha['state'], alpha['badge']), ('bad', 2))
        self.assertEqual((beta['state'], beta['badge']), ('good', 0), "a signal without data is not counted")
        self.assertEqual((gamma['state'], gamma['badge']), ('warn', 1))
        health = data['health']
        self.assertEqual(health['score'], round((20 + 60 + 100 + 60) / 4))
        self.assertEqual(health['state'], 'bad', "60 is at the limit of act now")
        self.assertEqual([w['key'] for w in health['watch']], ['alpha', 'gamma'], "the worst first")
        self.assertEqual(health['watch'][0]['signal']['label'], 'Rooms ready', "its worst signal")
        self.assertEqual((health['calm'], health['measured']), (1, 3))
        # the Overview gathers every branch's rows, act now first; the badge counts those
        self.assertEqual([row['title'] for row in data['queue']], ['Late arrival', 'A balance', 'A note'])
        self.assertEqual(data['act_now'], 1)
        self.assertEqual(data['queue'][1]['kind_label'], 'Money')
        self.assertEqual(data['queue'][0]['branch'], 'alpha')
        # the book: the Overview's and each branch's, each with its tier
        self.assertIn(('alpha', 'Alpha'), {(e['branch'], e['tier']) for e in data['book']})
        self.assertEqual(data['thresholds']['ready']['bad'], 70)
        # a branch: its own figures, rows and buttons (an action that does not exist is left out)
        branch = console(self.env, 'alpha', self.property)
        self.assertEqual(branch['payload'], {'answer': 42})
        self.assertEqual([row['branch'] for row in branch['queue']], ['alpha'] * 3)
        self.assertEqual([a['label'] for a in branch['actions']], ['Board'])
        self.assertNotIn('book', branch)
        # a row's action with a domain opens that action's model, only those records
        action = open_spec(self.env, data['queue'][1]['open'])
        self.assertEqual((action['res_model'], [list(term) for term in action['domain']]),
                         ('tk.resort.folio', [['balance', '>', 0]]))

    def test_a_click_opens_the_records_behind_the_figure(self):
        """The data contract of a clickable figure: exactly its records (a count reads len(ids)), the form when
        there is one, a domain when they are too many; only what the user may read."""
        self.make_tonight()
        ctx = self.env['tk.resort.control.room']._tk_cr_ctx(self.property)
        stays = self.here | self.coming
        spec = ctx.records(stays, 'Tonight', xmlid='tk_resort.tk_resort_reservation_action')
        self.assertEqual((spec['model'], spec['ids']), ('tk.resort.reservation', stays.ids))
        action = open_spec(self.env, spec)
        self.assertEqual((action['res_model'], action['domain'], action['name']),
                         ('tk.resort.reservation', [('id', 'in', stays.ids)], 'Tonight'))
        self.assertFalse(action['context']['create'], "a figure's records, not a place to create")
        self.assertEqual(action['views'], self.env['ir.actions.actions']._for_xml_id(
            'tk_resort.tk_resort_reservation_action')['views'], "the views of the action given")
        one = open_spec(self.env, ctx.records(self.here, 'In house'))
        self.assertEqual((one['res_id'], one['views']), (self.here.id, [[False, 'form']]), "one record: its form")
        units = open_spec(self.env, ctx.where('tk.resort.unit', [('property_id', '=', self.property.id)], 'Units'))
        self.assertEqual(units['domain'], [('property_id', '=', self.property.id)])
        self.assertNotIn('res_id', units)
        with self.assertRaises(AccessError):
            open_spec(self.env(user=self.user_front_desk), ctx.where('ir.cron', [], 'Jobs'))

    def test_one_issue_seen_by_two_branches_shows_once(self):
        """A guest's room not ready, raised by the front desk (one row per stay) and by housekeeping (one per unit):
        the Overview keeps the most urgent, at equal urgency the first branch's; each branch keeps its own."""
        def desk(prop, ctx):
            return [ctx.row('warn', 'arrivals', 'Ana · 2 rooms not ready', ref='RES/1', topic='arrival_ready'),
                    ctx.row('warn', 'arrivals', 'Ben · room not ready', ref='RES/2', topic='arrival_ready')]

        def rooms(prop, ctx):
            return [ctx.row('warn', 'rooms', 'R-1 · Ana', ref='RES/1', topic='arrival_ready', sort=-5),
                    ctx.row('warn', 'rooms', 'R-2 · Ana', ref='RES/1', topic='arrival_ready', sort=-5),
                    ctx.row('bad', 'rooms', 'R-3 · Ben', ref='RES/2', topic='arrival_ready'),
                    ctx.row('warn', 'rooms', 'R-4 · Ana', ref='RES/1', sort=-9)]   # no topic: another issue
        add_branch(self, 'desk', sequence=1, queue=desk)
        add_branch(self, 'house', sequence=2, queue=rooms)
        data = console(self.env, prop=self.property)
        self.assertEqual([row['title'] for row in data['queue']],
                         ['R-3 · Ben', 'R-4 · Ana', 'Ana · 2 rooms not ready'])
        self.assertEqual(data['act_now'], 1)
        self.assertEqual(len(console(self.env, 'house', self.property)['queue']), 4, "the branch keeps every row")

    def test_branch_figures_have_their_own_name(self):
        """A branch's figures are `_tk_cr_<key>`: no helper of the frame or of the Overview may carry that name
        (two did: `_tk_cr_revenue` and `_tk_cr_health`)."""
        console_model = self.env['tk.resort.control.room']
        model_class = type(console_model)
        # the real branches, past the setUp's patch on the registry class
        keys = [branch['key'] for branch in super(model_class, console_model)._tk_cr_branches()]
        self.assertIn('health', keys)
        frame = [cls for cls in model_class.__mro__
                 if cls.__module__.endswith(('.tk_resort_control_room', '.control_room.overview'))]
        self.assertTrue(frame)
        taken = {f'_tk_cr_{key}' for key in keys} & {name for cls in frame for name in vars(cls)}
        self.assertFalse(taken, "frame helpers named like a branch's figures")

    def test_a_failing_branch_is_left_out(self):
        """In production a branch that fails is logged and left out (the console still opens); tests let it fail."""
        def broken(prop, ctx):
            raise ValueError("boom")
        add_branch(self, 'broken', signals=broken)
        with self.assertRaises(ValueError):
            console(self.env, prop=self.property)

    # ------------------------------------------------------------------ the Overview

    def test_occupancy_tonight_and_last_year(self):
        self.make_tonight()
        self.env['tk.resort.forecast'].create({'property_id': self.property.id, 'date': self.today, 'occupancy': 60.0})
        Snapshot = self.env['tk.resort.kpi.snapshot']
        Snapshot.create({'property_id': self.property.id, 'unit_type_id': self.type_room.id, 'lead': 0,
                         'stay_date': self.today - timedelta(days=364), 'captured_on': self.today - timedelta(days=364),
                         'sold': 1, 'capacity': 4})
        Snapshot.create({'property_id': self.property.id, 'unit_type_id': self.type_room.id, 'lead': 1,
                         'stay_date': self.today, 'captured_on': self.day(-1), 'sold': 1, 'capacity': 4})
        data = console(self.env, prop=self.property)
        self.assertEqual(data['property']['sellable'], 4, "R-3 is out of order tonight")
        tile = self.tile(data, 'occupancy')
        self.assertEqual(tile['value'], '50%', "2 of 4 units")
        self.assertIn('forecast 60%', tile['sub'])
        self.assertEqual(tile['chip'], {'state': 'good', 'text': '+25 pts vs last year'})
        tonight = data['payload']['tonight']
        self.assertEqual((tonight['value'], tonight['forecast'], tonight['last_year']), (50.0, 60.0, 25.0))
        self.assertEqual(tonight['state'], 'bad', "50% is below the break-even assumption (60%)")
        room = next(t for t in tonight['types'] if t['name'] == 'Room')
        self.assertEqual((room['sold'], room['sellable'], room['ooo']), (2, 2, 1))
        minis = {mini['label']: mini['value'] for mini in tonight['minis']}
        self.assertIn('100', minis['ADR tonight'], "the BAR room is 100 a night")
        self.assertEqual(minis['picked up since yesterday'], '+1', "2 sold now, 1 at yesterday's snapshot")
        self.assertEqual(minis['on the books tomorrow'], '40%', "R-1 and R-2 stay a second night, 5 units")
        # the 60 nights: today in the middle, on the books from today
        nights = data['payload']['nights']
        self.assertEqual((len(nights['labels']), nights['today'], nights['labels'][30]), (60, 30, '2027-03-11'))
        self.assertEqual((nights['books'][30], nights['books'][31]), (50.0, 40.0))
        self.assertIsNone(nights['actual'][30])

    def test_revpar_and_the_month_by_source(self):
        self.make_tonight()
        stay, line = self.here, self.here.line_ids
        product = self.type_room._tk_product()
        stay._tk_post('room', product, 'Night 5', 400, night_date=date(2027, 3, 5), line=line)
        stay._tk_post('room', product, 'Night 6', 200, night_date=date(2027, 3, 6), line=line)
        stay._tk_post('room', product, 'Night 3 Feb', 300, night_date=date(2027, 2, 3), line=line)
        minibar = stay._tk_post('extra', self.minibar, 'Minibar', 50)
        minibar.date = date(2027, 3, 5)
        stay._tk_post('extra', self.minibar, "Today's minibar, not closed yet", 80)
        wrong = stay._tk_post('room', product, 'Posted twice', 999, night_date=date(2027, 3, 7), line=line)
        wrong.action_correct()
        data = console(self.env, prop=self.property)
        # 10 nights closed this month (1st to 10th) × 5 units for sale = 50; February: the same 10 nights
        revpar, trevpar = self.tile(data, 'revpar'), self.tile(data, 'trevpar')
        self.assertAlmostEqual(revpar['number'], 600 / 50)
        self.assertAlmostEqual(trevpar['number'], 650 / 50)
        self.assertEqual(revpar['chip']['state'], 'good')
        self.assertIn('+100.0%', revpar['chip']['text'], "12 against 6 (300 over February's 50)")
        self.assertIn('beyond the room', trevpar['sub'])
        mix = data['payload']['mix']
        self.assertEqual({part['key']: part['value'] for part in mix['parts']}, {'room': 600.0, 'extra': 50.0})
        self.assertEqual(mix['insight']['state'], 'good')
        self.assertIn('8%', mix['insight']['text'], "50 of 650 beyond the room, against 0% in February")
        # the first of the month: nothing closed yet, said so
        self.property.business_date = date(2027, 3, 1)
        data = console(self.env, prop=self.property)
        self.assertEqual(self.tile(data, 'revpar')['value'], '—')
        self.assertIn("tonight's audit", data['payload']['mix']['empty'])

    def test_pace_against_last_year(self):
        self.make_tonight()
        data = console(self.env, prop=self.property)
        pace = self.tile(data, 'pace')
        self.assertEqual(pace['chip'], {'state': 'note', 'text': 'no last year yet'})
        self.assertIn('first nightly snapshot', pace['sub'])
        # last year, as many days before each night: 1 of 5 units
        Snapshot = self.env['tk.resort.kpi.snapshot']
        for offset in range(30):
            night = self.day(offset) - timedelta(days=364)
            lead = _nearest_lead(offset)
            Snapshot.create({'property_id': self.property.id, 'unit_type_id': self.type_room.id, 'lead': lead,
                             'stay_date': night, 'captured_on': night - timedelta(days=lead), 'sold': 1,
                             'capacity': 5})
        pace = self.tile(console(self.env, prop=self.property), 'pace')
        # now: 4 nights sold (R-1, R-2 tonight and tomorrow) of 149 for sale (5 × 30, R-3 out tonight)
        self.assertAlmostEqual(pace['number'], round(100 * 4 / 149, 1))
        self.assertIn('20%', pace['sub'])
        self.assertEqual(pace['chip']['state'], 'bad', "3 against 20: 17 points behind")

    def test_spotlight(self):
        self.make_tonight()
        rich = self.env['res.partner'].create({'name': 'Rita Rich', 'tk_is_guest': True})
        self.book(start=0, nights=6, unit=self.villa, partner=rich)
        spot = console(self.env, prop=self.property)['payload']['spotlight']
        self.assertEqual(spot['title'], 'Rita Rich arrives', "no VIP, no returning guest: the biggest stay")
        self.assertIn('The biggest stay', spot['sub'])
        self.assertIn('14:00', spot['sub'], "no expected time: the property's check-in time")
        self.assertFalse(spot['photo'])
        self.guest.tk_vip_level_id = self.env.ref('tk_resort.vip_level_vip')
        self.coming.tk_expected_arrival = '09:30'
        self.type_room.image_1920 = PIXEL
        spot = console(self.env, prop=self.property)['payload']['spotlight']
        self.assertEqual(spot['title'], 'Ines Duarte arrives', "a VIP comes first")
        self.assertIn('09:30', spot['sub'])
        self.assertTrue(spot['vip'])
        self.assertEqual(spot['open'], {'res_model': 'tk.resort.reservation', 'res_id': self.coming.id})
        self.assertIn(f'/tk.resort.unit.type/{self.type_room.id}/', spot['photo'])
        self.assertEqual(spot['more'], 1)

    def test_on_shift_and_quick_actions(self):
        self.make_tonight()
        Task = self.env['tk.resort.hk.task']
        Task.create([{'unit_id': self.room_3.id, 'date': self.today, 'kind': 'departure',
                      'user_id': self.user_housekeeping.id},
                     {'unit_id': self.villa.id, 'date': self.today, 'kind': 'stayover',
                      'user_id': self.user_housekeeping.id, 'state': 'done'}])
        payload = console(self.env, prop=self.property)['payload']
        person = payload['shift']['people'][0]
        self.assertEqual((person['name'], person['load']), (self.user_housekeeping.name, '1 of 2 rooms'))
        self.assertEqual(person['open']['xmlid'], 'tk_resort.tk_resort_hk_task_action')
        self.assertTrue(payload['shift']['rounds'])
        # each action is a real one and opens for this user; the front desk does not plan rounds
        for action in payload['quick']:
            self.assertTrue(self.env.ref(action['open']['xmlid']))
        desk = console(self.env(user=self.user_front_desk), prop=self.property)['payload']
        self.assertIn('Run the night audit', [action['label'] for action in desk['quick']])
        housekeeper = console(self.env(user=self.user_housekeeping), prop=self.property)
        self.assertNotIn('New booking', [action['label'] for action in housekeeper['payload']['quick']])
        self.assertNotIn('tk_resort.tk_resort_booking_wizard_action', [a['xmlid'] for a in housekeeper['actions']])

    def test_empty_states(self):
        """A new property, the first of the month, nobody in: every part says what will appear and when."""
        prop = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI'})
        prop.business_date = date(2027, 3, 1)
        data = console(self.env, prop=prop)
        payload = data['payload']
        self.assertEqual(self.tile(data, 'occupancy')['value'], '—')
        self.assertEqual(self.tile(data, 'pace')['value'], '—')
        self.assertEqual(payload['tonight']['value'], None)
        self.assertTrue(payload['nights']['empty'])
        self.assertTrue(payload['mix']['empty'])
        self.assertEqual(payload['spotlight'], {'empty': 'No arrivals today.'})
        self.assertTrue(payload['shift']['empty'])
        self.assertEqual(data['queue'], [])
        self.assertIsNone(data['health']['score'])

    # ------------------------------------------------------------------ search, home screen, live

    def test_search(self):
        self.make_tonight()
        Console = self.env['tk.resort.control.room']
        self.assertEqual(search(Console.env, 'I'), [], "two letters at least")
        groups = {g['key']: g for g in search(Console.with_user(self.user_front_desk).env, 'Ines', self.property.id)}
        self.assertIn(self.here.id, [r['id'] for r in groups['reservations']['results']])
        self.assertIn(self.guest.id, [r['id'] for r in groups['guests']['results']])
        units = search(Console.env, 'R-2', self.property.id)
        self.assertEqual(units[0]['results'][0]['model'], 'tk.resort.unit')
        self.assertEqual(search(Console.env, 'R-2', self.property_b.id), [], "the other property's units")

    def test_managers_land_on_the_control_room(self):
        root = self.env.ref('tk_resort.tk_resort_menu_root')
        control_room = self.env.ref('tk_resort.tk_resort_control_room_action')
        tape_chart = self.env.ref('tk_resort.tk_resort_tape_chart_action')

        def app_action(user):
            return self.env['ir.ui.menu'].with_user(user).load_web_menus(False)[root.id]['actionID']
        self.assertEqual(app_action(self.user_manager), control_room.id)
        self.assertEqual(app_action(self.user_front_desk), tape_chart.id)
        self.assertNotIn(app_action(self.user_housekeeping), (control_room.id, tape_chart.id),
                         "a housekeeper keeps their own first screen")
        # the cached menus are not changed: the next user still gets their own
        self.assertEqual(app_action(self.user_front_desk), tape_chart.id)

    def test_changes_ping_the_console(self):
        self.env.cr.precommit.run()
        before = self.env['bus.bus'].sudo().search_count([])
        self.book(start=0, nights=1, unit=self.room_3)
        self.env.cr.precommit.run()
        messages = self.env['bus.bus'].sudo().search([], order='id desc', limit=5)
        self.assertGreater(self.env['bus.bus'].sudo().search_count([]), before)
        self.assertTrue(any('tk_resort/control_room' in message.message for message in messages))


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomRoutes(HttpCase):
    """The screen reads the console through its routes only, as the user, in the companies of the switcher."""

    def test_the_screen_reads_the_routes(self):
        self.authenticate('admin', 'admin')
        data = self.make_jsonrpc_request('/tk_resort/control_room/data', {'branch': 'overview', 'book': True})
        self.assertIn('branches', data)
        self.assertIn('book', data)
        self.assertEqual(self.make_jsonrpc_request('/tk_resort/control_room/search', {'query': 'a'}), [],
                         "two letters at least")
        partner = self.env.ref('base.partner_admin')
        action = self.make_jsonrpc_request('/tk_resort/control_room/open', {
            'spec': {'model': 'res.partner', 'ids': [partner.id], 'name': 'Me'}})
        self.assertEqual((action['res_model'], action['res_id']), ('res.partner', partner.id))
        mine = self.env.ref('base.user_admin').company_ids.ids
        self.assertTrue(self.make_jsonrpc_request('/tk_resort/control_room/data', {
            'context': {'allowed_company_ids': mine}}))
        elsewhere = self.env['res.company'].create({'name': 'Not Mine Resorts'})
        with mute_logger('odoo.http'), self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request('/tk_resort/control_room/data',
                                      {'context': {'allowed_company_ids': [elsewhere.id]}})
        new_test_user(self.env, login='tkr_cr_portal', groups='base.group_portal', password='tkr_cr_portal1')
        self.authenticate('tkr_cr_portal', 'tkr_cr_portal1')
        with mute_logger('odoo.http'), self.assertRaises(JsonRpcException):
            self.make_jsonrpc_request('/tk_resort/control_room/data', {})


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomOverviewUi(ControlRoomUiCase):
    """The Overview in a browser, its accessibility in light and dark (with a branch in the health card and a row
    needing attention). The tour is in test_insight_screens.py (tk_resort_control_room_tour)."""

    def setUp(self):
        super().setUp()
        add_tour_branch(self, self.arrival)

    def test_overview_accessibility(self):
        self.audit_console('overview', 'light')

    def test_overview_dark_accessibility(self):
        self.audit_console('overview', 'dark')

    def test_book_accessibility(self):
        self.audit_console('numbers', 'light', ready="!!document.querySelector('.o_tk_cr .cr-book')")

    def test_book_dark_accessibility(self):
        self.audit_console('numbers', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-book')")
