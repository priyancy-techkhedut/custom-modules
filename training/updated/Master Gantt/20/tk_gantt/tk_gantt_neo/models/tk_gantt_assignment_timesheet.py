# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class TkGanttAssignment(models.Model):
    _inherit = 'tk.gantt.assignment'

    def _tk_hourly_rates(self):
        """The assignment's rate, else the resource's, else the employee's hourly cost (when HR
        keeps hourly costs: Timesheets installs that)."""
        rates = super()._tk_hourly_rates()
        if 'hr.employee' not in self.env or 'hourly_cost' not in self.env['hr.employee']._fields:
            return rates
        missing = self.sudo().filtered(lambda assignment: not rates.get(assignment.id))
        if missing:
            # sudo: costing the plan needs the rates, not the right to open employees
            employees = self.env['hr.employee'].sudo().with_context(active_test=False).search(
                [('resource_id', 'in', missing.resource_id.ids)])
            costs = {employee.resource_id.id: employee.hourly_cost for employee in employees}
            for assignment in missing:
                rates[assignment.id] = costs.get(assignment.resource_id.id) or 0.0
        return rates
