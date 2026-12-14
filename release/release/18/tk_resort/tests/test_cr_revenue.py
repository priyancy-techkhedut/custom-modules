# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Revenue branch: the month's ADR, net ADR and commission against data made here, its RevPAR and
pace the same as the Overview's, the pace night by night and its rows, the rate coverage of the next 90 nights and
its gaps, the forecast error kept by the nightly backtest, the channel mix, cancellations by lead time, the empty
states and who sees it; what each figure opens (the records behind it); then the screen in a browser
(accessibility in light and dark, its rows, buttons, a tile and a night of the pace chart open Odoo)."""
from datetime import date, datetime, timedelta
from unittest.mock import patch

from odoo.tests import new_test_user, tagged

from odoo.addons.tk_resort.models.insight.control_room.overview import TkResortControlRoomOverview
from odoo.addons.tk_resort.models.insight.tk_resort_forecast import _nearest_lead

from .common import TkResortFolioCase
from .control_room_common import ControlRoomUiCase, console, open_spec


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomRevenue(TkResortFolioCase):
    """Test Lagoon on 11 March 2027: R-1 in house, R-2 arriving, R-3 out of order tonight; V-1 and V-2 (a multi-key
    villa) free."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = date(2027, 3, 11)
        cls.property.business_date = cls.today
        cls.property_b.business_date = cls.today
        cls.user_revenue = new_test_user(cls.env, login='tkr_cr_rv_revenue', groups='tk_resort.group_tk_resort_revenue')
        cls.agent.write({'tk_is_agent': True, 'tk_commission': 13.0})

    def branch(self, data, key='revenue'):
        return next(b for b in data['branches'] if b['key'] == key)

    def signal(self, data, key):
        return next(s for s in self.branch(data)['signals'] if s['key'] == key)

    def tile(self, data, key):
        return next(tile for tile in data['payload']['tiles'] if tile['key'] == key)

    def make_tonight(self):
        self.here = self.in_house(unit=self.room_1, nights=2)
        self.coming = self.book(start=0, nights=2, unit=self.room_2)
        self.env['tk.resort.unit.block'].create({'unit_id': self.room_3.id, 'kind': 'out_of_order', 'reason': 'Leak',
                                                 'date_from': self.today, 'date_to': self.day(1)})

    # ------------------------------------------------------------------ the month

    def test_month_tiles_and_the_overview_agree(self):
        self.make_tonight()
        stay, line = self.here, self.here.line_ids
        stay.agent_id = self.agent
        self.assertEqual(stay.commission_percent, 13.0)
        product = self.type_room._tk_product()
        stay._tk_post('room', product, 'Night 5', 400, night_date=date(2027, 3, 5), line=line)
        stay._tk_post('room', product, 'Night 6', 200, night_date=date(2027, 3, 6), line=line)
        stay._tk_post('room', product, 'Night 3 Feb', 300, night_date=date(2027, 2, 3), line=line)
        wrong = stay._tk_post('room', product, 'Posted twice', 999, night_date=date(2027, 3, 7), line=line)
        wrong.action_correct()
        data = console(self.env, 'revenue', self.property)
        self.assertEqual(data['branch'], 'revenue')
        # ADR: 600 over 2 room nights; February: 300 over 1 night, the same nights of last month
        adr = self.tile(data, 'adr')
        self.assertEqual(adr['number'], 300.0)
        self.assertIn('300', adr['value'])
        self.assertEqual(adr['chip']['state'], 'good')
        self.assertIn('+0.0%', adr['chip']['text'])
        self.assertEqual(adr['series'], [400.0, 200.0], "night by night, the corrected posting left out")
        # net ADR: the agent's 13% comes off: (600 − 78) / 2
        net = self.tile(data, 'net')
        self.assertEqual(net['number'], 261.0)
        self.assertEqual(net['chip'], {'state': 'warn', 'text': '13.0% to channels'})
        commission = self.signal(data, 'commission')
        self.assertEqual((commission['value'], commission['text'], commission['state']), (13.0, '13.0%', 'warn'))
        # RevPAR and pace: the Overview's own figures, the same text on both screens
        overview = console(self.env, 'overview', self.property)
        revpar = next(t for t in overview['payload']['tiles'] if t['key'] == 'revpar')
        self.assertEqual(self.tile(data, 'revpar')['value'], revpar['value'])
        self.assertAlmostEqual(revpar['number'], 600 / 50)
        self.assertEqual(len(self.tile(data, 'revpar')['series']), 10, "the 10 nights closed this month")
        pace = next(t for t in overview['payload']['tiles'] if t['key'] == 'pace')
        self.assertEqual(self.tile(data, 'pace')['value'], pace['value'])
        self.assertEqual(self.tile(data, 'pace')['chip'], pace['chip'])
        # the Overview's health card reads this branch's signals
        self.assertIn('revenue', [b['key'] for b in overview['branches']])
        self.assertEqual(self.signal(overview, 'commission')['value'], 13.0)

    def test_a_click_opens_the_records_behind_each_tile(self):
        """ADR, RevPAR and net ADR open the folios of the month's room postings (RevPAR the Overview's own); the pace
        opens the stays on the books for the next 30 nights."""
        self.make_tonight()
        stay, line = self.here, self.here.line_ids
        product = self.type_room._tk_product()
        stay._tk_post('room', product, 'Night 5', 400, night_date=date(2027, 3, 5), line=line)
        self.coming._tk_post('extra', self.minibar, 'Minibar', 30)   # a folio with no room night this month
        data = console(self.env, 'revenue', self.property)
        tiles = {tile['key']: tile for tile in data['payload']['tiles']}
        self.assertTrue(all(tile['open'] for tile in tiles.values() if tile['value'] != '—'),
                        "every tile with a figure opens its records")
        Folio = self.env['tk.resort.folio']
        for key in ('adr', 'revpar', 'net'):
            action = open_spec(self.env, tiles[key]['open'])
            self.assertEqual(action['res_model'], 'tk.resort.folio')
            self.assertEqual(Folio.search(action['domain']), stay.folio_ids, f"{key}: the folio of the postings")
        overview = console(self.env, 'overview', self.property)
        self.assertEqual(tiles['revpar']['open'],
                         next(t for t in overview['payload']['tiles'] if t['key'] == 'revpar')['open'],
                         "the same records as the Overview's RevPAR")
        action = open_spec(self.env, tiles['pace']['open'])
        self.assertEqual((action['res_model'], sorted(tiles['pace']['open']['ids'])),
                         ('tk.resort.reservation', sorted((self.here | self.coming).ids)))
        # nothing behind a figure: nothing to open
        empty = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI'})
        empty.business_date = date(2027, 3, 1)
        self.assertEqual([tile['open'] for tile in console(self.env, 'revenue', empty)['payload']['tiles']],
                         [False] * 4)

    def test_pace_night_by_night_and_its_rows(self):
        self.make_tonight()
        Snapshot = self.env['tk.resort.kpi.snapshot']
        for offset in range(30):  # last year, as many days before: 4 of 5 units the first 5 nights, then none
            night = self.day(offset) - timedelta(days=364)
            lead = _nearest_lead(offset)
            Snapshot.create({'property_id': self.property.id, 'unit_type_id': self.type_room.id, 'lead': lead,
                             'stay_date': night, 'captured_on': night - timedelta(days=lead),
                             'sold': 4 if offset < 5 else 0, 'capacity': 5})
        self.env['tk.resort.forecast'].create({'property_id': self.property.id, 'date': self.day(20),
                                               'occupancy': 96.0})
        overview_pace = TkResortControlRoomOverview._tk_cr_pace
        calls = []

        def counted(model, prop, ctx):
            calls.append(prop.id)
            return overview_pace(model, prop, ctx)
        with patch.object(TkResortControlRoomOverview, '_tk_cr_pace', counted):
            overview = console(self.env, 'overview', self.property)
        self.assertEqual(len(calls), 1, "the Overview's tile and this branch's signal share one pace")
        # now: 4 nights sold of 149 for sale (3%); last year 20 of 150 (13%): 10 points behind
        signal = self.signal(overview, 'pace')
        self.assertEqual((signal['value'], signal['text'], signal['state']), (-10, '−10 pts', 'bad'))
        tile = next(t for t in overview['payload']['tiles'] if t['key'] == 'pace')
        self.assertTrue(tile['chip']['text'].endswith(signal['text']), "the same gap on the Overview")
        data = console(self.env, 'revenue', self.property)
        pace = data['payload']['pace']
        self.assertEqual((pace['books'][0], pace['last_year'][0]), (50.0, 80.0))
        self.assertEqual((pace['books'][10], pace['last_year'][10]), (0.0, 0.0))
        self.assertEqual(pace['forecast'][20], 96.0)
        self.assertEqual((pace['colors'][0], pace['colors'][10], pace['colors'][20]), ('coralSoft', 'lilac', 'amber'))
        self.assertEqual(pace['insight']['state'], 'bad')
        self.assertIn('**5 of the 30 nights**', pace['insight']['text'])
        self.assertIn('1 night is forecast above 95%', pace['insight']['text'])
        # a night of the chart opens its stays: one open per night, none for a night with nothing on the books
        self.assertEqual(len(pace['opens']), len(pace['labels']))
        self.assertEqual(sorted(pace['opens'][0]['ids']), sorted((self.here | self.coming).ids))
        self.assertEqual(pace['opens'][0]['name'], 'Stays on Thu 11 Mar')
        self.assertFalse(pace['opens'][10])
        action = open_spec(self.env, pace['opens'][1])
        self.assertEqual(self.env['tk.resort.reservation'].search(action['domain']), self.here | self.coming)
        # one row: the five nights behind, opening the forecast of those nights
        rows = [row for row in data['queue'] if row['title'].startswith('Pace behind')]
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row['sev'], row['kind'], row['clock'], row['impact']),
                         ('warn', 'channels', 'tonight', '−80 pts'))
        self.assertIn('11–15 Mar', row['title'])
        self.assertEqual(row['open']['xmlid'], 'tk_resort.tk_resort_forecast_action')
        self.assertIn(['date', '<=', '2027-03-15'], [list(term) for term in row['open']['domain']])
        action = open_spec(self.env, row['open'])
        self.assertEqual(action['res_model'], 'tk.resort.forecast')

    def test_rate_coverage_and_its_gaps(self):
        # Room: a stop-sell on 2 nights; Villa: a night priced 0 (no price); the villa's keys are not counted
        Restriction = self.env['tk.resort.restriction']
        for offset in (2, 3):
            Restriction.create({'property_id': self.property.id, 'unit_type_id': self.type_room.id,
                                'date': self.day(offset), 'stop_sell': True})
        self.env['tk.resort.rate'].create({'rate_plan_id': self.bar.id, 'unit_type_id': self.type_villa.id,
                                           'date': self.day(5), 'price': 0.0})
        data = console(self.env, 'revenue', self.property)
        signal = self.signal(data, 'rate_cov')
        self.assertEqual((signal['value'], signal['text'], signal['state']), (98.3, '98.3%', 'good'),
                         "177 of 180 unit-type nights (Room and Villa, 90 nights)")
        gaps = data['payload']['trust']['gaps']
        self.assertEqual([gap['kind'] for gap in gaps], ['stop', 'price'])
        self.assertEqual(gaps[0]['text'], '**Room** · stop-sell on 2 nights, 13–14 Mar')
        self.assertEqual(gaps[1]['text'], '**Villa** · no price on 1 night, Tue 16 Mar')
        self.assertEqual(gaps[1]['open']['xmlid'], 'tk_resort.tk_resort_rate_grid_action')
        # the night with no price is coming soon: a row; the stop-sell (a choice) is not
        rows = [row for row in data['queue'] if 'no price' in row['title']]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['title'], rows[0]['sev'], rows[0]['clock']), ('Villa · no price', 'bad', 'in 5 days'))
        self.assertEqual(rows[0]['open']['xmlid'], 'tk_resort.tk_resort_rate_grid_action')
        # a whole stop-sell of the property (every unit type) on one night
        Restriction.create({'property_id': self.property.id, 'date': self.day(40), 'stop_sell': True})
        signal = self.signal(console(self.env, 'revenue', self.property), 'rate_cov')
        self.assertEqual((signal['value'], signal['state']), (97.2, 'warn'), "175 of 180")

    def test_forecast_error_from_the_nightly_backtest(self):
        self.env['tk.resort.kpi.snapshot']._tk_demo_history(self.property, days=60, seed=3)
        Forecast = self.env['tk.resort.forecast']
        result = Forecast._tk_accuracy(self.property)
        self.assertEqual(result['14'], Forecast._tk_backtest(self.property, self.day(-28), self.day(-1), lead=14),
                         "one history read, the same backtest")
        self.assertEqual(self.property.tk_forecast_accuracy['on'], '2027-03-11')
        data = console(self.env, 'revenue', self.property)
        expected = result['14']['error']
        self.assertEqual(self.signal(data, 'forecast_err')['value'], round(expected, 1))
        # an error over the limits: watch at 14 days, act now at 30
        self.property.tk_forecast_accuracy = {'7': {'nights': 28, 'error': 5.0, 'bias': 1.0},
                                              '14': {'nights': 28, 'error': 9.5, 'bias': 2.0},
                                              '30': {'nights': 28, 'error': 13.0, 'bias': -3.0}, 'on': '2027-03-11'}
        data = console(self.env, 'revenue', self.property)
        signal = self.signal(data, 'forecast_err')
        self.assertEqual((signal['value'], signal['text'], signal['state']), (9.5, '9.5%', 'warn'))
        trust = data['payload']['trust']
        self.assertEqual([row['chip']['state'] for row in trust['rows']], ['good', 'warn', 'bad'])
        self.assertEqual(trust['rows'][0]['tick'], 40.0, "the limit of 8 on a scale of 20")
        self.assertEqual(trust['insight']['state'], 'warn')
        self.assertIn('**9.5%**', trust['insight']['text'])
        self.assertEqual(trust['measured'], 'Measured on 11 Mar')
        # a lead opens the forecast it speaks of: the whole property's, from tonight to that many days ahead
        Forecast._tk_refresh(self.property, days=40)
        action = open_spec(self.env, trust['rows'][1]['open'])
        self.assertEqual((action['res_model'], action['name']), ('tk.resort.forecast', 'Forecast, the next 14 days'))
        found = Forecast.search(action['domain'])
        self.assertEqual(sorted(found.mapped('date')), [self.day(offset) for offset in range(15)])
        self.assertFalse(found.unit_type_id, "the whole property")
        # the nightly run keeps it
        with patch.object(type(Forecast), '_tk_accuracy', autospec=True) as accuracy:
            Forecast._tk_nightly(self.property)
        accuracy.assert_called_once()

    # ------------------------------------------------------------------ channels and cancellations

    def test_what_each_channel_leaves_us(self):
        sold = self.book(start=0, nights=4, unit=self.room_1, agent_id=self.agent.id)
        direct = self.book(start=0, nights=2, unit=self.villa)
        self.assertEqual(sold.commission_percent, 13.0)
        self.property.business_date = self.day(10)  # the stays are in the last 30 nights
        channels = console(self.env, 'revenue', self.property)['payload']['channels']
        agent, own = channels['rows']
        self.assertEqual(agent['name'], 'Coral Tours')
        self.assertTrue(agent['paid'])
        self.assertFalse(own['paid'])
        self.assertIn('of', agent['meta'])
        self.assertIn('67%', agent['meta'], "4 of the 6 nights")
        self.assertLess(agent['to'], agent['from'], "what we keep sits left of the ADR paid")
        self.assertEqual(own['from'], own['to'])
        self.assertEqual(channels['insight']['state'], 'warn', "the agent keeps 13%")
        self.assertIn('**Coral Tours**', channels['insight']['text'])
        self.assertIn('Direct is 33% of the nights', channels['insight']['text'])
        # each seller opens exactly the stays it counts (one stay: its form)
        self.assertEqual((agent['open']['ids'], own['open']['ids']), (sold.ids, direct.ids))
        action = open_spec(self.env, agent['open'])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.reservation', sold.id))
        self.assertFalse(channels['more_open'], "two sellers: none beyond the five shown")

    def test_cancellations_by_lead_time(self):
        Reservation = self.env['tk.resort.reservation']

        def made(start, days_before, cancel_fee=None, state='confirmed', unit=None):
            stay = self.book(start=start, nights=2, unit=unit or (self.villa if start > 20 else self.room_1),
                             state=state)
            if cancel_fee is not None:
                stay._tk_cancel(fee=cancel_fee)
            self.env.flush_all()
            self.env.cr.execute("UPDATE tk_resort_reservation SET create_date = %s WHERE id = %s",
                                [datetime.combine(self.day(-days_before), datetime.min.time()) + timedelta(hours=8),
                                 stay.id])
            return stay
        soon = made(2, 0)                # 2 days ahead: 0–3
        ahead = made(10, 0)              # 4–14
        cancelled = made(12, 0, 60.0)    # 4–14, cancelled with a fee
        lost = made(40, 5, 0.0)          # 45 days ahead: 31–60, cancelled for free
        made(45, 10)                     # 31–60
        quotation = made(4, 0, state='draft', unit=self.room_2)
        self.env.invalidate_all()
        cancel = console(self.env, 'revenue', self.property)['payload']['cancel']
        self.assertEqual(cancel['made'], [1, 2, 0, 2, 0], "the quotation is not a booking")
        self.assertEqual(cancel['rates'], [0.0, 50.0, None, 50.0, None])
        self.assertEqual(cancel['labels'][4], '60+ days')
        self.assertEqual(cancel['insight']['state'], 'bad', "2 of 5 cancelled: 40%")
        text = cancel['insight']['text']
        self.assertIn('**4–14 days** ahead cancel most (50%)', text)
        self.assertIn('Overall 40.0% cancelled', text)
        fee = round(100 * 60.0 / sum((cancelled | lost).mapped('amount_room')))
        self.assertIn(f'Fees recover {fee}%', text)
        action = open_spec(self.env, cancel['open'])
        self.assertEqual(Reservation.search(action['domain']), cancelled | lost)
        self.assertEqual(sorted(cancel['open']['ids']), sorted((cancelled | lost).ids))
        self.assertTrue(quotation)
        # each lead time opens its bookings: as many as its bar counts; an empty one, nothing
        self.assertEqual([len(spec['ids']) if spec else 0 for spec in cancel['opens']], cancel['made'])
        self.assertEqual(sorted(cancel['opens'][1]['ids']), sorted((ahead | cancelled).ids))
        self.assertEqual(cancel['opens'][1]['name'], f"Booked {cancel['labels'][1]} ahead, last 90 days")
        self.assertFalse(cancel['opens'][2])
        action = open_spec(self.env, cancel['opens'][0])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.reservation', soon.id))

    # ------------------------------------------------------------------ empty, roles

    def test_empty_states(self):
        prop = self.env['tk.resort.property'].create({'name': 'Empty Isle', 'code': 'EMI'})
        prop.business_date = date(2027, 3, 1)
        data = console(self.env, 'revenue', prop)
        payload = data['payload']
        self.assertEqual([tile['value'] for tile in payload['tiles']], ['—'] * 4)
        self.assertIn("tonight's audit", self.tile(data, 'adr')['sub'])
        self.assertTrue(payload['pace']['empty'])
        self.assertTrue(payload['channels']['empty'])
        self.assertTrue(payload['cancel']['empty'])
        self.assertTrue(payload['trust']['empty_errors'])
        self.assertEqual(payload['trust']['gaps'], [])
        branch = self.branch(data)
        self.assertEqual({s['state'] for s in branch['signals']}, {'none'}, "no data yet: out of the health")
        self.assertEqual((branch['state'], branch['badge']), ('none', 0))
        self.assertEqual(data['queue'], [])

    def test_who_sees_it(self):
        self.make_tonight()

        def keys(user):
            return [b['key'] for b in console(self.env(user=user), prop=self.property)['branches']]
        self.assertNotIn('revenue', keys(self.user_front_desk))
        self.assertNotIn('revenue', keys(self.user_housekeeping))
        self.assertIn('revenue', keys(self.user_revenue))
        self.assertIn('revenue', keys(self.user_manager))
        data = console(self.env(user=self.user_revenue), 'revenue', self.property)
        self.assertEqual(data['branch'], 'revenue')
        self.assertEqual(data['actions'][0]['xmlid'], 'tk_resort.tk_resort_rate_grid_action')
        self.assertLessEqual({a['xmlid'] for a in data['actions']}, {
            'tk_resort.tk_resort_rate_grid_action', 'tk_resort.tk_resort_forecast_action',
            'tk_resort.tk_resort_channel_action', 'tk_resort.tk_resort_rate_plan_action'})
        self.assertEqual(console(self.env(user=self.user_front_desk), 'revenue', self.property)['branch'], 'overview')
        book = console(self.env, 'numbers', self.property)['book']
        self.assertTrue({'adr', 'netadr', 'pace_ahead', 'channels', 'cancel', 'forecast_err', 'rate_cov'}
                        <= {entry['key'] for entry in book if entry['branch'] == 'revenue'})
        # in plain words: no model or field names
        for entry in [entry for entry in book if entry['branch'] == 'revenue']:
            for text in (entry['name'], entry['formula'], entry['source'], entry['opens']):
                self.assertTrue(text, entry['key'])
                self.assertNotRegex(text, r'`|tk\.resort|res\.partner|_id\b|_percent|price_subtotal|night_date',
                                    entry['key'])


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomRevenueUi(ControlRoomUiCase):
    """The Revenue branch in a browser: a night of Console Cove coming with no price (a row and a gap), a stop-sell."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        day = cls.prop.business_date
        cls.env['tk.resort.rate'].create({'rate_plan_id': cls.plan.id, 'unit_type_id': cls.room_type.id,
                                          'date': day + timedelta(days=3), 'price': 0.0})
        cls.env['tk.resort.restriction'].create({'property_id': cls.prop.id, 'date': day + timedelta(days=9),
                                                 'stop_sell': True})

    def test_revenue_accessibility(self):
        self.audit_console('revenue', 'light', ready="!!document.querySelector('.o_tk_cr .cr-revenue-pace')")

    def test_revenue_dark_accessibility(self):
        self.audit_console('revenue', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-revenue-pace')")

    def test_revenue_rows_open_odoo(self):
        """The row of the night with no price, and the gap's "Fix", open Rates & Availability."""
        click = """
(async () => {
    const wait = async (selector) => {
        for (let i = 0; i < 100; i++) {
            const el = document.querySelector(selector);
            if (el) { return el; }
            await new Promise((resolve) => setTimeout(resolve, 100));
        }
        throw new Error(`not found: ${selector}`);
    };
    %s
    await wait('.o_tk_rate_grid');
    console.log('test successful');
})();
"""
        row = """const row = [...document.querySelectorAll('.o_tk_cr .cr-q-row')]
        .find((el) => el.textContent.includes('no price'));
    if (!row) { throw new Error('no row for the night with no price'); }
    row.querySelector('.cr-go').click();"""
        fix = "(await wait('.o_tk_cr .cr-revenue-fix')).click();"
        for step in (row, fix):
            self.browser_js('/odoo/action-tk_resort.tk_resort_control_room_action?branch=revenue', click % step,
                            ready="!!document.querySelector('.o_tk_cr .cr-revenue-pace')", login='admin', timeout=90)

    def test_revenue_figures_open_their_records(self):
        """The pace tile, then tonight's bar of the pace chart, open the stays behind them (the one in house and the
        VIP arriving): a list of bookings."""
        click = """
(async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const wait = async (find) => {
        for (let i = 0; i < 100; i++) {
            const found = find();
            if (found) { return found; }
            await sleep(100);
        }
        throw new Error(`not found: ${find}`);
    };
    %s
    await wait(() => document.querySelector('.o_list_view .o_data_row'));
    const rows = document.querySelectorAll('.o_list_view .o_data_row').length;
    if (rows !== 2) { throw new Error(`${rows} stays opened, 2 expected`); }
    console.log('test successful');
})();
"""
        tile = """const tile = await wait(() => [...document.querySelectorAll('.o_tk_cr .cr-revenue-tile')]
        .find((el) => el.textContent.includes('Pace')));
    tile.querySelector('.cr-hit').click();"""
        night = """const canvas = await wait(() => document.querySelector('.o_tk_cr .cr-revenue-pace canvas'));
    const chart = await wait(() => window.Chart && window.Chart.getChart(canvas));
    await sleep(500);
    const bar = chart.getDatasetMeta(0).data[0], rect = canvas.getBoundingClientRect(), area = chart.chartArea;
    canvas.dispatchEvent(new MouseEvent('click', { bubbles: true, clientX: rect.left + bar.x,
                                                   clientY: rect.top + (area.top + area.bottom) / 2 }));"""
        for step in (tile, night):
            self.browser_js('/odoo/action-tk_resort.tk_resort_control_room_action?branch=revenue', click % step,
                            ready="!!document.querySelector('.o_tk_cr .cr-revenue-pace')", login='admin', timeout=90)
