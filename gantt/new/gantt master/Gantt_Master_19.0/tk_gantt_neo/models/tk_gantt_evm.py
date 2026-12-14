# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Earned value of a project (plan 12, Phase 8): the figures of evm.py from Odoo's records.

The budget is the project's active baseline when it holds costs ("Schedule + Cost"); progress
and actual costs are today's. The moment is the project's status date (else now), the same as
for the scheduler and the KPIs (ADR-005).
"""
from datetime import datetime, time, timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError
from odoo.tools.misc import format_amount

from .engine.calendar import DAY, epoch, to_datetime

from .engine.evm import EvmTask, measure, pv_curve

MONEY = ('bac', 'pv', 'ev', 'ac', 'sv', 'cv', 'eac', 'etc', 'vac')
INDICES = ('spi', 'cpi', 'tcpi')


class TkGanttEvm(models.AbstractModel):
    _name = 'tk.gantt.evm'
    _description = 'Gantt Master Earned Value'

    # ------------------------------------------------------------------
    # public (RPC)
    # ------------------------------------------------------------------

    @api.model
    def gantt_neo_evm(self, project_id):
        """The figures and the S-curve of a project the user can open."""
        self.env['tk.gantt.payload']._tk_check_viewer()
        project = self.env['project.project'].search([('id', '=', project_id)])
        if not project:
            raise AccessError(_("You cannot open this project in Gantt Master."))
        return self._tk_report(project)

    # ------------------------------------------------------------------
    # pieces (other modules extend them)
    # ------------------------------------------------------------------

    @api.model
    def _tk_cost_baseline(self, project):
        """The project's active baseline if it holds costs, else an empty recordset."""
        baseline = project.tk_current_baseline_id
        return baseline if baseline.baseline_type == 'full' else baseline.browse()

    @api.model
    def _tk_progress(self, task):
        """% complete for earned value: a finished task has earned all its budget."""
        if task.state == '1_done' or task.tk_actual_finish:
            return 100.0
        return min(max(task.tk_progress or 0.0, 0.0), 100.0)

    @api.model
    def _tk_budgets(self, tasks):
        """{task id: budget}: the task's cost in its project's active cost baseline."""
        if not tasks:
            return {}
        # sudo: the budget of a task the user can see, whoever captured the baseline
        lines = self.env['tk.gantt.baseline.line'].sudo().search([
            ('task_id', 'in', tasks.ids), ('baseline_id.is_current', '=', True),
            ('baseline_id.baseline_type', '=', 'full')])
        return {line.task_id.id: line.bl_cost for line in lines}

    @api.model
    def _tk_actual_costs(self, tasks, until=None):
        """{task id: actual cost} up to `until` (a datetime; None: everything so far). Here the
        other actual costs typed on the task; with Timesheets, the timesheets too."""
        return {task.id: task.tk_other_actual_cost or 0.0 for task in tasks.sudo()}

    @api.model
    def _tk_actual_cost_series(self, project, tasks, moments):
        """[(moment, actual cost)] for the S-curve, or None when costs carry no dates (then the
        curve has the snapshots' points only). With Timesheets, the timesheets date them."""
        return None

    @api.model
    def _tk_moment(self, project):
        return epoch(project.tk_status_date or fields.Datetime.now())

    @api.model
    def _tk_tasks(self, project, baseline):
        """EvmTask per task of the cost baseline (cancelled tasks are left out)."""
        Scheduler = self.env['tk.gantt.scheduler']
        settings = Scheduler._tk_settings()
        lines = baseline.line_ids.filtered(lambda line: line.task_id and line.task_id.state != '1_canceled')
        tasks = lines.task_id
        around = self._tk_moment(project)
        # what was spent by the status date: later costs belong to the next measure
        actual = self._tk_actual_costs(tasks, until=to_datetime(around))
        indexes = {}
        out = []
        for line in lines:
            task = line.task_id
            calendar = task.tk_calendar_effective_id
            if calendar.id not in indexes:
                indexes[calendar.id] = Scheduler._tk_calendar_index(calendar, around, settings) if calendar else None
            out.append(EvmTask(
                id=task.id,
                start=epoch(line.bl_start) if line.bl_start else None,
                finish=epoch(line.bl_end) if line.bl_end else None,
                budget=line.bl_cost or 0.0,
                progress=self._tk_progress(task),
                actual_cost=actual.get(task.id, 0.0),
                calendar=indexes[calendar.id],
            ))
        return out

    # ------------------------------------------------------------------
    # figures
    # ------------------------------------------------------------------

    @api.model
    def _tk_measure(self, project, moment=None):
        """{'available': bool, ...every figure, rounded}. Not available without a cost baseline."""
        project.ensure_one()
        currency = project.currency_id or self.env.company.currency_id
        baseline = self._tk_cost_baseline(project)
        moment = moment if moment is not None else self._tk_moment(project)
        base = {
            'project': project.display_name,
            'status_date': moment,
            'currency': {'code': currency.name, 'symbol': currency.symbol, 'digits': currency.decimal_places},
        }
        if not baseline:
            return dict(base, available=False, baseline=False, message=_(
                "Earned value needs an active baseline with costs: capture one of type Schedule + Cost."))
        result = measure(self._tk_tasks(project, baseline), moment)
        figures = {name: currency.round(getattr(result, name)) for name in MONEY}
        figures.update({name: round(getattr(result, name), 3) if getattr(result, name) is not None else None
                        for name in INDICES})
        return dict(base, available=True, baseline=baseline.name, baseline_id=baseline.id, **figures)

    @api.model
    def _tk_report(self, project):
        """The figures plus the S-curve: the baseline's PV week by week, the EV and AC of the
        snapshots and of the status date, and the forecast from AC now to EAC at the finish."""
        figures = self._tk_measure(project)
        if not figures['available']:
            return figures
        baseline = self._tk_cost_baseline(project)
        tasks = self._tk_tasks(project, baseline)
        moment = figures['status_date']
        starts = [task.start for task in tasks if task.start is not None]
        finishes = [task.finish for task in tasks if task.finish is not None]
        current = baseline.line_ids.task_id.filtered('tk_end')
        forecast_finish = max((epoch(task.tk_end) for task in current), default=None)
        if not starts:
            return dict(figures, pv=[], ev=[], ac=[], forecast=[])
        first, last = min(starts), max(finishes + [moment] + ([forecast_finish] if forecast_finish else []))
        moments = self._tk_weeks(project, first, last)
        currency = project.currency_id or self.env.company.currency_id
        snapshots = self.env['tk.gantt.evm.snapshot'].search(
            [('project_id', '=', project.id), ('baseline_id', '=', baseline.id)], order='date asc')
        zone = self._tk_zone(project)
        history = [(self._tk_day_moment(snapshot.date, zone), snapshot) for snapshot in snapshots]
        history = [(when, snapshot) for when, snapshot in history if when < moment - DAY / 2]
        ev = [[when, snapshot.ev] for when, snapshot in history] + [[moment, figures['ev']]]
        series = self._tk_actual_cost_series(project, baseline.line_ids.task_id, [m for m in moments if m <= moment])
        if series is not None:
            ac = [[when, currency.round(value)] for when, value in series] + [[moment, figures['ac']]]
        else:
            ac = [[when, snapshot.ac] for when, snapshot in history] + [[moment, figures['ac']]]
        forecast = []
        if forecast_finish and forecast_finish > moment:
            forecast = [[moment, figures['ac']], [forecast_finish, figures['eac']]]
        return dict(
            figures,
            pv=[[when, currency.round(value)] for when, value in pv_curve(tasks, moments)],
            ev=ev, ac=ac, forecast=forecast,
            baseline_finish=max(finishes) if finishes else None, forecast_finish=forecast_finish,
        )

    @api.model
    def _tk_zone(self, project):
        calendar = project._tk_calendar()
        return pytz.timezone(calendar.tz or 'UTC') if calendar else pytz.utc

    @api.model
    def _tk_day_moment(self, day, zone):
        """A date at the end of that day, in the project's time zone (a snapshot's moment)."""
        local = zone.localize(datetime.combine(day, time(23, 59, 59)))
        return int(local.astimezone(pytz.utc).timestamp())

    @api.model
    def _tk_weeks(self, project, first, last):
        """Mondays at midnight (project time zone) around [first, last], then `last` itself."""
        zone = self._tk_zone(project)
        start = to_datetime(first).replace(tzinfo=pytz.utc).astimezone(zone).date()
        start -= timedelta(days=start.weekday())
        moments = []
        day = start
        while True:
            moment = int(zone.localize(datetime.combine(day, time(0, 0))).astimezone(pytz.utc).timestamp())
            moments.append(moment)
            if moment >= last:
                break
            day += timedelta(days=7)
        return moments

    @api.model
    def _tk_format(self, project, amount):
        return format_amount(self.env, amount or 0.0, project.currency_id or self.env.company.currency_id)
