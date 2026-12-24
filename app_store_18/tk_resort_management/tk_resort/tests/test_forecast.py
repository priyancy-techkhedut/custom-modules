# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import time
from datetime import date, timedelta

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'tk_resort')
class TestForecast(TransactionCase):
    """Forecast Bay: 40 garden rooms and 10 villas, two years of history (Phase 8 exit: forecasts tested on two
    years of history)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Forecast Bay', 'code': 'FCB'})
        cls.prop.business_date = date(2026, 10, 12)
        Type = cls.env['tk.resort.unit.type']
        cls.garden = Type.create({'name': 'Garden', 'code': 'FGD', 'property_id': cls.prop.id})
        cls.villa = Type.create({'name': 'Villa', 'code': 'FVL', 'property_id': cls.prop.id, 'max_adults': 4,
                                 'max_occupancy': 4})
        Unit = cls.env['tk.resort.unit']
        Unit.create([{'name': f'FG-{i}', 'unit_type_id': cls.garden.id} for i in range(40)])
        Unit.create([{'name': f'FV-{i}', 'unit_type_id': cls.villa.id} for i in range(10)])
        cls.plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Bay Rate', 'code': 'FBR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.garden.id, 'price': 120}),
                          (0, 0, {'unit_type_id': cls.villa.id, 'price': 400})]})
        cls.guest = cls.env['res.partner'].create({'name': 'Forecast Guest'})
        cls.Snapshot = cls.env['tk.resort.kpi.snapshot']
        cls.Forecast = cls.env['tk.resort.forecast']
        cls.rows = cls.Snapshot._tk_demo_history(cls.prop, days=730, seed=11)

    def day(self, offset):
        return self.prop.business_date + timedelta(days=offset)

    def book(self, unit_type, start, nights, count=1):
        for _index in range(count):
            reservation = self.env['tk.resort.reservation'].create({
                'property_id': self.prop.id, 'partner_id': self.guest.id, 'rate_plan_id': self.plan.id,
                'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'rate_plan_id': self.plan.id,
                                     'date_from': self.day(start), 'date_to': self.day(start + nights), 'adults': 2})]})
            reservation.action_confirm()

    def test_backtest_on_two_years_of_history(self):
        self.assertEqual(self.rows, 2 * 730 * 17)
        month = self.Forecast._tk_backtest(self.prop, self.day(-120), self.day(-1), lead=30)
        self.assertEqual(month['nights'], 120)
        self.assertLess(month['error'], 6.0, "within 6 points of occupancy, 30 days ahead")
        self.assertLess(abs(month['bias']), 3.0, "neither optimistic nor pessimistic")
        week = self.Forecast._tk_backtest(self.prop, self.day(-120), self.day(-1), lead=7)
        quarter = self.Forecast._tk_backtest(self.prop, self.day(-120), self.day(-1), lead=90)
        self.assertLessEqual(week['error'], quarter['error'] + 0.5, "closer to the night, better")

    def test_the_books_come_first(self):
        self.book(self.villa, 20, 3, count=9)
        self.Forecast._tk_refresh(self.prop, days=60)
        night = self.Forecast.search([('property_id', '=', self.prop.id), ('unit_type_id', '=', self.villa.id),
                                      ('date', '=', self.day(21))])
        self.assertEqual((night.on_books, night.capacity), (9, 10))
        self.assertIn(night.forecast, (9, 10), "never below the books, never above what is for sale")
        self.assertGreater(night.adr, 0)
        total = self.Forecast.search([('property_id', '=', self.prop.id), ('unit_type_id', '=', False),
                                      ('date', '=', self.day(21))])
        self.assertEqual(total.capacity, 50)
        self.assertEqual(total.forecast, sum(self.Forecast.search([
            ('property_id', '=', self.prop.id), ('unit_type_id', '!=', False), ('date', '=', self.day(21))]).mapped('forecast')))
        self.assertEqual(night.confidence, 'high', "two years of comparable nights")

    def test_holidays_lift_the_forecast(self):
        # a local festival every year on the same weekday: it filled the resort; this year's is coming
        Holiday = self.env['tk.resort.holiday']
        festival = self.day(35)
        for years in (1, 2):
            past = festival - timedelta(days=364 * years)
            Holiday.create({'name': 'Lagoon Festival', 'date': past, 'property_id': self.prop.id})
            for row in self.Snapshot.search([('property_id', '=', self.prop.id), ('stay_date', '=', past),
                                             ('lead', '=', 0)]):
                row.sold = row.capacity  # the festival filled the resort
        before = self.Forecast._tk_compute(self.prop, self.prop.business_date, [festival])
        Holiday.create({'name': 'Lagoon Festival', 'date': festival, 'property_id': self.prop.id})
        after = self.Forecast._tk_compute(self.prop, self.prop.business_date, [festival])
        self.assertIn('Lagoon Festival', after[0]['holiday'])
        self.assertGreater(sum(r['forecast'] for r in after), sum(r['forecast'] for r in before),
                           "without this year's festival the full nights of the past are discounted")

    def test_photographing_the_books(self):
        self.book(self.garden, 5, 2, count=3)
        self.Snapshot._tk_capture(self.prop)
        self.Snapshot._tk_capture(self.prop)
        rows = self.Snapshot.search([('property_id', '=', self.prop.id), ('captured_on', '=', self.prop.business_date)])
        self.assertEqual(len(rows), 2 * 17, "one row per type and lead, taken twice: still one")
        five = rows.filtered(lambda r: r.lead == 5 and r.unit_type_id == self.garden)
        self.assertEqual((five.sold, five.capacity), (3, 40))
        self.assertAlmostEqual(five.revenue, 3 * 120)

    def test_a_year_ahead_in_time(self):
        started = time.monotonic()
        self.Forecast._tk_refresh(self.prop, days=365)
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, 10, "budget: 365 days in under 10 s")
        self.assertEqual(self.Forecast.search_count([('property_id', '=', self.prop.id)]), 365 * 3)


@tagged('post_install', '-at_install', 'tk_resort')
class TestHolidays(TransactionCase):

    def test_the_calendar(self):
        prop = self.env['tk.resort.property'].create({'name': 'Holiday Bay', 'code': 'HLB'})
        prop.country_id = self.env.ref('base.fr')
        prop.tk_holiday_country_ids = self.env.ref('base.fr') | self.env.ref('base.de')
        Holiday = self.env['tk.resort.holiday']
        found = Holiday._tk_for_property(prop, date(2027, 1, 1), date(2027, 12, 31))
        self.assertIn(date(2027, 1, 1), found)
        self.assertTrue(any('(DE)' in name for name in found[date(2027, 10, 3)]), "German Unity Day, a source market")
        count = Holiday.search_count([('country_id', 'in', prop.tk_holiday_country_ids.ids)])
        Holiday._tk_for_property(prop, date(2027, 1, 1), date(2027, 12, 31))
        self.assertEqual(Holiday.search_count([('country_id', 'in', prop.tk_holiday_country_ids.ids)]), count,
                         "loaded once")
        Holiday.search([('date', '=', date(2027, 10, 3)), ('country_id', '=', self.env.ref('base.de').id)]).active = False
        self.assertNotIn(date(2027, 10, 3), Holiday._tk_for_property(prop, date(2027, 10, 1), date(2027, 10, 5)))
        Holiday.create({'name': 'Regatta', 'date': date(2027, 6, 12), 'property_id': prop.id})
        self.assertEqual(Holiday._tk_for_property(prop, date(2027, 6, 12), date(2027, 6, 12)),
                         {date(2027, 6, 12): ['Regatta']})


@tagged('post_install', '-at_install', 'tk_resort')
class TestRateAdvisor(TransactionCase):
    """The advisor reads the stored forecast: each case writes the forecast it needs."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Advice Cove', 'code': 'ADC'})
        cls.prop.business_date = date(2026, 10, 12)
        cls.cabin = cls.env['tk.resort.unit.type'].create({'name': 'Cabin', 'code': 'ACB', 'property_id': cls.prop.id})
        cls.env['tk.resort.unit'].create([{'name': f'AC-{i}', 'unit_type_id': cls.cabin.id} for i in range(20)])
        cls.plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Cove Rate', 'code': 'ACR', 'property_id': cls.prop.id, 'rounding': 1.0,
            'price_ids': [(0, 0, {'unit_type_id': cls.cabin.id, 'price': 100, 'extra_adult_price': 20})]})
        cls.member = cls.env['tk.resort.rate.plan'].create({
            'name': 'Members', 'code': 'ACM', 'property_id': cls.prop.id, 'plan_type': 'derived',
            'parent_id': cls.plan.id, 'adjustment_type': 'percent', 'adjustment_value': -10})
        cls.Advice = cls.env['tk.resort.rate.advice']

    def night(self, lead, occupancy, booked, confidence='high', holiday=False):
        day = self.prop.business_date + timedelta(days=lead)
        self.env['tk.resort.forecast'].search([('property_id', '=', self.prop.id), ('date', '=', day)]).unlink()
        self.env['tk.resort.forecast'].create({
            'property_id': self.prop.id, 'unit_type_id': self.cabin.id, 'date': day, 'lead': lead, 'capacity': 20,
            'on_books': round(booked * 20 / 100), 'forecast': round(occupancy * 20 / 100), 'occupancy': occupancy,
            'otb_occupancy': booked, 'confidence': confidence, 'holiday': holiday})
        return day

    def advise(self, day):
        self.Advice._tk_advise(self.prop)
        return self.Advice.search([('property_id', '=', self.prop.id), ('date', '=', day), ('state', '=', 'new')])

    def test_full_nights_cost_more(self):
        day = self.night(30, occupancy=95, booked=88, holiday='Harvest Moon')
        advice = self.advise(day)
        # 10 points above 85: +15%, +5% as the target is already booked = 120; one step at most: 115
        self.assertEqual((advice.price, advice.suggested, advice.change), (100, 115, 15.0))
        self.assertIn('88% already booked', advice.reason)
        self.assertIn('Harvest Moon', advice.reason)
        advice.action_apply()
        self.assertEqual(self.plan._tk_prices(self.cabin, [day])[day][0], 115)
        self.assertEqual(self.member._tk_prices(self.cabin, [day])[day][0], 103.5, "the derived plan follows (-10%)")
        second = self.advise(day)
        self.assertEqual(second.suggested, 120, "the same demand: the rest of the way, then no more")
        second.action_apply()
        self.assertFalse(self.advise(day), "the price is right: nothing to advise")

    def test_empty_nights_close_in_cost_less(self):
        day = self.night(10, occupancy=40, booked=20)
        advice = self.advise(day)
        # 45 points under 85, 25 beyond the slack: -25%; one step: -15%
        self.assertEqual((advice.suggested, advice.change), (85, -15.0))
        far = self.night(60, occupancy=40, booked=5)
        self.assertFalse(self.advise(far), "far from the night, no discount")
        self.cabin.tk_rate_floor = 90
        self.assertEqual(self.advise(day).suggested, 90, "never under the floor")

    def test_quiet_middle_and_low_confidence(self):
        self.assertFalse(self.advise(self.night(20, occupancy=75, booked=40)), "within the slack: hold")
        advice = self.advise(self.night(20, occupancy=95, booked=50, confidence='low'))
        self.assertEqual(advice.suggested, 108, "half the move when the forecast has little history (+7.5%)")
        self.assertFalse(self.advise(self.night(5, occupancy=10, booked=10, confidence='low')),
                         "no history: the books alone never lower a price")
        self.assertIn('5 days to go', self.advise(self.night(5, occupancy=10, booked=10)).reason)

    def test_dismissed_and_autopilot(self):
        day = self.night(30, occupancy=95, booked=88)
        self.advise(day).action_dismiss()
        self.assertFalse(self.advise(day), "a dismissed advice is not given again")
        other = self.night(31, occupancy=95, booked=88)
        self.prop.tk_advice_auto = True
        self.Advice._tk_advise_and_apply(self.prop)
        self.assertEqual(self.plan._tk_prices(self.cabin, [other])[other][0], 115)
        self.assertEqual(self.plan._tk_prices(self.cabin, [day])[day][0], 100, "dismissed: left alone")

    def test_only_revenue_managers_apply(self):
        day = self.night(30, occupancy=95, booked=88)
        advice = self.advise(day)
        clerk = self.env['res.users'].create({
            'name': 'Advice Clerk', 'login': 'advice_clerk',
            'groups_id': [(6, 0, [self.env.ref('tk_resort.group_tk_resort_revenue').id])]})
        advice.with_user(clerk).action_apply()
        self.assertEqual(advice.state, 'applied')
        self.assertEqual(advice.decided_by, clerk)
        frontdesk = self.env['res.users'].create({
            'name': 'Advice Desk', 'login': 'advice_desk',
            'groups_id': [(6, 0, [self.env.ref('tk_resort.group_tk_resort_user').id])]})
        with self.assertRaises(UserError):
            self.advise(self.night(31, occupancy=95, booked=88)).with_user(frontdesk).action_apply()
