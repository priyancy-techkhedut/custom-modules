# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Regression tests of the Odoo 19 → 20 port: typed settings, the calendar's own time zone, access
through the `access` operator and the Viewer create block on Odoo 20's access API."""
from datetime import datetime

from odoo.tests import new_test_user, tagged

from .common import GanttNeoCase, office_week


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestOdoo20(GanttNeoCase):

    def test_unticked_setting_switches_rescheduling_off(self):
        """Odoo 20 stores an unticked box as False (19 deleted the parameter and Gantt Master read it as on)."""
        ICP = self.env['ir.config_parameter'].sudo()
        settings = self.env['res.config.settings'].create({'tk_gantt_auto_reschedule': False})
        settings.execute()
        self.assertIs(ICP.get_bool('tk_gantt_neo.auto_reschedule', True), False)
        self.assertIs(self.env['tk.gantt.payload']._tk_auto_reschedule(), False)
        self.assertFalse(self.env['res.config.settings'].create({}).tk_gantt_auto_reschedule, "the box shows unticked")
        # nothing moves at the commit any more
        Scheduler = self.env['tk.gantt.scheduler']
        self.task_a.tk_duration = 2
        self.link(self.task_a, self.task_b)
        Scheduler._tk_schedule_projects(self.project)
        start_b = self.task_b.tk_start
        self.task_a.tk_duration = 4
        self.env.cr.flush()
        self.assertEqual(self.task_b.tk_start, start_b, "no automatic reschedule")
        # and ticking it again works too
        self.env['res.config.settings'].create({'tk_gantt_auto_reschedule': True}).execute()
        self.assertIs(ICP.get_bool('tk_gantt_neo.auto_reschedule', False), True)

    def test_typed_numeric_settings(self):
        self.env['res.config.settings'].create({'tk_gantt_max_baselines': 4, 'tk_gantt_critical_float_days': 1.5}).execute()
        ICP = self.env['ir.config_parameter'].sudo()
        self.assertEqual(ICP.get_int('tk_gantt_neo.max_baselines'), 4)
        self.assertEqual(ICP.get_float('tk_gantt_neo.critical_float_days'), 1.5)

    def test_calendar_keeps_its_own_time_zone(self):
        """Odoo 20 has no time zone on working schedules; Gantt Master keeps one per schedule, so a site in
        India works 08:00 India time whatever the company's zone."""
        site = self.env['resource.calendar'].create({
            'name': 'Site IST', 'tz': 'Asia/Kolkata', 'attendance_ids': office_week()})
        self.assertEqual(site._tk_zone(), 'Asia/Kolkata')
        self.project.tk_calendar_id = site
        self.task_a.write({'tk_duration': 1, 'tk_start': datetime(2026, 10, 5, 2, 30)})  # Monday 08:00 IST
        self.env['tk.gantt.scheduler']._tk_schedule_projects(self.project)
        self.assertEqual((self.task_a.tk_start, self.task_a.tk_end),
                         (datetime(2026, 10, 5, 2, 30), datetime(2026, 10, 5, 11, 30)),
                         "08:00–17:00 India time, in UTC")
        # a new schedule takes the company's zone by default
        self.env.company.tz = 'Europe/Brussels'
        self.assertEqual(self.env['resource.calendar'].create({'name': 'Office'}).tz, 'Europe/Brussels')

    def test_access_follows_core_visibility(self):
        """Links and baselines follow the tasks and projects the user may read (Odoo 20 `access` operator):
        a team member of a private project sees them, a project administrator sees all."""
        secret = self.env['project.project'].create({'name': 'Secret', 'privacy_visibility': 'followers',
                                                     'tk_calendar_id': self.calendar.id})
        first, second = self.env['project.task'].create([
            {'name': 'S1', 'project_id': secret.id, 'tk_duration': 1},
            {'name': 'S2', 'project_id': secret.id, 'tk_duration': 1}])
        link = self.link(first, second)
        baseline = self.env['tk.gantt.baseline']._tk_capture(secret, name='Secret plan')
        Link, Baseline = self.env['tk.gantt.link'], self.env['tk.gantt.baseline']
        self.assertFalse(Link.with_user(self.user_planner).search([('id', '=', link.id)]))
        self.assertFalse(Baseline.with_user(self.user_planner).search([('id', '=', baseline.id)]))
        secret.allowed_internal_user_ids |= self.user_planner
        self.assertTrue(Link.with_user(self.user_planner).search([('id', '=', link.id)]))
        self.assertTrue(Baseline.with_user(self.user_planner).search([('id', '=', baseline.id)]))
        manager = new_test_user(self.env, login='tkg_pm_planner',
                                groups='tk_gantt_neo.group_gantt_planner,project.group_project_manager')
        self.assertTrue(Link.with_user(manager).search([('id', '=', link.id)]), "project administrators see all")

    def test_viewer_has_no_create_access(self):
        Task = self.env['project.task'].with_user(self.user_viewer)
        self.assertFalse(Task.has_access('create'))
        self.assertTrue(self.env['project.task'].with_user(self.user_planner).has_access('create'))

    def test_typed_dates_use_the_calendar_zone_not_the_company_zone(self):
        """Odoo 20's plan_hours / get_work_hours_count read moments in the company's zone; Gantt Master
        counts working time in the calendar's, as on Odoo 19."""
        self.env.company.tz = 'Europe/Brussels'   # the calendar is UTC, 08:00–12:00, 13:00–17:00
        self.task_a.write({'tk_duration': 1, 'tk_start': datetime(2026, 10, 5, 8, 0)})
        self.assertEqual(self.task_a.tk_end, datetime(2026, 10, 5, 17, 0), "one working day, calendar time")
        self.task_a.write({'tk_end': datetime(2026, 10, 6, 12, 0)})
        self.assertEqual(self.task_a.tk_duration, 1.5, "Mon 08:00 to Tue 12:00 = 12 working hours")
        self.assertEqual(self.calendar._tk_work_hours(datetime(2026, 10, 5, 13, 0), datetime(2026, 10, 7, 12, 0)), 16)
        self.assertEqual(self.calendar._tk_plan_hours(-4, datetime(2026, 10, 6, 12, 0)), datetime(2026, 10, 6, 8, 0))
