# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command
from odoo.tests import new_test_user, tagged

from .. import post_init_hook
from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestInstallHooks(GanttNeoCase):

    def test_post_init_adopts_core_dependencies_and_assignees(self):
        """Data that existed before Gantt Master was installed is adopted, not ignored."""
        worker = new_test_user(self.env, login='tkg_legacy', groups='project.group_project_user')
        # simulate pre-install data: write core fields without our sync
        legacy = self.env['project.task'].with_context(tk_gantt_syncing=True)
        legacy.browse(self.task_b.id).write({'depend_on_ids': [Command.link(self.task_a.id)],
                                             'user_ids': [Command.link(worker.id)]})
        self.assertFalse(self.task_b.tk_predecessor_link_ids)
        self.assertFalse(self.task_b.tk_assignment_ids)

        log_count = self.env['tk.gantt.change.log'].search_count([])
        post_init_hook(self.env)

        link = self.task_b.tk_predecessor_link_ids
        self.assertEqual((link.predecessor_task_id, link.link_type, link.lag_value), (self.task_a, 'fs', 0))
        self.assertEqual(self.task_b.tk_assignment_ids.user_id, worker)
        self.assertEqual(self.env['tk.gantt.change.log'].search_count([]), log_count,
                         "adopting existing data is not a user change")
        # running it twice changes nothing
        post_init_hook(self.env)
        self.assertEqual(self.task_b.tk_predecessor_link_ids, link)
