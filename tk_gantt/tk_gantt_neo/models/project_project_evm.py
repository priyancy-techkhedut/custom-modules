# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError

EVM_GROUP = 'tk_gantt_neo.group_gantt_viewer'


class ProjectProject(models.Model):
    _inherit = 'project.project'

    tk_evm_available = fields.Boolean(compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_message = fields.Char(compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_bac = fields.Monetary(string='Budget at Completion', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_pv = fields.Monetary(string='Planned Value', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_ev = fields.Monetary(string='Earned Value', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_ac = fields.Monetary(string='Actual Cost', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_sv = fields.Monetary(string='Schedule Variance', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_cv = fields.Monetary(string='Cost Variance', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_eac = fields.Monetary(string='Estimate at Completion', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_etc = fields.Monetary(string='Estimate to Complete', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_vac = fields.Monetary(string='Variance at Completion', compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_spi = fields.Float(string='SPI', digits=(12, 2), compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_cpi = fields.Float(string='CPI', digits=(12, 2), compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_tcpi = fields.Float(string='TCPI', digits=(12, 2), compute='_compute_tk_evm', groups=EVM_GROUP)
    tk_evm_snapshot_ids = fields.One2many('tk.gantt.evm.snapshot', 'project_id', string='Earned Value Snapshots',
                                          groups=EVM_GROUP)
    tk_evm_snapshot_count = fields.Integer(compute='_compute_tk_evm_snapshot_count', groups=EVM_GROUP)

    def _compute_tk_evm(self):
        Evm = self.env['tk.gantt.evm']
        for project in self:
            figures = Evm._tk_measure(project) if project.id else {'available': False, 'message': False}
            project.tk_evm_available = figures['available']
            project.tk_evm_message = figures.get('message') or False
            for name in ('bac', 'pv', 'ev', 'ac', 'sv', 'cv', 'eac', 'etc', 'vac', 'spi', 'cpi', 'tcpi'):
                project['tk_evm_%s' % name] = figures.get(name) or 0.0

    @api.depends('tk_evm_snapshot_ids')
    def _compute_tk_evm_snapshot_count(self):
        counts = dict(self.env['tk.gantt.evm.snapshot']._read_group(
            [('project_id', 'in', self.ids)], ['project_id'], ['__count']))
        for project in self:
            project.tk_evm_snapshot_count = counts.get(project, 0)

    def action_tk_evm_snapshot(self):
        """Record the earned value now (planners); the cron does it every week."""
        self.ensure_one()
        snapshot = self.env['tk.gantt.evm.snapshot']._tk_take(self)
        if not snapshot:
            raise UserError(_("Earned value needs an active baseline with costs: capture one of type "
                              "Schedule + Cost first."))
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {'type': 'success', 'message': _("Earned value recorded for %s.", snapshot.date),
                       'next': {'type': 'ir.actions.act_window_close'}},
        }

    def action_tk_evm_snapshots(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Earned Value: %s", self.display_name),
            'res_model': 'tk.gantt.evm.snapshot',
            'view_mode': 'list,graph,pivot',
            'views': [[False, 'list'], [False, 'graph'], [False, 'pivot']],
            'domain': [('project_id', '=', self.id)],
            'context': {'default_project_id': self.id},
        }
