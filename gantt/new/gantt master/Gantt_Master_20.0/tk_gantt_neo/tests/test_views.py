# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import new_test_user, tagged

from .common import GanttNeoCase

ACTIONS = {
    'tk_gantt_neo.tk_gantt_neo_link_action': 'viewer',
    'tk_gantt_neo.tk_gantt_neo_assignment_action': 'viewer',
    'tk_gantt_neo.tk_gantt_neo_baseline_action': 'viewer',
    'tk_gantt_neo.tk_gantt_neo_change_log_action': 'planner',
    'tk_gantt_neo.tk_gantt_neo_theme_action': 'manager',
    'tk_gantt_neo.tk_gantt_neo_column_action': 'manager',
    'tk_gantt_neo.tk_gantt_neo_view_config_action': 'manager',
}


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestViews(GanttNeoCase):
    """Every screen opens for the role it is meant for (what a login per group would show)."""

    def _users(self):
        return {'viewer': self.user_viewer, 'planner': self.user_planner, 'manager': self.user_manager}

    def test_actions_open_for_their_role(self):
        users = self._users()
        order = ['viewer', 'planner', 'manager']
        for xmlid, lowest_role in ACTIONS.items():
            action = self.env.ref(xmlid)
            view_types = [(False, view_type) for view_type in action.view_mode.split(',')] + [(False, 'search')]
            for role in order[order.index(lowest_role):]:
                with self.subTest(action=xmlid, role=role):
                    Model = self.env[action.res_model].with_user(users[role])
                    views = Model.get_views(view_types)
                    self.assertTrue(views['views'])
                    Model.search_read([], ['display_name'], limit=5)

    def test_task_and_project_forms_for_every_role(self):
        users = dict(self._users(), project_user=self.user_project)
        for role, user in users.items():
            with self.subTest(role=role):
                task_form = self.env['project.task'].with_user(user).get_views([(False, 'form')])
                arch = task_form['views']['form']['arch']
                self.assertEqual('tk_gantt_schedule' in arch, role != 'project_user',
                                 "only Gantt Master users see the Schedule page")
                self.task_a.with_user(user).read(['name', 'tk_start', 'tk_wbs_code'])
                self.env['project.project'].with_user(user).get_views([(False, 'form')])

    def test_settings_need_settings_rights(self):
        menu = self.env.ref('tk_gantt_neo.tk_gantt_neo_menu_settings')
        Menu = self.env['ir.ui.menu']
        self.assertIn(menu.id, Menu.with_user(self.env.ref('base.user_admin'))._visible_menu_ids())
        self.assertNotIn(menu.id, Menu.with_user(self.user_manager)._visible_menu_ids(),
                         "a Gantt administrator without Settings rights must not get a menu that fails")
        self.assertIn(self.env.ref('tk_gantt_neo.tk_gantt_neo_menu_themes').id,
                      Menu.with_user(self.user_manager)._visible_menu_ids())
        admin = new_test_user(self.env, login='tkg_system',
                              groups='base.group_system,tk_gantt_neo.group_gantt_manager')
        views = self.env['res.config.settings'].with_user(admin).get_views([(False, 'form')])
        self.assertIn('tk_gantt_critical_float_days', views['views']['form']['arch'])
