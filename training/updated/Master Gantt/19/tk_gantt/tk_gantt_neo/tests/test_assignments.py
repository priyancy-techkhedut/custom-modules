# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo import Command
from odoo.tests import new_test_user, tagged
from odoo.tools import mute_logger

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestAssignments(GanttNeoCase):
    """ADR-003: assignments are keyed on resources and synced with core assignees."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.worker = new_test_user(cls.env, login='tkg_worker', groups='project.group_project_user')
        cls.crane = cls.env['resource.resource'].create({
            'name': 'Crane', 'resource_type': 'material', 'calendar_id': cls.calendar.id,
            'company_id': cls.company.id,
        })

    def test_assignee_creates_assignment_and_resource(self):
        self.assertFalse(self.env['resource.resource'].search([('user_id', '=', self.worker.id)]))
        self.task_a.user_ids = [Command.link(self.worker.id)]
        assignment = self.task_a.tk_assignment_ids
        self.assertEqual(assignment.user_id, self.worker)
        self.assertEqual(assignment.units, 100)
        self.assertEqual(assignment.resource_id.resource_type, 'user')
        self.task_a.user_ids = [Command.unlink(self.worker.id)]
        self.assertFalse(self.task_a.tk_assignment_ids)

    def test_assignment_adds_and_removes_assignee(self):
        resource = self.env['tk.gantt.assignment']._tk_resource_for_user(self.worker, self.company)
        assignment = self.env['tk.gantt.assignment'].create({
            'task_id': self.task_b.id, 'resource_id': resource.id, 'units': 50})
        self.assertEqual(self.task_b.user_ids, self.worker)
        self.assertEqual(assignment.units, 50, "the sync must not reset units")
        assignment.unlink()
        self.assertFalse(self.task_b.user_ids)

    def test_equipment_never_touches_assignees(self):
        self.env['tk.gantt.assignment'].create({'task_id': self.task_c.id, 'resource_id': self.crane.id})
        self.assertFalse(self.task_c.user_ids)
        self.task_c.user_ids = [Command.link(self.worker.id)]
        self.assertEqual(set(self.task_c.tk_assignment_ids.mapped('resource_type')), {'user', 'material'})
        self.task_c.user_ids = [Command.clear()]
        self.assertEqual(self.task_c.tk_assignment_ids.resource_id, self.crane)

    def test_existing_resource_is_reused(self):
        self.task_a.user_ids = [Command.link(self.worker.id)]
        self.task_b.user_ids = [Command.link(self.worker.id)]
        self.assertEqual(self.task_a.tk_assignment_ids.resource_id, self.task_b.tk_assignment_ids.resource_id)

    def test_private_task_is_not_synced(self):
        task = self.env['project.task'].create({'name': 'To-do', 'user_ids': [Command.set(self.worker.ids)]})
        self.assertFalse(task.project_id)
        self.assertFalse(task.tk_assignment_ids)

    def test_planned_hours_follow_calendar_and_units(self):
        # Mon 08:00 -> Tue 17:00 = 16 working hours on the 40 h calendar
        self.task_a.write({'tk_start': self.dt('2026-10-05 08:00'), 'tk_end': self.dt('2026-10-06 17:00')})
        assignment = self.env['tk.gantt.assignment'].create({
            'task_id': self.task_a.id, 'resource_id': self.crane.id, 'units': 50})
        self.assertAlmostEqual(assignment.planned_hours, 8.0)
        # over a weekend: Fri 08:00 -> Mon 17:00 = 16 working hours
        self.task_a.write({'tk_start': self.dt('2026-10-09 08:00'), 'tk_end': self.dt('2026-10-12 17:00')})
        self.assertAlmostEqual(assignment.planned_hours, 8.0)

    @mute_logger('odoo.sql_db')
    def test_units_must_be_positive(self):
        with self.assertRaises(IntegrityError):
            self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': self.crane.id,
                                                    'units': 0})
            self.env.flush_all()

    @mute_logger('odoo.sql_db')
    def test_resource_once_per_task(self):
        self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': self.crane.id})
        with self.assertRaises(IntegrityError):
            self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': self.crane.id})
            self.env.flush_all()

    def test_assignment_bumps_project_version(self):
        version = self.project.tk_payload_version
        self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': self.crane.id})
        self.assertGreater(self.project.tk_payload_version, version)

    def test_effort_driven_duration_follows_the_people(self):
        """MS Project: work = duration x units. 4 days for one person are 2 days for two."""
        self.task_a.write({'tk_duration': 4, 'tk_effort_driven': True})
        first = self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': self.crane.id})
        self.assertEqual(self.task_a.tk_duration, 4, "the first resource sets the work")
        resource = self.env['tk.gantt.assignment']._tk_resource_for_user(self.worker, self.company)
        second = self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': resource.id})
        self.assertEqual(self.task_a.tk_duration, 2)
        second.units = 50
        self.assertAlmostEqual(self.task_a.tk_duration, 32 / 12, places=4)
        second.unlink()
        self.assertEqual(self.task_a.tk_duration, 4, "back to one person: back to 4 days")
        first.unlink()
        self.assertEqual(self.task_a.tk_duration, 4, "nobody left: the duration stays")

    def test_effort_driven_through_assignees(self):
        self.task_b.write({'tk_duration': 3, 'tk_effort_driven': True, 'user_ids': [Command.set(self.worker.ids)]})
        other = new_test_user(self.env, login='tkg_other_worker', groups='project.group_project_user')
        self.task_b.user_ids = [Command.link(other.id)]
        self.assertEqual(self.task_b.tk_duration, 1.5, "a second assignee halves the duration")

    def test_not_effort_driven_keeps_its_duration(self):
        self.task_c.tk_duration = 4
        self.env['tk.gantt.assignment'].create({'task_id': self.task_c.id, 'resource_id': self.crane.id})
        self.task_c.user_ids = [Command.link(self.worker.id)]
        self.assertEqual(self.task_c.tk_duration, 4)

