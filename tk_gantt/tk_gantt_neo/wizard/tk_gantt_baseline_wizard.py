# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models


class TkGanttBaselineWizard(models.TransientModel):
    """Capture a baseline (plan 12, Phase 6): freeze today's plan to compare against later."""
    _name = 'tk.gantt.baseline.wizard'
    _description = 'Capture Baseline'

    project_id = fields.Many2one('project.project', string='Project', required=True, readonly=True)
    name = fields.Char(required=True, default=lambda self: _("Baseline %s", fields.Date.to_string(
        fields.Date.context_today(self))))
    baseline_type = fields.Selection([
        ('schedule', 'Schedule (dates and durations)'),
        ('full', 'Full (with effort and cost)'),
    ], string='Keep', default='schedule', required=True)
    make_current = fields.Boolean(string='Make It the Active Baseline', default=True,
                                  help="The Gantt's baseline bars and the variance compare against the active baseline.")
    baseline_count = fields.Integer(compute='_compute_baseline_count', string='Baselines So Far')
    current_baseline_id = fields.Many2one(related='project_id.tk_current_baseline_id', string='Active Now')

    @api.depends('project_id')
    def _compute_baseline_count(self):
        for wizard in self:
            wizard.baseline_count = wizard.project_id.tk_baseline_count

    def action_capture(self):
        self.ensure_one()
        baseline = self.env['tk.gantt.baseline']._tk_capture(self.project_id, name=self.name,
                                                             baseline_type=self.baseline_type,
                                                             make_current=self.make_current)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'title': _("Baseline captured"),
                'message': _("%(name)s: %(count)s task(s) frozen.", name=baseline.name, count=len(baseline.line_ids)),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }
