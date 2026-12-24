# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged

from ..models.engine.calendar import epoch
from ..models.tk_gantt_payload import TASK_COLUMNS
from .common import GanttNeoCase

COLUMN = {name: index for index, name in enumerate(TASK_COLUMNS)}


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestGanttWrite(GanttNeoCase):
    """Edits from the Gantt screen round-trip (plan 6.4 - 6.6, Phase 4 exit)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].set_param('tk_gantt_neo.auto_reschedule', 'True')
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        # A (2 d) -> B (1 d) -> C (milestone); D is not scheduled
        cls.task_a.write({'tk_duration': 2})
        cls.task_b.write({'tk_duration': 1})
        cls.task_c.write({'tk_is_milestone': True})
        cls.ab = cls.link(cls.task_a, cls.task_b)
        cls.bc = cls.link(cls.task_b, cls.task_c)
        cls.env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)
        cls.Payload = cls.env['tk.gantt.payload']

    def payload(self, user=None):
        Payload = self.Payload.with_user(user) if user else self.Payload
        return Payload.gantt_neo_payload([self.project.id])

    def write(self, commands, user=None, payload=None, **options):
        payload = payload or self.payload(user)
        rows = {row[0]: row for row in payload['tasks']}
        options.setdefault('versions', {
            str(command['task']): rows[command['task']][COLUMN['version']]
            for command in commands if command.get('task') in rows})
        options.setdefault('payload_versions', payload['versions'])
        Payload = self.Payload.with_user(user) if user else self.Payload
        return Payload.gantt_neo_write([self.project.id], commands, options)

    @staticmethod
    def rows(result):
        return {row[COLUMN['id']]: row for row in result['tasks']}

    def test_move_sets_start_no_earlier_than_and_moves_successors(self):
        result = self.write([{'op': 'move', 'task': self.task_a.id, 'start': epoch(self.dt('2026-10-07 08:00'))}],
                            user=self.user_planner)
        self.assertEqual((self.task_a.tk_constraint_type, self.task_a.tk_constraint_date),
                         ('snet', self.dt('2026-10-07 08:00')))
        self.assertEqual(self.task_a.tk_end, self.dt('2026-10-08 17:00'))
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-09 08:00'), "the successor follows")
        rows = self.rows(result)
        self.assertIn(self.task_b.id, rows, "moved successors come back")
        self.assertEqual(rows[self.task_b.id][COLUMN['start']], epoch(self.dt('2026-10-09 08:00')))
        self.assertIsNone(rows[self.task_a.id][COLUMN['wbs']], "the outline is not recomputed for an edit")
        self.assertEqual(rows[self.task_a.id][COLUMN['version']], self.task_a.tk_schedule_version)
        self.assertFalse(result['reload'])
        self.assertEqual(result['versions'], {str(self.project.id): self.project.tk_payload_version})
        log = self.env['tk.gantt.change.log'].search([('task_id', '=', self.task_a.id), ('source', '=', 'gantt')])
        self.assertTrue(log, "Gantt edits are logged as such")
        self.assertEqual(log.user_id[:1], self.user_planner)

    def test_resize_changes_the_duration(self):
        a_start = self.task_a.tk_start
        self.write([{'op': 'resize', 'task': self.task_a.id, 'end': epoch(self.dt('2026-10-06 09:00'))}])
        # Monday 8 h + Tuesday 1 h = 9 h on an 8 h day: 1.125 days, kept to 4 decimals
        self.assertEqual(self.task_a.tk_duration, 1.125)
        self.assertEqual((self.task_a.tk_start, self.task_a.tk_end), (a_start, self.dt('2026-10-06 09:00')))
        self.assertEqual(self.task_a.tk_constraint_type, 'asap', "a finish is not a constraint")

    def test_span_moves_the_start_and_keeps_the_finish(self):
        self.write([{'op': 'span', 'task': self.task_a.id, 'start': epoch(self.dt('2026-10-06 08:00')),
                     'end': epoch(self.task_a.tk_end)}])
        self.assertEqual(self.task_a.tk_start, self.dt('2026-10-06 08:00'))
        self.assertEqual(self.task_a.tk_duration, 1)

    def test_progress_and_set(self):
        self.write([{'op': 'progress', 'task': self.task_b.id, 'value': 140},
                    {'op': 'set', 'task': self.task_a.id, 'values': {'name': 'Renamed', 'duration': 3}}])
        self.assertEqual(self.task_b.tk_progress, 100, "clamped")
        self.assertEqual((self.task_a.name, self.task_a.tk_duration), ('Renamed', 3))
        self.assertEqual(self.task_c.tk_start, self.dt('2026-10-08 17:00'), "longer A pushes the milestone")
        with self.assertRaises(Exception):
            self.write([{'op': 'set', 'task': self.task_a.id, 'values': {'user_ids': [1]}}])

    def test_undo_puts_everything_back(self):
        before = {task.id: (task.tk_start, task.tk_end, task.tk_constraint_type, task.tk_constraint_date)
                  for task in self.task_a | self.task_b | self.task_c}
        self.write([{'op': 'move', 'task': self.task_a.id, 'start': epoch(self.dt('2026-10-12 08:00'))}])
        self.assertNotEqual(self.task_c.tk_start, before[self.task_c.id][0])
        # what the browser sends for undo: the values it saw before, written as they are
        self.write([{'op': 'set', 'task': self.task_a.id, 'raw': True, 'values': {
            'start': epoch(before[self.task_a.id][0]), 'end': epoch(before[self.task_a.id][1]),
            'constraint': 'asap', 'constraint_date': False, 'duration': 2, 'uom': 'day'}}])
        after = {task.id: (task.tk_start, task.tk_end, task.tk_constraint_type, task.tk_constraint_date)
                 for task in self.task_a | self.task_b | self.task_c}
        self.assertEqual(after, before)

    def test_schedule_an_unscheduled_task(self):
        self.write([{'op': 'schedule', 'task': self.task_d.id, 'start': epoch(self.dt('2026-10-14 08:00')),
                     'duration': 1}])
        self.assertEqual((self.task_d.tk_start, self.task_d.tk_end),
                         (self.dt('2026-10-14 08:00'), self.dt('2026-10-14 17:00')))

    def test_links(self):
        result = self.write([{'op': 'link_add', 'pred': self.task_a.id, 'succ': self.task_d.id, 'type': 'ss',
                              'lag': 1, 'ref': -1}])
        link = self.env['tk.gantt.link'].browse(result['link_refs']['-1'])
        self.assertEqual((link.predecessor_task_id, link.successor_task_id, link.link_type, link.lag_value),
                         (self.task_a, self.task_d, 'ss', 1))
        self.assertIn(self.task_a, self.task_d.depend_on_ids, "core Blocked By follows")
        self.assertIn(link.id, [row[0] for row in result['links']])
        result = self.write([{'op': 'link_update', 'link': link.id, 'values': {'type': 'fs', 'lag': 0}}])
        self.assertEqual(link.link_type, 'fs')
        result = self.write([{'op': 'link_remove', 'link': link.id}])
        self.assertEqual(result['removed_links'], [link.id])
        self.assertNotIn(self.task_a, self.task_d.depend_on_ids)

    def test_add_then_remove_in_one_batch(self):
        result = self.write([{'op': 'link_add', 'pred': self.task_a.id, 'succ': self.task_d.id, 'ref': -7},
                             {'op': 'link_remove', 'link': -7}])
        self.assertFalse(self.env['tk.gantt.link'].search([('successor_task_id', '=', self.task_d.id)]))
        self.assertEqual(result['links'], [])

    def test_loop_is_refused(self):
        with self.assertRaisesRegex(ValidationError, "loop"):
            self.write([{'op': 'link_add', 'pred': self.task_c.id, 'succ': self.task_a.id}])

    def test_driving_flags_come_back(self):
        # a longer lag on a second path into C: the link from B stops driving C
        self.link(self.task_a, self.task_c)
        result = self.write([{'op': 'link_update', 'link': self.task_c.tk_predecessor_link_ids.filtered(
            lambda l: l.predecessor_task_id == self.task_a).id, 'values': {'lag': 5}}])
        self.assertFalse(self.bc.is_driving)
        links = {row[0]: row for row in result['links']}
        self.assertIn(self.bc.id, links)
        self.assertFalse(links[self.bc.id][6])

    def test_conflict_between_two_planners(self):
        """Plan 6.6: Diya and Rahul open the plan; Rahul moves A; Diya's move of A is not applied."""
        other = self.env['res.users'].create({
            'name': 'Rahul', 'login': 'tkg_rahul',
            'groups_id': [Command.set(self.env.ref('tk_gantt_neo.group_gantt_planner').ids)]})
        diya = self.payload(self.user_planner)
        self.write([{'op': 'set', 'task': self.task_a.id, 'values': {'duration': 4}}], user=other)
        wanted = epoch(self.dt('2026-10-07 08:00'))
        answer = self.write([{'op': 'move', 'task': self.task_a.id, 'start': wanted}], user=self.user_planner,
                            payload=diya)
        self.assertEqual(answer['conflict']['tasks'], [self.task_a.id])
        self.assertEqual(answer['conflict']['users'], ['Rahul'])
        self.assertEqual(self.rows(answer)[self.task_a.id][COLUMN['duration']], 4, "the current row comes back")
        self.assertEqual(self.task_a.tk_constraint_type, 'asap', "nothing applied")
        # "Keep mine": the same batch again, forced
        self.write([{'op': 'move', 'task': self.task_a.id, 'start': wanted}], user=self.user_planner,
                   payload=diya, force=True)
        self.assertEqual(self.task_a.tk_start, self.dt('2026-10-07 08:00'))
        self.assertEqual(self.task_a.tk_duration, 4, "Rahul's duration stays: only the start was mine")

    def test_deleted_task_and_link_are_conflicts(self):
        payload = self.payload()
        link_id = self.bc.id
        self.task_d.unlink()
        self.bc.unlink()
        answer = self.write([{'op': 'progress', 'task': self.task_d.id, 'value': 5},
                             {'op': 'link_remove', 'link': link_id}], payload=payload,
                            versions={str(self.task_d.id): 0})
        self.assertEqual(answer['conflict']['gone'], [self.task_d.id])
        self.assertEqual(answer['conflict']['gone_links'], [link_id])

    def test_reload_when_someone_else_changed_the_project(self):
        payload = self.payload()
        self.task_d.name = 'Changed elsewhere'  # bumps the payload version
        self.task_d.tk_duration = 1
        result = self.write([{'op': 'progress', 'task': self.task_a.id, 'value': 10}], payload=payload)
        self.assertTrue(result['reload'], "the browser missed a change: it reloads after this edit")

    def test_access(self):
        with self.assertRaises(AccessError):
            self.write([{'op': 'progress', 'task': self.task_a.id, 'value': 10}], user=self.user_viewer)
        with self.assertRaises(AccessError):
            self.Payload.with_user(self.user_project).gantt_neo_write(
                [self.project.id], [{'op': 'progress', 'task': self.task_a.id, 'value': 10}])

    def test_payload_has_what_the_preview_needs(self):
        other = self.env['project.project'].create({'name': 'Other', 'tk_calendar_id': self.calendar.id})
        outside = self.env['project.task'].create({
            'name': 'Permit', 'project_id': other.id, 'tk_duration': 1, 'user_ids': [Command.clear()],
            'tk_start': self.dt('2026-10-12 08:00')})
        self.env['tk.gantt.scheduler']._tk_schedule_projects(other)
        self.link(outside, self.task_a)
        payload = self.payload()
        rows = {row[0]: dict(zip(TASK_COLUMNS, row)) for row in payload['tasks']}
        self.assertEqual(rows[self.task_a.id]['hours'], self.task_a.tk_duration_hours)
        self.assertEqual(rows[self.task_a.id]['version'], self.task_a.tk_schedule_version)
        self.assertEqual([row[0] for row in payload['externals']], [outside.id])
        self.assertEqual([row[1:3] for row in payload['external_links']], [[outside.id, self.task_a.id]])
        meta = payload['meta']
        self.assertEqual(meta['schedule_start'], epoch(self.dt('2026-10-05 00:00')))
        self.assertEqual((meta['lag_calendar'], meta['honor_constraints'], meta['auto_reschedule']),
                         ('successor', True, True))
        calendar = payload['calendars'][self.calendar.id]
        self.assertEqual((calendar['hours_per_day'], calendar['hours_per_week']), (8, 40))
        self.assertLessEqual(calendar['lo'], meta['schedule_start'])
        self.assertEqual(payload['link_columns'][-1], 'mode')

    def test_assignments_from_the_gantt(self):
        crane = self.env['resource.resource'].create({'name': 'Crane', 'resource_type': 'material',
                                                      'calendar_id': self.calendar.id, 'company_id': self.company.id})
        person = self.env['tk.gantt.assignment']._tk_resource_for_user(self.user_planner, self.company)
        self.task_a.write({'tk_effort_driven': True})
        result = self.write([{'op': 'assign_add', 'task': self.task_a.id, 'resource': crane.id, 'units': 100,
                              'ref': -3}])
        first = self.env['tk.gantt.assignment'].browse(result['assignment_refs']['-3'])
        self.assertEqual((first.task_id, first.resource_id), (self.task_a, crane))
        self.assertEqual(result['assignment_tasks'], [self.task_a.id])
        self.assertEqual([row[0] for row in result['assignments']], [first.id])
        self.assertEqual(result['resources'][0][:3], [crane.id, 'Crane', 'material'])
        # a second resource on an effort-driven task: half the duration, and the planner becomes an assignee
        result = self.write([{'op': 'assign_add', 'task': self.task_a.id, 'resource': person.id, 'units': 100}])
        self.assertEqual(self.task_a.tk_duration, 1)
        self.assertIn(self.user_planner, self.task_a.user_ids)
        self.assertEqual(result['users'][self.user_planner.id], self.user_planner.name)
        self.assertEqual(self.rows(result)[self.task_a.id][COLUMN['duration']], 1, "the task row comes back")
        second = self.task_a.tk_assignment_ids.filtered(lambda a: a.resource_id == person)
        self.write([{'op': 'assign_update', 'assignment': second.id, 'units': 50}])
        self.assertAlmostEqual(self.task_a.tk_duration, 2 / 1.5, places=4)
        result = self.write([{'op': 'assign_remove', 'assignment': second.id}])
        self.assertEqual(self.task_a.tk_duration, 2)
        self.assertNotIn(self.user_planner, self.task_a.user_ids)
        self.assertEqual([row[0] for row in result['assignments']], [first.id])
        answer = self.write([{'op': 'assign_update', 'assignment': second.id, 'units': 10}])
        self.assertEqual(answer['conflict']['gone_links'], [second.id], "removed meanwhile")

