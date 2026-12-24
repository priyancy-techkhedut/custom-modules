# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's data: the one source its screen reads.

- /tk_resort/control_room/data: the console of one branch of one property (`console_data`);
- /tk_resort/control_room/search: the search of its head (`search_records`);
- /tk_resort/control_room/open: what a click opens (`open_action`): a tile, a point of a chart, a row, a button.

The route builds the console: the property, the branches this user sees with their signals and badges, the resort's
health, the rows needing attention, the open branch's figures and buttons, and the book. Each branch computes its
own figures in models/insight/control_room/<branch>.py (methods of `tk.resort.control.room`, sharing a `ctx`).

What a click opens (`open`, the data contract of every clickable figure):
- a record: {res_model, res_id} (`ctx.record`), its form;
- an existing action narrowed to a domain: {xmlid, domain, context, name} (`ctx.action`);
- the records behind a figure: {model, ids, name, xmlid} (`ctx.records`): exactly those records, so a count
  reads len(ids); or {model, domain, name, xmlid} (`ctx.where`) when they are too many to list.

Every route reads with the user's rights, in the companies chosen in Odoo's company switcher (the screen sends
them; Odoo checks they are the user's)."""
from odoo import fields, http
from odoo.exceptions import AccessError
from odoo.http import request
from odoo.tools.misc import format_date, formatLang

MODEL = 'tk.resort.control.room'


def console_data(env, branch='overview', property_id=False, book=False):
    """Everything the console draws for one branch of one property: the property, the menu (the branches this user
    sees, their signals and badges), the resort's health, the rows needing attention and the branch's own figures.
    `book`: also how every figure is made (the screen asks once)."""
    Console = env[MODEL]
    properties = env['tk.resort.property'].search([])
    prop = properties.filtered(lambda p: p.id == property_id)[:1] or properties[:1]
    if not prop:
        return {'property': False, 'properties': [], 'branches': [], 'branch': 'overview', 'payload': False}
    ctx = Console._tk_cr_ctx(prop)
    branches = Console._tk_cr_visible_branches(prop, ctx)
    ctx.branches = [b['key'] for b in branches]
    queues = {}
    for entry in branches:
        key = entry['key']
        signals = Console._tk_cr_call('signals_', key, prop, ctx, default=[]) or []
        states = [signal['state'] for signal in signals if signal['state'] != 'none']
        entry['signals'] = signals
        worst = 'bad' if 'bad' in states else 'warn' if 'warn' in states else 'good'
        entry['state'] = worst if states else 'none'
        entry['badge'] = len([state for state in states if state != 'good'])
        rows = Console._tk_cr_call('queue_', key, prop, ctx, default=[]) or []
        for row in rows:
            row['branch'] = key
        queues[key] = rows
    if branch not in ('overview', 'numbers') and branch not in ctx.branches:
        branch = 'overview'
    merged = Console._tk_cr_sort_rows([row for queue in queues.values() for row in queue])
    everything = Console._tk_cr_one_per_issue(merged, list(queues))  # an issue seen by two branches, once
    result = {
        'property': Console._tk_cr_header(prop, ctx),
        'properties': [{'id': p.id, 'name': p.name} for p in properties],
        'user': Console._tk_cr_user(),
        'branches': branches,
        'health': Console._tk_cr_health_score(branches),
        'act_now': len([row for row in everything if row['sev'] == 'bad']),
        'branch': branch,
        'actions': Console._tk_cr_actions(branch, ctx),
        'config': ctx.can_open('tk_resort.tk_resort_config_settings_action'),
        'now': fields.Datetime.to_string(ctx.now),
    }
    if branch == 'overview':
        result['payload'] = Console._tk_cr_call('', 'overview', prop, ctx, default=False)
        result['queue'] = everything
    elif branch == 'numbers':
        result['payload'] = False
        result['queue'] = []
    else:
        result['payload'] = Console._tk_cr_call('', branch, prop, ctx, default=False)
        result['queue'] = Console._tk_cr_sort_rows(queues.get(branch, []))
    if book or branch == 'numbers':
        result['book'] = Console._tk_cr_book(branches)
        result['thresholds'] = ctx.thresholds
    return result


def open_action(env, spec):
    """The window action of a click: exactly the records behind a figure (their list, or the form when there is
    one), or an existing action narrowed to a domain. Only what the user may read: the records' own rules apply."""
    spec = spec or {}
    if spec.get('model'):
        return _records_action(env, spec)
    action = env['ir.actions.actions']._for_xml_id(spec['xmlid'])
    if action.get('type') != 'ir.actions.act_window':
        return action
    return {
        'type': 'ir.actions.act_window', 'name': spec.get('name') or action.get('name'),
        'res_model': action['res_model'], 'views': action.get('views') or [[False, 'list'], [False, 'form']],
        'domain': spec.get('domain') or [], 'context': spec.get('context') or {}, 'target': 'current',
        'help': action.get('help'),
    }


def _records_action(env, spec):
    model = spec['model']
    if model not in env or not env[model].has_access('read'):
        raise AccessError(env._("You are not allowed to see these records."))
    ids = [int(record_id) for record_id in spec['ids']] if spec.get('ids') is not None else None
    domain = [('id', 'in', ids)] if ids is not None else list(spec.get('domain') or [])
    base = env['ir.actions.actions']._for_xml_id(spec['xmlid']) if spec.get('xmlid') else {}
    views = [[False, 'list'], [False, 'form']]
    if base.get('type') == 'ir.actions.act_window' and base.get('res_model') == model and base.get('views'):
        views = base['views']
    action = {
        'type': 'ir.actions.act_window', 'res_model': model, 'domain': domain, 'views': views, 'target': 'current',
        'name': spec.get('name') or base.get('name') or env[model]._description,
        'context': dict(spec.get('context') or {}, create=False), 'help': base.get('help'),
    }
    if base.get('res_model') == model:
        if base.get('search_view_id'):
            action['search_view_id'] = base['search_view_id']  # its filters and groupings at hand (none applied)
        if base.get('path'):
            action['path'] = base['path']  # the address bar names the screen, not the model
    if ids is not None and len(ids) == 1:
        # one record: its form, the action's own (a review opens with its reply box)
        action.update(res_id=ids[0], views=[next((view for view in views if view[1] == 'form'), [False, 'form'])])
    return action


def search_records(env, query, property_id=False, limit=5):
    """The search of the console's head: guests, bookings, units and folio invoices matching `query`, a few of
    each, each opening its record. Only what this user may read."""
    query = (query or '').strip()
    if len(query) < 2:
        return []
    _ = env._
    prop = env['tk.resort.property'].browse(property_id).exists() if property_id else env['tk.resort.property']
    on_prop = [('property_id', '=', prop.id)] if prop else []
    sources = [
        ('reservations', _("Bookings"), 'tk.resort.reservation', on_prop + [('state', '!=', 'draft')], 'door'),
        ('guests', _("Guests"), 'res.partner', [('tk_is_guest', '=', True)], 'users'),
        ('units', _("Units"), 'tk.resort.unit', on_prop, 'bed'),
        ('invoices', _("Folio invoices"), 'account.move', [('tk_folio_id', '!=', False)], 'receipt'),
    ]
    groups = []
    for key, label, model, domain, icon in sources:
        Model = env[model]
        if not Model.has_access('read'):
            continue
        records = Model.search(domain + [('display_name', 'ilike', query)], limit=limit)
        if records:
            groups.append({'key': key, 'label': label, 'icon': icon,
                           'results': [{'model': model, 'id': record.id, 'title': record.display_name,
                                        'sub': _search_sub(env, record)} for record in records]})
    return groups


def _search_sub(env, record):
    if record._name == 'tk.resort.reservation':
        states = dict(record._fields['state']._description_selection(env))
        return ' · '.join(filter(None, [
            f"{format_date(env, record.date_from)} → {format_date(env, record.date_to)}" if record.date_from else '',
            record.unit_names, states.get(record.state)]))
    if record._name == 'res.partner':
        return record.email or record.phone or ''
    if record._name == 'tk.resort.unit':
        states = dict(record._fields['hk_state']._description_selection(env))
        return ' · '.join(filter(None, [record.unit_type_id.name, states.get(record.hk_state)]))
    if record._name == 'account.move':
        return ' · '.join(filter(None, [record.partner_id.name, formatLang(
            env, record.amount_residual, currency_obj=record.currency_id)]))
    return ''


class TkResortControlRoomController(http.Controller):

    def _env(self, context=None):
        """The user's environment, in the companies of Odoo's company switcher (Odoo checks they are the user's).
        The console is for the resort's staff: portal users (housekeepers on the staff app) are refused."""
        if not request.env.user._is_internal():
            raise AccessError(request.env._("The Control Room is for the resort's staff."))
        companies = [int(company_id) for company_id in (context or {}).get('allowed_company_ids') or []]
        if not companies:
            return request.env
        if set(companies) - set(request.env.user._get_company_ids()):
            raise AccessError(request.env._("Access to unauthorized or invalid companies."))
        return request.env(context=dict(request.env.context, allowed_company_ids=companies))

    @http.route('/tk_resort/control_room/data', type='jsonrpc', auth='user')
    def control_room_data(self, branch='overview', property_id=False, book=False, context=None, **kw):
        return console_data(self._env(context), branch, property_id, book)

    @http.route('/tk_resort/control_room/search', type='jsonrpc', auth='user', readonly=True)
    def control_room_search(self, query='', property_id=False, context=None, **kw):
        return search_records(self._env(context), query, property_id)

    @http.route('/tk_resort/control_room/open', type='jsonrpc', auth='user')
    def control_room_open(self, spec=None, context=None, **kw):
        return open_action(self._env(context), spec)
