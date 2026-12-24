# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Accessibility (plan Phase 10: WCAG 2.2 AA): axe-core checks every screen tk_resort draws, in Chrome, against the
WCAG 2.0, 2.1 and 2.2 A and AA rules. Odoo's own web client and website frame are left out: each check covers
the part tk_resort renders."""
import json
from datetime import timedelta

from odoo.tests import HttpCase, new_test_user, tagged

AXE = """
(async () => {
    %(before)s
    // the page at rest: halfway through a fade the text is paler than it will be (a pulse that never ends, as
    // the Control Room's "Live" dot, is not waited for)
    await Promise.all(document.getAnimations().filter((animation) => animation.timeline === document.timeline
            && animation.effect?.getTiming().iterations !== Infinity)
        .map((animation) => animation.finished.catch(() => {})));
    await new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = '/tk_resort/static/tests/lib/axe/axe.min.js';
        script.onload = resolve;
        script.onerror = () => reject(new Error('axe-core did not load'));
        document.head.appendChild(script);
    });
    const scope = %(scope)s;
    const target = document.querySelector(scope);
    if (!target) {
        console.error(`accessibility: ${scope} is not on the page`);
        return;
    }
    // Odoo's own widgets inside the part (a kanban's column headers, its avatar and priority fields) are left out
    const exclude = %(exclude)s;
    const context = exclude.length ? {include: [target], exclude: exclude.map((selector) => [selector])} : target;
    const result = await axe.run(context, {
        runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']},
        resultTypes: ['violations'],
    });
    // then leave the page as found (a dialog edited for the check is discarded)
    %(after)s
    if (result.violations.length) {
        console.error('accessibility: ' + JSON.stringify(result.violations.map((v) => ({
            rule: v.id, impact: v.impact, help: v.help,
            where: v.nodes.slice(0, 4).map((n) => n.target.join(' ') + ' :: ' + n.failureSummary.split('\\n')[1]),
        })), null, 1));
    } else {
        console.log('test successful');
    }
})();
"""


@tagged('post_install', '-at_install', 'tk_resort')
class TestAccessibility(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        env['payment.provider'].search([('company_id', '=', env.company.id)]).write({'state': 'disabled'})
        cls.prop = env['tk.resort.property'].create({
            'name': 'Access Bay', 'code': 'ACB', 'sequence': -9, 'tk_web_published': True,
            'tk_wifi_name': 'AccessBay', 'tk_wifi_password': 'open-sea'})
        cls.room = env['tk.resort.unit.type'].create({'name': 'Bay Room', 'code': 'ABR', 'property_id': cls.prop.id,
                                                      'short_description': 'A room by the bay.'})
        cls.villa = env['tk.resort.unit.type'].create({'name': 'Bay Villa', 'code': 'ABV', 'property_id': cls.prop.id,
                                                       'max_adults': 4, 'max_occupancy': 4})
        cls.unit = env['tk.resort.unit'].create({'name': 'AB-1', 'unit_type_id': cls.room.id})
        env['tk.resort.unit'].create([{'name': 'AB-2', 'unit_type_id': cls.room.id},
                                      {'name': 'AV-1', 'unit_type_id': cls.villa.id}])
        cls.plan = env['tk.resort.rate.plan'].create({
            'name': 'Bay Rate', 'code': 'ABR', 'property_id': cls.prop.id, 'tk_web_published': True,
            'price_ids': [(0, 0, {'unit_type_id': cls.room.id, 'price': 120}),
                          (0, 0, {'unit_type_id': cls.villa.id, 'price': 300})]})
        cls.guest = env['res.partner'].create({'name': 'Ada Access', 'email': 'ada@example.com', 'tk_is_guest': True})
        day = cls.prop.business_date
        cls.stay = env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': cls.guest.id, 'rate_plan_id': cls.plan.id,
            'line_ids': [(0, 0, {'unit_type_id': cls.room.id, 'unit_id': cls.unit.id, 'rate_plan_id': cls.plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=3), 'adults': 2})]})
        cls.stay.action_confirm()
        cls.kiosk = env['tk.resort.kiosk'].create({'name': 'Access Lobby', 'property_id': cls.prop.id})
        cls.owner = env['res.partner'].create({'name': 'Otto Owner', 'email': 'otto@example.com'})
        contract = env['tk.resort.owner.contract'].create({
            'owner_id': cls.owner.id, 'property_id': cls.prop.id, 'unit_ids': [cls.unit.id], 'scheme': 'share',
            'date_start': day - timedelta(days=60)})
        contract.action_activate()
        new_test_user(env, login='access_owner', password='access_owner_pass', groups='base.group_portal',
                      partner_id=cls.owner.id)
        new_test_user(env, login='access_hk', password='access_hk_pass',
                      groups='tk_resort.group_tk_resort_housekeeping')
        env['tk.resort.hk.task'].create({'unit_id': cls.unit.id, 'date': day, 'kind': 'stayover'})

    def audit(self, url, scope, ready, login=None, before='', exclude=(), after=''):
        self.browser_js(url, AXE % {'scope': repr(scope), 'before': before, 'exclude': json.dumps(list(exclude)),
                                    'after': after}, ready=ready, login=login, timeout=90)

    # the guest's screens
    def test_booking_site(self):
        day = self.prop.business_date + timedelta(days=10)
        self.audit(f'/resort/{self.prop.id}?checkin={day}&checkout={day + timedelta(days=2)}&adults=2',
                   '#wrap', "!!document.querySelector('#wrap')")

    def test_booking_site_room_and_checkout(self):
        day = self.prop.business_date + timedelta(days=10)
        stay = f'checkin={day}&checkout={day + timedelta(days=2)}&adults=2&children=0'
        self.audit(f'/resort/{self.prop.id}/room/{self.room.id}?{stay}', '#wrap', "!!document.querySelector('#wrap')")
        self.audit(f'/resort/{self.prop.id}/book?type={self.room.id}&plan={self.plan.id}&{stay}', '#wrap',
                   "!!document.querySelector('.o_tk_summary')")

    def test_guest_app(self):
        self.audit(self.stay._tk_guest_app_path(), '.o_tk_guest_app', "!!document.querySelector('.o_tk_guest_app')")

    def test_my_stays(self):
        url = self.stay.partner_id._tk_my_stays_url()
        self.audit(url[url.index('/resort'):], '.o_tk_my_stays', "!!document.querySelector('.o_tk_ms_head')")
        self.audit('/resort/my-stays', '.o_tk_my_stays', "!!document.querySelector('.o_tk_ms_ask')")

    def test_stay_review(self):
        token = self.stay._rating_get_access_token()
        self.audit(f'/resort/review/{token}/5', '.o_tk_review', "!!document.querySelector('.o_tk_review')")

    def test_online_check_in(self):
        self.audit(f'/resort/stay/{self.stay.id}/checkin?access_token={self.stay.access_token}', '.o_tk_checkin',
                   "!!document.querySelector('.o_tk_checkin')")

    def test_kiosk(self):
        self.audit(f'/tk_resort/kiosk/{self.kiosk.sudo().token}', '.o_tk_checkin',
                   "!!document.querySelector('#tk_last_name')")

    def test_owner_portal(self):
        self.audit('/my/owner', '.o_tk_owner_portal', "!!document.querySelector('.o_tk_owner_portal')",
                   login='access_owner')

    # the staff's screens
    def test_staff_app(self):
        self.audit('/tk_resort/hk', 'body', "!!document.querySelector('.hk-card')", login='access_hk')

    def test_staff_app_every_section(self):
        for section, ready in (('rooms', '.hk-room'), ('found', '.hk-add'), ('repairs', '.hk-add'), ('closed', '.hk-nav')):
            self.audit('/tk_resort/hk', 'body', f"!!document.querySelector('.hk-card, .hk-empty')", login='access_hk', before=f"""
                document.querySelector('[data-section="{section}"]').click();
                await new Promise((resolve) => requestAnimationFrame(resolve));
                if (!document.querySelector('{ready}')) {{ console.error('accessibility: {section} is empty'); }}
            """)

    def test_tape_chart(self):
        self.audit('/odoo/action-tk_resort.tk_resort_tape_chart_action', '.o_tk_tape_chart',
                   "!!document.querySelector('.o_tk_tape_chart canvas')", login='admin')

    def test_stays_board(self):
        self.audit('/odoo/action-tk_resort.tk_resort_arrivals_action', '.o_tk_stays .o_content',
                   "!!document.querySelector('.o_tk_st_summary .o_tk_st_flag') && "
                   "!!document.querySelector('.o_tk_st_card button[name=action_check_in]')", login='admin')

    def test_rate_grid(self):
        self.audit('/odoo/action-tk_resort.tk_resort_rate_grid_action', '.o_tk_rate_grid',
                   "!!document.querySelector('.o_tk_rate_table')", login='admin')
        # the derived plans shown, three days dragged across: the bar to change them
        self.audit('/odoo/action-tk_resort.tk_resort_rate_grid_action', '.o_tk_rate_grid',
                   "!!document.querySelector('.o_tk_rate_table')", login='admin', before="""
    document.querySelector('.o_tk_rg_switch input').click();
    await new Promise((resolve) => setTimeout(resolve, 300));
    const cells = document.querySelectorAll('td.o_tk_price.o_tk_editable');
    cells[0].dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, button: 0}));
    cells[1].dispatchEvent(new PointerEvent('pointerenter'));
    cells[2].dispatchEvent(new PointerEvent('pointerenter'));
    window.dispatchEvent(new PointerEvent('pointerup'));
    await new Promise((resolve) => {
        const wait = setInterval(() => document.querySelector('.o_tk_rg_bulk') && (clearInterval(wait), resolve()), 100);
    });
""")

    def test_control_room(self):
        """The Control Room's Overview in the theme Auto gives it (Odoo's dark mode, else the computer's); its own
        light and dark themes: test_cr_overview.py."""
        self.audit('/odoo/action-tk_resort.tk_resort_control_room_action', '.o_tk_cr',
                   "!!document.querySelector('.o_tk_cr .cr-photo-card .cr-stat')", login='admin')

    def test_new_booking(self):
        """The room cards, a unit chosen (the basket shows); Odoo's own inputs (guest, dates, filters) left out."""
        before = """
    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction('tk_resort.tk_resort_booking_wizard_action',
        {additionalContext: {default_property_id: %d}});
    await new Promise((resolve) => {
        const wait = setInterval(() => document.querySelector('.o_tk_bk_plus') && (clearInterval(wait), resolve()), 100);
    });
    document.querySelector('.o_tk_bk_plus').click();
    await new Promise((resolve) => {
        const wait = setInterval(() => document.querySelector('.o_tk_bk_basket') && (clearInterval(wait), resolve()), 100);
    });
""" % self.prop.id
        self.audit('/odoo/action-tk_resort.tk_resort_reservation_action', '.o_tk_bk', "!!document.querySelector('.o_action')",
                   login='admin', before=before,
                   exclude=['.o_field_many2one', '.o_field_res_partner_many2one', '.o_field_daterange',
                            '.o_field_boolean_toggle'],
                   after="""
    document.querySelector('.modal footer button[data-hotkey="x"]').click();  // Discard
    await new Promise((resolve) => {
        const wait = setInterval(() => !document.querySelector('.o_tk_bk') && (clearInterval(wait), resolve()), 100);
    });
""")

    def test_reservation_form(self):
        """The summary at the top of a reservation (the rest of the form is Odoo's)."""
        self.audit(f'/odoo/action-tk_resort.tk_resort_reservation_action/{self.stay.id}', '.o_tk_rs',
                   "!!document.querySelector('.o_tk_rs .o_tk_rs_money')", login='admin')

    def test_housekeeping_board(self):
        self.audit('/odoo/action-tk_resort.tk_resort_hk_board_server_action', '.o_tk_hk_board .o_content',
                   "!!document.querySelector('.o_tk_hk_summary .o_tk_hk_person')", login='admin',
                   exclude=['.o_kanban_header', '.o_field_priority', '.o_field_many2one_avatar_user'])

    def test_unit_status(self):
        self.audit('/odoo/action-tk_resort.tk_resort_unit_status_action', '.o_tk_hk_units .o_content',
                   "!!document.querySelector('.o_tk_hk_card .o_tk_hk_status')", login='admin', exclude=['.o_kanban_header'])

    def test_resort_map(self):
        self.audit('/odoo/action-tk_resort.tk_resort_resort_map_action', '.o_tk_map',
                   "!!document.querySelector('.o_tk_map')", login='admin')

    def test_guest360(self):
        before = """
    await odoo.__WOWL_DEBUG__.root.env.services.action.doAction({type: 'ir.actions.client', tag: 'tk_resort.guest360',
        target: 'new', params: {partner_id: %d}});
    await new Promise((resolve) => {
        const wait = setInterval(() => document.querySelector('.o_tk_guest360') && (clearInterval(wait), resolve()), 100);
    });""" % self.guest.id
        self.audit('/odoo', '.o_tk_guest360', "!!odoo.__WOWL_DEBUG__", login='admin', before=before)

    def test_check_out_dialog(self):
        self.stay.action_check_in()
        before = """
    await odoo.__WOWL_DEBUG__.root.env.services.action.doActionButton({type: 'object', name: 'action_check_out',
        resModel: 'tk.resort.reservation', resId: %d, resIds: [%d], context: {}});
    await new Promise((resolve) => {
        const wait = setInterval(() => document.querySelector('.o_tk_co_card .o_tk_settle') && (clearInterval(wait), resolve()), 100);
    });""" % (self.stay.id, self.stay.id)
        # Odoo's own select menu (Paid With) is left out
        self.audit('/odoo', '.modal-content', "!!odoo.__WOWL_DEBUG__", login='admin', before=before,
                   exclude=['.o_field_selection'])

    def test_night_audit(self):
        """The wizard's checklist, the arrival's stays unfolded."""
        self.audit('/odoo/action-tk_resort.tk_resort_night_audit_wizard_action', '.modal .o_tk_na',
                   "!!document.querySelector('.o_tk_na_list')", login='admin', before="""
    document.querySelectorAll('.o_tk_na_stays').forEach((details) => { details.open = true; });
""")

    def test_night_audit_report(self):
        """A closed day's audit, as its report."""
        audit = self.env['tk.resort.night.audit'].create({
            'property_id': self.prop.id, 'business_date': self.prop.business_date - timedelta(days=1),
            'in_house': 2, 'occupancy': 66.7, 'nights_posted': 2, 'room_amount': 240, 'no_show_count': 1,
            'no_show_fees': 120, 'note': 'Not arrived, kept as confirmed: TEST'})
        self.audit(f'/odoo/action-tk_resort.tk_resort_night_audit_action/{audit.id}', '.o_tk_na_report',
                   "!!document.querySelector('.o_tk_na_report .o_tk_na_fig')", login='admin',
                   # Odoo's own widgets (its progress bar puts aria-value* on a plain div)
                   exclude=['.o_field_many2one_avatar_user', '.o_field_many2one', '.o_field_progressbar'])
