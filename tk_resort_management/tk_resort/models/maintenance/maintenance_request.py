# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import Command, api, fields, models

BLOCKS = [('none', 'Stays for Sale'), ('out_of_service', 'Out of Service'), ('out_of_order', 'Out of Order')]


class MaintenanceRequest(models.Model):
    """A maintenance request on a resort unit may take the unit out of order (or out of service) until done."""
    _inherit = 'maintenance.request'

    # whoever reports it owns it: Odoo shows a plain user only their own requests, so saving failed without it
    owner_user_id = fields.Many2one(default=lambda self: self.env.user)
    # removed from maintenance in 20.0; the resort dates its repairs with it (Control Room ages, time to repair)
    request_date = fields.Date('Request Date', tracking=True, default=fields.Date.context_today,
                               help="Date requested for the maintenance to happen")
    tk_unit_id = fields.Many2one('tk.resort.unit', string='Resort Unit', index='btree_not_null', tracking=True)
    tk_property_id = fields.Many2one(related='tk_unit_id.property_id', string='Resort Property', store=True)
    tk_block_kind = fields.Selection(BLOCKS, string='While Repaired', default='none', required=True, tracking=True,
                                     help="Out of Order: the unit is not for sale until the request is done. Out of "
                                          "Service: still for sale, not assigned automatically.")
    tk_block_from = fields.Date(string='Blocked From')
    tk_block_to = fields.Date(string='Expected Back On')
    tk_block_id = fields.Many2one('tk.resort.unit.block', string='Unit Block', readonly=True, copy=False)
    # where it was reported (a housekeeping task, a guest request…): told when the repair is done
    tk_reported_from = fields.Reference(selection='_selection_tk_reported_from', string='Reported From',
                                        readonly=True, copy=False)
    tk_guest_request_ids = fields.One2many('tk.resort.guest.request', 'maintenance_request_id', string='Guest Requests',
                                           readonly=True)
    tk_repair_state = fields.Selection([('new', 'New'), ('in_progress', 'In Progress'), ('done', 'Done'),
                                        ('cancelled', 'Cancelled')], string='Repair Status',
                                       compute='_compute_tk_repair_state')

    @api.model
    def _selection_tk_reported_from(self):
        """The resort's documents an issue can be reported from (any with a chatter)."""
        models = self.env['ir.model'].sudo().search([('model', '=like', 'tk.resort.%'), ('is_mail_thread', '=', True)])
        return [(model.model, model.name) for model in models]

    @api.depends('stage_id', 'state')
    def _compute_tk_repair_state(self):
        first = self.env['maintenance.stage'].search([], order='sequence, id', limit=1)
        for request in self:
            request.tk_repair_state = 'cancelled' if request.state == 'cancelled' else 'done' if request.state == 'done' \
                else 'new' if request.stage_id == first else 'in_progress'

    def _compute_owner(self):
        """hr_maintenance (when installed) gives a request an owner only for equipment assigned to an employee;
        otherwise the one who reports it owns it, or they could not save it (Odoo's rule: own requests only)."""
        if hasattr(super(), '_compute_owner'):
            super()._compute_owner()
        for request in self:
            request.owner_user_id = request.owner_user_id or request.create_uid or self.env.user

    @api.model_create_multi
    def create(self, vals_list):
        requests = super().create(vals_list)
        requests._tk_sync_block()
        return requests

    def write(self, vals):
        res = super().write(vals)
        if {'tk_unit_id', 'tk_block_kind', 'tk_block_from', 'tk_block_to', 'stage_id', 'state'} & vals.keys():
            self._tk_sync_block()
        if vals.get('state') == 'done':
            done = self.filtered(lambda r: r.state == 'done')
            if done:
                self.env['tk.resort.guest.request'].sudo().search(
                    [('maintenance_request_id', 'in', done.ids)]).action_done()
                done._tk_after_repair()
        return res

    def _tk_after_repair(self):
        """Repaired: the unit goes back to housekeeping (dirty: the repair left its traces) and the task that
        reported it is told. Its block (if any) ends with the request (_tk_sync_block)."""
        for request in self.filtered('tk_unit_id'):
            request.tk_unit_id.sudo()._tk_set_hk_state('dirty')
            request.tk_unit_id.sudo().message_post(body=self.env._(
                "Repaired: %(repair)s. To be cleaned before it is sold.", repair=request.name))
            origin = request.tk_reported_from
            if origin and hasattr(origin, 'message_post'):
                origin.sudo().message_post(body=self.env._(
                    "The issue reported here is repaired: %(repair)s.", repair=request.name))

    def _tk_stage(self, xmlid, done):
        """Odoo's stage, or (renamed or removed) the first folded stage / the last open one."""
        stage = self.env.ref(xmlid, raise_if_not_found=False)
        if not stage:
            stages = self.env['maintenance.stage'].search([], order='sequence, id')
            stage = stages.filtered('fold')[:1] if done else stages.filtered(lambda s: not s.fold)[-1:]
        return stage

    def action_tk_start(self):
        """The technician starts: In Progress, assigned to them unless someone already is."""
        stage = self._tk_stage('maintenance.stage_1', False)
        for request in self.filtered(lambda r: r.state not in ('done', 'cancelled')):
            request.write({'stage_id': stage.id, 'user_ids': [] if request.user_ids else [Command.link(self.env.user.id)]})
        return True

    def action_tk_done(self):
        """Repaired: the unit's block ends, the unit goes to housekeeping, the guest request is closed."""
        self.filtered(lambda r: r.state not in ('done', 'cancelled')).write(
            {'stage_id': self._tk_stage('maintenance.stage_3', True).id, 'state': 'done'})
        return True

    def _tk_sync_block(self):
        """Keep the unit block in line with the request: created, moved, finished with it. Taking a unit off
        sale (or moving its dates) is for those who may block units; closing the request ends the block."""
        Block = self.env['tk.resort.unit.block'].sudo()
        for request in self.filtered('tk_unit_id'):
            block = request.tk_block_id
            if request.state in ('done', 'cancelled') or request.tk_block_kind == 'none':
                if block and block.state == 'active':
                    block.action_finish() if request.state == 'done' else block.action_cancel()
                continue
            start = request.tk_block_from or request.tk_unit_id.property_id.business_date
            end = request.tk_block_to if request.tk_block_to and request.tk_block_to > start \
                else start + timedelta(days=1)
            values = {'unit_id': request.tk_unit_id.id, 'kind': request.tk_block_kind, 'date_from': start,
                      'date_to': end, 'reason': request.name}
            if block and block.state == 'active':
                if any(block[name] != (value if name != 'unit_id' else request.tk_unit_id)
                       for name, value in values.items()):
                    self.env['tk.resort.unit.block'].check_access('write')
                    block.write(values)
            else:
                self.env['tk.resort.unit.block'].check_access('create')
                request.tk_block_id = Block.create(values)


class TkResortUnit(models.Model):
    _inherit = 'tk.resort.unit'

    maintenance_request_ids = fields.One2many('maintenance.request', 'tk_unit_id', string='Maintenance Requests')
    maintenance_count = fields.Integer(compute='_compute_maintenance_count')

    @api.depends('maintenance_request_ids.state')
    def _compute_maintenance_count(self):
        for unit in self:
            unit.maintenance_count = len(unit.maintenance_request_ids.filtered(lambda request: request.state not in ('done', 'cancelled')))

    def _tk_report_issue(self, description, image=False, reporter=False, origin=False):
        """An issue reported in a unit (by housekeeping, the front desk, the staff app) is a maintenance request.
        `origin`: the document it was reported from, told when the repair is done."""
        self.ensure_one()
        self.check_access('read')
        request = self.env['maintenance.request'].sudo().create({
            'name': description[:80],
            'description': description,
            'tk_unit_id': self.id,
            'maintenance_type': 'corrective',
            'priority': '2',
            'company_id': self.company_id.id,
            'tk_reported_from': f'{origin._name},{origin.id}' if origin else False,
        })
        if image:
            request.message_post(body=self.env._("Photo of the issue"), attachments=[(f'{self.name}.jpg', image)],
                                 author_id=(reporter or self.env.user).partner_id.id)
        self.sudo().message_post(body=self.env._("Issue reported: %(description)s", description=description),
                                 author_id=(reporter or self.env.user).partner_id.id)
        return request

    def action_open_maintenance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Maintenance of %(unit)s", unit=self.name),
            'res_model': 'maintenance.request', 'view_mode': 'list,form',
            'domain': [('tk_unit_id', '=', self.id)], 'context': {'default_tk_unit_id': self.id},
        }


class TkResortGuestRequest(models.Model):
    _inherit = 'tk.resort.guest.request'

    maintenance_request_id = fields.Many2one('maintenance.request', string='Repair', readonly=True, copy=False,
                                             index='btree_not_null', ondelete='set null')

    def _tk_dispatch(self):
        """Something broken in the unit: a repair request, in progress until maintenance closes it."""
        res = super()._tk_dispatch()
        for request in self.filtered(lambda r: r.team == 'maintenance' and r.unit_id):
            description = f"{request.type_id.name}: {request.description}" if request.description \
                else request.type_id.name
            repair = request.unit_id.sudo()._tk_report_issue(
                self.env._("%(description)s (guest request %(request)s)", description=description,
                           request=request.name), origin=request)
            request.write({'maintenance_request_id': repair.id, 'res_model': repair._name, 'res_id': repair.id,
                           'state': 'in_progress'})
        return res
