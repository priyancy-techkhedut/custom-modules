# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestLinks(GanttNeoCase):
    """ADR-002: tk.gantt.link and core "Blocked By" (depend_on_ids) are one truth."""

    def _pairs(self, tasks):
        links = self.env['tk.gantt.link'].search([('successor_task_id', 'in', tasks.ids)])
        return {(link.predecessor_task_id, link.successor_task_id) for link in links}

    def test_link_create_and_delete_sync_core(self):
        link = self.link(self.task_a, self.task_b, link_type='ss', lag_value=2)
        self.assertEqual(self.task_b.depend_on_ids, self.task_a)
        self.assertEqual(self.task_a.dependent_ids, self.task_b)
        link.unlink()
        self.assertFalse(self.task_b.depend_on_ids)

    def test_blocked_by_edit_creates_and_removes_links(self):
        self.task_b.depend_on_ids = [Command.link(self.task_a.id)]
        link = self.task_b.tk_predecessor_link_ids
        self.assertEqual(link.predecessor_task_id, self.task_a)
        self.assertEqual((link.link_type, link.lag_value), ('fs', 0))
        self.task_b.depend_on_ids = [Command.unlink(self.task_a.id)]
        self.assertFalse(self.task_b.tk_predecessor_link_ids)

    def test_blocking_edit_creates_links(self):
        """Writing the other side ("Block") syncs the successors."""
        self.task_a.dependent_ids = [Command.set([self.task_b.id, self.task_c.id])]
        self.assertEqual(self._pairs(self.task_b | self.task_c),
                         {(self.task_a, self.task_b), (self.task_a, self.task_c)})
        self.task_a.dependent_ids = [Command.set([self.task_c.id])]
        self.assertEqual(self._pairs(self.task_b | self.task_c), {(self.task_a, self.task_c)})

    def test_core_rewrite_keeps_link_type_and_lag(self):
        self.link(self.task_a, self.task_b, link_type='ss', lag_value=2, lag_uom='hour')
        self.task_b.depend_on_ids = [Command.set([self.task_a.id, self.task_c.id])]
        kept = self.task_b.tk_predecessor_link_ids.filtered(lambda l: l.predecessor_task_id == self.task_a)
        self.assertEqual((kept.link_type, kept.lag_value, kept.lag_uom), ('ss', 2, 'hour'))
        self.assertEqual(len(self.task_b.tk_predecessor_link_ids), 2)

    def test_archived_predecessor_keeps_its_link(self):
        self.link(self.task_a, self.task_b)
        self.task_a.active = False
        self.task_b._tk_sync_links_from_core()
        self.assertEqual(self.task_b.tk_predecessor_link_ids.predecessor_task_id, self.task_a)

    def test_task_create_with_blocked_by(self):
        task = self.env['project.task'].create({
            'name': 'New', 'project_id': self.project.id, 'depend_on_ids': [Command.set(self.task_a.ids)],
        })
        self.assertEqual(task.tk_predecessor_link_ids.predecessor_task_id, self.task_a)

    def test_moving_link_endpoint_syncs_core(self):
        link = self.link(self.task_a, self.task_b)
        link.successor_task_id = self.task_c
        self.assertFalse(self.task_b.depend_on_ids)
        self.assertEqual(self.task_c.depend_on_ids, self.task_a)

    @mute_logger('odoo.sql_db')
    def test_one_link_per_pair(self):
        self.link(self.task_a, self.task_b)
        with self.assertRaises(IntegrityError):
            self.link(self.task_a, self.task_b, link_type='ss')
            self.env.flush_all()

    @mute_logger('odoo.sql_db')
    def test_no_self_link(self):
        with self.assertRaises(IntegrityError):
            self.link(self.task_a, self.task_a)
            self.env.flush_all()

    def test_cycle_is_refused_and_shown(self):
        self.link(self.task_a, self.task_b)
        self.link(self.task_b, self.task_c)
        with self.assertRaises(ValidationError) as error:
            self.link(self.task_c, self.task_a)
        self.assertIn('Task A → Task B → Task C → Task A', str(error.exception))

    def test_cross_company_link_is_refused(self):
        other_company = self.env['res.company'].create({'name': 'Other Co'})
        other_project = self.env['project.project'].create({'name': 'Elsewhere', 'company_id': other_company.id})
        other_task = self.env['project.task'].create({'name': 'Far', 'project_id': other_project.id})
        self.project.company_id = self.company
        with self.assertRaises(ValidationError):
            self.link(other_task, self.task_a)

    def test_cross_project_link_is_flagged(self):
        other_project = self.env['project.project'].create({'name': 'Other'})
        other_task = self.env['project.task'].create({'name': 'Other task', 'project_id': other_project.id})
        link = self.link(other_task, self.task_a)
        self.assertTrue(link.is_cross_project)
        self.assertEqual(link.project_id, self.project)
        self.assertEqual(link.predecessor_project_id, other_project)

    def test_display_name(self):
        link = self.link(self.task_a, self.task_b, link_type='ss', lag_value=2)
        self.assertEqual(link.display_name, 'Task A → Task B (SS+2d)')
        link.write({'link_type': 'ff', 'lag_value': -1.5, 'lag_uom': 'hour'})
        self.assertEqual(link.display_name, 'Task A → Task B (FF-1.5h)')

    def test_link_changes_are_logged_and_versioned(self):
        version = self.project.tk_payload_version
        link = self.link(self.task_a, self.task_b)
        self.assertGreater(self.project.tk_payload_version, version)
        link.lag_value = 3
        link.unlink()
        logs = self.env['tk.gantt.change.log'].search([('field_name', '=', 'link'), ('task_id', '=', self.task_b.id)])
        self.assertEqual(logs.sorted('id').mapped('command'), ['link_add', 'link_update', 'link_remove'])

    def test_copy_keeps_links_on_the_right_tasks(self):
        """Core pairs sub-task copies by position and swaps equal siblings; we must not."""
        for allow_dependencies in (False, True):
            with self.subTest(allow_task_dependencies=allow_dependencies):
                project = self.env['project.project'].create({
                    'name': 'Copy test', 'allow_task_dependencies': allow_dependencies})
                Task = self.env['project.task']
                parent, outside = Task.create([
                    {'name': 'Phase', 'project_id': project.id, 'user_ids': [Command.clear()]},
                    {'name': 'Outside', 'project_id': project.id, 'user_ids': [Command.clear()]},
                ])
                first = Task.create({'name': 'First', 'project_id': project.id, 'parent_id': parent.id,
                                     'user_ids': [Command.clear()]})
                second = Task.create({'name': 'Second', 'project_id': project.id, 'parent_id': parent.id,
                                      'user_ids': [Command.clear()]})
                self.link(first, second, link_type='ss', lag_value=1)
                self.link(second, outside, link_type='ff')
                copy = parent.copy()
                copied_first = copy.child_ids.filtered(lambda t: t.name.startswith('First'))
                copied_second = copy.child_ids.filtered(lambda t: t.name.startswith('Second'))
                link = copied_second.tk_predecessor_link_ids
                self.assertEqual(link.predecessor_task_id, copied_first)
                self.assertEqual((link.link_type, link.lag_value), ('ss', 1))
                self.assertEqual(copied_second.depend_on_ids, copied_first)
                self.assertFalse(copied_first.depend_on_ids)
                to_outside = copied_second.tk_successor_link_ids
                self.assertEqual((to_outside.successor_task_id, to_outside.link_type), (outside, 'ff'))
                self.assertEqual(outside.depend_on_ids, second | copied_second)
