# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The housekeeping staff app: a small installable web app (PWA) for phones, working offline.

The phone keeps the tasks of the day and a queue of what was done; the queue is sent to /sync when the
connection is back, in order. Every action is idempotent (done twice is done once).

A housekeeper is an internal user, or a portal user with the role "Housekeeping App (Portal)". A portal user has no
right on any record, so this controller is their gate: it reads and acts with sudo, on the properties they work at,
and only what the app offers. Nothing here shows a guest's name."""
import base64
import json

from odoo import fields, http
from odoo.exceptions import AccessError, UserError
from odoo.http import request
from odoo.tools.misc import file_open

from odoo.addons.website.controllers.main import Website

APP = '/tk_resort/hk'
STATIC = '/tk_resort/static/pwa/housekeeping'
PORTAL = 'tk_resort.group_tk_resort_hk_portal'


class TkResortStaffHome(Website):

    def _login_redirect(self, uid, redirect=None):
        """A portal housekeeper lands on their work."""
        if not redirect and request.env['res.users'].sudo().browse(uid).has_group(PORTAL):
            redirect = APP
        return super()._login_redirect(uid, redirect=redirect)


class TkResortStaffApp(http.Controller):

    def _tk_check_team(self):
        if not request.env.user.has_groups(f'tk_resort.group_tk_resort_housekeeping,{PORTAL}'):
            raise AccessError(request.env._("The housekeeping app is for the housekeeping team."))

    def _tk_model(self, name):
        """The model as this user works with it: their own rights, or sudo for a portal housekeeper."""
        model = request.env[name]
        return model.sudo() if request.env.user.has_group(PORTAL) else model

    def _tk_properties(self):
        """Where this user works: for a portal housekeeper, as the rules do it for the team."""
        user = request.env.user
        if not user.has_group(PORTAL):
            return request.env['tk.resort.property'].search([])
        properties = request.env['tk.resort.property'].sudo().search([('company_id', 'in', user.company_ids.ids)])
        return properties.filtered(lambda prop: not prop.user_ids or user in prop.user_ids)

    def _tk_task(self, task_id):
        task = self._tk_model('tk.resort.hk.task').browse(int(task_id or 0)).exists()
        if not task or task.property_id not in self._tk_properties():
            raise UserError(request.env._("This task does not exist any more."))
        return task

    def _tk_unit(self, unit_id):
        unit = self._tk_model('tk.resort.unit').browse(int(unit_id or 0)).exists()
        if not unit or unit.property_id not in self._tk_properties():
            raise UserError(request.env._("This unit does not exist any more."))
        return unit

    def _tk_hotels(self, properties):
        """The hotels of the app's header, with their logo (none: the app shows the initials). In the page, so they
        show offline too."""
        return [{'id': prop.id, **prop._tk_brand()} for prop in properties.sudo()]

    @http.route(APP, type='http', auth='user', methods=['GET'])
    def app(self, **kwargs):
        self._tk_check_team()
        return request.render('tk_resort.hk_app', {
            'static': STATIC, 'user': request.env.user, 'title': request.env._("Housekeeping"),
            'hotels': json.dumps(self._tk_hotels(self._tk_properties()))})

    @http.route(f'{APP}/manifest.webmanifest', type='http', auth='public', methods=['GET'])
    def manifest(self, **kwargs):
        manifest = {
            'name': request.env._("Resort Housekeeping"), 'short_name': request.env._("Housekeeping"),
            'start_url': APP, 'scope': APP,
            'display': 'standalone', 'background_color': '#eef7f7', 'theme_color': '#eef7f7',
            'icons': [{'src': f'{STATIC}/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                      {'src': f'{STATIC}/icon-512.png', 'sizes': '512x512', 'type': 'image/png'}],
        }
        return request.make_response(json.dumps(manifest),
                                     headers=[('Content-Type', 'application/manifest+json')])

    @http.route(f'{APP}/sw.js', type='http', auth='public', methods=['GET'])
    def service_worker(self, **kwargs):
        with file_open('tk_resort/static/pwa/housekeeping/sw.js', 'rb') as f:
            body = f.read()
        return request.make_response(body, headers=[
            ('Content-Type', 'text/javascript'), ('Service-Worker-Allowed', APP), ('Cache-Control', 'no-cache')])

    # ------------------------------------------------------------------ data

    def _tk_labels(self, model, field):
        return dict(model._fields[field]._description_selection(model.env))

    def _tk_rooms(self, properties):
        Unit = self._tk_model('tk.resort.unit')
        states = self._tk_labels(Unit, 'hk_state')
        occupancy = self._tk_labels(Unit, 'occupancy')
        blocks = self._tk_labels(Unit, 'block_state')
        return [{
            'id': unit.id, 'name': unit.name, 'zone': unit.zone_id.complete_name or '', 'property_id': unit.property_id.id,
            'hk_state': unit.hk_state, 'hk_state_label': states.get(unit.hk_state),
            'occupancy_label': occupancy.get(unit.occupancy) or '', 'block_label': blocks.get(unit.block_state) or '',
        } for unit in Unit.search([('property_id', 'in', properties.ids)])]

    def _tk_found_items(self, properties):
        Item = self._tk_model('tk.resort.lost.found')
        states = self._tk_labels(Item, 'state')
        return [{
            'id': item.id, 'name': item.name, 'description': item.description, 'storage': item.storage or '',
            'property_id': item.property_id.id,
            'where': item.unit_id.name or item.place or '', 'state_label': states.get(item.state),
            'state': item.state, 'date': fields.Date.to_string(item.found_on.date()),
        } for item in Item.search([('property_id', 'in', properties.ids), ('state', 'in', ('kept', 'claimed'))],
                                  order='found_on desc', limit=60)]

    def _tk_repairs(self, properties):
        repairs = self._tk_model('maintenance.request').search(
            [('tk_unit_id.property_id', 'in', properties.ids), ('state', 'not in', ('done', 'cancelled'))],
            order='create_date desc', limit=60)
        return [{'id': repair.id, 'name': repair.name, 'unit': repair.tk_unit_id.name,
                 'property_id': repair.tk_unit_id.property_id.id,
                 'stage': repair.stage_id.name or '', 'date': fields.Date.to_string(repair.create_date.date())}
                for repair in repairs]

    def _tk_closed_units(self, properties):
        Block = self._tk_model('tk.resort.unit.block')
        kinds = self._tk_labels(Block, 'kind')
        today = min(properties.mapped('business_date'), default=fields.Date.context_today(request.env.user))
        return [{'id': block.id, 'unit': block.unit_id.name, 'property_id': block.property_id.id,
                 'kind': block.kind, 'kind_label': kinds.get(block.kind),
                 'reason': block.reason, 'date_from': fields.Date.to_string(block.date_from),
                 'date_to': fields.Date.to_string(block.date_to)}
                for block in Block.search([('property_id', 'in', properties.ids), ('state', '=', 'active'),
                                           ('date_to', '>=', today)], order='date_from')]

    def _tk_tasks_payload(self):
        self._tk_check_team()
        env = request.env
        portal = env.user.has_group(PORTAL)
        supervisor = env.user.has_group('tk_resort.group_tk_resort_hk_supervisor')
        everything = supervisor or env.user.tk_hk_all_tasks
        properties = self._tk_properties()
        Task = self._tk_model('tk.resort.hk.task')
        tasks = Task.browse()
        for prop in properties:
            domain = [('property_id', '=', prop.id), ('date', '=', prop.business_date),
                      ('state', 'in', ('todo', 'in_progress', 'done'))]
            if not everything:
                domain += ['|', ('user_id', '=', env.user.id), ('user_id', '=', False)]
            tasks |= Task.search(domain)
        kinds = self._tk_labels(Task, 'kind')
        states = self._tk_labels(Task, 'state')
        return {
            'user': env.user.name,
            'supervisor': supervisor,
            'all_tasks': bool(everything),
            'server_time': fields.Datetime.to_string(fields.Datetime.now()),
            'rooms': self._tk_rooms(properties),
            'found': self._tk_found_items(properties),
            'repairs': self._tk_repairs(properties),
            'closed': self._tk_closed_units(properties),
            'tasks': [{
                'id': task.id,
                'unit': task.unit_id.name,
                'zone': task.zone_id.complete_name or '',
                'property': task.property_id.name,
                'property_id': task.property_id.id,
                'kind': task.kind, 'kind_label': kinds.get(task.kind),
                'state': task.state, 'state_label': states.get(task.state),
                'priority': task.priority,
                'mine': task.user_id == env.user,
                'assigned': task.user_id.name or '',
                'hk_state': task.unit_id.hk_state,
                'occupancy': task.unit_id.occupancy,
                'guest_note': task.reservation_id.guest_note or '',
                'note': task.note or '',
                'checks': [{'id': check.id, 'name': check.name, 'done': check.done} for check in task.check_ids],
                'guide_url': '' if portal else task._tk_guide_url() or '',
            } for task in tasks.sorted(lambda t: (t.property_id.sequence, -int(t.priority), t.route_sequence, t.id))],
        }

    @http.route(f'{APP}/api/tasks', type='jsonrpc', auth='user')
    def tasks(self, **kwargs):
        return self._tk_tasks_payload()

    @http.route(f'{APP}/api/sync', type='jsonrpc', auth='user')
    def sync(self, actions=None, **kwargs):
        """Apply the actions queued on the phone, in order. Each one stands alone: one refused action does not
        stop the others. Returns what happened to each and the fresh tasks."""
        self._tk_check_team()
        results = []
        for action in actions or []:
            try:
                with request.env.cr.savepoint():
                    self._tk_apply(action)
                results.append({'uid': action.get('uid'), 'ok': True})
            except (UserError, AccessError) as error:
                results.append({'uid': action.get('uid'), 'ok': False, 'error': str(error)})
        return {'results': results, **self._tk_tasks_payload()}

    def _tk_apply(self, action):
        env = request.env
        kind = action.get('action')
        if kind in ('mark_clean', 'mark_dirty'):
            unit = self._tk_unit(action.get('unit_id'))
            if kind == 'mark_clean':
                unit.action_mark_clean()
            else:
                unit.action_mark_dirty()
            return
        if kind == 'found_edit':
            item = self._tk_model('tk.resort.lost.found').browse(int(action.get('item_id') or 0)).exists()
            if not item or item.property_id not in self._tk_properties():
                raise UserError(env._("This item does not exist any more."))
            item.write({'description': (action.get('description') or '').strip() or item.description,
                        'storage': (action.get('storage') or '').strip() or False})
            return
        task = self._tk_task(action.get('task_id'))
        task.check_access('write')
        supervisor = env.user.has_group('tk_resort.group_tk_resort_hk_supervisor')
        # someone else's task: only its person works on it; a supervisor inspects it (passes or sends it back)
        if task.user_id and task.user_id != env.user and not (supervisor and kind in ('inspect', 'reject')):
            raise UserError(env._("%(task)s is assigned to %(user)s.", task=task.name, user=task.user_id.name))
        if kind == 'start':
            if task.state == 'todo':
                task.action_start()
        elif kind == 'check':
            check = task.check_ids.filtered(lambda c: c.id == int(action.get('check_id') or 0))
            check.done = bool(action.get('done'))
        elif kind == 'note':
            task.note = action.get('note') or False
        elif kind == 'photo':
            task.photo = action.get('photo') or False
        elif kind == 'done':
            if action.get('photo'):
                task.photo = action['photo']
            task.action_done()
        elif kind == 'skip':
            task.action_skip()
        elif kind == 'inspect':
            task.action_inspect()
        elif kind == 'reject':
            task.action_reject()
        else:
            raise UserError(env._("Unknown action: %(action)s", action=kind))

    @http.route(f'{APP}/api/report', type='jsonrpc', auth='user')
    def report(self, task_id=None, unit_id=None, kind='issue', description='', photo=None, **kwargs):
        """An issue in the unit (a maintenance request) or an item found (lost and found): from a task, or from the
        lists, with the unit chosen."""
        self._tk_check_team()
        env = request.env
        task = self._tk_task(task_id) if task_id else None
        unit = task.unit_id if task else self._tk_unit(unit_id)
        if not description:
            raise UserError(env._("Describe what you found."))
        image = base64.b64decode(photo) if photo else False
        if kind == 'found':
            item = self._tk_model('tk.resort.lost.found').create({
                'description': description, 'property_id': unit.property_id.id, 'unit_id': unit.id,
                'photo': photo or False,
            })
            return {'ok': True, 'reference': item.name}
        (task or unit)._tk_report_issue(description, image=image)
        return {'ok': True}
