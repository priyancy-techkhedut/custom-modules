# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""CalendarIndex: working-time arithmetic, pure Python (no database)."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from odoo.tests import BaseCase, tagged

from ..models.engine.calendar import HOUR, CalendarError, CalendarIndex, ElapsedCalendar


def utc(text):
    return int(datetime.strptime(text, '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp())


def show(moment, zone=timezone.utc):
    return datetime.fromtimestamp(moment, zone).strftime('%Y-%m-%d %H:%M')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestCalendarIndex(BaseCase):

    def setUp(self):
        super().setUp()
        # Mon-Fri 08-12 / 13-17, UTC; Wednesday 7 Oct 2026 is a holiday
        self.calendar = CalendarIndex.from_weekly([0, 1, 2, 3, 4], [(8, 12), (13, 17)], holidays=['2026-10-07'])

    def test_finish_and_start_semantics(self):
        cal = self.calendar
        self.assertEqual(show(cal.add_working(utc('2026-10-05 08:00'), 8 * HOUR)), '2026-10-05 17:00')
        self.assertEqual(show(cal.sub_working(utc('2026-10-06 17:00'), 8 * HOUR)), '2026-10-06 08:00')
        self.assertEqual(show(cal.add_working(utc('2026-10-05 08:00'), 4 * HOUR)), '2026-10-05 12:00')
        self.assertEqual(show(cal.sub_working(utc('2026-10-05 17:00'), 4 * HOUR)), '2026-10-05 13:00')

    def test_snapping(self):
        cal = self.calendar
        self.assertEqual(show(cal.snap_forward(utc('2026-10-05 17:00'))), '2026-10-06 08:00')
        self.assertEqual(show(cal.snap_forward(utc('2026-10-05 12:30'))), '2026-10-05 13:00')
        self.assertEqual(show(cal.snap_forward(utc('2026-10-05 10:00'))), '2026-10-05 10:00')
        self.assertEqual(show(cal.snap_backward(utc('2026-10-06 08:00'))), '2026-10-05 17:00')
        self.assertEqual(show(cal.snap_backward(utc('2026-10-05 17:00'))), '2026-10-05 17:00')
        self.assertEqual(show(cal.snap_forward(utc('2026-10-09 18:00'))), '2026-10-12 08:00', "over the weekend")
        self.assertEqual(show(cal.snap_instant(utc('2026-10-05 17:00'))), '2026-10-05 17:00')
        self.assertEqual(show(cal.snap_instant(utc('2026-10-05 20:00'))), '2026-10-06 08:00')

    def test_holiday_and_weekend(self):
        cal = self.calendar
        # 24 h from Monday: Mon, Tue, (Wed off), Thu
        self.assertEqual(show(cal.add_working(utc('2026-10-05 08:00'), 24 * HOUR)), '2026-10-08 17:00')
        self.assertEqual(cal.working_between(utc('2026-10-05 08:00'), utc('2026-10-12 08:00')), 32 * HOUR)
        self.assertEqual(cal.working_between(utc('2026-10-12 08:00'), utc('2026-10-05 08:00')), -32 * HOUR)
        self.assertFalse(cal.is_working(utc('2026-10-07 10:00')))

    def test_lazy_horizon(self):
        """Questions far outside the loaded horizon extend it, both ways."""
        cal = self.calendar
        self.assertEqual(show(cal.add_working(utc('2029-06-04 08:00'), 8 * HOUR)), '2029-06-04 17:00')
        self.assertEqual(show(cal.sub_working(utc('2023-06-05 17:00'), 8 * HOUR)), '2023-06-05 08:00')
        self.assertEqual(show(cal.add_working(utc('2026-10-05 08:00'), 8 * HOUR)), '2026-10-05 17:00')

    def test_daylight_saving_time(self):
        """London goes back to GMT on 25 Oct 2026: work stays 09-17 local time."""
        zone = ZoneInfo('Europe/London')
        cal = CalendarIndex.from_weekly([0, 1, 2, 3, 4], [(9, 17)], tz='Europe/London')
        start = int(datetime(2026, 10, 22, 9, 0, tzinfo=zone).timestamp())
        finish = cal.add_working(start, 24 * HOUR)
        self.assertEqual(show(finish, zone), '2026-10-26 17:00')
        self.assertEqual(finish - start, (4 * 24 + 8) * HOUR + HOUR, "the night of the change is one hour longer")
        self.assertEqual(cal.working_between(start, finish), 24 * HOUR)

    def test_no_working_time_is_refused(self):
        cal = CalendarIndex.from_weekly([], [(8, 17)])
        with self.assertRaises(CalendarError):
            cal.add_working(utc('2026-10-05 08:00'), HOUR)

    def test_elapsed_calendar(self):
        cal = ElapsedCalendar()
        moment = utc('2026-10-10 22:00')  # a Saturday night is working time on a 24 h calendar
        self.assertEqual(cal.add_working(moment, 5 * HOUR), moment + 5 * HOUR)
        self.assertEqual(cal.snap_forward(moment), moment)
        self.assertEqual(cal.hours_per_day, 24.0)
