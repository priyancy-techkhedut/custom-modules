# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Helpers for the Control Room's tests (the frame's and each branch's, tests/test_cr_<branch>.py):

- `console(env, branch, prop)`: the console's answer, as the screen gets it; `open_spec(env, spec)`: what a
  click opens; `search(env, query, property_id)`: the head's search;
- `add_branch(case, key, ...)`: a branch made up for a test (its menu entry, signals, rows, figures, book), gone
  after the test: to test the frame (health, badges, visibility) without the real branches;
- `ControlRoomUiCase`: a browser test with a small property and stays, and `audit_console(branch, mode)`, the
  axe-core check of a screen of the console in its light or dark theme (the Enterprise add-on runs the same
  audits in Odoo's dark and light themes: tk_resort_enterprise/tests/test_dark_theme.py finds them by name)."""
from datetime import timedelta
from unittest.mock import patch

from odoo.tests import HttpCase

from odoo.addons.tk_resort.controllers.insight.control_room import console_data, open_action, search_records

from .test_accessibility import AXE

MODEL = 'tk.resort.control.room'


def console(env, branch='overview', prop=None, book=False):
    """The console's answer, as the route /tk_resort/control_room/data gives it to the screen."""
    return console_data(env, branch, prop.id if prop else False, book)


def open_spec(env, spec):
    """The window action a click opens (the route /tk_resort/control_room/open)."""
    return open_action(env, spec)


def search(env, query, property_id=False):
    """The search of the console's head (the route /tk_resort/control_room/search)."""
    return search_records(env, query, property_id)


def only_made_up_branches(case):
    """Hide the real branches for the duration of the test `case`: the frame's tests (roles, health, badges, the
    tour's score) then see only the branches they add with `add_branch`. Call it before `add_branch`."""
    patcher = patch.object(type(case.env[MODEL]), '_tk_cr_branches', lambda self: [])
    patcher.start()
    case.addCleanup(patcher.stop)


def add_branch(case, key, label=None, groups=None, sequence=90, signals=None, queue=None, payload=None, book=None,
               actions=None, visible=None):
    """Add a branch for the duration of the test `case`. `signals`, `queue`, `payload`: functions (prop, ctx) ->
    the branch's answer, as a branch file defines them; `book`, `actions`: lists."""
    model_class = type(case.env[MODEL])
    original = model_class._tk_cr_branches

    def branches(self):
        return original(self) + [{'key': key, 'label': label or key.title(), 'sub': f"{label or key} figures",
                                  'icon': 'pulse', 'sequence': sequence, 'groups': groups}]
    methods = {'_tk_cr_branches': branches}
    if signals:
        methods[f'_tk_cr_signals_{key}'] = lambda self, prop, ctx: signals(prop, ctx)
    if queue:
        methods[f'_tk_cr_queue_{key}'] = lambda self, prop, ctx: queue(prop, ctx)
    if payload:
        methods[f'_tk_cr_{key}'] = lambda self, prop, ctx: payload(prop, ctx)
    if book is not None:
        methods[f'_tk_cr_book_{key}'] = lambda self: book
    if actions is not None:
        methods[f'_tk_cr_actions_{key}'] = lambda self: actions
    if visible is not None:
        methods[f'_tk_cr_visible_{key}'] = lambda self, prop, ctx: visible(prop, ctx)
    for name, method in methods.items():
        patcher = patch.object(model_class, name, method, create=True)
        patcher.start()
        case.addCleanup(patcher.stop)


def add_tour_branch(case, stay):
    """The branch the tour opens from the health card ("Tour desk", rooms ready at 50%: act now) and its row,
    which opens `stay` (any property's console shows it)."""
    add_branch(
        case, 'tour_desk', label='Tour desk', sequence=1,
        signals=lambda prop, ctx: [ctx.signal('ready', 'Rooms ready when due', 50.0, '50%')],
        queue=lambda prop, ctx: [ctx.row('bad', 'arrivals', f'{stay.partner_id.name} not ready', sub=stay.name,
                                         clock='arrives 15:30', impact='3 nights',
                                         why='Unit dirty, cleaning not started', open=ctx.record(stay))])


class ControlRoomUiCase(HttpCase):
    """A property ("Console Cove") with three rooms: one stay in house, one arriving today (a VIP), a third room
    out of order tonight."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.prop = env['tk.resort.property'].create({'name': 'Console Cove', 'code': 'CCV', 'sequence': -20})
        cls.room_type = env['tk.resort.unit.type'].create({'name': 'Cove Room', 'code': 'CVR',
                                                           'property_id': cls.prop.id})
        Unit = env['tk.resort.unit']
        cls.units = Unit.create([{'name': f'CV-{n}', 'unit_type_id': cls.room_type.id} for n in (1, 2, 3)])
        cls.plan = env['tk.resort.rate.plan'].create({
            'name': 'Cove Rate', 'code': 'CVR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.room_type.id, 'price': 210})]})
        day = cls.prop.business_date
        cls.guest = env['res.partner'].create({'name': 'Ines Console', 'email': 'ines.console@example.com',
                                               'tk_is_guest': True})
        cls.vip = env['res.partner'].create({'name': 'Victor Vip', 'tk_is_guest': True,
                                             'tk_vip_level_id': env.ref('tk_resort.vip_level_vip').id})

        def stay(partner, unit, nights):
            reservation = env['tk.resort.reservation'].create({
                'property_id': cls.prop.id, 'partner_id': partner.id, 'rate_plan_id': cls.plan.id,
                'line_ids': [(0, 0, {'unit_type_id': cls.room_type.id, 'unit_id': unit.id, 'rate_plan_id': cls.plan.id,
                                     'date_from': day, 'date_to': day + timedelta(days=nights)})]})
            reservation.action_confirm()
            return reservation
        cls.in_house = stay(cls.guest, cls.units[0], 2)
        cls.in_house.action_check_in()
        cls.arrival = stay(cls.vip, cls.units[1], 3)
        cls.arrival.tk_expected_arrival = '15:30'
        env['tk.resort.unit.block'].create({'unit_id': cls.units[2].id, 'kind': 'out_of_order', 'reason': 'Leak',
                                            'date_from': day, 'date_to': day + timedelta(days=2)})

    def audit_console(self, branch='overview', mode='light', ready=None, login='admin'):
        """axe-core on the console's `branch` in its `mode` (light, dark), the theme chosen in the browser first."""
        ready = ready or "!!document.querySelector('.o_tk_cr .cr-view > *')"
        before = """
    localStorage.setItem('tk_resort.control_room.mode', '%(mode)s');
    const root = document.querySelector('.o_tk_cr');
    if (root.dataset.mode !== '%(mode)s') {
        root.querySelector('.cr-theme-btn').click();
        await new Promise((resolve) => setTimeout(resolve, 50));
        root.querySelector('.cr-mode-seg [data-mode="%(mode)s"]').click();
        root.querySelector('.cr-theme-btn').click();
        await new Promise((resolve) => setTimeout(resolve, 300));
    }
    if (root.dataset.mode !== '%(mode)s') { console.error('accessibility: the console is not in %(mode)s'); }
""" % {'mode': mode}
        after = "localStorage.removeItem('tk_resort.control_room.mode');"
        url = '/odoo/action-tk_resort.tk_resort_control_room_action'
        if branch != 'overview':
            url += f'?branch={branch}'
        self.browser_js(url, AXE % {'scope': repr('.o_tk_cr'), 'before': before, 'exclude': '[]', 'after': after},
                        ready=ready, login=login, timeout=90)
