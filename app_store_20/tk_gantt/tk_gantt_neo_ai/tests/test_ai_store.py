# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Store images of the AI add-on, on the demo tower (tagged -standard):

    ./odoo-bin -d DEMO_DB ... --test-tags tk_gantt_store/tk_gantt_neo_ai --screenshots=DIR
"""
import json
import os

from odoo.tests import HttpCase, tagged
from odoo.tools import config

from odoo.addons.tk_gantt_neo.tests.test_store_screens import store_capture

COMMON = """
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const $ = (selector) => document.querySelector(selector);
    const until = async (selector, what) => {
        for (let i = 0; i < 400; i++) { if ($(selector)) { return; } await wait(50); }
        throw new Error('timeout: ' + (what || selector));
    };
    const rect = (selector) => {
        const box = $(selector)?.getBoundingClientRect();
        return box ? [Math.round(box.left), Math.round(box.top), Math.round(box.width), Math.round(box.height)] : null;
    };
    const shot = async (name, highlights) => {
        await wait(800);
        console.log('[RECTS] ' + name + ' ' + JSON.stringify(highlights.map(rect).filter(Boolean)));
        await wait(100);
        console.log('[SHOT] ' + name);
        await wait(1100);
    };
"""

ASK_CODE = """
(async () => {%s
    localStorage.removeItem('tk_gantt_neo.panels');
    $('button[name=action_tk_open_gantt]').click();
    await until('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 'the Gantt');
    $('.o_gantt_neo_ai').click();
    await until('.modal .o_field_widget[name=preview] .alert', 'the estimate');
    $('.modal .o_field_widget[name=kind] input[value=risk]')?.click();
    await wait(600);
    await shot('ai_01_ask', ['.modal .o_field_widget[name=preview]', '.o_gantt_neo_ai']);
    console.log('test successful');
})();
""" % COMMON

REPORT_CODE = """
(async () => {%s
    await until('.o_tk_ai_report .o_tk_ai_figure', 'the report');
    await shot('ai_02_report', ['.o_tk_ai_figures', '.o_tk_ai_alerts']);
    $('.o_tk_ai_drivers').scrollIntoView({ block: 'center' });
    await shot('ai_03_drivers', ['.o_tk_ai_drivers']);
    console.log('test successful');
})();
""" % COMMON


@tagged('post_install', '-at_install', '-standard', 'tk_gantt_store')
class TestAiStoreScreens(HttpCase):
    browser_size = '1600x1000'

    def test_ai_store_screens(self):
        tower = self.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False)
        risk = self.env['tk.gantt.ai.report'].search([('project_id', '=', tower.id), ('kind', '=', 'risk')], limit=1) \
            if tower else None
        if not risk:
            self.skipTest("needs the demo data")
        self.env['tk.ai.provider'].with_context(active_test=False).search([]).write({'active': False})
        risk._tk_generate()  # today's figures (written from them: no provider is active yet)
        manager = self.env.ref('tk_gantt_neo.demo_user_aarav', raise_if_not_found=False)
        if manager:
            risk.user_id = manager
        # a provider, so the dialog shows its estimate (nothing is sent: the report is not run)
        self.env['tk.ai.provider'].create({'name': 'Claude', 'kind': 'anthropic', 'api_key': 'sk-ant-store-shot'})
        rects = {}
        with store_capture(rects):
            self.browser_js('/odoo/action-project.open_view_project_all/%s' % tower.id, ASK_CODE,
                            "!!document.querySelector('.o_form_view')", login='admin', timeout=300)
            self.browser_js('/odoo/action-tk_gantt_neo_ai.tk_gantt_ai_report_action/%s' % risk.id, REPORT_CODE,
                            "!!document.querySelector('.o_form_view')", login='admin', timeout=300)
        folder = config['screenshots']
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, 'ai_store_rects.json'), 'w', encoding='utf-8') as file:
            json.dump(rects, file, indent=1)
