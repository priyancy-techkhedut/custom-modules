# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Gantt screen in a real browser: hoot unit tests, tours (LTR and RTL),
screenshots and the render benchmark."""
import base64
import contextlib
import json
import os
from datetime import date
from unittest.mock import patch

from odoo import Command, api
from odoo.tests import HttpCase, tagged
from odoo.tests.common import ChromeBrowser
from odoo.tools import config

from odoo.addons.web.tests.test_js import unit_test_error_checker

from .test_workload import make_plan


@contextlib.contextmanager
def screenshots_on_request():
    """The page logs "[SHOT] name" and the browser saves a screenshot (--screenshots dir)."""
    original = ChromeBrowser._handle_console

    def handle(self, type, args=None, stackTrace=None, **kw):  # pylint: disable=redefined-builtin
        text = str(self._from_remoteobject(args[0])) if args else ''
        if text.startswith('[SHOT] '):
            self.take_screenshot(prefix='%s_' % text[7:].strip())
        return original(self, type, args, stackTrace, **kw)

    with patch.object(ChromeBrowser, '_handle_console', handle):
        yield


class GanttUiCase(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        env['ir.config_parameter'].set_param('tk_gantt_neo.auto_reschedule', 'True')
        calendar = env['resource.calendar'].create({'name': 'Tour 40h', 'tz': 'UTC'})
        cls.project = env['project.project'].create({
            'name': 'Tour Tower', 'tk_calendar_id': calendar.id, 'privacy_visibility': 'employees',
            'date_start': date(2026, 10, 5), 'date': date(2027, 3, 31),
        })
        Task = env['project.task']
        cls.phase = Task.create({'name': 'Tour Phase', 'project_id': cls.project.id, 'sequence': 1,
                                 'tk_progress_mode': 'subtask', 'user_ids': [Command.clear()]})
        cls.dig = Task.create({'name': 'Tour Dig', 'project_id': cls.project.id, 'parent_id': cls.phase.id,
                               'sequence': 2, 'tk_duration': 3, 'user_ids': [Command.set(env.ref('base.user_admin').ids)]})
        cls.pour = Task.create({'name': 'Tour Pour', 'project_id': cls.project.id, 'parent_id': cls.phase.id,
                                'sequence': 3, 'tk_duration': 2, 'user_ids': [Command.clear()]})
        cls.done = Task.create({'name': 'Tour Handover', 'project_id': cls.project.id, 'sequence': 4,
                                'tk_is_milestone': True, 'user_ids': [Command.clear()]})
        env['tk.gantt.link'].create([
            {'predecessor_task_id': cls.dig.id, 'successor_task_id': cls.pour.id},
            {'predecessor_task_id': cls.pour.id, 'successor_task_id': cls.done.id},
        ])
        env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestGanttUi(GanttUiCase):

    def test_hoot_unit_tests(self):
        """Hoot tests of the render core: time scale, viewport, store, scene, links, SVG parity."""
        self.browser_js(
            '/web/tests?headless&loglevel=2&preset=desktop&timeout=15000&filter=%40tk_gantt_neo',
            "", "", login='admin', timeout=900,
            success_signal="[HOOT] test suite succeeded",
            error_checker=unit_test_error_checker,
        )

    def test_gantt_tour(self):
        """Phase 3 exit: the plan renders at every zoom level; outline, toggles, theme, selection."""
        self.start_tour('/odoo/action-project.open_view_project_all/%s' % self.project.id, 'tk_gantt_neo_tour',
                        login='admin')
        view = self.env['tk.gantt.view.config'].search([('user_id', '=', self.env.ref('base.user_admin').id),
                                                       ('project_id', '=', self.project.id)])
        self.assertTrue(view, "the screen saved the view")
        self.assertIn(self.phase.id, view.ui_state.get('collapsed', []))

    def test_gantt_tour_rtl(self):
        """The same screen, right to left (Arabic, Hebrew, Persian)."""
        self.start_tour('/odoo/action-project.open_view_project_all/%s' % self.project.id, 'tk_gantt_neo_tour_rtl',
                        login='admin')

    def test_gantt_edit_tour(self):
        """Phase 4 exit: edits round-trip (keyboard, drag, links, details, inbox), conflicts per plan 6.6."""
        permit = self.env['project.task'].create({'name': 'Tour Permit', 'project_id': self.project.id,
                                                  'sequence': 5, 'user_ids': [Command.clear()]})
        self.start_tour('/odoo/action-project.open_view_project_all/%s' % self.project.id, 'tk_gantt_neo_edit_tour',
                        login='admin')
        self.assertTrue(permit.tk_start, "scheduled from the inbox")
        self.assertEqual(self.pour.tk_duration, 6, "after Reload, the other tab's duration")
        self.assertIn(self.done, self.dig.tk_successor_link_ids.successor_task_id, "the keyboard link")
        self.assertFalse(permit.tk_predecessor_link_ids, "the drawn link was removed again")
        logs = self.env['tk.gantt.change.log'].search([('project_id', '=', self.project.id), ('source', '=', 'gantt')])
        self.assertTrue(logs, "edits from the Gantt are logged as such")

    def test_gantt_workload_tour(self):
        """Phase 5: the workload pane, staffing from the details panel, levelling from the toolbar."""
        self.start_tour('/odoo/action-project.open_view_project_all/%s' % self.project.id,
                        'tk_gantt_neo_workload_tour', login='admin')
        self.assertTrue(self.pour.tk_assignment_ids, "assigned, removed, then put back by undo")
        self.assertEqual(self.pour.tk_assignment_ids.units, 50, "the undo brings back the half-time assignment")
        self.assertTrue(self.pour.tk_effort_driven)

    def test_gantt_report_tour(self):
        """Phase 6: summary, driving path, the four exports, a baseline from the Gantt, variance, history."""
        self.start_tour('/odoo/action-project.open_view_project_all/%s' % self.project.id,
                        'tk_gantt_neo_report_tour', login='admin')
        self.assertEqual(self.project.tk_current_baseline_id.name, 'Tour Signed')

    def test_gantt_edit_tour_rtl(self):
        start = self.dig.tk_start
        self.start_tour('/odoo/action-project.open_view_project_all/%s' % self.project.id,
                        'tk_gantt_neo_edit_tour_rtl', login='admin')
        self.assertEqual(self.dig.tk_start, start, "moved, then undone")


SCREEN_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const until = async (selector) => {
        for (let i = 0; i < 150 && !document.querySelector(selector); i++) { await wait(100); }
    };
    const shot = async (name) => { await wait(700); console.log('[SHOT] ' + name + '_' + DIR); await wait(900); };
    const DIR = %(direction)s;
    if (DIR === 'rtl') { localStorage.setItem('tk_gantt_neo.direction', 'rtl'); }
    else { localStorage.removeItem('tk_gantt_neo.direction'); }
    document.querySelector('button[name=action_tk_open_gantt]').click();
    await until('.o_gantt_neo[data-status=ready] .o_gantt_neo_row');
    document.querySelector('.o_gantt_neo_fit').click();
    await shot('fit');
    // select Pile driving: the zoom presets keep the selected task in view
    const row = [...document.querySelectorAll('.o_gantt_neo_row')].find((el) => el.textContent.includes('Pile driving'));
    if (row) { row.click(); }
    for (const zoom of ['hour', 'day', 'week', 'month', 'quarter', 'year']) {
        document.querySelector('.o_gantt_neo_zoom[data-zoom=' + zoom + ']').click();
        await shot('zoom_' + zoom);
    }
    document.querySelector('.o_gantt_neo_zoom[data-zoom=week]').click();
    document.querySelector('[data-toggle=baseline]').click();
    document.querySelector('[data-toggle=float]').click();
    await shot('baseline_float');
    // Phase 4: editing tools
    document.querySelector('[data-toggle=baseline]').click();
    document.querySelector('[data-toggle=float]').click();
    document.querySelector('[data-panel=inspector]').click();
    document.querySelector('[data-panel=inbox]').click();
    const find = (text) => [...document.querySelectorAll('.o_gantt_neo_row')].find((el) => el.textContent.includes(text));
    await wait(300);
    find('Pile driving')?.click();
    await shot('edit_panels');
    const key = (name) => document.querySelector('.o_gantt_neo_scroller').dispatchEvent(
        new KeyboardEvent('keydown', { key: name, bubbles: true, cancelable: true }));
    key('l');
    key('ArrowDown');
    key('ArrowDown');
    await shot('link_mode');
    key('Escape');
    document.querySelector('[data-panel=inspector]').click();
    document.querySelector('[data-panel=inbox]').click();
    // Phase 5: the workload under the chart, then one person's tasks outlined
    document.querySelector('[data-toggle=workload]').click();
    await until('.o_gantt_neo_workload_row');
    await shot('workload');
    [...document.querySelectorAll('.o_gantt_neo_workload_row')].find((el) => el.textContent.includes('Kabir'))?.click();
    await shot('workload_kabir');
    document.querySelector('[data-toggle=workload]').click();
    // Phase 6: the summary, what drives the topping out, the export menu, a PDF
    document.querySelector('[data-panel=summary]').click();
    await until('.o_gantt_neo_summary[data-loaded="1"]');
    find('Foundation inspection')?.click();
    document.querySelector('[data-toggle=driving]').click();
    await shot('summary_driving');
    document.querySelector('.o_gantt_neo_export').click();
    await until('.o_gantt_neo_export_menu');
    await shot('export_menu');
    document.querySelector('.o_gantt_neo_export_menu .o_gantt_neo_export_pdf').click();
    await until('.o_gantt_neo[data-exported=pdf]');
    // A4: the tower's rows on two pages
    document.querySelector('.o_gantt_neo_export').click();
    await until('.o_gantt_neo_export_menu');
    document.querySelector('.o_gantt_neo_export_menu .o_gantt_neo_export_pdf_a4').click();
    await until('.o_gantt_neo[data-exporting="1"]');
    await until('.o_gantt_neo[data-exported=pdf][data-exporting="0"]');
    document.querySelector('[data-toggle=driving]').click();
    document.querySelector('[data-panel=summary]').click();
    localStorage.removeItem('tk_gantt_neo.direction');
    console.log('test successful');
})();
"""


PARITY_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const root = () => document.querySelector('.o_gantt_neo');
    const until = async (test, what) => {
        for (let i = 0; i < 400; i++) { if (test()) { return; } await wait(50); }
        throw new Error('timeout: ' + what);
    };
    document.querySelector('button[name=action_tk_open_gantt]').click();
    await until(() => document.querySelector('.o_gantt_neo[data-status=ready] .o_gantt_neo_row'), 'the plan');
    const key = (name, options = {}) => document.querySelector('.o_gantt_neo_scroller').dispatchEvent(
        new KeyboardEvent('keydown', { key: name, bubbles: true, cancelable: true, ...options }));
    const writes = () => Number(root().dataset.writes);
    const idle = () => root().dataset.pending === '0' && root().dataset.reloading === '0';
    const focused = () => document.querySelector('.o_gantt_neo_row.o_focused');
    // summary, unscheduled, locked, done, started: not moved with the arrows; milestones have no duration
    const FIXED = 1 | 16 | 32 | 128 | 256;
    const MILESTONE = 2;
    const wrong = [];
    let tasks = 0;
    // the counters start again with each project: add them up
    const total = { writes: 0, exact: 0 };
    const count = () => {
        total.writes += writes();
        total.exact += Number(root().dataset.exact);
    };
    const select = document.querySelector('.o_gantt_neo_project');
    const projects = [...select.options].map((option) => [option.value, option.textContent])
        .filter(([, name]) => /Riverside|ERP Rollout|Product Launch/.test(name));
    for (const [projectId, projectName] of projects) {
        if (select.value !== projectId) {
            count();
            select.value = projectId;
            select.dispatchEvent(new Event('change', { bubbles: true }));
            await wait(100);
            await until(() => root().dataset.status === 'ready' && idle(), 'project ' + projectName);
        }
        document.querySelector('[data-outline=expand]').click();
        await wait(150);
        document.querySelector('.o_gantt_neo_row').click();
        await until(focused, 'the first row selected');
        const seen = new Set();
        for (let i = 0; i < 500; i++) {
            await until(idle, 'idle');
            const current = focused();
            if (!current || seen.has(current.dataset.id)) { break; }
            seen.add(current.dataset.id);
            const flags = Number(current.dataset.flags);
            if (!(flags & FIXED)) {
                tasks++;
                const edits = [['ArrowRight', {}], ['z', { ctrlKey: true }]];
                if (!(flags & MILESTONE)) {
                    edits.push(['ArrowRight', { shiftKey: true }], ['z', { ctrlKey: true }]);
                }
                for (const [name, options] of edits) {
                    const before = writes();
                    key(name, options);
                    await until(() => writes() > before && idle(), name + ' on ' + current.textContent.trim());
                    if (root().dataset.corrected) {
                        wrong.push(projectName + ' / ' + current.textContent.trim().slice(0, 40) + ' / '
                                   + (options.shiftKey ? 'longer' : options.ctrlKey ? 'undo' : 'move')
                                   + ' -> ' + root().dataset.corrected);
                    }
                }
            }
            const id = current.dataset.id;
            key('ArrowDown');
            // the next row, or the same one at the end of the plan
            for (let n = 0; n < 20 && focused()?.dataset.id === id; n++) { await wait(25); }
        }
    }
    count();
    const result = { projects: projects.length, tasks, ...total, wrong };
    result.ratio = result.writes ? result.exact / result.writes : 0;
    console.log('[PARITY] ' + JSON.stringify(result));
    if (result.writes >= 40 && result.ratio >= 0.95) {
        console.log('test successful');
    } else {
        console.error('[PARITY] the browser guessed ' + result.exact + ' of ' + result.writes + ' answers');
    }
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestPrediction(HttpCase):
    """Phase 4 exit: the browser's guess matches the server on 95 %+ of edits on the demo plan.

    In the three demo projects, every task that can move is moved one working day and made one
    working day longer with the keyboard, each time undone: every answer from the server is
    compared with what the browser showed before it came.
    """

    def test_prediction_matches_the_server(self):
        project = self.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False)
        if not project:
            self.skipTest("needs the demo data")
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % project.id, PARITY_CODE,
                        "!!document.querySelector('button[name=action_tk_open_gantt]')", login='admin', timeout=900)


@tagged('post_install', '-at_install', '-standard', 'tk_gantt_screens')
class TestGanttScreens(GanttUiCase):
    """Screenshots of the demo tower at every zoom, LTR and RTL.

    ./odoo-bin ... --test-tags tk_gantt_screens --screenshots=DIR
    """

    def _screens(self, direction):
        project = self.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False) or self.project
        Export = type(self.env['tk.gantt.export'])
        original = Export.gantt_neo_export_pdf

        exports = []

        @api.model
        def export_pdf(model, project_id, svg, options=None):
            # Odoo 18: wkhtmltopdf fetches the report assets from this server, which waits for the
            # test cursor held by this very request. The browser gets the HTML (as in every test);
            # the real PDF is rendered below, from the test, once the browser is done.
            exports.append((project_id, svg, options))
            return original(model, project_id, svg, options)

        with screenshots_on_request(), patch.object(Export, 'gantt_neo_export_pdf', export_pdf):
            self.browser_js('/odoo/action-project.open_view_project_all/%s' % project.id,
                            SCREEN_CODE % {'direction': json.dumps(direction)},
                            "!!document.querySelector('button[name=action_tk_open_gantt]')",
                            login='admin', timeout=240)
        folder = config['screenshots']
        os.makedirs(folder, exist_ok=True)
        for project_id, svg, options in exports:
            # a real PDF (tests get HTML otherwise), kept next to the screenshots
            result = original(self.env['tk.gantt.export'].with_context(force_report_rendering=True),
                              project_id, svg, options)
            paper = (options or {}).get('paper', 'a3')
            with open(os.path.join(folder, 'export_%s_%s.pdf' % (paper, direction)), 'wb') as file:
                file.write(base64.b64decode(result['data']))

    def test_screens_ltr(self):
        self._screens('ltr')

    def test_screens_rtl(self):
        self._screens('rtl')


@tagged('post_install', '-at_install', '-standard', 'tk_gantt_perf')
class TestRenderPerformance(HttpCase):
    """Phase 3 exit: 60 fps pan and zoom on 10,000 tasks / 25,000 links (p95 frame < 16 ms)."""

    def test_render_benchmark(self):
        self.browser_js('/tk_gantt_neo/static/tests/bench/render_bench.html', '', '', timeout=300,
                        success_signal='[BENCH] passed')



WORKLOAD_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const until = async (test, what) => {
        for (let i = 0; i < 300; i++) { if (test()) { return; } await wait(50); }
        throw new Error('timeout: ' + what);
    };
    const expected = %(expected)s;
    localStorage.removeItem('tk_gantt_neo.direction');
    document.querySelector('button[name=action_tk_open_gantt]').click();
    await until(() => document.querySelector('.o_gantt_neo[data-status=ready]'), 'the plan');
    if (!document.querySelector('.o_gantt_neo_workload')) {
        document.querySelector('[data-toggle=workload]').click();
    }
    await until(() => document.querySelector('.o_gantt_neo_workload[data-totals]'), 'the workload');
    const got = JSON.parse(document.querySelector('.o_gantt_neo_workload').dataset.totals);
    const problems = [];
    for (const [id, [capacity, demand]] of Object.entries(expected)) {
        const [c, d] = got[id] || [];
        if (Math.abs(c - capacity) > 0.01 || Math.abs(d - demand) > 0.01) {
            problems.push(id + ': server ' + capacity + ' / ' + demand + ' h, browser ' + c + ' / ' + d + ' h');
        }
    }
    console.log('[WORKLOAD] ' + JSON.stringify({ expected, got }));
    if (problems.length || Object.keys(got).length !== Object.keys(expected).length) {
        console.error('[WORKLOAD] ' + (problems.join('; ') || 'not the same resources'));
    } else {
        console.log('test successful');
    }
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestWorkloadParity(HttpCase):
    """Phase 5 exit, in the browser: the heatmap's hours are the server's hours (5 people,
    40 tasks, time off), resource by resource over the whole plan."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.calendar = cls.env['resource.calendar'].create({'name': 'Parity 40h UTC', 'tz': 'UTC'})
        cls.project = cls.env['project.project'].create({'name': 'Workload Parity', 'tk_calendar_id': cls.calendar.id})
        cls.people, cls.tasks, cls.plan = make_plan(cls.env, cls.project, cls.calendar, cls.env.company)

    def test_heatmap_hours_are_the_server_hours(self):
        payload = self.env['tk.gantt.payload'].gantt_neo_payload([self.project.id])
        meta = payload['meta']
        lo = meta['project_start'] - meta['project_start'] % 86400
        hi = meta['project_finish'] - (meta['project_finish'] - 1) % 86400 + 86399
        table = self.env['tk.gantt.payload']._tk_workload(self.project, lo, hi, tz='UTC')
        expected = {str(resource_id): [round(sum(cell['capacity'] for cell in cells.values()), 2),
                                       round(sum(cell['demand'] for cell in cells.values()), 2)]
                    for resource_id, cells in table.items()}
        self.assertEqual(len(expected), 5)
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % self.project.id,
                        WORKLOAD_CODE % {'expected': json.dumps(expected)},
                        "!!document.querySelector('button[name=action_tk_open_gantt]')", login='admin', timeout=120)


MEMORY_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const root = () => document.querySelector('.o_gantt_neo');
    const until = async (test, what) => {
        for (let i = 0; i < 600; i++) { if (test()) { return; } await wait(25); }
        throw new Error('timeout: ' + what);
    };
    const ready = (id) => root()?.dataset.status === 'ready' && root().dataset.reloading === '0'
                          && (!id || root().dataset.project === id);
    // a full collection, several times: what is still there is held by something
    const heap = async () => {
        for (let i = 0; i < 4; i++) { window.gc(); await wait(60); }
        return performance.memory.usedJSHeapSize;
    };
    // every Map, Set, array and plain object the Gantt's components hold, three levels down
    const containers = () => {
        const found = [];
        const walk = (node) => {
            if (!node) { return; }
            if (node.component?.constructor?.name?.startsWith('GanttNeo')) { found.push(node.component); }
            for (const child of Object.values(node.children || {})) { walk(child); }
        };
        walk(odoo.__WOWL_DEBUG__.root.__owl__);
        const out = {};
        const seen = new WeakSet();
        const measure = (value, path, depth) => {
            if (!value || typeof value !== 'object' || seen.has(value) || value instanceof Node) { return; }
            seen.add(value);
            if (value instanceof Map || value instanceof Set) { out[path] = value.size; return; }
            if (Array.isArray(value)) { out[path] = value.length; return; }
            if (value.constructor === Object) { out[path] = Object.keys(value).length; }
            if (depth > 0) {
                for (const [key, child] of Object.entries(value)) {
                    if (!['env', 'props', '__owl__'].includes(key)) { measure(child, path + '.' + key, depth - 1); }
                }
            }
        };
        found.forEach((component) => measure(component, component.constructor.name, 3));
        return out;
    };
    const click = (selector) => document.querySelector(selector).click();
    document.querySelector('button[name=action_tk_open_gantt]').click();
    await until(() => ready(), 'the Gantt');
    const select = () => document.querySelector('.o_gantt_neo_project');
    const ids = [...select().options].filter((option) => %(names)s.includes(option.textContent.trim()))
        .map((option) => option.value);
    if (ids.length !== %(count)s) { throw new Error('projects found: ' + ids.length); }
    // every project once, with the summary, the details and the workload opened and closed
    const round = async () => {
        for (const id of ids) {
            select().value = id;
            select().dispatchEvent(new Event('change', { bubbles: true }));
            await until(() => ready(id), 'project ' + id);
            click('[data-panel=summary]');
            await until(() => document.querySelector('.o_gantt_neo_summary[data-loaded="1"]'), 'the summary');
            click('[data-panel=summary]');
            click('[data-panel=inspector]');
            document.querySelector('.o_gantt_neo_row')?.click();
            await wait(30);
            click('[data-panel=inspector]');
            click('[data-toggle=workload]');
            await until(() => document.querySelector('.o_gantt_neo_workload'), 'the workload');
            await wait(30);
            click('[data-toggle=workload]');
            await until(() => ready(id) && !document.querySelector('.o_gantt_neo_workload'), 'workload closed');
        }
    };
    for (let i = 0; i < 4; i++) { await round(); }   // warm: compiled code, caches of the session
    const before = await heap();
    const nodesBefore = document.getElementsByTagName('*').length;
    const sizesBefore = containers();
    for (let i = 0; i < %(rounds)s; i++) { await round(); }
    const after = await heap();
    const nodesAfter = document.getElementsByTagName('*').length;
    const sizesAfter = containers();
    const grew = Object.keys(sizesAfter).filter((key) => sizesAfter[key] > (sizesBefore[key] || 0) + 2)
        .map((key) => key + ' ' + (sizesBefore[key] || 0) + ' -> ' + sizesAfter[key]);
    const switches = %(rounds)s * ids.length;
    const result = { switches, perSwitch: Math.round((after - before) / switches), nodesBefore, nodesAfter,
                     containers: Object.keys(sizesAfter).length, grew };
    console.log('[MEM] ' + JSON.stringify(result));
    if (result.perSwitch < %(per_switch)s && nodesAfter <= nodesBefore + 20 && result.containers > 30 && !grew.length) {
        console.log('test successful');
    } else {
        console.error('[MEM] something piles up: ' + JSON.stringify(result));
    }
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestGanttMemory(GanttUiCase):
    """Phase 7: switching projects and panels again and again piles nothing up: no list, map or
    set of the Gantt's components grows, the page keeps its elements, and the heap after a full
    collection grows by less than 64 KB a switch (measured 3-21 KB: compiled code and Odoo's own
    bookkeeping; a plan kept by mistake is more than 100 KB).

    Not tested: that a closed Gantt is freed. In this browser Odoo's own views stay in memory
    after you leave them too (pitfall 48), so it would test Odoo, not Gantt Master."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.calendar = cls.env['resource.calendar'].create({'name': 'Memory 40h UTC', 'tz': 'UTC'})
        cls.plans = cls.env['project.project'].create([
            {'name': 'Memory Plan %d' % n, 'tk_calendar_id': cls.calendar.id, 'privacy_visibility': 'employees'}
            for n in (1, 2)])
        for plan in cls.plans:
            make_plan(cls.env, plan, cls.calendar, cls.env.company)

    def test_switching_projects_does_not_pile_up(self):
        names = [self.project.name] + self.plans.mapped('name')
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % self.project.id,
                        MEMORY_CODE % {'names': json.dumps(names), 'count': len(names), 'rounds': 8,
                                       'per_switch': 64 * 1024},
                        "!!document.querySelector('button[name=action_tk_open_gantt]')", login='admin', timeout=300)



A11Y_CODE = """
(async () => {
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const root = () => document.querySelector('.o_gantt_neo');
    const until = async (test, what) => {
        for (let i = 0; i < 600; i++) { if (test()) { return; } await wait(25); }
        throw new Error('timeout: ' + what);
    };
    const ready = () => root()?.dataset.status === 'ready' && root().dataset.reloading === '0';
    const click = (selector) => document.querySelector(selector).click();
    const rgb = (value) => {
        const probe = document.createElement('span');
        probe.style.color = value;
        document.body.appendChild(probe);
        const parts = getComputedStyle(probe).color.match(/[\\d.]+/g).slice(0, 3).map(Number);
        probe.remove();
        return parts;
    };
    const luminance = (color) => {
        const [r, g, b] = color.map((v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const contrast = (a, b) => {
        const [la, lb] = [luminance(rgb(a)), luminance(rgb(b))];
        return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
    };
    const visible = (el) => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
    const describe = (el) => el.tagName.toLowerCase() + '.' + [...el.classList].slice(0, 3).join('.');
    const named = (el) => {
        if (el.getAttribute('aria-label')?.trim() || el.getAttribute('title')?.trim()) { return true; }
        const by = el.getAttribute('aria-labelledby');
        if (by && by.split(/\\s+/).some((id) => document.getElementById(id)?.textContent.trim())) { return true; }
        if (!['INPUT', 'SELECT', 'TEXTAREA'].includes(el.tagName) && el.textContent.trim()) { return true; }
        return [...(el.labels || [])].some((label) => label.textContent.trim()) || !!el.placeholder?.trim();
    };

    document.querySelector('button[name=action_tk_open_gantt]').click();
    await until(ready, 'the Gantt');
    // everything open: the details of a task, the workload, the export menu (the summary is a panel too)
    click('[data-panel=inspector]');
    document.querySelector('.o_gantt_neo_row:not(.o_gantt_neo_row_summary)')?.click();
    [...document.querySelectorAll('.o_gantt_neo_row')].find((row) => row.textContent.includes('Tour Dig'))?.click();
    await until(() => document.querySelector('.o_gantt_neo_inspector input'), 'the details');
    click('[data-toggle=workload]');
    await until(() => document.querySelector('.o_gantt_neo_workload'), 'the workload');
    click('.o_gantt_neo_export');
    await until(() => document.querySelector('.o_gantt_neo_export_menu'), 'the export menu');
    const problems = [];
    const scopes = () => [...document.querySelectorAll('.o_gantt_neo, .o_gantt_neo_export_menu')];
    const controls = scopes().flatMap((scope) => [...scope.querySelectorAll(
        'button, a[href], input:not([type=hidden]), select, textarea, [role=button], [tabindex]:not([tabindex="-1"])')])
        .filter(visible);
    for (const el of controls.filter((el) => !named(el))) {
        problems.push('no name: ' + describe(el));
    }
    for (const icon of scopes().flatMap((scope) => [...scope.querySelectorAll('.fa')])) {
        if (icon.getAttribute('aria-hidden') !== 'true' && !icon.getAttribute('aria-label') && !icon.getAttribute('title')) {
            problems.push('icon read aloud without a name: ' + describe(icon));
        }
    }
    if (!document.querySelector('.o_gantt_neo canvas[role=img][aria-label]')) { problems.push('the chart has no name'); }
    if (!document.querySelector('.o_gantt_neo_scroller[aria-label][tabindex="0"]')) { problems.push('the chart cannot be reached with Tab'); }
    if (!document.querySelector('.o_gantt_neo [aria-live]')) { problems.push('no live region for announcements'); }
    click('.o_gantt_neo_export');
    click('[data-panel=inspector]');
    click('[data-toggle=workload]');
    click('[data-panel=summary]');
    await until(() => document.querySelector('.o_gantt_neo_summary[data-loaded="1"]'), 'the summary');
    for (const el of [...document.querySelectorAll('.o_gantt_neo_summary a, .o_gantt_neo_summary button')].filter((el) => !named(el))) {
        problems.push('no name: ' + describe(el));
    }
    click('[data-panel=summary]');

    // every theme on the menu, as the screen draws it
    const select = document.querySelector('.o_gantt_neo_theme');
    const themes = [...select.options].map((option) => [option.value, option.textContent.trim()]).filter(([value]) => value);
    for (const [value, name] of themes) {
        select.value = value;
        select.dispatchEvent(new Event('change', { bubbles: true }));
        await wait(150);
        await until(ready, 'theme ' + name);
        const style = getComputedStyle(root());
        const token = (key) => style.getPropertyValue('--gantt-neo-' + key).trim();
        const need = (fg, bg, min) => {
            const ratio = contrast(token(fg), token(bg));
            if (ratio < min) { problems.push(name + ': ' + fg + ' on ' + bg + ' ' + ratio.toFixed(2) + ' < ' + min); }
        };
        for (const text of ['text', 'text-muted']) {
            for (const ground of ['bg', 'surface', 'weekend-bg']) { need(text, ground, name === 'High Contrast' ? 7 : 4.5); }
        }
        need('selection-text', 'selection', 4.5);
        for (const line of ['focus', 'link', 'today-line']) { need(line, 'bg', 3); }
    }
    console.log('[A11Y] ' + JSON.stringify({ controls: controls.length, themes: themes.length, problems }));
    if (!problems.length && controls.length > 40 && themes.length >= 9) {
        console.log('test successful');
    } else {
        console.error('[A11Y] ' + problems.join(' | '));
    }
})();
"""


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestGanttAccessibility(GanttUiCase):
    """Phase 7, accessibility: every control of the Gantt has a name a screen reader can say,
    icons are silent or named, the chart can be reached with Tab and announces changes, and
    every theme on the menu draws text at 4.5:1 (High Contrast 7:1), lines and the focus ring
    at 3:1 (WCAG 2.2 AA; the colours are checked as the browser computes them)."""

    def test_gantt_accessibility(self):
        self.browser_js('/odoo/action-project.open_view_project_all/%s' % self.project.id, A11Y_CODE,
                        "!!document.querySelector('button[name=action_tk_open_gantt]')", login='admin', timeout=300)
