# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class TkGanttAssignment(models.Model):
    _inherit = 'tk.gantt.assignment'

    def _tk_hourly_rates(self):
        """The assignment's own rate, else its resource's hourly cost."""
        rates = super()._tk_hourly_rates()
        # sudo: a planner costs the plan with rates they may not edit
        resources = {assignment.id: assignment.resource_id for assignment in self.sudo()}
        for assignment_id, resource in resources.items():
            if not rates.get(assignment_id):
                rates[assignment_id] = resource.tk_hourly_cost or 0.0
        return rates
