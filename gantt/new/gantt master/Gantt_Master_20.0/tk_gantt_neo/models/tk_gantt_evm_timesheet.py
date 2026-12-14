# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime

import pytz

from odoo import api, models

from .engine.calendar import to_datetime


class TkGanttEvm(models.AbstractModel):
    """With Timesheets installed, the timesheets are the actual cost of the work."""
    _inherit = 'tk.gantt.evm'

    @api.model
    def _tk_has_timesheets(self):
        return 'account.analytic.line' in self.env and 'task_id' in self.env['account.analytic.line']._fields

    @api.model
    def _tk_timesheet_costs(self, tasks, until=None):
        """{task id: cost of its timesheets} (Odoo stores a timesheet's cost as a negative amount)."""
        if not tasks or not self._tk_has_timesheets():
            return {}
        domain = [('task_id', 'in', tasks.ids), ('project_id', '!=', False)]
        if until:
            domain.append(('date', '<=', until.date() if isinstance(until, datetime) else until))
        # sudo: the cost of the work, whoever logged it (people see only their own timesheets)
        groups = self.env['account.analytic.line'].sudo()._read_group(domain, ['task_id'], ['amount:sum'])
        return {task.id: -amount for task, amount in groups}

    @api.model
    def _tk_actual_costs(self, tasks, until=None):
        costs = super()._tk_actual_costs(tasks, until=until)
        for task_id, cost in self._tk_timesheet_costs(tasks, until=until).items():
            costs[task_id] = costs.get(task_id, 0.0) + cost
        return costs

    @api.model
    def _tk_actual_cost_series(self, project, tasks, moments):
        """The timesheets' cost, added up day by day (the other actual costs have no date: they
        show in the status date's point only)."""
        if not tasks or not moments or not self._tk_has_timesheets():
            return None
        groups = self.env['account.analytic.line'].sudo()._read_group(
            [('task_id', 'in', tasks.ids), ('project_id', '!=', False)], ['date:day'], ['amount:sum'])
        if not groups:
            return None
        zone = self._tk_zone(project)
        days = sorted((day, -amount) for day, amount in groups)
        series, total, index = [], 0.0, 0
        for moment in moments:
            local_day = to_datetime(moment).replace(tzinfo=pytz.utc).astimezone(zone).date()
            while index < len(days) and days[index][0] < local_day:
                total += days[index][1]
                index += 1
            series.append((moment, total))
        return series
