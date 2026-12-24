# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from odoo.addons.tk_gantt_neo.tests.common import GanttNeoCase

from .. import post_init_hook, pre_init_hook


@tagged('post_install', '-at_install', 'tk_gantt_neo_enterprise')
class TestEnterpriseDates(GanttNeoCase):
    """ADR-001 on Enterprise: one set of planned dates for both Gantts."""

    def test_date_fields_hook(self):
        self.assertEqual(self.env['project.task']._tk_gantt_date_fields(),
                         {'start': 'tk_start', 'end': 'tk_end', 'deadline': 'tk_deadline'})

    def test_gantt_neo_writes_native_fields(self):
        self.task_a.write({'tk_start': self.dt('2026-10-05 08:00'), 'tk_end': self.dt('2026-10-06 17:00')})
        self.assertEqual(self.task_a.planned_date_begin, self.dt('2026-10-05 08:00'))
        self.assertEqual(self.task_a.date_deadline, self.dt('2026-10-06 17:00'))

    def test_native_gantt_writes_show_in_gantt_neo(self):
        self.task_a.write({'planned_date_begin': self.dt('2026-10-07 08:00'),
                           'date_deadline': self.dt('2026-10-08 17:00')})
        self.assertEqual((self.task_a.tk_start, self.task_a.tk_end),
                         (self.dt('2026-10-07 08:00'), self.dt('2026-10-08 17:00')))

    def test_one_log_row_and_one_version_per_change(self):
        """Writing tk_start is a nested write of planned_date_begin: log and count it once."""
        Log = self.env['tk.gantt.change.log']
        domain = [('task_id', '=', self.task_a.id), ('field_name', '=', 'tk_start')]
        self.task_a.tk_start = self.dt('2026-10-05 08:00')
        self.assertEqual(self.task_a.tk_schedule_version, 1)
        self.assertEqual(Log.search_count(domain), 1)
        # a native edit (Enterprise Gantt drag) counts too, under the same name
        self.task_a.planned_date_begin = self.dt('2026-10-06 08:00')
        self.assertEqual(self.task_a.tk_schedule_version, 2)
        self.assertEqual(Log.search_count(domain), 2)
        # a drag on an auto-scheduled task means "not before" (MS Project)
        self.assertEqual((self.task_a.tk_constraint_type, self.task_a.tk_constraint_date),
                         ('snet', self.dt('2026-10-06 08:00')))

    def test_committed_deadline_is_separate(self):
        self.task_a.tk_deadline = self.dt('2026-10-30 17:00')
        self.task_a.tk_end = self.dt('2026-11-05 17:00')
        self.assertEqual(self.task_a.tk_deadline, self.dt('2026-10-30 17:00'))

    def test_install_moves_existing_dates(self):
        """Dates set in Gantt Master before the bridge existed move into the native fields."""
        task, clash = self.task_b, self.task_c
        self.env.flush_all()
        self.env.cr.execute("""
            UPDATE project_task SET tk_start = '2026-10-05 08:00', tk_end = '2026-10-09 17:00',
                                    planned_date_begin = NULL, date_deadline = '2026-10-20 17:00', tk_deadline = NULL
             WHERE id = %s""", [task.id])
        # start after the existing end: left untouched rather than breaking Enterprise's check
        self.env.cr.execute("""
            UPDATE project_task SET tk_start = '2026-10-25 08:00', tk_end = NULL,
                                    planned_date_begin = NULL, date_deadline = '2026-10-20 17:00'
             WHERE id = %s""", [clash.id])
        pre_init_hook(self.env)
        post_init_hook(self.env)
        self.env.invalidate_all()
        self.assertEqual((task.planned_date_begin, task.date_deadline),
                         (self.dt('2026-10-05 08:00'), self.dt('2026-10-09 17:00')))
        self.assertEqual(task.tk_deadline, self.dt('2026-10-20 17:00'), "the old deadline is kept")
        self.assertEqual((task.tk_start, task.tk_end), (task.planned_date_begin, task.date_deadline))
        self.assertFalse(clash.planned_date_begin)
        self.assertEqual(clash.date_deadline, self.dt('2026-10-20 17:00'))
