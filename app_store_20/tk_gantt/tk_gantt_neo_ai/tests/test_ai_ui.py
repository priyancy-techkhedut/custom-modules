# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""In the browser: the Gantt's AI button, the wizard, the report it writes (from templates: no key)."""
from datetime import date

from odoo.tests import HttpCase, tagged
from odoo.addons.tk_gantt_neo.tests.common import office_week

UI_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const until = async (selector, what) => {
        for (let i = 0; i < 400; i++) { if (document.querySelector(selector)) { return; } await wait(50); }
        throw new Error('timeout: ' + (what || selector));
    };
    const click = async (selector) => { await until(selector); document.querySelector(selector).click(); };
    await click('button[name=action_tk_open_gantt]');
    await until('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 'the Gantt');
    await click('.o_gantt_neo_ai');
    await until('.modal .o_field_widget[name=preview] .alert', 'the wizard with its note');
    await click('.modal button[name=action_run]');
    await until('.o_tk_ai_report .o_tk_ai_figure', 'the report');
    await until('.o_tk_ai_report a.o_tk_ai_chip', 'links to the tasks');
    console.log('test successful');
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestAiUi(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        env['tk.ai.provider'].with_context(active_test=False).search([]).write({'active': False})
        calendar = env['resource.calendar'].create({'name': 'AI UI 40h', 'tz': 'UTC', 'attendance_ids': office_week()})
        cls.project = env['project.project'].create({
            'name': 'AI Tower', 'tk_calendar_id': calendar.id, 'privacy_visibility': 'employees',
            'date_start': date(2026, 10, 5), 'date': date(2026, 10, 30)})
        Task = env['project.task']
        first = Task.create({'name': 'AI Foundations', 'project_id': cls.project.id, 'tk_duration': 3,
                             'user_ids': []})
        second = Task.create({'name': 'AI Frame', 'project_id': cls.project.id, 'tk_duration': 5, 'user_ids': []})
        env['tk.gantt.link'].create({'predecessor_task_id': first.id, 'successor_task_id': second.id})
        env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)

    def test_ask_from_the_gantt(self):
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % self.project.id, UI_CODE,
                        "!!document.querySelector('.o_form_view')", login='admin', timeout=180)
