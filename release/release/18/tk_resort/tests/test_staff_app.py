# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import ast
import html
import json
import re
from datetime import timedelta

from odoo.tests import Form, HttpCase, new_test_user, tagged
from odoo.tools import mute_logger

PIXEL = b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
from odoo.tools import mute_logger


class TkResortStaffAppCase(HttpCase):
    """A property with three units, two of them dirty with a departure clean each: one for the housekeeper,
    one for nobody; a third task belongs to a colleague."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # sequence -1: the first property, so the tape chart opens on it
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Staff Lagoon', 'code': 'STAFF', 'sequence': -1})
        cls.unit_type = cls.env['tk.resort.unit.type'].create({
            'name': 'Staff Room', 'code': 'SFR', 'property_id': cls.prop.id, 'sequence': 0})
        Unit = cls.env['tk.resort.unit']
        cls.unit_1, cls.unit_2, cls.unit_3 = Unit.create([
            {'name': f'SF-{i}', 'unit_type_id': cls.unit_type.id, 'sequence': i} for i in (1, 2, 3)])
        cls.housekeeper = new_test_user(cls.env, login='tkr_hk_app', groups='tk_resort.group_tk_resort_housekeeping')
        cls.colleague = new_test_user(cls.env, login='tkr_hk_mate', groups='tk_resort.group_tk_resort_housekeeping')
        cls.desk = new_test_user(cls.env, login='tkr_hk_nope', groups='base.group_user')
        (cls.unit_1 | cls.unit_2).write({'hk_state': 'dirty'})
        Task = cls.env['tk.resort.hk.task']
        day = cls.prop.business_date
        cls.mine = Task.create({'unit_id': cls.unit_1.id, 'date': day, 'kind': 'departure',
                                'user_id': cls.housekeeper.id})
        cls.open_task = Task.create({'unit_id': cls.unit_2.id, 'date': day, 'kind': 'departure'})
        cls.theirs = Task.create({'unit_id': cls.unit_3.id, 'date': day, 'kind': 'stayover',
                                  'user_id': cls.colleague.id})

    def rpc(self, route, **params):
        return self.make_jsonrpc_request(f'/tk_resort/hk/api/{route}', params)


@tagged('post_install', '-at_install', 'tk_resort')
class TestStaffApp(TkResortStaffAppCase):

    def test_app_shell(self):
        self.authenticate('tkr_hk_app', 'tkr_hk_app')
        page = self.url_open('/tk_resort/hk')
        self.assertEqual(page.status_code, 200)
        self.assertTrue(page.text.startswith('<!DOCTYPE html>'), "standards mode, not printed as text")
        self.assertIn('/tk_resort/hk/manifest.webmanifest', page.text)
        self.assertIn('hk-labels', page.text)
        manifest = self.url_open('/tk_resort/hk/manifest.webmanifest').json()
        self.assertEqual((manifest['start_url'], manifest['display']), ('/tk_resort/hk', 'standalone'))
        worker = self.url_open('/tk_resort/hk/sw.js')
        self.assertEqual(worker.headers['Service-Worker-Allowed'], '/tk_resort/hk')
        self.assertIn('text/javascript', worker.headers['Content-Type'])
        icon = self.url_open(manifest['icons'][0]['src'])
        self.assertEqual(icon.status_code, 200)

    def test_the_app_is_translatable(self):
        """Odoo never translates a template starting with a doctype: every text of the app is in the screen."""
        arch_db = self.env['ir.ui.view']._fields['arch_db']
        terms = arch_db.get_trans_terms(self.env.ref('tk_resort.hk_app_screen').arch_db)
        self.assertIn('Swipe a card right when it is done, left for do not disturb.', terms)
        self.assertIn('Report an Issue', terms)

    @mute_logger('odoo.http')
    def test_app_is_for_the_housekeeping_team(self):
        self.authenticate('tkr_hk_nope', 'tkr_hk_nope')
        self.assertEqual(self.url_open('/tk_resort/hk').status_code, 403)

    def test_a_housekeeper_sees_own_and_open_tasks(self):
        self.authenticate('tkr_hk_app', 'tkr_hk_app')
        data = self.rpc('tasks')
        units = {task['unit']: task for task in data['tasks']}
        self.assertIn('SF-1', units)
        self.assertIn('SF-2', units)
        self.assertNotIn('SF-3', units, "a colleague's task")
        self.assertTrue(units['SF-1']['mine'])
        self.assertTrue(units['SF-1']['checks'], "the departure checklist")
        self.assertFalse(data['supervisor'])

    def test_sync_applies_the_queue_in_order(self):
        self.authenticate('tkr_hk_app', 'tkr_hk_app')
        check = self.mine.check_ids[0]
        result = self.rpc('sync', actions=[
            {'uid': 'a1', 'task_id': self.mine.id, 'action': 'start'},
            {'uid': 'a2', 'task_id': self.mine.id, 'action': 'check', 'check_id': check.id, 'done': True},
            {'uid': 'a3', 'task_id': self.mine.id, 'action': 'note', 'note': 'Extra towels left'},
            {'uid': 'a4', 'task_id': self.mine.id, 'action': 'inspect'},     # refused: not a supervisor
            {'uid': 'a5', 'task_id': self.mine.id, 'action': 'done'},
            {'uid': 'a6', 'task_id': self.mine.id, 'action': 'done'},        # sent twice: done once
            {'uid': 'a7', 'task_id': 999999, 'action': 'done'},
        ])
        outcome = {r['uid']: r['ok'] for r in result['results']}
        self.assertEqual(outcome, {'a1': True, 'a2': True, 'a3': True, 'a4': False, 'a5': True, 'a6': True,
                                   'a7': False})
        self.assertIn('supervisors', result['results'][3]['error'])
        self.assertEqual((self.mine.state, self.mine.note, check.done), ('done', 'Extra towels left', True))
        self.assertEqual(self.mine.user_id, self.housekeeper)
        self.assertEqual(self.unit_1.hk_state, 'inspected', "the property does not inspect: ready at once")

    def test_a_housekeeper_cannot_touch_a_colleagues_task(self):
        self.authenticate('tkr_hk_app', 'tkr_hk_app')
        result = self.rpc('sync', actions=[{'uid': 'x', 'task_id': self.theirs.id, 'action': 'done'}])
        self.assertFalse(result['results'][0]['ok'])
        self.assertIn('assigned to', result['results'][0]['error'])
        self.assertEqual(self.theirs.state, 'todo')

    def test_a_supervisor_inspects_a_colleagues_task_but_does_not_do_it(self):
        new_test_user(self.env, login='tkr_hk_boss', groups='tk_resort.group_tk_resort_hk_supervisor')
        self.authenticate('tkr_hk_boss', 'tkr_hk_boss')
        result = self.rpc('sync', actions=[
            {'uid': 'a', 'task_id': self.theirs.id, 'action': 'done'},
            {'uid': 'b', 'task_id': self.theirs.id, 'action': 'note', 'note': 'mine now'},
        ])
        self.assertEqual([r['ok'] for r in result['results']], [False, False])
        self.assertEqual((self.theirs.state, self.theirs.note), ('todo', False))
        self.theirs.with_user(self.colleague).action_done()
        result = self.rpc('sync', actions=[{'uid': 'c', 'task_id': self.theirs.id, 'action': 'reject'}])
        self.assertTrue(result['results'][0]['ok'], "a supervisor still sends the work back")
        self.assertEqual(self.theirs.state, 'todo')

    def test_report_an_issue_and_a_found_item(self):
        self.authenticate('tkr_hk_app', 'tkr_hk_app')
        self.rpc('report', task_id=self.open_task.id, kind='issue', description='Lamp flickers',
                 photo='iVBORw0KGgo=')
        request = self.env['maintenance.request'].search([('tk_unit_id', '=', self.unit_2.id)])
        self.assertEqual(request.name, 'Lamp flickers')
        self.assertTrue(request.message_ids.attachment_ids, "the photo")
        found = self.rpc('report', task_id=self.open_task.id, kind='found', description='Blue scarf')
        item = self.env['tk.resort.lost.found'].search([('name', '=', found['reference'])])
        self.assertEqual((item.unit_id, item.found_by_id), (self.unit_2, self.housekeeper))


@tagged('post_install', '-at_install', 'tk_resort')
class TestStaffAppPortal(TkResortStaffAppCase):
    """A housekeeper on a portal account: everything through the app, nothing else."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.maria = new_test_user(cls.env, login='tkr_hk_portal', groups='tk_resort.group_tk_resort_hk_portal')
        cls.mine.user_id = cls.maria

    def setUp(self):
        super().setUp()
        self.authenticate('tkr_hk_portal', 'tkr_hk_portal')

    def hotels(self):
        page = self.url_open('/tk_resort/hk').text
        data = json.loads(html.unescape(re.search(r'data-hotels="([^"]*)"', page).group(1)))
        return {hotel['name']: hotel for hotel in data}

    def task_ids(self):
        """Of the tasks of this test: the database may hold the demo's."""
        return {task['id'] for task in self.rpc('tasks')['tasks']} & set((self.mine | self.open_task | self.theirs).ids)

    def test_a_portal_user_with_no_right_on_any_record(self):
        self.assertTrue(self.maria.share)
        self.assertFalse(self.maria.has_group('base.group_user'))
        for model in ('tk.resort.hk.task', 'tk.resort.unit', 'tk.resort.reservation', 'tk.resort.folio',
                      'tk.resort.lost.found', 'maintenance.request'):
            self.assertFalse(self.env[model].with_user(self.maria).has_access('read'), model)

    def test_the_login_opens_the_app(self):
        self.authenticate(None, None)
        page = self.url_open('/web/login').text
        csrf = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        answer = self.url_open('/web/login', allow_redirects=False, data={
            'login': 'tkr_hk_portal', 'password': 'tkr_hk_portal', 'csrf_token': csrf})
        self.assertTrue(answer.headers['Location'].endswith('/tk_resort/hk'), answer.headers['Location'])

    def test_my_account_links_to_the_app(self):
        self.assertIn('/tk_resort/hk', self.url_open('/my').text)
        self.assertEqual(self.url_open('/tk_resort/hk').status_code, 200)

    def test_own_and_unassigned_tasks_then_all_with_the_box(self):
        self.assertEqual(self.task_ids(), {self.mine.id, self.open_task.id})
        self.assertFalse(self.rpc('tasks')['all_tasks'])
        self.maria.tk_hk_all_tasks = True
        self.assertEqual(self.task_ids(), {self.mine.id, self.open_task.id, self.theirs.id})
        self.assertTrue(self.rpc('tasks')['all_tasks'])

    def test_all_tasks_shows_a_colleagues_task_without_working_on_it(self):
        self.maria.tk_hk_all_tasks = True
        result = self.rpc('sync', actions=[{'uid': 'a', 'task_id': self.theirs.id, 'action': 'done'}])
        self.assertFalse(result['results'][0]['ok'])
        self.assertEqual(self.theirs.state, 'todo')

    def test_work_on_a_task(self):
        result = self.rpc('sync', actions=[{'uid': 'a', 'task_id': self.mine.id, 'action': 'start'},
                                           {'uid': 'b', 'task_id': self.mine.id, 'action': 'done'}])
        self.assertTrue(all(item['ok'] for item in result['results']), result['results'])
        self.assertEqual(self.mine.state, 'done')
        self.assertNotEqual(self.unit_1.hk_state, 'dirty')

    def test_a_supervisors_work_stays_with_the_supervisors(self):
        self.mine.state = 'done'
        result = self.rpc('sync', actions=[{'uid': 'a', 'task_id': self.mine.id, 'action': 'inspect'}])
        self.assertFalse(result['results'][0]['ok'])

    def test_rooms_at_a_glance(self):
        rooms = {room['name']: room for room in self.rpc('tasks')['rooms']}
        self.assertEqual(rooms['SF-1']['hk_state'], 'dirty')
        self.rpc('sync', actions=[{'uid': 'a', 'unit_id': self.unit_1.id, 'action': 'mark_clean'}])
        self.assertEqual(self.unit_1.hk_state, 'clean')
        self.rpc('sync', actions=[{'uid': 'b', 'unit_id': self.unit_1.id, 'action': 'mark_dirty'}])
        self.assertEqual(self.unit_1.hk_state, 'dirty')

    def test_lost_and_found(self):
        self.rpc('report', kind='found', unit_id=self.unit_1.id, description='A blue scarf')
        data = self.rpc('tasks')
        item = next(item for item in data['found'] if item['description'] == 'A blue scarf')
        self.assertEqual(item['where'], 'SF-1')
        self.rpc('sync', actions=[{'uid': 'a', 'action': 'found_edit', 'item_id': item['id'],
                                   'description': 'A dark blue scarf', 'storage': 'Box 3'}])
        record = self.env['tk.resort.lost.found'].browse(item['id'])
        self.assertEqual((record.description, record.storage, record.found_by_id), ('A dark blue scarf', 'Box 3', self.maria))

    def test_repairs_and_closed_units(self):
        self.rpc('report', kind='issue', unit_id=self.unit_2.id, description='The tap drips')
        self.env['tk.resort.unit.block'].create({
            'unit_id': self.unit_3.id, 'reason': 'New floor', 'date_from': self.prop.business_date,
            'date_to': self.prop.business_date + timedelta(days=3)})
        data = self.rpc('tasks')
        self.assertIn(('SF-2', 'The tap drips'), [(repair['unit'], repair['name']) for repair in data['repairs']])
        self.assertIn(('SF-3', 'New floor'), [(block['unit'], block['reason']) for block in data['closed']])

    def test_the_hotel_in_the_header(self):
        company = self.prop.company_id
        company.logo = company._get_logo()   # Odoo's placeholder
        self.assertEqual(self.hotels()['Staff Lagoon']['logo'], '', "no logo of its own: the app shows the initials")
        company.logo = PIXEL
        self.assertTrue(self.hotels()['Staff Lagoon']['logo'].startswith('data:image/'), "the company's logo")
        self.prop.logo = PIXEL
        self.assertEqual(self.hotels()['Staff Lagoon']['logo'],
                         'data:image/png;base64,' + self.prop.logo_256.decode(), "the hotel's own logo first")
        rooms = self.rpc('tasks')['rooms']
        self.assertTrue(all(room['property_id'] for room in rooms))

    def test_only_the_properties_they_work_at(self):
        other = self.env['tk.resort.property'].create({'name': 'Elsewhere', 'code': 'ELSE', 'user_ids': [(6, 0, self.colleague.ids)]})
        unit_type = self.env['tk.resort.unit.type'].create({'name': 'Far Room', 'code': 'FAR', 'property_id': other.id})
        far = self.env['tk.resort.unit'].create({'name': 'FAR-1', 'unit_type_id': unit_type.id})
        self.assertNotIn('FAR-1', [room['name'] for room in self.rpc('tasks')['rooms']])
        self.assertNotIn('Elsewhere', self.hotels())
        result = self.rpc('sync', actions=[{'uid': 'a', 'unit_id': far.id, 'action': 'mark_clean'}])
        self.assertFalse(result['results'][0]['ok'])
        other.user_ids = [(4, self.maria.id)]
        self.assertIn('FAR-1', [room['name'] for room in self.rpc('tasks')['rooms']])

    def test_another_portal_user_gets_nothing(self):
        new_test_user(self.env, login='tkr_hk_guest', groups='base.group_portal')
        self.authenticate('tkr_hk_guest', 'tkr_hk_guest')
        self.assertNotEqual(self.url_open('/tk_resort/hk').status_code, 200)
        with self.assertRaises(Exception), mute_logger('odoo.http'):
            self.rpc('tasks')

    def test_the_supervisor_can_give_them_work(self):
        boss = new_test_user(self.env, login='tkr_hk_chief', groups='tk_resort.group_tk_resort_hk_supervisor')
        Task = self.env['tk.resort.hk.task']
        Wizard = self.env['tk.resort.hk.rounds.wizard']
        self.assertIn(self.maria, Task._tk_housekeepers(self.prop))
        Users = self.env['res.users'].with_user(boss)
        for field in (Task._fields['user_id'], Wizard._fields['user_ids']):
            self.assertIn(self.maria.id, Users.search(ast.literal_eval(field.domain)).ids, field.name)
        self.assertNotIn(self.maria, self.env['res.users'].search([('tk_hk_portal', '=', False)]))
        self.open_task.with_user(boss).user_id = self.maria
        self.assertEqual(self.open_task.user_id.name, self.maria.name)
        wizard = Wizard.with_user(boss).create({'property_id': self.prop.id, 'date': self.prop.business_date})
        self.assertIn(self.maria.id, wizard.user_ids.ids)

    def test_add_a_housekeeper_from_their_screen(self):
        action = self.env['ir.actions.act_window']._for_xml_id('tk_resort.tk_resort_hk_portal_user_action')
        form = Form(self.env['res.users'].with_context(ast.literal_eval(action['context'])),
                    view='tk_resort.tk_resort_hk_portal_user_view_form')
        form.name = 'Ana Lima'
        form.login = 'ana@example.com'
        form.tk_hk_all_tasks = True
        ana = form.save()
        self.assertTrue(ana.share and ana.tk_hk_portal and ana.tk_hk_all_tasks)
        self.assertFalse(ana.has_group('base.group_user'))
        self.assertIn(ana, self.env['res.users'].search(ast.literal_eval(action['domain'])))

    def test_the_box_on_a_portal_user(self):
        user = new_test_user(self.env, login='tkr_hk_plain', groups='base.group_portal')
        self.assertFalse(user.tk_hk_portal)
        user.tk_hk_portal = True
        self.assertTrue(user.has_group('tk_resort.group_tk_resort_hk_portal'))
        user.tk_hk_portal = False
        self.assertFalse(user.has_group('tk_resort.group_tk_resort_hk_portal'))
        self.assertTrue(user.share)

    def test_switch_hotel_in_the_browser(self):
        bay = self.env['tk.resort.property'].create({'name': 'Second Bay', 'code': 'SBAY', 'sequence': 5})
        unit_type = self.env['tk.resort.unit.type'].create({'name': 'Bay Room', 'code': 'SBR', 'property_id': bay.id})
        unit = self.env['tk.resort.unit'].create({'name': 'SB-1', 'unit_type_id': unit_type.id})
        self.env['tk.resort.hk.task'].create({'unit_id': unit.id, 'date': bay.business_date, 'kind': 'departure',
                                              'user_id': self.maria.id})
        code = """
            (async () => {
                const wait = async (test, what) => {
                    for (let i = 0; i < 100; i++) {
                        if (test()) { return; }
                        await new Promise((resolve) => setTimeout(resolve, 50));
                    }
                    throw new Error(what);
                };
                const units = () => [...document.querySelectorAll(".hk-card .hk-unit")].map((unit) => unit.textContent);
                await wait(() => units().includes("SF-1"), "the first hotel's tasks");
                if (units().includes("SB-1")) { throw new Error("another hotel's task in the list"); }
                document.querySelector("[data-hotel-menu]").click();
                await wait(() => document.querySelector(".hk-hotels"), "the list of hotels");
                [...document.querySelectorAll("[data-hotel]")].find((hotel) => hotel.textContent.includes("Second Bay")).click();
                await wait(() => units().includes("SB-1") && !units().includes("SF-1"), "the other hotel's tasks");
                if (!document.querySelector(".hk-brand").textContent.includes("Second Bay")) { throw new Error("the header"); }
                if (!document.title.startsWith("Second Bay")) { throw new Error("the title"); }
                console.log("test successful");
            })();
        """
        self.browser_js('/tk_resort/hk', code, ready='window.tkHkReady', login='tkr_hk_portal', timeout=60)

    def test_every_section_in_the_browser(self):
        code = """
            (async () => {
                const wait = async (test, what) => {
                    for (let i = 0; i < 100; i++) {
                        if (test()) { return; }
                        await new Promise((resolve) => setTimeout(resolve, 50));
                    }
                    throw new Error(what);
                };
                const open = (section) => document.querySelector(`[data-section="${section}"]`).click();
                await wait(() => document.querySelector(".hk-card"), "the tasks");
                if (document.querySelector(".hk-tab")) { throw new Error("one list: no tabs"); }
                open("rooms");
                await wait(() => document.querySelector("[data-room]"), "the rooms");
                [...document.querySelectorAll("[data-room]")].find((room) => room.textContent.includes("SF-1")).click();
                await wait(() => document.querySelector('[data-mark="mark_clean"]'), "the room");
                document.querySelector('[data-mark="mark_clean"]').click();
                await wait(() => document.querySelector(".hk-grid") && !document.querySelector(".hk-pending"), "marked clean");
                open("found");
                await wait(() => document.querySelector(".hk-add"), "lost and found");
                document.querySelector(".hk-add").click();
                await wait(() => document.querySelector(".hk-room-select"), "the form");
                const room = document.querySelector(".hk-room-select");
                room.value = [...room.options].find((option) => option.textContent === "SF-2").value;
                room.dispatchEvent(new Event("change", { bubbles: true }));
                const text = document.querySelector(".hk-report-text");
                text.value = "A straw hat";
                text.dispatchEvent(new Event("input", { bubbles: true }));
                document.querySelector("[data-report-send]").click();
                await wait(() => document.querySelector(".hk-list")?.textContent.includes("A straw hat"), "the item");
                open("repairs");
                await wait(() => document.querySelector(".hk-add"), "the repairs");
                open("closed");
                await wait(() => document.querySelector(".hk-nothing, .hk-card"), "the closed units");
                console.log("test successful");
            })();
        """
        self.browser_js('/tk_resort/hk', code, ready='window.tkHkReady', login='tkr_hk_portal', timeout=60)
        self.assertEqual(self.unit_1.hk_state, 'clean')
        self.assertTrue(self.env['tk.resort.lost.found'].search([('description', '=', 'A straw hat'), ('unit_id', '=', self.unit_2.id)]))


@tagged('post_install', '-at_install', 'tk_resort')
class TestStaffAppInBrowser(TkResortStaffAppCase):

    def test_offline_then_back_online(self):
        """On the phone: the connection drops, the unit is finished anyway, the work is sent when it is back."""
        code = """
            (async () => {
                const wait = async (test, what) => {
                    for (let i = 0; i < 200; i++) {
                        if (test()) { return; }
                        await new Promise((r) => setTimeout(r, 25));
                    }
                    throw new Error(`timeout: ${what}`);
                };
                try {
                    const online = window.fetch;
                    window.fetch = () => Promise.reject(new TypeError("offline"));
                    document.querySelector('.hk-card[data-task="%(task)s"]').click();
                    await wait(() => document.querySelector('[data-act="done"]'), "the task opens");
                    document.querySelector('[data-act="done"]').click();
                    await wait(() => document.querySelector('.hk-pending'), "one action waiting");
                    await wait(() => document.querySelector('.hk-banner'), "the offline banner");
                    window.fetch = online;
                    window.dispatchEvent(new Event("online"));
                    await wait(() => !document.querySelector('.hk-pending') && !document.querySelector('.hk-banner'),
                               "the queue is sent");
                    console.log("test successful");
                } catch (error) {
                    console.error(error.message);
                }
            })();
        """ % {'task': self.open_task.id}
        self.browser_js('/tk_resort/hk', code, ready='window.tkHkReady', login='tkr_hk_app', timeout=60)
        self.assertEqual((self.open_task.state, self.open_task.user_id), ('done', self.housekeeper))
        self.assertTrue(self.unit_2.hk_ready)

    def test_swipe_a_card_right_when_done(self):
        code = """
            (async () => {
                const wait = async (test, what) => {
                    for (let i = 0; i < 200; i++) {
                        if (test()) { return; }
                        await new Promise((r) => setTimeout(r, 25));
                    }
                    throw new Error(`timeout: ${what}`);
                };
                try {
                    const row = document.querySelector('[data-swipe="%(task)s"]');
                    const card = row.querySelector(".hk-card");
                    const rect = row.getBoundingClientRect();
                    const at = (x) => ({ bubbles: true, button: 0, pointerId: 7, clientX: rect.left + x,
                                         clientY: rect.top + 20 });
                    card.dispatchEvent(new PointerEvent("pointerdown", at(20)));
                    for (const x of [40, 80, 120, 160]) {
                        card.dispatchEvent(new PointerEvent("pointermove", at(x)));
                    }
                    if (!row.classList.contains("hk-swipe-armed")) { throw new Error("the swipe is not armed"); }
                    card.dispatchEvent(new PointerEvent("pointerup", at(160)));
                    card.click();   // the click that ends a real swipe: it must not open the task
                    await wait(() => !document.querySelector('[data-swipe="%(task)s"]'), "the card leaves the list");
                    if (document.querySelector(".hk-detail")) { throw new Error("the swipe opened the task"); }
                    await wait(() => !document.querySelector(".hk-pending"), "the action is sent");
                    console.log("test successful");
                } catch (error) {
                    console.error(error.message);
                }
            })();
        """ % {'task': self.mine.id}
        self.browser_js('/tk_resort/hk', code, ready='window.tkHkReady', login='tkr_hk_app', timeout=60)
        self.assertEqual(self.mine.state, 'done')
        self.assertTrue(self.unit_1.hk_ready)

    def test_report_an_issue_and_a_found_item_on_the_phone(self):
        """Written in the app (no browser pop-up): an issue becomes a maintenance request, a found item a lost and
        found record."""
        code = """
            (async () => {
                const wait = async (test, what) => {
                    for (let i = 0; i < 200; i++) {
                        if (test()) { return; }
                        await new Promise((r) => setTimeout(r, 25));
                    }
                    throw new Error(`timeout: ${what}`);
                };
                const report = async (kind, words) => {
                    document.querySelector(`[data-report="${kind}"]`).click();
                    await wait(() => document.querySelector(".hk-report-text"), `the ${kind} form`);
                    const text = document.querySelector(".hk-report-text");
                    text.value = words;
                    text.dispatchEvent(new Event("input", { bubbles: true }));
                    document.querySelector("[data-report-send]").click();
                    await wait(() => !document.querySelector(".hk-report") && document.querySelector(".hk-toast"),
                               `the ${kind} is sent`);
                };
                try {
                    document.querySelector('.hk-card[data-task="%(task)s"]').click();
                    await wait(() => document.querySelector('[data-report="issue"]'), "the task opens");
                    await report("issue", "Dripping tap in the bathroom");
                    await report("found", "Black sunglasses under the bed");
                    console.log("test successful");
                } catch (error) {
                    console.error(error.message);
                }
            })();
        """ % {'task': self.open_task.id}
        self.browser_js('/tk_resort/hk', code, ready='window.tkHkReady', login='tkr_hk_app', timeout=60)
        self.assertTrue(self.env['maintenance.request'].search(
            [('tk_unit_id', '=', self.open_task.unit_id.id), ('name', '=', 'Dripping tap in the bathroom')]))
        self.assertTrue(self.env['tk.resort.lost.found'].search(
            [('description', '=', 'Black sunglasses under the bed'), ('unit_id', '=', self.open_task.unit_id.id)]))
        self.assertFalse(self.open_task.note, "the report is not the task's note")

    def test_cleaned_on_the_phone_ready_on_the_chart_within_2s(self):
        """Phase 4 exit: the front desk sees the unit ready on the tape chart less than 2 seconds after the
        housekeeper finishes it (the tour times it from the phone's request)."""
        self.start_tour('/odoo', 'tk_resort_live_status_tour', login='admin', timeout=120)
        self.assertEqual(self.open_task.state, 'done')
        self.assertTrue(self.unit_2.hk_ready)
