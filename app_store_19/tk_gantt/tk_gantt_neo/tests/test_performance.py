# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Performance budgets (plan 12), 10,000 tasks / 25,000 links:

* the engine schedules them in < 500 ms (Phase 2, measured ~0.35 s);
* the Gantt screen gets them in < 1.5 s (Phase 3, measured ~0.8 s);
* one edit is saved, the project rescheduled and the answer built in < 3 s (measured ~1.0 s; it
  was 40 s with an OR search over the links, ~4 s with an ORM read and write per task);
* auto-scheduled: the first schedule (every task gets dates) and an edit that moves every task
  in < 20 s each (measured ~6.7 and ~6 s; 84 s with an ORM write per task), an edit that moves
  the project finish (every float changes) in < 10 s (measured ~3.4 s). Phase 7, ADR-012.

Tagged -standard so it does not run on every customer's --test-enable:
    --test-tags tk_gantt_perf
"""
import logging
import random
import time
from datetime import date, datetime, timedelta, timezone

from odoo import Command
from odoo.sql_db import db_connect
from odoo.tests import BaseCase, TransactionCase, tagged

from ..models.engine.calendar import HOUR, CalendarIndex
from ..models.engine.cpm import schedule
from ..models.engine.types import LinkEdge, ScheduleInput, TaskNode

_logger = logging.getLogger(__name__)

BUDGET_MS = 500
PAYLOAD_BUDGET_MS = 1500
WRITE_BUDGET_MS = 3000
CASCADE_BUDGET_MS = 20000
FINISH_BUDGET_MS = 10000


def synthetic(tasks_count=10000, links_count=25000, seed=42):
    rng = random.Random(seed)
    calendar = CalendarIndex.from_weekly([0, 1, 2, 3, 4], [(8, 12), (13, 17)], tz='Europe/Paris', key='main')
    start = int(datetime(2026, 10, 5, 6, 0, tzinfo=timezone.utc).timestamp())
    tasks = {}
    for task_id in range(1, tasks_count + 1):
        tasks[task_id] = TaskNode(id=task_id, duration=rng.randint(1, 10) * 8 * HOUR, calendar='main',
                                  parent=tasks_count + 1 + (task_id - 1) // 10)
    for summary in range(tasks_count + 1, tasks_count + 1 + tasks_count // 10):
        tasks[summary] = TaskNode(id=summary, calendar='main')
    links, seen = [], set()
    while len(links) < links_count:
        successor = rng.randint(2, tasks_count)
        predecessor = rng.randint(max(1, successor - 60), successor - 1)
        if (predecessor, successor) in seen:
            continue
        seen.add((predecessor, successor))
        draw = rng.random()
        link_type = 'fs' if draw < .8 else 'ss' if draw < .9 else 'ff' if draw < .97 else 'sf'
        links.append(LinkEdge(id=len(links) + 1, predecessor=predecessor, successor=successor, type=link_type,
                              lag=rng.choice([0, 0, 0, 1, 2, -1])))
    return ScheduleInput(tasks=tasks, links=links, calendars={'main': calendar}, project_start=start,
                         project_calendar='main')


@tagged('-standard', 'tk_gantt_perf')
class TestEnginePerformance(BaseCase):

    def test_10k_tasks_25k_links(self):
        data = synthetic()
        schedule(data)  # load the calendar horizon once, as a warm server would have it
        best = min(self._timed(data) for _run in range(3))
        _logger.info("[PERF] engine, 10k tasks / 25k links: %.0f ms", best)
        self.assertLess(best, BUDGET_MS, "engine took %.0f ms" % best)

    @staticmethod
    def _timed(data):
        started = time.perf_counter()
        schedule(data)
        return (time.perf_counter() - started) * 1000


@tagged('-standard', 'tk_gantt_perf', 'post_install', '-at_install')
class TestPayloadPerformance(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # each run creates and rolls back 10,000 tasks: without a vacuum the next run measures
        # PostgreSQL walking the dead rows (40 s instead of 9 s), not Gantt Master
        with db_connect(cls.env.cr.dbname).cursor() as cr:
            cr._cnx.autocommit = True
            for table in ('project_task', 'tk_gantt_link', 'tk_gantt_assignment', 'tk_gantt_change_log',
                          'project_task_user_rel'):
                cr.execute('VACUUM ANALYZE %s' % table)

    def test_payload_10k_tasks_25k_links(self):
        rng = random.Random(3)
        quiet = dict(tk_gantt_no_schedule=True, tracking_disable=True, mail_create_nolog=True,
                     tk_gantt_skip_log=True, tk_gantt_syncing=True)
        Task = self.env['project.task'].with_context(**quiet)
        project = self.env['project.project'].with_context(**quiet).create({
            'name': 'Perf 10k', 'date_start': date(2026, 10, 5), 'date': date(2030, 12, 31)})
        phases = Task.create([{'name': 'Phase %d' % i, 'project_id': project.id, 'sequence': i,
                               'user_ids': [Command.clear()]} for i in range(1000)])
        base = datetime(2026, 10, 5, 8)
        leaves = Task.create([{
            'name': 'Task %d.%d' % (i, c), 'project_id': project.id, 'parent_id': phase.id, 'sequence': c,
            'tk_duration': 2, 'tk_start': base + timedelta(days=i * 1.5 + c),
            'tk_end': base + timedelta(days=i * 1.5 + c + 2), 'tk_schedule_mode': 'manual',
            'user_ids': [Command.set(self.env.user.ids)],
        } for i, phase in enumerate(phases) for c in range(9)])
        ids, pairs = leaves.ids, set()
        while len(pairs) < 25000:
            j = rng.randint(1, len(ids) - 1)
            pairs.add((ids[max(0, j - rng.randint(1, 60))], ids[j]))
        self.env.flush_all()
        # links by SQL: the ORM path (loop check, "Blocked By" sync) is not what is measured here
        self.env.cr.execute("""
            INSERT INTO tk_gantt_link (predecessor_task_id, successor_task_id, link_type, lag_value, lag_uom,
                                       lag_calendar_mode, project_id, predecessor_project_id, is_driving)
            SELECT a, b, 'fs', 0, 'day', 'working', %s, %s, false FROM unnest(%s::int[], %s::int[]) AS t(a, b)
        """, [project.id, project.id, [a for a, _b in pairs], [b for _a, b in pairs]])
        Payload = self.env['tk.gantt.payload']
        timings = []
        for _run in range(3):
            self.env.invalidate_all()
            started = time.perf_counter()
            payload = Payload.gantt_neo_payload([project.id])
            timings.append((time.perf_counter() - started) * 1000)
        self.assertEqual((len(payload['tasks']), len(payload['links'])), (10000, 25000))
        _logger.info("[PERF] payload: %.0f ms", min(timings))
        self.assertLess(min(timings), PAYLOAD_BUDGET_MS, "payload took %.0f ms" % min(timings))
        # one edit from the Gantt on a scheduled project: write, reschedule the whole project, answer with
        # what changed
        Scheduler = self.env['tk.gantt.scheduler']
        Scheduler._tk_schedule_projects(project)
        elapsed = self._timed_move(project, leaves[5000], 1)
        _logger.info("[PERF] one edit saved and rescheduled: %.0f ms", elapsed)
        self.assertLess(elapsed, WRITE_BUDGET_MS, "saving one edit took %.0f ms" % elapsed)

        # the same plan auto-scheduled from scratch: every task gets its dates (an import)
        self.env.flush_all()
        self.env.cr.execute("UPDATE project_task SET tk_schedule_mode = 'auto', tk_start = NULL, tk_end = NULL "
                            "WHERE id = ANY(%s)", [leaves.ids])
        self.env.invalidate_all()
        started = time.perf_counter()
        outcome = Scheduler._tk_schedule_projects(project)
        self.env.flush_all()
        elapsed = (time.perf_counter() - started) * 1000
        moved = sum(1 for change in outcome[project.id]['changes'].values() if change['dates'])
        _logger.info("[PERF] first schedule, %d tasks get dates: %.0f ms", moved, elapsed)
        self.assertGreater(moved, 9000)
        self.assertLess(elapsed, CASCADE_BUDGET_MS, "the first schedule took %.0f ms" % elapsed)
        # the first task a week later: everything after it follows
        elapsed = self._timed_move(project, leaves[0], 5)
        _logger.info("[PERF] an edit that moves the whole plan: %.0f ms", elapsed)
        self.assertLess(elapsed, CASCADE_BUDGET_MS, "moving the whole plan took %.0f ms" % elapsed)
        # one of the last tasks later: the project finish moves, every float changes
        elapsed = self._timed_move(project, leaves[-20], 2)
        _logger.info("[PERF] an edit that moves the finish: %.0f ms", elapsed)
        self.assertLess(elapsed, FINISH_BUDGET_MS, "moving the finish took %.0f ms" % elapsed)

    def _timed_move(self, project, task, days):
        start = int((task.tk_start - datetime(1970, 1, 1)).total_seconds())
        self.env.invalidate_all()
        started = time.perf_counter()
        self.env['tk.gantt.payload'].gantt_neo_write(
            [project.id], [{'op': 'move', 'task': task.id, 'start': start + days * 86400}], {})
        self.env.flush_all()
        return (time.perf_counter() - started) * 1000
