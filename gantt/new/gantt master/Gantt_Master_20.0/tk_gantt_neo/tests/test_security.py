# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestSecurity(GanttNeoCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.private_project = cls.env['project.project'].create({
            'name': 'Secret Bid', 'privacy_visibility': 'followers', 'tk_calendar_id': cls.calendar.id,
        })
        cls.secret_task = cls.env['project.task'].create({'name': 'Secret task', 'project_id': cls.private_project.id})
        cls.secret_other = cls.env['project.task'].create({'name': 'Secret other',
                                                           'project_id': cls.private_project.id})
        cls.public_link = cls.link(cls.task_a, cls.task_b)
        cls.private_link = cls.link(cls.secret_task, cls.secret_other)
        cls.cross_link = cls.link(cls.secret_task, cls.task_c)
        cls.baseline_public = cls.env['tk.gantt.baseline']._tk_capture(cls.project)
        cls.baseline_private = cls.env['tk.gantt.baseline']._tk_capture(cls.private_project)
        cls.user_project_manager = new_test_user(
            cls.env, login='tkg_project_admin', groups='project.group_project_manager,tk_gantt_neo.group_gantt_viewer')
        cls.portal = new_test_user(cls.env, login='tkg_portal', groups='base.group_portal')

    def test_viewer_is_read_only(self):
        Link = self.env['tk.gantt.link'].with_user(self.user_viewer)
        self.assertIn(self.public_link, Link.search([]))
        with self.assertRaises(AccessError):
            Link.create({'predecessor_task_id': self.task_c.id, 'successor_task_id': self.task_d.id})
        with self.assertRaises(AccessError):
            self.public_link.with_user(self.user_viewer).lag_value = 2
        with self.assertRaises(AccessError):
            self.public_link.with_user(self.user_viewer).unlink()
        with self.assertRaises(AccessError):
            self.env['tk.gantt.baseline'].with_user(self.user_viewer)._tk_capture(self.project)

    def test_planner_links_and_core_follows(self):
        Link = self.env['tk.gantt.link'].with_user(self.user_planner)
        link = Link.create({'predecessor_task_id': self.task_c.id, 'successor_task_id': self.task_d.id})
        self.assertEqual(self.task_d.depend_on_ids, self.task_c)
        link.unlink()
        self.assertFalse(self.task_d.depend_on_ids)

    def test_planner_cannot_delete_baselines(self):
        with self.assertRaises(AccessError):
            self.baseline_public.with_user(self.user_planner).unlink()
        self.baseline_public.with_user(self.user_manager).unlink()

    def test_followers_only_project_is_hidden(self):
        """Rules follow core visibility (access operator); a link needs both tasks visible."""
        for model, visible, hidden in [
            ('tk.gantt.link', self.public_link, self.private_link | self.cross_link),
            ('tk.gantt.baseline', self.baseline_public, self.baseline_private),
            ('tk.gantt.baseline.line', self.baseline_public.line_ids, self.baseline_private.line_ids),
        ]:
            with self.subTest(model=model):
                found = self.env[model].with_user(self.user_planner).search([])
                self.assertTrue(visible <= found)
                self.assertFalse(hidden & found)
        # a team member of the private project sees it (Odoo 20: members, no longer followers)
        self.private_project.allowed_internal_user_ids |= self.user_planner
        found = self.env['tk.gantt.link'].with_user(self.user_planner).search([])
        self.assertTrue((self.private_link | self.cross_link) <= found)

    def test_project_administrator_sees_everything(self):
        found = self.env['tk.gantt.link'].with_user(self.user_project_manager).search([])
        self.assertTrue((self.public_link | self.private_link | self.cross_link) <= found)

    def test_assignment_visibility(self):
        crane = self.env['resource.resource'].create({'name': 'Crane', 'resource_type': 'material'})
        public = self.env['tk.gantt.assignment'].create({'task_id': self.task_a.id, 'resource_id': crane.id})
        private = self.env['tk.gantt.assignment'].create({'task_id': self.secret_task.id, 'resource_id': crane.id})
        found = self.env['tk.gantt.assignment'].with_user(self.user_planner).search([])
        self.assertIn(public, found)
        self.assertNotIn(private, found)

    def test_change_log_rights(self):
        self.task_a.tk_start = self.dt('2026-10-05 08:00')
        Log = self.env['tk.gantt.change.log']
        self.assertTrue(Log.with_user(self.user_planner).search([('task_id', '=', self.task_a.id)]))
        with self.assertRaises(AccessError):
            Log.with_user(self.user_viewer).search([])
        log = Log.search([('task_id', '=', self.task_a.id)], limit=1)
        with self.assertRaises(UserError):  # AccessError is a UserError
            log.with_user(self.user_manager).write({'new_value': 'forged'})
        with self.assertRaises(UserError):  # AccessError is a UserError
            log.with_user(self.user_manager).unlink()

    def test_saved_views_are_personal(self):
        mine = self.env['tk.gantt.view.config'].with_user(self.user_planner).create({})
        other = self.env['tk.gantt.view.config'].with_user(self.user_viewer).create({})
        self.assertEqual(self.env['tk.gantt.view.config'].with_user(self.user_planner).search([]), mine)
        self.assertTrue((mine | other) <= self.env['tk.gantt.view.config'].with_user(self.user_manager).search([]))

    def test_viewers_cannot_create_tasks(self):
        """User report: Gantt Master Viewers must not create tasks or sub-tasks (their role includes Project / User)."""
        Task = self.env['project.task']
        viewer = Task.with_user(self.user_viewer)
        self.assertFalse(viewer.has_access('create'), "so the views hide New")
        with self.assertRaisesRegex(AccessError, 'Viewers cannot create tasks'):
            viewer.create({'name': 'Viewer task', 'project_id': self.project.id})
        with self.assertRaisesRegex(AccessError, 'Viewers cannot create tasks'):
            viewer.create({'name': 'Viewer sub-task', 'project_id': self.project.id, 'parent_id': self.task_a.id})
        with self.assertRaises(AccessError):
            self.task_a.with_user(self.user_viewer).copy()
        self.assertTrue(self.task_a.with_user(self.user_viewer).name, "they still read tasks")
        arch = viewer.get_views([(False, 'list')])['views']['list']['arch']
        self.assertIn('create="False"', arch)
        # planners, plain Project users (no Gantt Master role) and administrators are not affected
        for user in (self.user_planner, self.user_project, self.user_manager):
            with self.subTest(user=user.login):
                task = Task.with_user(user).create({'name': 'Task by %s' % user.login, 'project_id': self.project.id})
                self.assertTrue(task)

    def test_plain_project_user_keeps_core_features(self):
        """A Project user without Gantt Master rights edits "Blocked By" and assignees; the sync still runs."""
        task_d = self.task_d.with_user(self.user_project)
        task_d.write({
            'depend_on_ids': [Command.link(self.task_a.id)],
            'user_ids': [Command.link(self.user_project.id)],
        })
        self.assertEqual(self.task_d.tk_predecessor_link_ids.predecessor_task_id, self.task_a)
        self.assertEqual(self.task_d.tk_assignment_ids.user_id, self.user_project)
        with self.assertRaises(AccessError):
            self.env['tk.gantt.link'].with_user(self.user_project).search([])

    def test_portal_has_no_access(self):
        for model in ('tk.gantt.link', 'tk.gantt.assignment', 'tk.gantt.baseline', 'tk.gantt.change.log'):
            with self.subTest(model=model), self.assertRaises(AccessError):
                self.env[model].with_user(self.portal).search([])

    def test_multi_company(self):
        other_company = self.env['res.company'].create({'name': 'Gantt Other Co'})
        other_project = self.env['project.project'].create({'name': 'Other Co Project',
                                                            'company_id': other_company.id})
        first, second = self.env['project.task'].create([
            {'name': 'Other 1', 'project_id': other_project.id},
            {'name': 'Other 2', 'project_id': other_project.id},
        ])
        link = self.link(first, second)
        self.assertEqual(link.company_id, other_company)
        self.assertNotIn(link, self.env['tk.gantt.link'].with_user(self.user_planner).search([]))
