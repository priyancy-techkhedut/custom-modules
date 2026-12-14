# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models

COST_GROUP = 'tk_gantt_neo.group_gantt_viewer'


class ProjectTask(models.Model):
    _inherit = 'project.task'

    tk_currency_id = fields.Many2one('res.currency', compute='_compute_tk_currency_id', string='Cost Currency')
    tk_fixed_cost = fields.Monetary(
        string='Fixed Cost', currency_field='tk_currency_id', groups=COST_GROUP,
        help="Materials, subcontracts, equipment hire: added to the cost of the work and spread over the task "
             "like it.")
    tk_other_actual_cost = fields.Monetary(
        string='Other Actual Cost', currency_field='tk_currency_id', groups=COST_GROUP,
        help="Spent on this task so far outside timesheets: purchases, subcontracts, expenses.")
    tk_planned_cost = fields.Monetary(
        string='Planned Cost', compute='_compute_tk_costs', currency_field='tk_currency_id', groups=COST_GROUP,
        help="The task's work at the hourly rates plus its fixed cost, on the current plan.")
    tk_actual_cost = fields.Monetary(
        string='Actual Cost', compute='_compute_tk_costs', currency_field='tk_currency_id', groups=COST_GROUP,
        help="What the task has cost so far.")
    tk_earned_value = fields.Monetary(
        string='Earned Value', compute='_compute_tk_costs', currency_field='tk_currency_id', groups=COST_GROUP,
        help="The task's budget in the cost baseline times its % complete.")
    tk_cost_variance = fields.Monetary(
        string='Cost Variance', compute='_compute_tk_costs', currency_field='tk_currency_id', groups=COST_GROUP,
        help="Earned value minus actual cost: negative means over budget.")

    @api.depends('company_id', 'project_id.company_id')
    def _compute_tk_currency_id(self):
        for task in self:
            task.tk_currency_id = (task.company_id or task.project_id.company_id or self.env.company).currency_id

    @api.depends('tk_fixed_cost', 'tk_other_actual_cost', 'tk_progress', 'state', 'tk_assignment_ids.planned_hours',
                 'tk_assignment_ids.cost_rate')
    def _compute_tk_costs(self):
        saved = self.filtered('id')
        Evm = self.env['tk.gantt.evm']
        planned = saved._tk_planned_costs()
        actual = Evm._tk_actual_costs(saved)
        budgets = Evm._tk_budgets(saved)
        for task in self:
            earned = budgets.get(task.id, 0.0) * Evm._tk_progress(task) / 100.0
            task.tk_planned_cost = planned.get(task.id, 0.0)
            task.tk_actual_cost = actual.get(task.id, 0.0)
            task.tk_earned_value = earned
            task.tk_cost_variance = earned - actual.get(task.id, 0.0)

    def _tk_planned_costs(self):
        """The work at its rates plus the fixed cost."""
        costs = super()._tk_planned_costs()
        for task in self.sudo():
            costs[task.id] = costs.get(task.id, 0.0) + (task.tk_fixed_cost or 0.0)
        return costs
