# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Rooms & upkeep: the units now, the rooms of today's arrivals not ready, the cleaning time
against the standard and the cleaning running over, the inspections failed per housekeeper, the units out of order
and the repairs by age, against data made here; what a click on each figure opens (exactly the records it is made
of); what a housekeeping supervisor, maintenance and the front desk see, and that each of them opens every row and
figure shown; then the screen in a browser (accessibility, light and dark)."""
from datetime import date, datetime, time, timedelta

from freezegun import freeze_time

from odoo.tests import new_test_user, tagged

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec

NOW = '2027-03-11 06:00:00'      # 10:00 in Dubai, the property's time
TECHNICAL = r"`|tk\.resort\.|res\.partner|maintenance\.request|\b[a-z]+_[a-z_]+\b"   # a model or a field name
NBSP = ' '


def rows_of(data):
    return [row for row in data['queue'] if row['branch'] == 'rooms']


def figure_opens(payload):
    """Every open of the screen's figures: the tiles, the parts of the ring and its figure, the kinds of cleaning,
    the housekeepers, the units out of order, the parts of the repairs bar."""
    found = [tile['open'] for tile in payload['tiles']] + [payload['units'].get('ready_open')]
    found += [segment['open'] for segment in payload['units'].get('segments', [])]
    found += [bar['open'] for bar in payload['clean'].get('bars', [])]
    found += [row['open'] for row in payload['keepers'].get('rows', [])]
    found += [unit['open'] for unit in payload['ooo']['units']]
    found += [part['open'] for part in (payload['ooo']['repairs'] or {}).get('parts', [])]
    return [spec for spec in found if spec]


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomRooms(TkResortFolioCase):
    """Test Lagoon (Asia/Dubai) on 11 March 2027 at 10:00: R-1, R-2, R-3, the villa V-1 and the multi-key villa V-2
    (its keys are not units of their own here)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date(2027, 3, 11)
        cls.property.business_date = cls.today
        cls.property_b.business_date = cls.today
        cls.property.tk_hk_inspection = True
        cls.user_supervisor = new_test_user(cls.env, login='tkr_cr_rooms_sup', name='Sofia Supervisor',
                                            groups='tk_resort.group_tk_resort_hk_supervisor')
        cls.user_maintenance = new_test_user(cls.env, login='tkr_cr_rooms_mnt', name='Kevin Repairs',
                                             groups='tk_resort.group_tk_resort_maintenance')
        cls.aisha = new_test_user(cls.env, login='tkr_cr_rooms_aisha', name='Aisha Nasir',
                                  groups='tk_resort.group_tk_resort_housekeeping')
        cls.ibrahim = new_test_user(cls.env, login='tkr_cr_rooms_ibrahim', name='Ibrahim Rasheed',
                                    groups='tk_resort.group_tk_resort_housekeeping')
        cls.Task = cls.env['tk.resort.hk.task']
        cls.Repair = cls.env['maintenance.request']

    # ------------------------------------------------------------------ helpers

    def at(self, hour, offset=0):
        """The property's local time `hour` (14.5 = 14:30) on the business date + `offset` days, in UTC."""
        local = datetime.combine(self.day(offset), time()) + timedelta(minutes=round(hour * 60))
        return local - timedelta(hours=4)  # Asia/Dubai, UTC+4 all year

    def task(self, unit, kind='departure', state='todo', user=None, offset=0, start=None, minutes=None, planned=0,
             fails=0):
        task = self.Task.create({'unit_id': unit.id, 'kind': kind, 'date': self.day(offset),
                                 'user_id': user.id if user else False, 'planned_minutes': planned})
        values = {'state': state, 'inspection_fails': fails}
        if start is not None:
            values['started_at'] = self.at(start, offset)
            if minutes is not None:
                values['finished_at'] = values['started_at'] + timedelta(minutes=minutes)
        task.write(values)
        return task

    def rooms(self, env=None, prop=None):
        data = console(env or self.env, 'rooms', prop or self.property)
        return data, next(b for b in data['branches'] if b['key'] == 'rooms')

    def signal(self, branch, key):
        return next((s for s in branch['signals'] if s['key'] == key), None)

    def tile(self, data, key):
        return next(tile for tile in data['payload']['tiles'] if tile['key'] == key)

    def make_day(self):
        """R-3 out of order tonight through a repair (back on the 14th, the forecast says 95% full at 200); R-1
        being cleaned by Aisha for a guest due at 14:00 (the check-in time); R-2 dirty for a guest due at 11:30;
        V-1 clean, not inspected, for a guest due at 16:00; V-2 inspected for a guest due at 12:00; a repair of
        R-1 open for 10 days, one of V-1 opened today, one of R-2 done in 3 days."""
        self.blocked = self.Repair.create({
            'name': 'Water heater', 'tk_unit_id': self.room_3.id, 'tk_block_kind': 'out_of_order',
            'tk_block_from': self.today, 'tk_block_to': self.day(3), 'request_date': self.day(-2)})
        for offset in range(3):
            self.env['tk.resort.forecast'].create({
                'property_id': self.property.id, 'unit_type_id': self.type_room.id, 'date': self.day(offset),
                'occupancy': 95.0, 'adr': 200.0})
        (self.room_1 | self.room_2).hk_state = 'dirty'
        self.villa.hk_state = 'clean'
        self.cleaning = self.task(self.room_1, user=self.aisha, state='in_progress', start=9.5)
        guests = self.env['res.partner'].create([{'name': name, 'tk_is_guest': True} for name in (
            'Rita Room One', 'Omar Room Two', 'Vera Villa', 'Victor Villa Two')])
        self.arrival_1 = self.book(start=0, nights=2, unit=self.room_1, partner=guests[0])
        self.arrival_2 = self.book(start=0, nights=4, unit=self.room_2, partner=guests[1], tk_expected_arrival='11:30')
        self.arrival_v1 = self.book(start=0, nights=1, unit=self.villa, partner=guests[2], tk_expected_arrival='16:00')
        self.arrival_v2 = self.book(start=0, nights=2, unit=self.villa_2, partner=guests[3],
                                    tk_expected_arrival='12:00')
        self.old_repair = self.Repair.create({'name': 'Loose tiles', 'tk_unit_id': self.room_1.id,
                                              'request_date': self.day(-10)})
        self.new_repair = self.Repair.create({'name': 'Lamp', 'tk_unit_id': self.villa.id,
                                              'request_date': self.today})
        done = self.Repair.create({'name': 'Tap', 'tk_unit_id': self.room_2.id, 'request_date': self.day(-5)})
        done.stage_id = self.env.ref('maintenance.stage_3')
        done.close_date = self.day(-2)
        (self.room_1 | self.room_2).hk_state = 'dirty'  # the repair done made R-2 dirty already

    def assertRecords(self, spec, records, what=''):
        """A click on the figure opens exactly `records`, in the views of their list (or the form of the one)."""
        self.assertTrue(spec, f"{what}: not clickable")
        action = open_spec(self.env, spec)
        self.assertEqual(action['res_model'], records._name, what)
        self.assertEqual(self.env[records._name].search(action['domain']), records.sorted('id'), what)
        if len(records) == 1:
            self.assertEqual((action['res_id'], [view[1] for view in action['views']]), (records.id, ['form']),
                             what)  # one record: its form (the action's own when given)

    def assertOpens(self, user, spec, what=''):
        """`user` opens what a row, a tile or a button points at, as the web client would (the form and its
        fields, or the action's list): a figure's records, every one of them."""
        self.assertTrue(spec, f"nothing to open: {what}")
        Console = self.env['tk.resort.control.room'].with_user(user)
        if spec.get('model'):
            action = open_spec(Console.env, spec)
            self.assertEqual(sorted(self.env[action['res_model']].with_user(user).search(action['domain']).ids),
                             sorted(spec['ids']), f"{what}: {user.login} sees every record behind the figure")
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

    # ------------------------------------------------------------------ the units now, the rooms of today's arrivals

    @freeze_time(NOW)
    def test_units_now_and_rooms_of_arrivals(self):
        self.make_day()
        data, branch = self.rooms()
        units = data['payload']['units']
        self.assertEqual({s['key']: s['value'] for s in units['segments']},
                         {'inspected': 1, 'clean': 1, 'progress': 1, 'dirty': 1, 'ooo': 1},
                         "V-2 inspected, V-1 clean, R-1 being cleaned, R-2 dirty, R-3 out of order")
        self.assertEqual((units['ready'], units['total'], units['ready_text']), (1, 5, '1/5'),
                         "clean is not ready where the property inspects")
        self.assertEqual(units['insight']['state'], 'bad')
        self.assertIn("3 of the 4 rooms of today's arrivals are not ready", units['insight']['text'])
        ready = self.tile(data, 'ready')
        self.assertEqual((ready['value'], ready['chip']), ('1/5', {'state': 'bad', 'text': '3 waiting'}))
        self.assertEqual(ready['sub'], '1 dirty · 1 being cleaned')
        arrivals = [row for row in rows_of(data) if row['why'] == 'Arriving today, room not ready']
        self.assertEqual([(row['sev'], row['title']) for row in arrivals],
                         [('bad', 'R-2 · Room'), ('warn', 'R-1 · Room'), ('warn', 'V-1 · Villa')])
        due, cleaning, clean = arrivals
        self.assertEqual(due['sub'], 'Dirty, cleaning not started')
        self.assertEqual(due['clock'], f'guest due 11:30 · in 1{NBSP}h{NBSP}30')
        self.assertEqual(due['impact'], f'Omar Room Two · 4{NBSP}nights')
        self.assertEqual(due['open'], {'res_model': 'tk.resort.unit', 'res_id': self.room_2.id}, "no task: the unit")
        self.assertEqual(cleaning['sub'], 'Being cleaned · Aisha Nasir')
        self.assertEqual(cleaning['clock'], f'guest due 14:00 · in 4{NBSP}h', "no time given: the check-in time")
        self.assertEqual(cleaning['open'], {'res_model': 'tk.resort.hk.task', 'res_id': self.cleaning.id})
        self.assertEqual(clean['sub'], 'Clean, not inspected yet')
        # once in, or ready, the rows go
        self.property.tk_checkin_ready_only = False
        self.arrival_2.action_check_in()
        self.villa.hk_state = 'inspected'
        data, _branch = self.rooms()
        titles = [row['title'] for row in rows_of(data) if row['why'] == 'Arriving today, room not ready']
        self.assertEqual(titles, ['R-1 · Room'])
        # a guest due already, the room still being cleaned: act now
        with freeze_time('2027-03-11 10:30:00'):
            data, _branch = self.rooms()
        late = next(row for row in rows_of(data) if row['title'] == 'R-1 · Room')
        self.assertEqual((late['sev'], late['clock']), ('bad', f'guest due 14:00 · 30{NBSP}min ago'))

    # ------------------------------------------------------------------ cleaning time

    @freeze_time(NOW)
    def test_cleaning_time_against_the_standard(self):
        self.task(self.room_1, state='done', start=8.0, minutes=42)                 # standard 35 (the usual)
        self.task(self.room_2, state='inspected', start=8.25, minutes=48, planned=40)
        self.task(self.room_3, state='done', start=8.5, minutes=2)                  # not timed on the app
        self.task(self.villa, kind='stayover', state='done', start=9.0, minutes=25)  # standard 20
        self.task(self.villa, kind='departure', state='done', start=7.0, minutes=50, offset=-1)
        late = self.task(self.villa_2, kind='deep', state='in_progress', start=7.0, user=self.ibrahim)
        self.task(self.room_2, kind='stayover', state='in_progress', start=9.8)
        data, branch = self.rooms()
        signal = self.signal(branch, 'clean_over')
        self.assertEqual((signal['value'], signal['state'], signal['text']), (20.0, 'warn', '+20%'),
                         "90 minutes against 75: 42 + 48 against 35 + 40")
        tile = self.tile(data, 'departure')
        self.assertEqual((tile['value'], tile['chip']), (f'45{NBSP}min', {'state': 'warn', 'text': '+20%'}))
        self.assertIn(f'standard 38{NBSP}min', tile['sub'])
        self.assertEqual(tile['series'][-2:], [50.0, 45.0], "yesterday's departure, today's")
        clean = data['payload']['clean']
        self.assertEqual([(bar['kind'], bar['today'], bar['standard'], bar['state']) for bar in clean['bars']],
                         [('departure', 45.0, 37.5, 'warn'), ('stayover', 25.0, 20.0, 'bad')])
        self.assertEqual(clean['insight']['state'], 'bad')
        self.assertIn('**Stay-over Service** takes', clean['insight']['text'])
        # cleaning running over its planned time: the deep clean, 3 hours against 2
        over = [row for row in rows_of(data) if 'planned' in row['clock']]
        self.assertEqual(len(over), 1, "the stay-over started 12 minutes ago is fine")
        self.assertEqual((over[0]['sev'], over[0]['title']), ('warn', 'V-2 · Deep Clean'))
        self.assertEqual(over[0]['clock'], f'3{NBSP}h, planned 2{NBSP}h')
        self.assertEqual(over[0]['impact'], '+50% over')
        self.assertEqual(over[0]['sub'], 'Ibrahim Rasheed, started 07:00')
        self.assertEqual(over[0]['open'], {'res_model': 'tk.resort.hk.task', 'res_id': late.id})
        late.priority = '1'
        over = [row for row in rows_of(self.rooms()[0]) if 'planned' in row['clock']]
        self.assertEqual(over[0]['sev'], 'bad', "a guest arrives today in that unit")

    # ------------------------------------------------------------------ inspections

    @freeze_time(NOW)
    def test_inspections_failed(self):
        task = self.task(self.room_1, user=self.aisha, state='done', start=8.0, minutes=40)
        task.with_user(self.user_supervisor).action_reject()
        self.assertEqual((task.inspection_fails, task.state, self.room_1.hk_state), (1, 'todo', 'dirty'))
        task.action_done()
        task.with_user(self.user_supervisor).action_inspect()
        self.assertEqual((task.inspection_fails, task.state), (1, 'inspected'))
        self.task(self.room_2, user=self.aisha, state='inspected', offset=-2)
        self.task(self.room_3, kind='stayover', user=self.aisha, state='inspected', offset=-3, fails=1)
        self.task(self.villa, user=self.ibrahim, state='inspected', offset=-1)
        self.task(self.villa_2, kind='stayover', user=self.ibrahim, state='done', offset=-1)
        self.task(self.room_1, user=self.ibrahim, state='inspected', offset=-10, fails=3)   # before the week
        data, branch = self.rooms()
        signal = self.signal(branch, 'insp_fail')
        self.assertAlmostEqual(signal['value'], 100 * 2 / 6)
        self.assertEqual((signal['state'], signal['text']), ('bad', '33%'))
        tile = self.tile(data, 'insp_fail')
        self.assertEqual((tile['value'], tile['chip']), ('33%', {'state': 'bad', 'text': '2 of 6'}))
        self.assertEqual(tile['series'][3], 75.0, "ten days ago: 3 failed of 4")
        self.assertEqual(tile['series'][-4:], [50.0, 0.0, 0.0, 50.0])
        keepers = data['payload']['keepers']
        self.assertEqual(keepers['mode'], 'fails')
        self.assertEqual([(row['name'], row['state'], row['chip']['text']) for row in keepers['rows']],
                         [('Aisha Nasir', 'bad', '40% failed'), ('Ibrahim Rasheed', 'good', '0% failed')])
        self.assertIn(f'1{NBSP}room today · 2{NBSP}h', keepers['rows'][0]['meta'],
                      "cleaned again after the failed inspection: 08:00 to 10:00")
        self.assertIn('**Aisha Nasir** failed 40%', keepers['insight']['text'])
        # a property that does not inspect: no such signal, the week's rooms instead
        self.property.tk_hk_inspection = False
        data, branch = self.rooms()
        self.assertIsNone(self.signal(branch, 'insp_fail'))
        self.assertEqual(self.tile(data, 'insp_fail')['value'], '—')
        keepers = data['payload']['keepers']
        self.assertEqual(keepers['mode'], 'rooms')
        self.assertEqual([row['name'] for row in keepers['rows']], ['Aisha Nasir', 'Ibrahim Rasheed'])
        self.assertIn('does not inspect', keepers['note'])

    # ------------------------------------------------------------------ out of order, repairs

    @freeze_time(NOW)
    def test_out_of_order_and_repairs(self):
        self.make_day()
        data, branch = self.rooms()
        signal = self.signal(branch, 'ooo')
        self.assertEqual((signal['value'], signal['state'], signal['text']), (1.0, 'warn', f'1{NBSP}unit'))
        tile = self.tile(data, 'ooo')
        self.assertEqual((tile['value'], tile['state'], tile['chip']['state']), (f'1{NBSP}unit', 'warn', 'warn'))
        self.assertIn('600', tile['chip']['text'], "3 nights × 200")
        self.assertEqual(tile['series'][-1], 1)
        self.assertEqual(tile['sub'], 'R-3, Water heater')
        row = next(row for row in rows_of(data) if row['title'] == 'R-3 out of order')
        self.assertEqual(row['sev'], 'bad', "95% full on those nights")
        self.assertEqual(row['clock'], f'3{NBSP}nights')
        self.assertIn('600', row['impact'])
        self.assertIn('Forecast 95%', row['why'])
        self.assertEqual(row['open'], {'res_model': 'maintenance.request', 'res_id': self.blocked.id})
        old = next(row for row in rows_of(data) if row['title'] == 'Repair · R-1')
        self.assertEqual((old['sev'], old['clock'], old['sub']), ('warn', f'open 10{NBSP}days', 'Loose tiles'))
        self.assertNotIn('Repair · V-1', [row['title'] for row in rows_of(data)], "opened today: not late")
        ooo = data['payload']['ooo']
        self.assertEqual([part['value'] for part in ooo['repairs']['parts']], [1, 1, 0, 1],
                         "V-1 today, R-3 two days ago, R-1 ten days ago")
        self.assertIn('**R-3** (Water heater) is out for 3', ooo['insight']['text'])
        self.assertIn('Repairs take 3.0 days on average', ooo['insight']['text'])
        self.assertEqual(ooo['units'][0]['open'], {'res_model': 'maintenance.request', 'res_id': self.blocked.id})

    # ------------------------------------------------------------------ what a click opens

    @freeze_time(NOW)
    def test_every_figure_opens_its_records(self):
        """Each tile, part of the ring, kind of cleaning, housekeeper and part of the repairs bar opens exactly the
        records its figure is made of: a count opens the records counted, a share the records of its numerator."""
        self.make_day()
        timed = self.task(self.room_2, state='done', start=8.0, minutes=42) | self.task(
            self.room_3, state='inspected', start=8.25, minutes=48, planned=40)
        self.task(self.villa, state='done', start=8.5, minutes=2)                 # not timed on the app: left out
        stayover = self.task(self.villa, kind='stayover', state='done', start=9.0, minutes=25, user=self.ibrahim)
        failed = self.task(self.villa_2, user=self.aisha, state='inspected', offset=-2, fails=1)
        passed = self.task(self.room_2, user=self.ibrahim, state='inspected', offset=-1)
        self.task(self.room_1, user=self.ibrahim, state='inspected', offset=-9, fails=2)  # before the week
        data, _branch = self.rooms()
        payload = data['payload']
        tiles = {tile['key']: tile for tile in payload['tiles']}
        for tile in tiles.values():
            self.assertEqual(bool(tile['open']), tile['value'] != '—', f"{tile['key']}: a figure opens its records")
        # the counts: exactly the records counted
        ready, ooo = tiles['ready'], tiles['ooo']
        self.assertEqual((ready['value'], len(ready['open']['ids'])), ('1/5', ready['number']))
        self.assertRecords(ready['open'], self.villa_2, "ready to sell: the unit inspected")
        self.assertEqual(payload['units']['ready_open'], ready['open'], "the figure in the ring: the same")
        self.assertEqual((ooo['value'], len(ooo['open']['ids'])), (f'1{NBSP}unit', ooo['number']))
        self.assertRecords(ooo['open'], self.blocked.tk_block_id, "out of order: the unit's block")
        # the shares and means: the records of their numerator
        self.assertEqual(tiles['departure']['value'], f'45{NBSP}min')
        self.assertRecords(tiles['departure']['open'], timed, "the departure cleans timed today")
        self.assertEqual(tiles['insp_fail']['value'], '25%', "1 failed of 4 this week")
        self.assertRecords(tiles['insp_fail']['open'], failed, "the task whose inspection failed")
        # the ring: one open per part, the units in that state
        segments = {segment['key']: segment for segment in payload['units']['segments']}
        self.assertEqual(len(segments), 5)
        for key, unit in (('inspected', self.villa_2), ('clean', self.villa), ('progress', self.room_1),
                          ('dirty', self.room_2), ('ooo', self.room_3)):
            self.assertEqual(len(segments[key]['open']['ids']), segments[key]['value'], key)
            self.assertRecords(segments[key]['open'], unit, key)
        # the cleaning chart: one open per kind, today's tasks of that kind (those timed)
        bars = payload['clean']['bars']
        self.assertEqual([bar['kind'] for bar in bars], ['departure', 'stayover'])
        self.assertRecords(bars[0]['open'], timed, "departure cleans timed today")
        self.assertRecords(bars[1]['open'], stayover, "the stay-over timed today")
        # a housekeeper: their tasks of the week
        keepers = {row['name']: row for row in payload['keepers']['rows']}
        self.assertRecords(keepers['Aisha Nasir']['open'], self.cleaning | failed, "Aisha's week")
        self.assertRecords(keepers['Ibrahim Rasheed']['open'], stayover | passed, "Ibrahim's week")
        # the repairs bar: a part opens its repairs; an empty part opens nothing
        parts = payload['ooo']['repairs']['parts']
        self.assertEqual([part['value'] for part in parts], [1, 1, 0, 1])
        self.assertRecords(parts[0]['open'], self.new_repair, "opened today")
        self.assertRecords(parts[1]['open'], self.blocked, "opened two days ago")
        self.assertFalse(parts[2]['open'])
        self.assertRecords(parts[3]['open'], self.old_repair, "open over a week")

    @freeze_time(NOW)
    def test_nothing_behind_a_figure_opens_nothing(self):
        """A figure with nothing behind it ("—", an empty state, a part at 0) is not clickable."""
        prop = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI', 'tk_hk_inspection': True})
        payload = self.rooms(prop=prop)[0]['payload']
        self.assertEqual(figure_opens(payload), [])
        self.assertFalse(payload['units']['ready_open'])

    # ------------------------------------------------------------------ who sees it, what they open

    @freeze_time(NOW)
    def test_each_role_opens_every_row(self):
        self.make_day()
        self.task(self.villa_2, kind='deep', state='in_progress', start=7.0, user=self.ibrahim)
        housekeeper = self.env(user=self.aisha)
        self.assertNotIn('rooms', [b['key'] for b in console(housekeeper, prop=self.property)['branches']])
        seen = {}
        for user in (self.user_supervisor, self.user_maintenance, self.user_front_desk, self.user_manager):
            with self.subTest(user=user.login):
                data, branch = self.rooms(self.env(user=user))
                self.assertEqual(data['branch'], 'rooms')
                rows = rows_of(data)
                seen[user.login] = rows
                for row in rows:
                    self.assertOpens(user, row['open'], row['title'])
                for spec in figure_opens(data['payload']):
                    self.assertOpens(user, spec, spec.get('name', ''))
                for action in data['actions']:
                    self.assertOpens(user, {'xmlid': action['xmlid']}, action['label'])
        # repairs: for those who see every repair; the others see the units out of order (their blocks)
        supervisor = [row['title'] for row in seen['tkr_cr_rooms_sup']]
        self.assertIn('R-3 out of order', supervisor)
        self.assertNotIn('Repair · R-1', supervisor)
        block = next(row for row in seen['tkr_cr_rooms_sup'] if row['title'] == 'R-3 out of order')
        self.assertEqual(block['open']['res_model'], 'tk.resort.unit.block')
        payload = self.rooms(self.env(user=self.user_supervisor))[0]['payload']
        self.assertFalse(payload['ooo']['repairs'])
        self.assertIn('maintenance team', payload['ooo']['note'])
        self.assertIn('Repair · R-1', [row['title'] for row in seen['tkr_cr_rooms_mnt']])
        self.assertTrue(self.rooms(self.env(user=self.user_maintenance))[0]['payload']['ooo']['repairs'])
        actions = {a['xmlid'] for a in self.rooms(self.env(user=self.user_front_desk))[0]['actions']}
        self.assertNotIn('tk_resort.tk_resort_hk_rounds_wizard_action', actions, "supervisors plan the rounds")

    # ------------------------------------------------------------------ nothing yet

    def test_empty_states(self):
        prop = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI', 'tk_hk_inspection': True})
        data, branch = self.rooms(prop=prop)
        payload = data['payload']
        self.assertTrue(payload['units']['empty'])
        self.assertTrue(payload['clean']['empty'])
        self.assertTrue(payload['keepers']['empty'])
        self.assertEqual(payload['ooo']['units'], [])
        self.assertEqual(payload['ooo']['insight']['text'], 'Every unit is for sale tonight.')
        self.assertEqual(self.tile(data, 'ready')['value'], '—')
        self.assertEqual(self.tile(data, 'departure')['value'], '—')
        self.assertEqual(self.tile(data, 'insp_fail')['value'], '—')
        self.assertEqual(rows_of(data), [])
        self.assertEqual([s['state'] for s in branch['signals']], ['none', 'none', 'none'],
                         "no inspection yet, no unit, no departure timed: nothing measured, out of the health")
        self.assertNotIn('rooms', [watch['key'] for watch in data['health']['watch']],
                         "Rooms is out of the resort's health (other branches may still report)")
        book = [entry for entry in console(self.env, 'rooms', prop, book=True)['book'] if entry['branch'] == 'rooms']
        self.assertTrue({'unit_status', 'clean_time', 'insp_fail', 'ooo'} <= {entry['key'] for entry in book})
        for entry in book:
            for text in (entry['name'], entry['formula'], entry['source'], entry['opens']):
                self.assertNotRegex(text, TECHNICAL, f"{entry['key']}: in plain words, no technical name")


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomRoomsUi(ControlRoomUiCase):
    """Rooms & upkeep in a browser: the VIP's room dirty, a cleaning under way, a unit out of order (the base)."""

    def setUp(self):
        super().setUp()
        self.units[1].hk_state = 'dirty'
        self.env['tk.resort.hk.task'].create({'unit_id': self.units[1].id, 'kind': 'departure', 'priority': '1'})
        self.env['maintenance.request'].create({'name': 'Leaking tap', 'tk_unit_id': self.units[0].id,
                                                'request_date': self.prop.business_date - timedelta(days=9)})

    def test_rooms_accessibility(self):
        self.audit_console('rooms', 'light', ready="!!document.querySelector('.o_tk_cr .cr-rooms-units')")

    def test_rooms_dark_accessibility(self):
        self.audit_console('rooms', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-rooms-units')")
