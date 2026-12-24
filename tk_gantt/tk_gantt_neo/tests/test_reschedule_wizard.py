# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestRescheduleWizard(GanttNeoCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # core Odoo keeps a project start only together with its end date
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        cls.env['ir.config_parameter'].set_param('tk_gantt_neo.auto_reschedule', 'False')
        (cls.task_a | cls.task_b).write({'tk_duration': 2})
        cls.link(cls.task_a, cls.task_b)
        cls.env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)

    def open_wizard(self, user=None):
        project = self.project.with_user(user) if user else self.project
        action = project.action_tk_reschedule()
        return self.env['tk.gantt.reschedule.wizard'].browse(action['res_id'])

    def test_preview_shows_changes_and_writes_nothing(self):
        self.task_a.tk_duration = 4
        wizard = self.open_wizard()
        self.assertEqual(wizard.moved_count, 2)
        self.assertEqual(wizard.slip_days, 2)
        line_b = wizard.line_ids.filtered(lambda line: line.task_id == self.task_b)
        self.assertEqual((line_b.old_start, line_b.new_start), (self.dt('2026-10-07 08:00'), self.dt('2026-10-09 08:00')))
        self.assertEqual(line_b.shift_days, 2)
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-07 08:00'), "preview only")

    def test_apply(self):
        self.task_a.tk_duration = 4
        wizard = self.open_wizard()
        action = wizard.action_apply()
        self.assertEqual(action['tag'], 'display_notification')
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-09 08:00'))

    def test_status_date_from_the_wizard(self):
        wizard = self.open_wizard()
        self.assertEqual(wizard.moved_count, 0)
        wizard.status_date = self.dt('2026-10-12 00:00')
        wizard.action_refresh()
        self.assertEqual(wizard.moved_count, 2)
        wizard.action_apply()
        self.assertEqual(self.project.tk_status_date, self.dt('2026-10-12 00:00'))
        self.assertEqual(self.task_a.tk_start, self.dt('2026-10-12 08:00'))

    def test_only_gantt_administrators(self):
        with self.assertRaises(AccessError):
            self.open_wizard(self.user_planner)
        self.assertTrue(self.open_wizard(self.user_manager))
