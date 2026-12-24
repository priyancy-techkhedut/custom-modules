# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Resource levelling (plan 5.3), pure Python: who waits, how long, and what cannot be helped."""
from datetime import datetime, timezone

from odoo.tests import BaseCase, tagged

from ..models.engine.calendar import HOUR, CalendarIndex, LocalDays
from ..models.engine.leveller import level
from ..models.engine.types import LinkEdge, ScheduleInput, TaskNode

DAY_HOURS = 8 * HOUR


def at(text):
    """'2026-10-05 08:00' (UTC; 5 Oct 2026 is a Monday) -> epoch."""
    return int(datetime.strptime(text, '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp())


def office(holidays=()):
    return CalendarIndex.from_weekly([0, 1, 2, 3, 4], [(8, 12), (13, 17)], tz='UTC', holidays=holidays, key='main')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestLeveller(BaseCase):

    def setUp(self):
        super().setUp()
        self.calendar = office()
        self.days = LocalDays('UTC')

    def plan(self, tasks, links=(), **settings):
        return ScheduleInput(tasks={task.id: task for task in tasks}, links=list(links),
                             calendars={'main': self.calendar}, project_start=at('2026-10-05 00:00'),
                             project_calendar='main', **settings)

    def task(self, task_id, days, **values):
        return TaskNode(task_id, duration=days * DAY_HOURS, calendar='main', **values)

    def starts(self, outcome):
        return {task_id: datetime.fromtimestamp(result.early_start, timezone.utc).strftime('%a %d %H:%M')
                for task_id, result in outcome.result.tasks.items()}

    def test_one_person_two_tasks_the_longer_goes_first(self):
        data = self.plan([self.task(1, 2), self.task(2, 3)])
        outcome = level(data, {1: [(7, 100)], 2: [(7, 100)]}, {7: office()}, self.days)
        # same float and start: the longer task (2) first, then 1 after it
        self.assertEqual(self.starts(outcome), {1: 'Thu 08 08:00', 2: 'Mon 05 08:00'})
        self.assertEqual(set(outcome.level_starts), {1})
        self.assertEqual(outcome.blocking[1], {7})
        self.assertFalse(outcome.unresolved)

    def test_less_float_goes_first(self):
        # 2 is followed by a long chain (no float), 1 is free: 1 waits even though it is longer
        data = self.plan([self.task(1, 3), self.task(2, 1), self.task(3, 6)], [LinkEdge(1, 2, 3)])
        outcome = level(data, {1: [(7, 100)], 2: [(7, 100)]}, {7: office()}, self.days)
        starts = self.starts(outcome)
        self.assertEqual((starts[2], starts[1], starts[3]), ('Mon 05 08:00', 'Tue 06 08:00', 'Tue 06 08:00'))

    def test_half_time_tasks_share_a_person(self):
        data = self.plan([self.task(1, 2), self.task(2, 2)])
        outcome = level(data, {1: [(7, 50)], 2: [(7, 50)]}, {7: office()}, self.days)
        self.assertFalse(outcome.level_starts, "50 % + 50 % fit in one person's day")

    def test_successors_follow_a_waiting_task(self):
        # 1 (2 d) -> 3 (1 d) and 2 (3 d): no float either way; the longer, 2, goes first
        data = self.plan([self.task(1, 2), self.task(2, 3), self.task(3, 1)], [LinkEdge(1, 1, 3)])
        outcome = level(data, {1: [(7, 100)], 2: [(7, 100)]}, {7: office()}, self.days)
        starts = self.starts(outcome)
        self.assertEqual((starts[2], starts[1], starts[3]), ('Mon 05 08:00', 'Thu 08 08:00', 'Mon 12 08:00'))
        self.assertGreater(outcome.result.project_finish, outcome.reference.project_finish)

    def test_time_off_makes_the_task_wait(self):
        person = office(holidays=['2026-10-06'])  # away on Tuesday
        data = self.plan([self.task(1, 2)])
        outcome = level(data, {1: [(7, 100)]}, {7: person}, self.days, bases={7: office()})
        self.assertEqual(self.starts(outcome)[1], 'Wed 07 08:00', "Monday then Tuesday off: start after it")

    def test_a_day_the_person_never_works_is_not_waited_for(self):
        # the task calendar works Saturdays, the person never does: waiting would last forever
        site = CalendarIndex.from_weekly([0, 1, 2, 3, 4, 5], [(8, 12), (13, 17)], tz='UTC', key='site')
        data = ScheduleInput(tasks={1: TaskNode(1, duration=6 * DAY_HOURS, calendar='site')}, links=[],
                             calendars={'site': site}, project_start=at('2026-10-05 00:00'), project_calendar='site')
        person = office()
        outcome = level(data, {1: [(7, 100)]}, {7: person}, self.days, bases={7: office()})
        self.assertEqual(outcome.unresolved, {1: 'alone'})
        self.assertFalse(outcome.level_starts)

    def test_a_task_too_big_on_its_own_is_reported(self):
        data = self.plan([self.task(1, 2)])
        outcome = level(data, {1: [(7, 200)]}, {7: office()}, self.days)
        self.assertEqual(outcome.unresolved, {1: 'alone'})
        self.assertFalse(outcome.level_starts, "waiting would not help")

    def test_a_constraint_holds_the_task(self):
        # both without float, same start: the longer (1) goes first; 2 must start on Monday (MSO)
        data = self.plan([self.task(1, 2),
                          self.task(2, 1, constraint='mso', constraint_date=at('2026-10-05 08:00'))])
        outcome = level(data, {1: [(7, 100)], 2: [(7, 100)]}, {7: office()}, self.days)
        self.assertEqual(outcome.unresolved, {2: 'constraint'})
        self.assertFalse(outcome.level_starts, "2 goes back to its place, still over-allocated")

    def test_within_float_the_finish_does_not_move(self):
        # 1 and 2 (3 days each) on one person; 2 drives the finish through 3: nobody may push it
        data = self.plan([self.task(1, 3), self.task(2, 3), self.task(3, 1)], [LinkEdge(1, 2, 3)])
        outcome = level(data, {1: [(7, 100)], 2: [(7, 100)]}, {7: office()}, self.days, within_float=True)
        self.assertEqual(outcome.result.project_finish, outcome.reference.project_finish)
        self.assertEqual(outcome.unresolved, {1: 'float'}, "1 has only 1 day of float: it cannot wait 3")

    def test_other_projects_take_their_share(self):
        data = self.plan([self.task(1, 1)])
        busy = [(7, at('2026-10-05 08:00'), at('2026-10-06 17:00'), 100, self.calendar)]
        outcome = level(data, {1: [(7, 100)]}, {7: office()}, self.days, other_load=busy)
        self.assertEqual(self.starts(outcome)[1], 'Wed 07 08:00')

    def test_priority_beats_float(self):
        data = self.plan([self.task(1, 1), self.task(2, 1)])
        outcome = level(data, {1: [(7, 100)], 2: [(7, 100)]}, {7: office()}, self.days, priorities={2: 1})
        self.assertEqual(set(outcome.level_starts), {1}, "the starred task goes first")

    def test_a_previous_levelling_is_not_kept(self):
        data = self.plan([self.task(1, 1, level_start=at('2026-10-09 08:00'))])
        outcome = level(data, {1: [(7, 100)]}, {7: office()}, self.days)
        self.assertEqual(self.starts(outcome)[1], 'Mon 05 08:00')
        self.assertFalse(outcome.level_starts)
