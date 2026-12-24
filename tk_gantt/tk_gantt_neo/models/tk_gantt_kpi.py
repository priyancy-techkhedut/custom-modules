# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Project KPIs (plan 12, Phase 6): one plain dict, used by the Gantt summary panel, the
PDF header and later the AI addon. Every figure is defined here once:

* finish / start: the scheduled span of the work (leaf tasks with dates);
* slip: working days from the active baseline's finish to today's planned finish;
* progress: % complete of the work, weighted by duration (done = 100 %);
* planned progress: % of the work the plan (the active baseline, else the current dates)
  says should be done at the status date (else now), same weights;
* schedule index: progress / planned progress (1 = on plan, < 1 = behind);
* critical / negative float / late (finishing after its deadline) / overdue (should be
  finished by the status date and is not): open leaf tasks only;
* next milestones; people over-allocated from the status date to the finish (hours over).
"""
from odoo import _, api, fields, models
from odoo.exceptions import AccessError

from .engine.calendar import HOUR, epoch, to_datetime


class TkGanttKpi(models.AbstractModel):
    _name = 'tk.gantt.kpi'
    _description = 'Gantt Master KPIs'

    @api.model
    def gantt_neo_kpis(self, project_id):
        """KPIs of a project the user can open (RPC)."""
        self.env['tk.gantt.payload']._tk_check_viewer()
        project = self.env['project.project'].search([('id', '=', project_id)])
        if not project:
            raise AccessError(_("You cannot open this project in Gantt Master."))
        return self._tk_kpis(project)

    @api.model
    def _tk_kpis(self, project, now=None):
        project.ensure_one()
        Task = self.env['project.task']
        tasks = Task.search([('project_id', '=', project.id), ('is_template', '=', False),
                             ('state', '!=', '1_canceled')])
        parents = set(tasks.parent_id.ids)
        leaves = tasks.filtered(lambda task: task.id not in parents)
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        moment = epoch(project.tk_status_date or now or fields.Datetime.now())
        Scheduler = self.env['tk.gantt.scheduler']
        settings = Scheduler._tk_settings()
        project_calendar = Scheduler._tk_calendar_index(project._tk_calendar(), moment, settings)
        indexes = {}

        def calendar_of(task):
            key = task.tk_calendar_effective_id.id
            if key not in indexes:
                indexes[key] = Scheduler._tk_calendar_index(task.tk_calendar_effective_id, moment, settings) \
                    if key else project_calendar
            return indexes[key]

        def is_done(task):
            return task.state == '1_done' or bool(task.tk_actual_finish)

        # under way: work has visibly begun, whichever way the team records it. % complete and the actual
        # start are Gantt Master's; Odoo users move the card past the first stage or log hours (Odoo's own
        # state cannot tell: every new task is "In Progress" there)
        first_stage = {}
        timesheets = 'effective_hours' in Task._fields

        def is_under_way(task):
            if task.tk_actual_start or (task.tk_progress or 0) > 0:
                return True
            if timesheets and (task.effective_hours or 0) > 0:
                return True
            stage = task.stage_id
            if not stage or stage.fold:
                return False
            if task.project_id.id not in first_stage:
                stages = task.project_id.type_ids.sorted(lambda s: (s.sequence, s.id))
                first_stage[task.project_id.id] = stages[:1].id
            return stage.id != first_stage[task.project_id.id]

        dated = leaves.filtered(lambda task: task.tk_start and task.tk_end)
        open_tasks = dated.filtered(lambda task: not is_done(task))
        start = min((epoch(task.tk_start) for task in dated), default=None)
        finish = max((epoch(task.tk_end) for task in dated), default=None)
        baseline = project.tk_current_baseline_id
        baseline_finish = epoch(baseline.bl_finish) if baseline and baseline.bl_finish else None
        per_day = project_calendar.hours_per_day * HOUR
        slip = round(project_calendar.working_between(baseline_finish, finish) / per_day, 2) \
            if baseline_finish and finish else None

        # progress, weighted by duration (a task without duration weighs as one hour)
        baseline_dates = {line.task_id.id: (line.bl_start, line.bl_end) for line in baseline.line_ids} if baseline else {}
        weight_total = done_weight = planned_weight = 0.0
        for task in dated:
            weight = task.tk_duration_hours or 1.0
            weight_total += weight
            done_weight += weight * (100.0 if is_done(task) else min(max(task.tk_progress or 0.0, 0.0), 100.0)) / 100
            plan_start, plan_end = baseline_dates.get(task.id) or (task.tk_start, task.tk_end)
            if not (plan_start and plan_end):
                plan_start, plan_end = task.tk_start, task.tk_end
            plan_start, plan_end = epoch(plan_start), epoch(plan_end)
            calendar = calendar_of(task)
            if moment >= plan_end:
                share = 1.0
            elif moment <= plan_start:
                share = 0.0
            else:
                span = calendar.working_between(plan_start, plan_end)
                share = calendar.working_between(plan_start, moment) / span if span > 0 else 1.0
            planned_weight += weight * share
        progress = round(100.0 * done_weight / weight_total, 1) if weight_total else 0.0
        planned = round(100.0 * planned_weight / weight_total, 1) if weight_total else 0.0

        milestones = []
        for task in open_tasks.filtered('tk_is_milestone').sorted('tk_start')[:5]:
            per = calendar_of(task).hours_per_day * HOUR
            milestones.append({'id': task.id, 'name': task.name, 'date': epoch(task.tk_start),
                               'float_days': round((task.tk_total_float_hours or 0.0) * HOUR / per, 2),
                               'critical': task.tk_is_critical})

        over = []
        if finish and finish > moment:
            table = self.env['tk.gantt.payload']._tk_workload(project, moment, finish)
            names = {resource.id: resource.name for resource in self.env['resource.resource'].sudo().browse(table)}
            for resource_id, cells in table.items():
                hours = sum(max(0.0, cell['demand'] - cell['capacity']) for cell in cells.values()
                            if cell['capacity'] is not None)
                if hours >= 0.5:
                    over.append({'id': resource_id, 'name': names.get(resource_id, ''), 'hours': round(hours, 1)})
            over.sort(key=lambda row: -row['hours'])

        return {
            'project': project.display_name,
            'status_date': moment,
            'start': start,
            'finish': finish,
            'baseline': baseline.name if baseline else False,
            'baseline_finish': baseline_finish,
            'slip_days': slip,
            'deadline': epoch(fields.Datetime.to_datetime(project.date)) if project.date else None,
            'tasks': len(leaves),
            'done': len(dated.filtered(is_done)),
            'in_progress': len(open_tasks.filtered(is_under_way)),
            'unscheduled': len(leaves) - len(dated),
            'progress': progress,
            'planned_progress': planned,
            'schedule_index': round(progress / planned, 2) if planned else None,
            'critical': len(open_tasks.filtered('tk_is_critical')),
            'negative_float': len(open_tasks.filtered(lambda task: (task.tk_total_float_hours or 0) < 0)),
            'late': len(open_tasks.filtered(lambda task: task[deadline_field] and task.tk_end > task[deadline_field])),
            'overdue': len(open_tasks.filtered(lambda task: epoch(task.tk_end) < moment)),
            'milestones': milestones,
            'over_allocated': over[:5],
        }

    @api.model
    def _tk_kpi_lines(self, kpis):
        """The KPIs as [(label, text)] for a report header."""
        date = lambda value: fields.Date.to_string(to_datetime(value).date()) if value else '—'
        lines = [
            (_("Status date"), date(kpis['status_date'])),
            (_("Finish"), date(kpis['finish'])),
        ]
        if kpis['baseline']:
            lines.append((_("Against baseline"), _("%(days)s working days (%(name)s)", days=kpis['slip_days'],
                                                     name=kpis['baseline'])))
        lines += [
            (_("Progress"), _("%(done)s %% done, %(planned)s %% planned", done=kpis['progress'],
                              planned=kpis['planned_progress'])),
            (_("Critical tasks"), str(kpis['critical'])),
            (_("Late / overdue"), '%s / %s' % (kpis['late'], kpis['overdue'])),
        ]
        return lines
