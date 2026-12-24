# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class TkGanttBaselineLine(models.Model):
    _name = 'tk.gantt.baseline.line'
    _description = 'Gantt Baseline Line'
    _order = 'baseline_id, bl_start, id'

    baseline_id = fields.Many2one('tk.gantt.baseline', string='Baseline', required=True, ondelete='cascade',
                                  index=True)
    task_id = fields.Many2one('project.task', string='Task', required=True, ondelete='cascade', index=True)
    project_id = fields.Many2one(related='baseline_id.project_id', store=True, index=True, string='Project')
    company_id = fields.Many2one(related='baseline_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='baseline_id.currency_id', string='Currency')
    bl_start = fields.Datetime(string='Baseline Start')
    bl_end = fields.Datetime(string='Baseline Finish')
    bl_duration_hours = fields.Float(string='Baseline Duration (h)')
    bl_effort_hours = fields.Float(string='Baseline Effort (h)')
    bl_cost = fields.Monetary(string='Baseline Cost', currency_field='currency_id')
    bl_progress = fields.Float(string='Baseline % Complete')
    # Variance against the live task: computed, never stored
    task_start = fields.Datetime(related='task_id.tk_start', string='Current Start')
    task_end = fields.Datetime(related='task_id.tk_end', string='Current Finish')
    var_start_days = fields.Float(string='Start Variance (d)', compute='_compute_variance',
                                  help="Working days; positive = later than the baseline.")
    var_finish_days = fields.Float(string='Finish Variance (d)', compute='_compute_variance',
                                   help="Working days; positive = later than the baseline.")
    var_cost = fields.Monetary(string='Cost Variance', compute='_compute_variance', currency_field='currency_id')

    _sql_constraints = [
        ('unique_task', 'UNIQUE(baseline_id, task_id)',
         'A task appears only once in a baseline.'),
    ]

    @api.depends('bl_start', 'bl_end', 'bl_cost', 'task_id.tk_start', 'task_id.tk_end',
                 'task_id.tk_calendar_effective_id', 'task_id.tk_assignment_ids.planned_hours',
                 'task_id.tk_assignment_ids.cost_rate')
    def _compute_variance(self):
        default_hpd = self.env['project.task']._tk_default_hours_per_day()
        costs = self.filtered(lambda line: line.baseline_id.baseline_type == 'full').task_id._tk_planned_costs()
        for line in self:
            task = line.task_id
            calendar = task.tk_calendar_effective_id
            hours_per_day = calendar.hours_per_day or default_hpd
            line.var_start_days = self._tk_working_hours_between(calendar, line.bl_start, task.tk_start) / hours_per_day
            line.var_finish_days = self._tk_working_hours_between(calendar, line.bl_end, task.tk_end) / hours_per_day
            line.var_cost = costs.get(task.id, 0.0) - line.bl_cost if line.baseline_id.baseline_type == 'full' else 0.0

    @api.model
    def _tk_working_hours_between(self, calendar, date_from, date_to):
        """Signed working hours from date_from to date_to (0 when a date is missing)."""
        if not (date_from and date_to) or date_from == date_to:
            return 0.0
        sign = 1.0
        if date_to < date_from:
            date_from, date_to, sign = date_to, date_from, -1.0
        if calendar:
            hours = calendar.get_work_hours_count(date_from, date_to, compute_leaves=True)
        else:
            hours = (date_to - date_from).total_seconds() / 3600.0
        return sign * hours
