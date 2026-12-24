# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Demo costs (Phase 8), on top of the core demo: hourly rates for the crew and the crane,
material costs on the tower, cost baselines, what has been spent, and weekly snapshots back to
the start, so the S-curve has a past.

The tower runs late (the signed plan expected the work under way two working days earlier;
the crane comes two days late) and over budget (actual costs 6 to 18 % above the earned value);
the ERP roll-out is slightly under budget; the launch has not started. The live schedule is the
core demo's, untouched: only the baseline and the costs are added.
"""
from datetime import timedelta

import pytz

from odoo import api, models

from .engine.calendar import DAY, epoch, to_datetime

from .engine.evm import EvmTask, measure

RATES = {'aarav': 75.0, 'diya': 65.0, 'kabir': 55.0, 'rohan': 48.0, 'meera': 40.0}
CRANE_RATE = 140.0
# tower materials and subcontracts, by WBS code
FIXED_COSTS = {
    '1.2.2': 15000, '2.1.1': 22000, '2.2.1': 42000, '2.2.2': 16000, '2.2.3': 14000, '2.2.5': 12000,
    '3.1.1.2': 9500, '3.1.1.3': 18000, '3.1.2.2': 9500, '3.1.2.3': 18000, '3.1.3.2': 9500, '3.1.3.3': 18000,
    '3.2': 38000, '4.1': 120000, '4.2': 36000, '5.1': 85000, '5.2': 42000, '5.3': 60000,
}
# actual cost / earned value, by project
OVERRUN = {'tower': (1.06, 1.18), 'erp': (0.94, 0.99), 'launch': (1.0, 1.0)}


class TkGanttEvmDemo(models.AbstractModel):
    _name = 'tk.gantt.evm.demo'
    _description = 'Gantt Master Earned Value Demo'

    @api.model
    def _load_demo(self):
        tower = self.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False)
        if not tower or self.env['tk.gantt.evm.snapshot'].search_count([('project_id', '=', tower.id)]):
            return
        self = self.with_context(tk_gantt_source='system', tk_gantt_skip_log=True, tk_gantt_no_schedule=True,
                                 mail_notrack=True, tracking_disable=True)
        company = self.env.company
        Assignment = self.env['tk.gantt.assignment']
        for key, rate in RATES.items():
            user = self.env.ref('tk_gantt_neo.demo_user_%s' % key, raise_if_not_found=False)
            if user:
                Assignment._tk_resource_for_user(user, company).tk_hourly_cost = rate
        self.env.ref('tk_gantt_neo.demo_resource_crane').tk_hourly_cost = CRANE_RATE
        for code, amount in FIXED_COSTS.items():
            task = self.env.ref('tk_gantt_neo.demo_task_tower_%s' % code.replace('.', '_'), raise_if_not_found=False)
            if task:
                task.tk_fixed_cost = amount

        projects = {key: self.env.ref('tk_gantt_neo.demo_project_%s' % key) for key in ('tower', 'erp', 'launch')}
        Baseline = self.env['tk.gantt.baseline']
        # the tower's Contract Baseline becomes a cost baseline (its budget is today's cost plan:
        # the crane's delay moved work, it did not change its cost); the others are budgeted now
        contract = self.env.ref('tk_gantt_neo.demo_baseline_tower')
        costs = contract.line_ids.task_id._tk_planned_costs()
        contract.baseline_type = 'full'
        for line in contract.line_ids:
            line.bl_cost = costs.get(line.task_id.id, 0.0)
        self._demo_behind(contract)
        for key in ('erp', 'launch'):
            Baseline._tk_capture(projects[key], name='Approved Budget', baseline_type='full')
        for key, project in projects.items():
            self._demo_spending(project, *OVERRUN[key], costs if key == 'tower' else None)
            self._demo_history(project)

    @api.model
    def _demo_behind(self, baseline):
        """The signed plan expected the work under way two working days earlier."""
        for line in baseline.line_ids:
            task = line.task_id
            if not (task.tk_actual_start and not task.tk_actual_finish and line.bl_start and line.bl_end):
                continue
            calendar = task.tk_calendar_effective_id
            line.write({'bl_start': calendar.plan_hours(-16, line.bl_start, compute_leaves=True),
                        'bl_end': calendar.plan_hours(-16, line.bl_end, compute_leaves=True)})

    @api.model
    def _demo_spending(self, project, low, high, costs=None):
        """What the work done so far cost: its earned value, 'low' to 'high' times."""
        Evm = self.env['tk.gantt.evm']
        tasks = self.env['project.task'].search([('project_id', '=', project.id)], order='id')
        for index, task in enumerate(tasks):
            progress = Evm._tk_progress(task)
            if not progress:
                continue
            budget = costs.get(task.id) if costs is not None else task._tk_planned_costs()[task.id]
            factor = low + (high - low) * ((index * 37) % 11) / 10
            task.tk_other_actual_cost = round((budget or 0.0) * progress / 100.0 * factor, -1)

    @api.model
    def _demo_history(self, project):
        """Weekly snapshots from the first baseline week to the status date, with the work and the
        spending each task had then: its progress and cost grown linearly from its actual start."""
        Evm = self.env['tk.gantt.evm']
        baseline = Evm._tk_cost_baseline(project)
        if not baseline:
            return
        moment = Evm._tk_moment(project)
        tasks = Evm._tk_tasks(project, baseline)
        records = {task.id: task for task in baseline.line_ids.task_id}
        zone = Evm._tk_zone(project)
        weeks = [week for week in Evm._tk_weeks(project, min(t.start for t in tasks if t.start), moment) if week < moment]
        currency = project.currency_id or self.env.company.currency_id
        Snapshot = self.env['tk.gantt.evm.snapshot']
        for week in weeks[1:]:
            then = []
            for task in tasks:
                record = records[task.id]
                share = 0.0
                if record.tk_actual_start:
                    begin = epoch(record.tk_actual_start)
                    end = epoch(record.tk_actual_finish) if record.tk_actual_finish else moment
                    share = 1.0 if week >= end else max(0.0, (week - begin) / max(end - begin, DAY))
                then.append(EvmTask(id=task.id, start=task.start, finish=task.finish, budget=task.budget,
                                    progress=task.progress * share, actual_cost=task.actual_cost * share,
                                    calendar=task.calendar))
            result = measure(then, week)
            day = (to_datetime(week).replace(tzinfo=pytz.utc).astimezone(zone) - timedelta(seconds=1)).date()
            Snapshot.create({
                'project_id': project.id, 'date': day, 'baseline_id': baseline.id, 'currency_id': currency.id,
                **{name: currency.round(getattr(result, name)) for name in
                   ('bac', 'pv', 'ev', 'ac', 'sv', 'cv', 'eac', 'etc', 'vac')},
                **{name: round(getattr(result, name) or 0.0, 3) for name in ('spi', 'cpi', 'tcpi')},
            })
        Snapshot._tk_take(project)
