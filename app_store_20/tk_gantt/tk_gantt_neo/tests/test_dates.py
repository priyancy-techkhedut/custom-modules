# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import GanttNeoCase, office_week


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestDates(GanttNeoCase):

    def test_date_fields_hook(self):
        """ADR-001: field names come from one hook; Community keeps date_deadline as the deadline."""
        fields_map = self.env['project.task']._tk_gantt_date_fields()
        self.assertEqual(fields_map['start'], 'tk_start')
        self.assertEqual(fields_map['end'], 'tk_end')
        if 'planned_date_begin' not in self.env['project.task']._fields:
            self.assertEqual(fields_map['deadline'], 'date_deadline')

    def test_schedule_never_touches_the_deadline(self):
        if 'planned_date_begin' in self.env['project.task']._fields:
            self.skipTest("Enterprise: the bridge binds tk_end to date_deadline on purpose")
        deadline = self.dt('2026-10-30 17:00')
        self.task_a.date_deadline = deadline
        self.task_a.write({'tk_start': self.dt('2026-10-05 08:00'), 'tk_end': self.dt('2026-11-10 17:00')})
        self.assertEqual(self.task_a.date_deadline, deadline)

    def test_no_chatter_tracking_on_engine_fields(self):
        before = len(self.task_a.message_ids)
        # how the engine writes (Phase 2): never tracked, on every edition
        self.task_a.with_context(tracking_disable=True).write({
            'tk_start': self.dt('2026-10-05 08:00'), 'tk_end': self.dt('2026-10-06 17:00')})
        self.task_a.write({'tk_duration': 2, 'tk_progress': 10})
        self.task_a.flush_recordset()
        self.assertEqual(len(self.task_a.message_ids), before)
        if 'planned_date_begin' in self.env['project.task']._fields:
            return  # Enterprise tracks its planned dates itself on form edits
        self.task_a.write({'tk_start': self.dt('2026-10-07 08:00'), 'tk_end': self.dt('2026-10-08 17:00')})
        self.task_a.flush_recordset()
        self.assertEqual(len(self.task_a.message_ids), before)

    def test_schedule_version_bumps_only_on_real_changes(self):
        task = self.task_a
        project_version = self.project.tk_payload_version
        task.tk_start = self.dt('2026-10-05 08:00')
        self.assertEqual(task.tk_schedule_version, 1)
        self.assertGreater(self.project.tk_payload_version, project_version)
        task.tk_start = self.dt('2026-10-05 08:00')  # same value
        self.assertEqual(task.tk_schedule_version, 1)
        task.tk_progress = 40  # not a date/duration field
        self.assertEqual(task.tk_schedule_version, 1)
        task.tk_duration = 3
        self.assertEqual(task.tk_schedule_version, 2)

    def test_change_log_rows(self):
        Log = self.env['tk.gantt.change.log']
        self.task_a.with_context(tk_gantt_source='gantt', tk_gantt_batch='batch-1').write({
            'tk_start': self.dt('2026-10-05 08:00'),
            'tk_constraint_type': 'alap',
        })
        logs = Log.search([('task_id', '=', self.task_a.id)])
        # a typed start moves the finish too (the duration stays)
        self.assertEqual(set(logs.mapped('field_name')), {'tk_start', 'tk_end', 'tk_constraint_type'})
        self.assertEqual(set(logs.mapped('batch_uid')), {'batch-1'})
        self.assertEqual(set(logs.mapped('source')), {'gantt'})
        self.assertEqual(logs.user_id, self.env.user)
        start_log = logs.filtered(lambda l: l.field_name == 'tk_start')
        self.assertFalse(start_log.old_value)
        self.assertEqual(start_log.new_datetime, self.dt('2026-10-05 08:00'))
        constraint_log = logs.filtered(lambda l: l.field_name == 'tk_constraint_type')
        self.assertEqual((constraint_log.old_value, constraint_log.new_value),
                         ('As Soon As Possible', 'As Late As Possible'))

    def test_change_log_is_append_only(self):
        self.task_a.tk_start = self.dt('2026-10-05 08:00')
        log = self.env['tk.gantt.change.log'].search([('task_id', '=', self.task_a.id)], limit=1)
        with self.assertRaises(UserError):
            log.sudo().write({'new_value': 'forged'})
        with self.assertRaises(UserError):
            log.sudo().unlink()
        with self.assertRaises(UserError):
            self.env['tk.gantt.change.log'].sudo().create({'task_name': 'forged'})

    def test_log_keeps_task_name_after_delete(self):
        task = self.env['project.task'].create({'name': 'Short-lived', 'project_id': self.project.id})
        task.tk_start = self.dt('2026-10-05 08:00')
        logs = self.env['tk.gantt.change.log'].search([('task_id', '=', task.id)])
        task.unlink()
        logs.invalidate_recordset()
        self.assertFalse(logs.task_id)
        self.assertEqual(set(logs.mapped('task_name')), {'Short-lived'})

    def test_duration_hours(self):
        task = self.task_a
        task.write({'tk_duration': 2, 'tk_duration_uom': 'day'})
        self.assertEqual(task.tk_duration_hours, 16)
        task.tk_duration_uom = 'week'
        self.assertEqual(task.tk_duration_hours, 80)
        task.write({'tk_duration': 5, 'tk_duration_uom': 'hour'})
        self.assertEqual(task.tk_duration_hours, 5)
        task.tk_is_milestone = True
        self.assertEqual(task.tk_duration_hours, 0)

    def test_actual_dates_set_the_duration(self):
        """Actual start and finish: the duration becomes the working time between them (8 h a day calendar)."""
        task = self.task_a
        task.write({'tk_duration': 6, 'tk_duration_uom': 'day'})
        task.tk_actual_start = self.dt('2026-10-05 08:00')  # Mon
        self.assertEqual(task.tk_duration, 6, "an actual start alone does not end the task")
        task.tk_actual_finish = self.dt('2026-10-06 17:00')  # Tue: 2 working days
        self.assertEqual(task.tk_duration, 2)
        task.write({'tk_actual_start': self.dt('2026-10-05 13:00'), 'tk_actual_finish': self.dt('2026-10-07 12:00')})
        self.assertEqual(task.tk_duration, 2, "Mon 13:00 to Wed 12:00: 4 + 8 + 4 h")
        task.write({'tk_duration_uom': 'hour', 'tk_actual_finish': self.dt('2026-10-05 15:00')})
        self.assertEqual(task.tk_duration, 2, "in the task's own unit: 2 hours")
        task.write({'tk_actual_finish': self.dt('2026-10-06 12:00'), 'tk_duration': 9})
        self.assertEqual(task.tk_duration, 9, "a duration given with the dates wins")

    def test_effective_calendar(self):
        self.assertEqual(self.task_a.tk_calendar_effective_id, self.calendar)
        other = self.env['resource.calendar'].create({'name': 'Night shift', 'tz': 'UTC', 'attendance_ids': office_week()})
        self.task_a.tk_calendar_id = other
        self.assertEqual(self.task_a.tk_calendar_effective_id, other)
        self.project.tk_calendar_id = False
        self.assertEqual(self.task_b.tk_calendar_effective_id, self.company.resource_calendar_id)

    def test_outline_numbers(self):
        project = self.env['project.project'].create({'name': 'Outline'})
        Task = self.env['project.task']
        first = Task.create({'name': 'Phase 1', 'project_id': project.id, 'sequence': 1})
        second = Task.create({'name': 'Phase 2', 'project_id': project.id, 'sequence': 2})
        child_1 = Task.create({'name': '1.1', 'project_id': project.id, 'parent_id': first.id, 'sequence': 1})
        child_2 = Task.create({'name': '1.2', 'project_id': project.id, 'parent_id': first.id, 'sequence': 2})
        grandchild = Task.create({'name': '1.2.1', 'project_id': project.id, 'parent_id': child_2.id})
        self.assertEqual([t.tk_wbs_code for t in (first, second, child_1, child_2, grandchild)],
                         ['1', '2', '1.1', '1.2', '1.2.1'])
        self.assertEqual(grandchild.tk_level, 3)
        self.assertTrue(first.tk_is_summary)
        self.assertFalse(child_1.tk_is_summary)

    def test_date_constraints(self):
        with self.assertRaises(ValidationError):
            self.task_a.write({'tk_start': self.dt('2026-10-06 08:00'), 'tk_end': self.dt('2026-10-05 08:00')})
        with self.assertRaises(ValidationError):
            self.task_a.write({'tk_actual_start': self.dt('2026-10-06 08:00'),
                               'tk_actual_finish': self.dt('2026-10-05 08:00')})
        with self.assertRaises(ValidationError):
            self.task_a.tk_constraint_type = 'snet'
        self.task_a.write({'tk_constraint_type': 'snet', 'tk_constraint_date': self.dt('2026-10-05 08:00')})

    @mute_logger('odoo.sql_db')
    def test_progress_range(self):
        with self.assertRaises(IntegrityError):
            self.task_a.tk_progress = 150
            self.task_a.flush_recordset()

    def test_can_plan_flag(self):
        self.assertTrue(self.task_a.with_user(self.user_planner).tk_can_plan)
        self.assertFalse(self.task_a.with_user(self.user_viewer).tk_can_plan)

    def test_task_create_and_delete_bump_project_version(self):
        version = self.project.tk_payload_version
        task = self.env['project.task'].create({'name': 'New', 'project_id': self.project.id})
        self.assertGreater(self.project.tk_payload_version, version)
        version = self.project.tk_payload_version
        task.unlink()
        self.assertGreater(self.project.tk_payload_version, version)

    def test_moving_task_to_another_project_bumps_both(self):
        other = self.env['project.project'].create({'name': 'Other'})
        versions = (self.project.tk_payload_version, other.tk_payload_version)
        self.task_d.project_id = other
        self.assertGreater(self.project.tk_payload_version, versions[0])
        self.assertGreater(other.tk_payload_version, versions[1])
        self.assertEqual(self.task_d.tk_calendar_effective_id, self.company.resource_calendar_id)
        self.assertFalse(self.task_d.user_ids - self.task_d.tk_assignment_ids.user_id)
        self.assertEqual(self.task_d.tk_assignment_ids, self.env['tk.gantt.assignment'])
        self.task_d.user_ids = [Command.link(self.user_planner.id)]
        self.assertEqual(self.task_d.tk_assignment_ids.user_id, self.user_planner)
