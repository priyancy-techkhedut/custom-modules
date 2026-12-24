# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
from datetime import date

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from ..models.engine.calendar import epoch
from ..models.tk_gantt_payload import FLAGS, SCHEMA, TASK_COLUMNS
from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestPayload(GanttNeoCase):
    """The Gantt screen's one call (plan 6.5)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        Task = cls.env['project.task']
        cls.phase = Task.create({'name': 'Phase', 'project_id': cls.project.id, 'sequence': 0,
                                 'user_ids': [Command.clear()]})
        (cls.task_b | cls.task_a).write({'parent_id': cls.phase.id})
        cls.task_a.write({'sequence': 1, 'tk_duration': 2})
        cls.task_b.write({'sequence': 2, 'tk_duration': 1, 'user_ids': [Command.set(cls.user_planner.ids)]})
        # the deadline field differs per edition (Enterprise: tk_deadline): ask the hook
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        cls.task_c.write({'sequence': 3, 'tk_is_milestone': True, deadline_field: cls.dt('2026-10-06 12:00')})
        cls.link(cls.task_a, cls.task_b)
        cls.link(cls.task_b, cls.task_c)
        cls.env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)
        cls.Payload = cls.env['tk.gantt.payload']

    def payload(self, user=None, options=None):
        Payload = self.Payload.with_user(user) if user else self.Payload
        return Payload.gantt_neo_payload([self.project.id], options)

    def rows(self, payload):
        column = {name: index for index, name in enumerate(payload['task_columns'])}
        return {row[column['name']]: {name: row[index] for name, index in column.items()} for row in payload['tasks']}

    def test_shape_and_outline(self):
        payload = self.payload()
        self.assertEqual(payload['schema'], SCHEMA)
        self.assertEqual(payload['task_columns'], TASK_COLUMNS)
        json.dumps(payload)  # the RPC can send it
        names = [row[3] for row in payload['tasks']]
        self.assertEqual(names, ['Phase', 'Task A', 'Task B', 'Task C', 'Task D'], "parents first, (sequence, id)")
        rows = self.rows(payload)
        self.assertEqual([rows[name]['wbs'] for name in names], ['1', '1.1', '1.2', '2', '3'])
        self.assertEqual(rows['Task A']['parent'], self.phase.id)
        self.assertEqual(rows['Task A']['start'], epoch(self.task_a.tk_start))
        self.assertEqual(rows['Task B']['users'], self.user_planner.ids)
        self.assertEqual(payload['users'][self.user_planner.id], self.user_planner.name)

    def test_flags(self):
        rows = self.rows(self.payload())
        self.assertTrue(rows['Phase']['flags'] & FLAGS['summary'])
        self.assertTrue(rows['Task A']['flags'] & FLAGS['critical'])
        self.assertTrue(rows['Task C']['flags'] & FLAGS['milestone'])
        # Task C finishes after its deadline: late, and the deadline drives negative float
        self.assertTrue(rows['Task C']['flags'] & FLAGS['late'])
        self.assertTrue(rows['Task C']['flags'] & FLAGS['negative'])
        self.assertTrue(rows['Task D']['flags'] & FLAGS['unscheduled'])
        self.assertEqual(rows['Task C']['deadline'], epoch(self.dt('2026-10-06 12:00')))

    def test_links_calendars_baseline(self):
        self.env['tk.gantt.baseline']._tk_capture(self.project, name='Signed')
        payload = self.payload()
        self.assertEqual(len(payload['links']), 2)
        driving = {tuple(link[1:3]): link[6] for link in payload['links']}
        self.assertTrue(driving[(self.task_a.id, self.task_b.id)])
        calendar = payload['calendars'][self.calendar.id]
        self.assertEqual(calendar['hours_per_day'], 8)
        intervals = calendar['intervals']
        self.assertTrue(intervals[0][0] < epoch(self.dt('2026-10-05 08:00')) < intervals[-1][1])
        self.assertEqual(sorted(intervals), intervals)
        self.assertEqual(payload['meta']['calendar'], self.calendar.id)
        self.assertEqual({row[0] for row in payload['baseline']}, set(self.project.task_ids.ids) & {
            row[0] for row in payload['tasks']})

    def test_columns_themes_view(self):
        self.env['tk.gantt.column'].search([('code', 'in', ('mode', 'constraint'))]).visible_default = True
        payload = self.payload()
        codes = [column['code'] for column in payload['columns'] if column['visible']]
        self.assertIn('name', codes)
        self.assertIn('total_float', codes)
        self.assertEqual(len(payload['themes']), self.env['tk.gantt.theme'].search_count([]))
        self.assertTrue(payload['default_theme_id'])
        self.assertEqual(payload['view'], {})
        rows = self.rows(payload)
        mode = payload['extra_columns'].index('mode')
        self.assertEqual(rows['Task A']['extra'][mode], 'Auto Scheduled', "selection labels come ready")
        constraint = payload['extra_columns'].index('constraint')
        self.assertEqual(rows['Task A']['extra'][constraint], 'As Soon As Possible')

    def test_unchanged_when_versions_match(self):
        payload = self.payload()
        again = self.payload(options={'versions': payload['versions']})
        self.assertEqual(again, {'schema': SCHEMA, 'unchanged': True, 'versions': payload['versions']})
        self.task_a.tk_duration = 5
        self.assertNotIn('unchanged', self.payload(options={'versions': payload['versions']}))

    def test_save_view(self):
        Payload = self.Payload.with_user(self.user_viewer)
        dark = self.env.ref('tk_gantt_neo.theme_dark')
        Payload.gantt_neo_save_view(self.project.id, {'zoom': 'month', 'show_critical': False, 'theme_id': dark.id,
                                                     'ui_state': {'collapsed': [self.phase.id]}, 'user_id': 1})
        view = self.payload(user=self.user_viewer)['view']
        self.assertEqual((view['zoom'], view['show_critical'], view['theme_id']), ('month', False, dark.id))
        self.assertEqual(view['ui_state'], {'collapsed': [self.phase.id]})
        config = self.env['tk.gantt.view.config'].search([('project_id', '=', self.project.id)])
        self.assertEqual(config.user_id, self.user_viewer, "user_id cannot be forced")
        Payload.gantt_neo_save_view(self.project.id, {'zoom': 'day'})
        self.assertEqual(config.zoom, 'day')
        self.assertEqual(len(self.env['tk.gantt.view.config'].search([('project_id', '=', self.project.id)])), 1)

    def test_projects_list(self):
        projects = self.Payload.with_user(self.user_viewer).gantt_neo_projects()
        self.assertIn(self.project.id, [project['id'] for project in projects])

    def test_access(self):
        with self.assertRaises(AccessError):
            self.payload(user=self.user_project)  # a Project user without Gantt Master rights
        secret = self.env['project.project'].create({'name': 'Secret', 'privacy_visibility': 'followers'})
        self.env['project.task'].create({'name': 'Hidden', 'project_id': secret.id, 'tk_duration': 1})
        with self.assertRaises(AccessError):
            self.Payload.with_user(self.user_viewer).gantt_neo_payload([secret.id])
        # a task of the project the viewer cannot see is not in the payload
        private = self.env['project.task'].create({'name': 'Private', 'project_id': self.project.id,
                                                   'user_ids': [Command.clear()]})
        self.project.privacy_visibility = 'followers'
        self.project.message_subscribe(partner_ids=self.user_viewer.partner_id.ids)
        private.message_unsubscribe(partner_ids=self.user_viewer.partner_id.ids)
        names = [row[3] for row in self.payload(user=self.user_viewer)['tasks']]
        self.assertIn('Task A', names)

    def test_open_gantt_from_the_project(self):
        action = self.project.action_tk_open_gantt()
        self.assertEqual(action['tag'], 'tk_gantt_neo.gantt')
        self.assertEqual(action['params'], {'project_id': self.project.id})
