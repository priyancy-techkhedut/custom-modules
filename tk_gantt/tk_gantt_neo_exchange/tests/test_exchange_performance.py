# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Importing a large MS Project file (tagged -standard): preview and import of 2,000 tasks.

    ./odoo-bin -d DB ... --test-tags tk_gantt_perf
"""
import logging
import time
from datetime import datetime, timedelta

from odoo.tests import tagged
from odoo.tools import BinaryBytes

from ..models.formats import mspdi
from ..models.formats.plan import Assignment, Calendar, Link, Plan, Resource, Task
from .common import ExchangeCase

_logger = logging.getLogger(__name__)
PHASES, PER_PHASE = 100, 19          # 100 summary tasks of 19 tasks: 2,000 rows
BUDGET = 60.0                        # seconds for the preview and the import together (measured: ~35 s)


def large_plan():
    start = datetime(2026, 11, 2, 8, 0)
    plan = Plan(name='Large Plan', start=start, finish=start + timedelta(days=700), calendar='1')
    plan.calendars['1'] = Calendar('1', 'Standard', {day: ((480, 720), (780, 1020)) if day < 5 else ()
                                                     for day in range(7)})
    for index in range(50):
        plan.resources['r%d' % index] = Resource('r%d' % index, 'Crew %02d' % index)
    previous = None
    for phase in range(PHASES):
        summary = Task(key='s%d' % phase, name='Phase %d' % (phase + 1), summary=True)
        plan.tasks.append(summary)
        for number in range(PER_PHASE):
            key = 't%d_%d' % (phase, number)
            plan.tasks.append(Task(key=key, name='Task %d.%d' % (phase + 1, number + 1), parent=summary.key,
                                   duration_hours=8.0 * (1 + number % 4), start=start, finish=start))
            if previous:
                plan.links.append(Link(previous, key, 'fs' if number % 5 else 'ss', 8.0 if number % 7 == 0 else 0.0))
            if number % 3 == 0:
                plan.assignments.append(Assignment(key, 'r%d' % ((phase + number) % 50), 100.0))
            previous = key
    return plan


@tagged('-standard', 'tk_gantt_perf')
class TestExchangePerformance(ExchangeCase):

    def test_large_import(self):
        data = mspdi.write(large_plan())
        job = self.env['tk.gantt.exchange.job'].with_user(self.importer).create({
            'file': BinaryBytes(data), 'filename': 'large.xml', 'tz': 'UTC'})
        started = time.monotonic()
        job.action_analyse()
        analysed = time.monotonic()
        job.action_preview()
        previewed = time.monotonic()
        self.assertEqual((job.state, job.error), ('preview', False))
        job.action_import()
        imported = time.monotonic()
        self.assertEqual(job.state, 'done')
        tasks = self.env['project.task'].search_count([('project_id', '=', job.project_id.id)])
        self.assertEqual(tasks, PHASES * (PER_PHASE + 1))
        _logger.info("[PERF] import of %s tasks: read %.1f s, preview %.1f s, import %.1f s", tasks,
                     analysed - started, previewed - analysed, imported - previewed)
        self.assertLess(imported - analysed, BUDGET)
