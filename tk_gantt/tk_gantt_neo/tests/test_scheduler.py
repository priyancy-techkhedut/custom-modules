# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The scheduler inside Odoo: calendars from resource.calendar, writes, commit-time runs."""
from datetime import date

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from ..models.engine.calendar import HOUR, epoch
from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestScheduler(GanttNeoCase):
    """Chain A (2 d) -> B (1 d) -> C (2 d, FS + 1 d), D (1 d) alone; project starts Monday 5 Oct 2026."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # core Odoo keeps a project start only together with its end date
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        cls.task_a.tk_duration = 2
        cls.task_b.tk_duration = 1
        cls.task_c.tk_duration = 2
        cls.task_d.tk_duration = 1
        cls.link_ab = cls.link(cls.task_a, cls.task_b)
        cls.link_bc = cls.link(cls.task_b, cls.task_c, lag_value=1)
        cls.Scheduler = cls.env['tk.gantt.scheduler']

    def schedule(self):
        return self.Scheduler._tk_schedule_projects(self.project)

    def commit_hooks(self):
        """What happens when the transaction commits: precommit hooks run."""
        self.env.cr.flush()

    def dates(self, task):
        return task.tk_start, task.tk_end

    def test_calendar_matches_odoo(self):
        """Phase 0 calendar spike, kept as a test: our index agrees with Odoo's own plan_hours."""
        # Odoo 20's plan_hours reads moments in the company's zone: give it the calendar's (UTC)
        self.env.company.tz = 'UTC'
        self.env['resource.calendar.leaves'].create({
            'name': 'Holiday', 'calendar_id': self.calendar.id,
            'date_from': self.dt('2026-10-07 00:00'), 'date_to': self.dt('2026-10-07 23:59')})
        index = self.Scheduler._tk_calendar_index(self.calendar, epoch(self.dt('2026-10-05 00:00')),
                                                  self.Scheduler._tk_settings())
        for start, hours in (('2026-10-05 08:00', 8), ('2026-10-05 10:00', 20), ('2026-10-09 13:00', 40)):
            with self.subTest(start=start, hours=hours):
                expected = self.calendar.plan_hours(hours, self.dt(start), compute_leaves=True)
                got = index.add_working(epoch(self.dt(start)), hours * HOUR)
                self.assertEqual(got, epoch(expected))
                self.assertEqual(self.calendar._tk_plan_hours(hours, self.dt(start)), expected,
                                 "the calendar-zone helper agrees with Odoo")
        self.assertEqual(index.working_between(epoch(self.dt('2026-10-05 08:00')), epoch(self.dt('2026-10-12 08:00'))),
                         32 * HOUR)

    def test_schedule_writes_dates_floats_and_driving(self):
        self.schedule()
        self.assertEqual(self.dates(self.task_a), (self.dt('2026-10-05 08:00'), self.dt('2026-10-06 17:00')))
        self.assertEqual(self.dates(self.task_b), (self.dt('2026-10-07 08:00'), self.dt('2026-10-07 17:00')))
        self.assertEqual(self.dates(self.task_c), (self.dt('2026-10-09 08:00'), self.dt('2026-10-12 17:00')))
        self.assertTrue(self.task_a.tk_is_critical and self.task_c.tk_is_critical)
        self.assertEqual(self.task_a.tk_total_float_hours, 0)
        # D (1 day) can slip until Monday 12 Oct 17:00: 5 working days
        self.assertEqual(self.task_d.tk_total_float_days, 5)
        self.assertFalse(self.task_d.tk_is_critical)
        self.assertEqual(self.task_c.tk_late_finish, self.dt('2026-10-12 17:00'))
        self.assertTrue(self.link_ab.is_driving and self.link_bc.is_driving)

    def test_engine_writes_are_logged_once_and_never_tracked(self):
        messages = len(self.task_c.message_ids)
        # Odoo 20 runs the reschedule queued by the class fixture before the test (its class savepoint
        # flushes with the precommit hooks): lengthen A without rescheduling so C has to move
        self.task_a.with_context(tk_gantt_no_schedule=True).tk_duration = 3
        last_log = self.env['tk.gantt.change.log'].search([], limit=1).id
        self.schedule()
        logs = self.env['tk.gantt.change.log'].search([('task_id', '=', self.task_c.id), ('id', '>', last_log)])
        self.assertEqual(set(logs.mapped('source')), {'engine'})
        self.assertEqual(len(set(logs.mapped('batch_uid'))), 1)
        self.assertEqual(len(self.task_c.message_ids), messages)
        version = self.task_c.tk_schedule_version
        self.schedule()  # nothing changed: nothing written
        self.assertEqual(self.task_c.tk_schedule_version, version)

    def test_changes_reschedule_at_commit(self):
        self.schedule()
        self.task_a.tk_duration = 3
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-07 08:00'), "nothing moves before the commit")
        self.commit_hooks()
        self.assertEqual(self.dates(self.task_a), (self.dt('2026-10-05 08:00'), self.dt('2026-10-07 17:00')))
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-08 08:00'))
        self.assertEqual(self.task_c.tk_end, self.dt('2026-10-13 17:00'))

    def test_link_changes_reschedule_at_commit(self):
        self.schedule()
        self.link(self.task_c, self.task_d)
        self.commit_hooks()
        self.assertEqual(self.task_d.tk_start, self.dt('2026-10-13 08:00'))

    def test_typed_start_becomes_start_no_earlier_than(self):
        """A person moving an auto-scheduled task means "not before" (MS Project)."""
        self.schedule()
        self.task_b.tk_start = self.dt('2026-10-12 08:00')
        self.assertEqual((self.task_b.tk_constraint_type, self.task_b.tk_constraint_date),
                         ('snet', self.dt('2026-10-12 08:00')))
        self.commit_hooks()
        self.assertEqual(self.dates(self.task_b), (self.dt('2026-10-12 08:00'), self.dt('2026-10-12 17:00')))
        self.assertEqual(self.task_c.tk_start, self.dt('2026-10-14 08:00'), "successors follow")

    def test_typed_finish_changes_the_duration(self):
        self.schedule()
        self.task_a.tk_end = self.dt('2026-10-08 17:00')
        self.assertEqual(self.task_a.tk_duration, 4)
        self.commit_hooks()
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-09 08:00'))

    def test_created_with_a_start(self):
        task = self.env['project.task'].create({
            'name': 'Delivery', 'project_id': self.project.id, 'tk_start': self.dt('2026-10-14 08:00'),
            'tk_end': self.dt('2026-10-15 17:00'), 'user_ids': [Command.clear()]})
        self.assertEqual((task.tk_constraint_type, task.tk_duration), ('snet', 2))

    def test_manual_task_is_not_moved(self):
        self.task_b.write({'tk_schedule_mode': 'manual', 'tk_start': self.dt('2026-10-12 08:00'),
                           'tk_end': self.dt('2026-10-12 17:00')})
        self.assertEqual(self.task_b.tk_constraint_type, 'asap', "manual tasks need no constraint")
        self.schedule()
        self.assertEqual(self.dates(self.task_b), (self.dt('2026-10-12 08:00'), self.dt('2026-10-12 17:00')))
        self.assertEqual(self.task_c.tk_start, self.dt('2026-10-14 08:00'))

    def test_done_task_keeps_its_actual_dates(self):
        self.task_a.write({'tk_actual_start': self.dt('2026-10-05 08:00'),
                           'tk_actual_finish': self.dt('2026-10-08 12:00'), 'tk_progress': 100})
        self.schedule()
        self.assertEqual(self.dates(self.task_a), (self.dt('2026-10-05 08:00'), self.dt('2026-10-08 12:00')))
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-08 13:00'))
        self.assertFalse(self.task_a.tk_is_critical, "finished work is not critical")

    def test_status_date(self):
        self.project.tk_status_date = self.dt('2026-10-14 00:00')
        self.schedule()
        self.assertEqual(self.task_a.tk_start, self.dt('2026-10-14 08:00'), "not started: not in the past")
        self.assertEqual(self.task_d.tk_start, self.dt('2026-10-14 08:00'))

    def test_summary_roll_up(self):
        parent = self.env['project.task'].create({'name': 'Phase', 'project_id': self.project.id,
                                                  'tk_progress_mode': 'subtask', 'user_ids': [Command.clear()]})
        (self.task_a | self.task_b).parent_id = parent
        self.task_a.tk_progress = 50
        self.schedule()
        self.assertEqual(self.dates(parent), (self.dt('2026-10-05 08:00'), self.dt('2026-10-07 17:00')))
        self.assertEqual(parent.tk_duration, 3)
        self.assertAlmostEqual(parent.tk_progress, 100 / 3, places=1)
        self.assertTrue(parent.tk_is_critical)

    def test_cross_project_successor_follows(self):
        other = self.env['project.project'].create({'name': 'Fit-out', 'tk_calendar_id': self.calendar.id,
                                                    'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        follower = self.env['project.task'].create({'name': 'Fit-out start', 'project_id': other.id,
                                                    'tk_duration': 1, 'user_ids': [Command.clear()]})
        self.link(self.task_c, follower)
        # the link queues both projects for the commit (on Odoo 20 the fixture's tasks are already
        # scheduled when the test starts, so an explicit run of this project moves nothing downstream)
        self.commit_hooks()
        self.assertEqual(follower.tk_start, self.dt('2026-10-13 08:00'))
        self.task_a.tk_duration = 4
        self.commit_hooks()
        self.assertEqual(follower.tk_start, self.dt('2026-10-15 08:00'))

    def test_new_holiday_reschedules(self):
        self.schedule()
        self.env['resource.calendar.leaves'].create({
            'name': 'Bridge day', 'calendar_id': self.calendar.id,
            'date_from': self.dt('2026-10-06 00:00'), 'date_to': self.dt('2026-10-06 23:59')})
        self.commit_hooks()
        self.assertEqual(self.task_a.tk_end, self.dt('2026-10-07 17:00'))
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-08 08:00'))

    def test_float_only_run_moves_nothing(self):
        self.schedule()
        self.task_a.with_context(tk_gantt_no_schedule=True).tk_duration = 5
        versions = self.task_b.tk_schedule_version
        self.Scheduler._cron_tk_recompute_float()
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-07 08:00'), "dates stay")
        self.assertEqual(self.task_b.tk_schedule_version, versions, "no false conflicts for open screens")
        self.assertEqual(self.task_b.tk_early_start, self.dt('2026-10-12 08:00'), "analysis is fresh")

    def test_auto_reschedule_can_be_turned_off(self):
        self.schedule()
        self.env['ir.config_parameter'].set_bool('tk_gantt_neo.auto_reschedule', False)
        self.task_a.tk_duration = 3
        self.commit_hooks()
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-07 08:00'))

    def test_loop_in_data_is_reported(self):
        """Links are checked on save; a loop coming from raw data still fails clearly."""
        self.env.cr.execute("INSERT INTO tk_gantt_link (predecessor_task_id, successor_task_id, link_type, lag_value, "
                            "lag_uom, lag_calendar_mode) VALUES (%s, %s, 'fs', 0, 'day', 'working')",
                            [self.task_c.id, self.task_a.id])
        with self.assertRaisesRegex(UserError, 'loop'):
            self.schedule()

    def test_task_cannot_be_linked_to_its_parent(self):
        self.task_d.parent_id = self.task_c
        with self.assertRaises(ValidationError):
            self.link(self.task_d, self.task_c)
        with self.assertRaises(ValidationError):
            self.link(self.task_c, self.task_d)

    def test_typed_start_keeps_the_duration(self):
        self.schedule()
        self.task_c.tk_start = self.dt('2026-10-21 08:00')
        self.assertEqual(self.task_c.tk_end, self.dt('2026-10-22 17:00'), "2 days later, before the scheduler runs")

    def test_unscheduled_tasks_are_left_alone(self):
        idea = self.env['project.task'].create({'name': 'Idea', 'project_id': self.project.id,
                                                'user_ids': [Command.clear()]})
        self.schedule()
        self.assertFalse(idea.tk_start)
