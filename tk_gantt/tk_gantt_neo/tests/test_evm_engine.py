# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The earned value arithmetic against numbers worked out by hand (no database).

Calendar: Monday to Friday, 8-12 and 13-17 UTC (8 h a day). 5 Oct 2026 is a Monday.
* A: budget 1,000, Mon 08:00 to Fri 17:00 (40 h), 60 % done, cost 700 so far
* B: budget 400, the next Mon 08:00 to Tue 17:00, not started
* C: a milestone worth 100, Wed 17:00, reached, cost 50
"""
from datetime import datetime, timezone

from odoo.tests import BaseCase, tagged

from ..models.engine.calendar import CalendarIndex

from ..models.engine.evm import EvmTask, measure, planned_share, pv_curve


def ts(text):
    return int(datetime.strptime(text, '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp())


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestEvmEngine(BaseCase):

    def setUp(self):
        super().setUp()
        self.calendar = CalendarIndex.from_weekly([0, 1, 2, 3, 4], [(8, 12), (13, 17)], tz='UTC', key='main')
        self.a = EvmTask(1, ts('2026-10-05 08:00'), ts('2026-10-09 17:00'), 1000.0, 60.0, 700.0, self.calendar)
        self.b = EvmTask(2, ts('2026-10-12 08:00'), ts('2026-10-13 17:00'), 400.0, 0.0, 0.0, self.calendar)
        self.c = EvmTask(3, ts('2026-10-07 17:00'), ts('2026-10-07 17:00'), 100.0, 100.0, 50.0, self.calendar)

    def test_planned_share_follows_working_time(self):
        cases = [
            ('2026-10-05 08:00', 0.0),    # not started yet
            ('2026-10-07 17:00', 0.6),    # 24 h of 40
            ('2026-10-07 12:30', 0.5),    # lunch: 20 h, as at noon
            ('2026-10-08 12:00', 0.7),    # 28 h
            ('2026-10-10 12:00', 1.0),    # Saturday: done on Friday
        ]
        for moment, share in cases:
            with self.subTest(moment=moment):
                self.assertAlmostEqual(planned_share(self.a, ts(moment)), share)
        self.assertEqual(planned_share(self.c, ts('2026-10-07 16:59')), 0.0, "a milestone's budget falls on its date")
        self.assertEqual(planned_share(self.c, ts('2026-10-07 17:00')), 1.0)
        elapsed = EvmTask(4, 0, 10 * 86400, 10.0)
        self.assertAlmostEqual(planned_share(elapsed, int(2.5 * 86400)), 0.25, msg="no calendar: elapsed time")
        self.assertEqual(planned_share(EvmTask(5, None, None, 10.0), ts('2026-10-07 17:00')), 0.0)

    def test_the_figures(self):
        result = measure([self.a, self.b, self.c], ts('2026-10-07 17:00'))
        self.assertEqual((result.bac, result.pv, result.ev, result.ac), (1500.0, 700.0, 700.0, 750.0))
        self.assertEqual((result.sv, result.cv), (0.0, -50.0))
        self.assertAlmostEqual(result.spi, 1.0)
        self.assertAlmostEqual(result.cpi, 700 / 750)
        self.assertAlmostEqual(result.eac, 1500 / (700 / 750))       # 1,607.14
        self.assertAlmostEqual(result.etc, 1500 / (700 / 750) - 750)  # 857.14
        self.assertAlmostEqual(result.vac, 1500 - 1500 / (700 / 750))
        self.assertAlmostEqual(result.tcpi, 800 / 750)
        # Thursday noon: A plans 700, the milestone 100; nothing more was done
        result = measure([self.a, self.b, self.c], ts('2026-10-08 12:00'))
        self.assertEqual((result.pv, result.sv), (800.0, -100.0))
        self.assertAlmostEqual(result.spi, 700 / 800)

    def test_no_base_no_index(self):
        result = measure([self.b], ts('2026-10-05 08:00'))
        self.assertEqual((result.spi, result.cpi), (None, None), "nothing planned, nothing spent")
        self.assertEqual(result.eac, 400.0, "without costs, the estimate is the budget")
        spent = measure([EvmTask(1, 0, 10, 100.0, 100.0, 150.0)], 20)
        self.assertIsNone(spent.tcpi, "the budget is spent: no efficiency can save it")

    def test_s_curve_rises_to_the_budget(self):
        moments = [ts('2026-10-%02d 00:00' % day) for day in range(5, 16)]
        curve = pv_curve([self.a, self.b, self.c], moments)
        values = [value for _moment, value in curve]
        self.assertEqual(values, sorted(values))
        self.assertEqual(values[0], 0.0)
        self.assertEqual(values[-1], 1500.0)
