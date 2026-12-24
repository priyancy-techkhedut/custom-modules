# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command, _, api, fields, models
from odoo.addons.tk_gantt_neo.tools import create_unique_index_where
from odoo.exceptions import UserError


class TkGanttBaseline(models.Model):
    _name = 'tk.gantt.baseline'
    _description = 'Gantt Baseline'
    _order = 'capture_date desc, id desc'

    name = fields.Char(required=True)
    project_id = fields.Many2one('project.project', string='Project', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='project_id.company_id', store=True, index=True)
    currency_id = fields.Many2one('res.currency', compute='_compute_currency_id', string='Currency')
    capture_date = fields.Datetime(string='Captured On', default=fields.Datetime.now, readonly=True)
    captured_by_id = fields.Many2one('res.users', string='Captured By', default=lambda self: self.env.user,
                                     readonly=True)
    baseline_type = fields.Selection([
        ('schedule', 'Schedule Only'),
        ('full', 'Schedule + Cost'),
    ], string='Type', default='schedule', required=True)
    is_current = fields.Boolean(string='Active Baseline', copy=False,
                                help="The baseline used for ghost bars, variance and EVM.")
    line_ids = fields.One2many('tk.gantt.baseline.line', 'baseline_id', string='Tasks', copy=True)
    line_count = fields.Integer(compute='_compute_line_count', string='Task Count')
    note = fields.Text()
    bl_start = fields.Datetime(string='Baseline Start', compute='_compute_rollup', store=True)
    bl_finish = fields.Datetime(string='Baseline Finish', compute='_compute_rollup', store=True)
    bl_cost = fields.Monetary(string='Baseline Cost', compute='_compute_rollup', store=True,
                              currency_field='currency_id')

    def init(self):
        # A project has only one active baseline.
        create_unique_index_where(self.env.cr, 'tk_gantt_baseline_one_current_per_project', self._table,
                                  'project_id', 'is_current IS TRUE')

    @api.depends('company_id')
    def _compute_currency_id(self):
        for baseline in self:
            # a project may have no company (shared)
            baseline.currency_id = (baseline.company_id or self.env.company).currency_id

    @api.depends('line_ids')
    def _compute_line_count(self):
        for baseline in self:
            baseline.line_count = len(baseline.line_ids)

    @api.depends('line_ids.bl_start', 'line_ids.bl_end', 'line_ids.bl_cost')
    def _compute_rollup(self):
        for baseline in self:
            starts = [d for d in baseline.line_ids.mapped('bl_start') if d]
            ends = [d for d in baseline.line_ids.mapped('bl_end') if d]
            baseline.bl_start = min(starts) if starts else False
            baseline.bl_finish = max(ends) if ends else False
            baseline.bl_cost = sum(baseline.line_ids.mapped('bl_cost'))

    @api.model_create_multi
    def create(self, vals_list):
        max_baselines = int(self.env['ir.config_parameter'].sudo().get_param('tk_gantt_neo.max_baselines', 11))
        per_project = {}
        for vals in vals_list:
            if vals.get('project_id'):
                per_project[vals['project_id']] = per_project.get(vals['project_id'], 0) + 1
        for project_id, new_count in per_project.items():
            existing = self.search_count([('project_id', '=', project_id)])
            if existing + new_count > max_baselines:
                project = self.env['project.project'].browse(project_id)
                raise UserError(_("%(project)s already has %(count)s baselines (the limit is %(max)s). "
                                  "Delete an old one first.",
                                  project=project.display_name, count=existing, max=max_baselines))
        current_projects = [vals['project_id'] for vals in vals_list if vals.get('is_current') and vals.get('project_id')]
        self._tk_clear_current(current_projects)
        baselines = super().create(vals_list)
        self.env['project.project']._tk_bump_payload_version(baselines.project_id.ids)
        return baselines

    def write(self, vals):
        if vals.get('is_current'):
            if len(self) > 1:
                raise UserError(_("Only one baseline can be made active at a time."))
            self._tk_clear_current(self.project_id.ids, exclude=self)
        res = super().write(vals)
        self.env['project.project']._tk_bump_payload_version(self.project_id.ids)
        return res

    def unlink(self):
        project_ids = self.project_id.ids
        res = super().unlink()
        self.env['project.project']._tk_bump_payload_version(project_ids)
        return res

    def _tk_clear_current(self, project_ids, exclude=None):
        others = self.search([('project_id', 'in', project_ids), ('is_current', '=', True)])
        if exclude:
            others -= exclude
        if others:
            others.write({'is_current': False})
            # the unique index checks row by row: the old one must be cleared in SQL first
            others.flush_recordset(['is_current'])

    def action_set_current(self):
        self.ensure_one()
        self.is_current = True

    @api.model
    def _tk_capture(self, project, name=None, baseline_type='schedule', make_current=True):
        """Freeze the current plan of a project into a new baseline."""
        project.ensure_one()
        tasks = self.env['project.task'].search([('project_id', '=', project.id)])
        baseline = self.create({
            'name': name or _("Baseline %s", fields.Date.to_string(fields.Date.context_today(self))),
            'project_id': project.id,
            'baseline_type': baseline_type,
            'is_current': make_current,
            'line_ids': [Command.create(line_vals) for line_vals in tasks._tk_baseline_line_values(baseline_type)],
        })
        return baseline

    def action_view_lines(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Variance: %s", self.name),
            'res_model': 'tk.gantt.baseline.line',
            'view_mode': 'list',
            'views': [[False, 'list']],  # the Gantt opens it through an RPC (pitfall 39)
            'domain': [('baseline_id', '=', self.id)],
            'context': {'default_baseline_id': self.id},
        }


class ProjectTask(models.Model):
    _inherit = 'project.task'

    def _tk_planned_costs(self):
        """{task id: planned cost}: the hours of its assignments at their hourly rates. Hook: the
        EVM add-on adds the task's fixed cost."""
        assignments = self.tk_assignment_ids
        rates = assignments._tk_hourly_rates()
        costs = dict.fromkeys(self.ids, 0.0)
        for assignment in assignments:
            costs[assignment.task_id.id] += assignment.planned_hours * rates[assignment.id]
        return costs

    def _tk_baseline_line_values(self, baseline_type='schedule'):
        values = []
        costs = self._tk_planned_costs() if baseline_type == 'full' else {}
        for task in self:
            cost = costs.get(task.id, 0.0)
            values.append({
                'task_id': task.id,
                'bl_start': task.tk_start,
                'bl_end': task.tk_end,
                'bl_duration_hours': task.tk_duration_hours,
                'bl_effort_hours': task.allocated_hours,
                'bl_cost': cost,
                'bl_progress': task.tk_progress,
            })
        return values
