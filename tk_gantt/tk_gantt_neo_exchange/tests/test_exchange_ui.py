# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""In the browser: the export menu's MS Project, iCal and import entries, the import form with
its report; over HTTP: the milestone feed."""

from odoo.tests import HttpCase, tagged
from odoo.tools import BinaryBytes

from .common import TZ, fixture

GANTT_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const until = async (selector, what) => {
        for (let i = 0; i < 300; i++) { if (document.querySelector(selector)) { return; } await wait(50); }
        throw new Error('timeout: ' + (what || selector));
    };
    const click = async (selector) => { await until(selector); document.querySelector(selector).click(); };
    await click('button[name=action_tk_open_gantt]');
    await until('.o_gantt_neo[data-status=ready] .o_gantt_neo_row', 'the Gantt');
    for (const kind of ['mspdi', 'ical']) {
        await click('.o_gantt_neo_export');
        await click('.o_gantt_neo_export_' + kind);
        await until('.o_gantt_neo[data-exported=' + kind + ']', 'the ' + kind + ' export');
    }
    await click('.o_gantt_neo_export');
    await click('.o_gantt_neo_import');
    await until('.o_tk_exchange_form .o_field_widget[name=file]', 'the import form');
    console.log('test successful');
})();
"""

REPORT_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const until = async (selector, what) => {
        for (let i = 0; i < 300; i++) { if (document.querySelector(selector)) { return; } await wait(50); }
        throw new Error('timeout: ' + (what || selector));
    };
    await until('.o_tk_exchange_report .o_tk_match[data-match=all]', 'the report: every date as in the file');
    if (!/12 of 12/.test(document.querySelector('.o_tk_exchange_report').textContent.replace(/\\s+/g, ' '))) {
        throw new Error('the count of matching tasks is missing');
    }
    document.querySelector('.o_notebook .nav-link[name=calendars]').click();
    await until('.o_field_widget[name=calendar_ids] .o_data_row', 'the calendar mapping');
    document.querySelector('.o_notebook .nav-link[name=resources]').click();
    await until('.o_field_widget[name=resource_ids] .o_data_row', 'the resource mapping');
    if (!document.querySelector('button[name=action_open_gantt]')) { throw new Error('no Open in Gantt'); }
    console.log('test successful');
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestExchangeUi(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.ref('base.user_admin').tz = TZ
        job = cls.env['tk.gantt.exchange.job'].create({
            'file': BinaryBytes(fixture('office_fitout.xml')), 'filename': 'office_fitout.xml', 'tz': TZ})
        job.action_analyse()
        job.action_preview()
        job.action_import()
        cls.job = job
        cls.project = job.project_id
        cls.project.privacy_visibility = 'employees'

    def test_gantt_menu(self):
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % self.project.id, GANTT_CODE,
                        "!!document.querySelector('.o_form_view')", login='admin', timeout=180)

    def test_import_report(self):
        self.browser_js('/odoo/action-tk_gantt_neo_exchange.tk_gantt_exchange_job_action/%s' % self.job.id,
                        REPORT_CODE, "!!document.querySelector('.o_form_view')", login='admin', timeout=120)

    def test_milestone_feed(self):
        url = '/gantt_neo/milestones/%s/%s.ics'
        self.assertEqual(self.url_open(url % (self.project.id, 'nothing')).status_code, 404, "not published")
        self.project.action_tk_ical_enable()
        token = self.project.tk_ical_token
        response = self.url_open(url % (self.project.id, token))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers['Content-Type'].startswith('text/calendar'))
        self.assertIn('SUMMARY:Move in', response.text)
        wrong = token[:-1] + ('A' if token[-1] != 'A' else 'B')  # one character off
        self.assertEqual(self.url_open(url % (self.project.id, wrong)).status_code, 404)
        self.project.action_tk_ical_disable()
        self.assertEqual(self.url_open(url % (self.project.id, token)).status_code, 404)
