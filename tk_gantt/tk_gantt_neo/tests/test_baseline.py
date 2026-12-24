# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestBaseline(GanttNeoCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.task_a.write({'tk_start': cls.dt('2026-10-05 08:00'), 'tk_end': cls.dt('2026-10-06 17:00'),
                          'tk_duration': 2, 'allocated_hours': 16})
        cls.task_b.write({'tk_start': cls.dt('2026-10-07 08:00'), 'tk_end': cls.dt('2026-10-09 17:00'),
                          'tk_duration': 3})
        cls.Baseline = cls.env['tk.gantt.baseline']

    def test_capture(self):
        baseline = self.Baseline._tk_capture(self.project, name='Signed')
        self.assertTrue(baseline.is_current)
        self.assertEqual(baseline.line_count, 4)
        line_a = baseline.line_ids.filtered(lambda l: l.task_id == self.task_a)
        self.assertEqual((line_a.bl_start, line_a.bl_end), (self.task_a.tk_start, self.task_a.tk_end))
        self.assertEqual(line_a.bl_duration_hours, 16)
        self.assertEqual(line_a.bl_effort_hours, 16)
        self.assertEqual(baseline.bl_start, self.dt('2026-10-05 08:00'))
        self.assertEqual(baseline.bl_finish, self.dt('2026-10-09 17:00'))
        self.assertTrue(baseline.currency_id)
        self.assertEqual(self.project.tk_current_baseline_id, baseline)
        self.assertEqual(self.project.tk_baseline_count, 1)

    def test_only_one_active_baseline(self):
        first = self.Baseline._tk_capture(self.project, name='First')
        second = self.Baseline._tk_capture(self.project, name='Second')
        self.assertFalse(first.is_current)
        self.assertTrue(second.is_current)
        first.action_set_current()
        self.assertTrue(first.is_current)
        self.assertFalse(second.is_current)

    def test_baseline_limit(self):
        self.env['ir.config_parameter'].set_param('tk_gantt_neo.max_baselines', 2)
        self.Baseline._tk_capture(self.project, name='1')
        self.Baseline._tk_capture(self.project, name='2')
        with self.assertRaises(UserError):
            self.Baseline._tk_capture(self.project, name='3')

    def test_variance_in_working_days(self):
        baseline = self.Baseline._tk_capture(self.project)
        line = baseline.line_ids.filtered(lambda l: l.task_id == self.task_b)
        # Wed-Fri moves to Fri-Tue: +2 working days over the weekend
        self.task_b.write({'tk_start': self.dt('2026-10-09 08:00'), 'tk_end': self.dt('2026-10-13 17:00')})
        line.invalidate_recordset()
        self.assertAlmostEqual(line.var_start_days, 2.0)
        self.assertAlmostEqual(line.var_finish_days, 2.0)
        # earlier than the baseline = negative
        self.task_b.write({'tk_start': self.dt('2026-10-06 08:00'), 'tk_end': self.dt('2026-10-08 17:00')})
        line.invalidate_recordset()
        self.assertAlmostEqual(line.var_start_days, -1.0)

    def test_full_baseline_keeps_cost(self):
        crane = self.env['resource.resource'].create({'name': 'Crane', 'resource_type': 'material',
                                                      'calendar_id': self.calendar.id})
        self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': crane.id,
                                                'cost_rate': 50})
        baseline = self.Baseline._tk_capture(self.project, baseline_type='full')
        self.assertAlmostEqual(baseline.bl_cost, 16 * 50)
        schedule_only = self.Baseline._tk_capture(self.project)
        self.assertEqual(schedule_only.bl_cost, 0)

    def test_deleting_the_task_removes_its_line(self):
        task = self.env['project.task'].create({'name': 'Gone', 'project_id': self.project.id})
        baseline = self.Baseline._tk_capture(self.project)
        task.unlink()
        self.assertEqual(baseline.line_count, 4)
