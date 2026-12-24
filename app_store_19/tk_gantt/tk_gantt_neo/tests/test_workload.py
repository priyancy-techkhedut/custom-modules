# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Workload: capacity and demand per person per day (plan 4.5, Phase 5 exit).

Five people, forty tasks, a day and a half-day of time off; the expected hours are worked
out the way a spreadsheet would (8 h a weekday, minus time off; units % x 8 h for every
weekday a task covers) and the server must give the same numbers, to the hour.
"""
import random
from datetime import date, datetime, timedelta, timezone

from odoo.tests import tagged

from ..models.engine.calendar import epoch
from .common import GanttNeoCase

MONDAY = date(2026, 10, 5)
DAYS = [MONDAY + timedelta(days=n) for n in range(19)]          # Mon 5 Oct -> Fri 23 Oct
WORKDAYS = [day for day in DAYS if day.weekday() < 5]


def ts(day, hour):
    return datetime(day.year, day.month, day.day, hour)


def make_plan(env, project, calendar, company):
    """Five people (UTC, 8 h a weekday), a day and a half-day of time off, forty manual tasks
    of whole working days. Returns (people, tasks, plan: [(person, first workday, workdays, units)])."""
    project.write({'date_start': MONDAY, 'date': date(2026, 12, 31)})
    people = env['resource.resource'].create([{
        'name': 'Person %d' % n, 'resource_type': 'user', 'calendar_id': calendar.id, 'tz': 'UTC',
        'company_id': company.id,
    } for n in range(5)])
    # time off: Person 2 all of Wednesday 7 Oct, Person 3 Thursday 8 Oct afternoon
    Leave = env['resource.calendar.leaves']
    Leave.create({'name': 'Day off', 'resource_id': people[2].id, 'calendar_id': calendar.id,
                  'date_from': ts(date(2026, 10, 7), 0), 'date_to': ts(date(2026, 10, 7), 23) + timedelta(minutes=59),
                  'time_type': 'leave', 'company_id': company.id})
    Leave.create({'name': 'Dentist', 'resource_id': people[3].id, 'calendar_id': calendar.id,
                  'date_from': ts(date(2026, 10, 8), 13), 'date_to': ts(date(2026, 10, 8), 17),
                  'time_type': 'leave', 'company_id': company.id})
    rng = random.Random(5)
    plan = []
    values = []
    for n in range(40):
        person = n % 5
        first = rng.randint(0, 10)
        length = rng.randint(1, 4)
        units = rng.choice([100, 100, 50, 25])
        plan.append((person, first, length, units))
        values.append({
            'name': 'Work %d' % n, 'project_id': project.id, 'tk_schedule_mode': 'manual',
            'tk_duration': length, 'tk_start': ts(WORKDAYS[first], 8),
            'tk_end': ts(WORKDAYS[first + length - 1], 17), 'user_ids': [],
        })
    tasks = env['project.task'].create(values)
    env['tk.gantt.assignment'].create([
        {'task_id': task.id, 'resource_id': people[person].id, 'units': units}
        for task, (person, _first, _length, units) in zip(tasks, plan)])
    return people, tasks, plan


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestWorkload(GanttNeoCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.people, cls.tasks, cls.plan = make_plan(cls.env, cls.project, cls.calendar, cls.company)

    def expected(self):
        """The spreadsheet: {person: {day: (capacity h, demand h)}}."""
        table = {}
        for person in range(5):
            for day in DAYS:
                capacity = 8.0 if day.weekday() < 5 else 0.0
                if person == 2 and day == date(2026, 10, 7):
                    capacity = 0.0
                if person == 3 and day == date(2026, 10, 8):
                    capacity = 4.0
                demand = 0.0
                for owner, first, length, units in self.plan:
                    if owner == person and day.weekday() < 5 and WORKDAYS[first] <= day <= WORKDAYS[first + length - 1]:
                        demand += 8.0 * units / 100.0
                table.setdefault(person, {})[day] = (capacity, demand)
        return table

    def workload(self):
        lo = epoch(ts(MONDAY, 0))
        hi = epoch(ts(DAYS[-1] + timedelta(days=1), 0))
        return self.env['tk.gantt.payload']._tk_workload(self.project, lo, hi, tz='UTC')

    def test_reconciles_to_the_hour(self):
        expected = self.expected()
        got = self.workload()
        problems = []
        for person, resource in enumerate(self.people):
            for day in DAYS:
                cell = got[resource.id][day]
                want = expected[person][day]
                if abs(cell['capacity'] - want[0]) > 0.01 or abs(cell['demand'] - want[1]) > 0.01:
                    problems.append('%s %s: expected %s, got %s' % (
                        resource.name, day, want, (round(cell['capacity'], 2), round(cell['demand'], 2))))
        self.assertEqual(problems, [])
        self.assertTrue(any(demand > capacity for days in expected.values() for capacity, demand in days.values()),
                        "the plan over-allocates someone: the test means something")

    def test_tasks_and_other_projects_are_counted(self):
        other = self.env['project.project'].create({'name': 'Elsewhere', 'tk_calendar_id': self.calendar.id})
        outside = self.env['project.task'].create({
            'name': 'Audit', 'project_id': other.id, 'tk_schedule_mode': 'manual', 'tk_duration': 1,
            'tk_start': ts(date(2026, 10, 12), 8), 'tk_end': ts(date(2026, 10, 12), 17), 'user_ids': []})
        self.env['tk.gantt.assignment'].create({'task_id': outside.id, 'resource_id': self.people[0].id, 'units': 50})
        cell = self.workload()[self.people[0].id][date(2026, 10, 12)]
        self.assertAlmostEqual(cell['other'], 4.0)
        self.assertAlmostEqual(cell['demand'], sum(cell['tasks'].values()) + 4.0)
        self.assertTrue(set(cell['tasks']) <= set(self.tasks.ids))

    def test_payload_carries_what_the_browser_needs(self):
        payload = self.env['tk.gantt.payload'].gantt_neo_payload([self.project.id])
        self.assertEqual(payload['resource_columns'], ['id', 'name', 'type', 'user', 'calendar'])
        self.assertEqual({row[0] for row in payload['resources']}, set(self.people.ids))
        self.assertEqual(len(payload['assignments']), 40)
        gaps = payload['resource_times'][self.people[2].id]['gaps']
        day_off = (epoch(ts(date(2026, 10, 7), 8)), epoch(ts(date(2026, 10, 7), 17)))
        self.assertEqual((gaps[0][0], gaps[-1][1]), day_off, "Wednesday's working time, lunch excluded")
        self.assertEqual(payload['resource_times'][self.people[3].id]['gaps'],
                         [[epoch(ts(date(2026, 10, 8), 13)), epoch(ts(date(2026, 10, 8), 17))]])
        self.assertNotIn(self.people[0].id, payload['resource_times'], "no time off: nothing to send")
        self.assertIn(self.calendar.id, payload['calendars'])
