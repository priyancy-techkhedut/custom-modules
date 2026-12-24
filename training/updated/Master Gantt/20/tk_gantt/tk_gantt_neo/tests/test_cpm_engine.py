# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The CPM engine, pure Python: the fixture corpus and behaviours no fixture shows."""
import os

from odoo.tests import BaseCase, tagged

from ..models.engine.calendar import DAY, ElapsedCalendar
from ..models.engine.cpm import schedule
from ..models.engine.fixtures import BASE, JS_FIXTURES, FixtureCase, export_js, load
from ..models.engine.types import CycleError, LinkEdge, ScheduleInput, TaskNode

FIXTURES = os.path.join(os.path.dirname(__file__), 'fixtures')


def day(value):
    return BASE + int(value * DAY)


def network(tasks, links, **settings):
    return ScheduleInput(tasks={task.id: task for task in tasks}, links=links, calendars={'main': ElapsedCalendar()},
                         project_start=BASE, project_calendar='main', **settings)


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestCpmFixtures(BaseCase):
    """Named networks with known answers (tests/fixtures). Add every bug found as a new fixture."""

    def test_fixture_corpus(self):
        fixtures = load(FIXTURES)
        self.assertGreaterEqual(len(fixtures), 30)
        for fixture in fixtures:
            with self.subTest(fixture=fixture['name']):
                self.assertEqual(FixtureCase(fixture).run(), [], fixture['description'])

    def test_js_fixtures_are_current(self):
        """The browser engine runs the same corpus (hoot test cpm.test.js) from a generated module.
        After changing a fixture, in an Odoo shell:
            from odoo.addons.tk_gantt_neo.models.engine import fixtures; fixtures.write_js()
        """
        expected = export_js(load(FIXTURES))
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), JS_FIXTURES)
        with open(path, encoding='utf-8') as handle:
            current = handle.read()
        self.assertTrue(current == expected, "static/tests/helpers/cpm_fixtures.js is out of date: run "
                                             "fixtures.write_js() (models/engine/fixtures.py) in an Odoo shell")


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestCpmEngine(BaseCase):

    def test_cycle_error_names_the_loop(self):
        data = network([TaskNode(1, DAY), TaskNode(2, DAY), TaskNode(3, DAY), TaskNode(4, DAY)],
                       [LinkEdge(1, 1, 2), LinkEdge(2, 2, 3), LinkEdge(3, 3, 2), LinkEdge(4, 3, 4)])
        with self.assertRaises(CycleError) as error:
            schedule(data)
        path = error.exception.path
        self.assertEqual(path[0], path[-1])
        self.assertEqual(set(path), {2, 3})

    def test_finish_to_finish_into_a_summary_reaches_its_last_leaves(self):
        # S = {C1 -> C2}; P (5 d) FF into S: only C2 (the last leaf) must finish after P
        data = network([TaskNode(1, 5 * DAY), TaskNode(2, 0), TaskNode(3, DAY, parent=2), TaskNode(4, DAY, parent=2)],
                       [LinkEdge(1, 3, 4), LinkEdge(2, 1, 2, type='ff')])
        result = schedule(data)
        self.assertEqual(result.tasks[3].early_start, day(0), "the first leaf is free")
        self.assertEqual(result.tasks[4].early_finish, day(5))
        self.assertEqual(result.tasks[2].early_finish, day(5), "the summary rolls up")

    def test_summary_progress_is_weighted_by_duration(self):
        data = network([TaskNode(10, 0), TaskNode(1, 9 * DAY, parent=10, progress=100),
                        TaskNode(2, 1 * DAY, parent=10, progress=0)], [])
        result = schedule(data)
        self.assertAlmostEqual(result.tasks[10].progress, 90.0)
        self.assertTrue(result.tasks[10].summary)

    def test_nested_summaries(self):
        data = network([TaskNode(100, 0), TaskNode(10, 0, parent=100), TaskNode(1, 2 * DAY, parent=10),
                        TaskNode(2, 3 * DAY, parent=100)], [LinkEdge(1, 1, 2)])
        result = schedule(data)
        self.assertEqual((result.tasks[10].early_start, result.tasks[10].early_finish), (day(0), day(2)))
        self.assertEqual((result.tasks[100].early_start, result.tasks[100].early_finish), (day(0), day(5)))

    def test_external_tasks_are_never_moved_nor_counted(self):
        data = network([TaskNode(1, DAY), TaskNode(9, 0, start=day(50), finish=day(60), external=True)],
                       [LinkEdge(1, 1, 9)])
        result = schedule(data)
        self.assertEqual((result.tasks[9].early_start, result.tasks[9].early_finish), (day(50), day(60)))
        self.assertEqual(result.project_finish, day(1), "another project's task is not our finish")
        self.assertFalse(result.tasks[9].critical)

    def test_same_input_same_output(self):
        tasks = [TaskNode(i, (i % 5 + 1) * DAY) for i in range(1, 60)]
        links = [LinkEdge(i, i, i + 1, type=('fs', 'ss', 'ff', 'sf')[i % 4], lag=i % 3) for i in range(1, 59)]
        first, second = schedule(network(tasks, links)), schedule(network(tasks, links))
        self.assertEqual({k: (v.early_start, v.late_finish, v.total_float) for k, v in first.tasks.items()},
                         {k: (v.early_start, v.late_finish, v.total_float) for k, v in second.tasks.items()})
        self.assertEqual(first.driving, second.driving)
