# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""In the browser: the S-curve on the project form, the earned value card in the Gantt's
summary and its S-curve dialog (the S-curve geometry: Hoot, in test_gantt_ui)."""
from odoo.tests import HttpCase, tagged
from .common import office_week


UI_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const until = async (selector, what) => {
        for (let i = 0; i < 300; i++) { if (document.querySelector(selector)) { return; } await wait(50); }
        throw new Error('timeout: ' + (what || selector));
    };
    const click = async (selector) => { await until(selector); document.querySelector(selector).click(); };
    await click('.o_notebook .nav-link[name=tk_gantt_evm]');
    await until('.o_tk_evm_scurve[data-loaded="1"] svg path.o_pv[d^="M"]', 'the S-curve on the form');
    await until('.o_field_widget[name=tk_evm_cpi]');
    await click('button[name=action_tk_open_gantt]');
    await until('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 'the Gantt');
    await click('[data-panel=summary]');
    await until('.o_gantt_neo_summary[data-loaded="1"] .o_kpi_evm', 'the earned value card');
    if (!/0\\.83/.test(document.querySelector('.o_kpi_evm').textContent)) { throw new Error('SPI / CPI not shown'); }
    await click('.o_kpi_evm .o_tk_evm_open');
    await until('.modal .o_tk_evm_scurve[data-loaded="1"] .o_tk_evm_figures', 'the S-curve dialog');
    await click('.modal .btn-close');
    await click('[data-panel=summary]');
    console.log('test successful');
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestEvmUi(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        calendar = env['resource.calendar'].create({'name': 'EVM UI 40h', 'tz': 'UTC', 'attendance_ids': office_week()})
        cls.project = env['project.project'].create({'name': 'EVM Tower', 'tk_calendar_id': calendar.id,
                                                     'privacy_visibility': 'employees'})
        welder = env['resource.resource'].create({'name': 'EVM Welder', 'calendar_id': calendar.id, 'tz': 'UTC',
                                                  'tk_hourly_cost': 50.0})
        Task = env['project.task'].with_context(tk_gantt_no_schedule=True)
        task = Task.create({'name': 'EVM Steel', 'project_id': cls.project.id, 'user_ids': [],
                            'tk_schedule_mode': 'manual', 'tk_start': '2026-10-05 08:00:00',
                            'tk_end': '2026-10-09 17:00:00', 'tk_fixed_cost': 3000.0})
        env['tk.gantt.assignment'].create({'task_id': task.id, 'resource_id': welder.id})
        cls.project.tk_status_date = '2026-10-07 17:00:00'
        env['tk.gantt.baseline']._tk_capture(cls.project, name='Budget', baseline_type='full')
        task.write({'tk_progress': 50.0, 'tk_other_actual_cost': 3000.0})

    def test_s_curve_on_the_form_and_in_the_gantt(self):
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % self.project.id, UI_CODE,
                        "!!document.querySelector('.o_notebook')", login='admin', timeout=180)

