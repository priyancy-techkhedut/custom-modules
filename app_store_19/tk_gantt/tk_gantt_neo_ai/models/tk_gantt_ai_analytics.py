# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The facts an AI report is written from, computed here and nowhere else (plan 7): the model
narrates, it never computes. Every task, milestone and person in the facts has a reference
([T12], [R4]) the model must use: the report turns them into links and drops any it invents.
"""
from dataclasses import replace
from datetime import datetime, timezone

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from odoo.addons.tk_gantt_neo.models.engine.calendar import HOUR, epoch
from odoo.addons.tk_gantt_neo.models.engine.cpm import schedule
from odoo.addons.tk_gantt_neo.models.engine.types import CycleError

from .analytics.risk import monte_carlo, runs_for, spread_for

NEAR_CRITICAL_DAYS = 5.0
LIST_LIMIT = 15
DATE_FIELDS = ('tk_start', 'tk_end', 'tk_constraint_date', 'tk_actual_start', 'tk_actual_finish', 'tk_level_start',
               'planned_date_begin', 'date_deadline', 'tk_deadline')


def percentile(values, share):
    values = sorted(values)
    return values[min(len(values) - 1, int(share * len(values)))] if values else None


class TkGanttAiAnalytics(models.AbstractModel):
    _name = 'tk.gantt.ai.analytics'
    _description = 'Gantt Master AI Analytics'

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    @api.model
    def _tk_zone(self, project):
        return pytz.timezone(project._tk_calendar().tz or self.env.user.tz or 'UTC')

    @api.model
    def _tk_local(self, moment, zone):
        """'2026-11-27 12:00' of an epoch (or None)."""
        if moment is None:
            return None
        return datetime.fromtimestamp(moment, tz=timezone.utc).astimezone(zone).strftime('%Y-%m-%d %H:%M')

    @api.model
    def _tk_built(self, project):
        Scheduler = self.env['tk.gantt.scheduler']
        built = Scheduler._tk_build(project, Scheduler._tk_settings())
        if not built:
            raise UserError(_("%s has no scheduled task yet.", project.display_name))
        return built

    @api.model
    def _tk_varied(self, data):
        """Open tasks whose remaining work can vary: leaves, auto-scheduled, not done or fixed."""
        parents = {node.parent for node in data.tasks.values() if node.parent}
        return [task_id for task_id, node in data.tasks.items()
                if task_id not in parents and not node.external and not node.done and node.actual_finish is None
                and not node.milestone and node.mode == 'auto' and not node.locked and node.duration]

    # ------------------------------------------------------------------
    # the facts
    # ------------------------------------------------------------------

    @api.model
    def _tk_facts(self, project, with_risk=True):
        """Everything a report may say, as JSON-able data with references."""
        project.ensure_one()
        zone = self._tk_zone(project)
        local = lambda moment: self._tk_local(moment, zone)
        kpis = self.env['tk.gantt.kpi']._tk_kpis(project)
        built = self._tk_built(project)
        data, rows = built.data, built.rows
        calendar = built.calendars[False]
        records = {}

        def task_ref(task_id):
            key = 'T%d' % task_id
            records.setdefault(key, {'model': 'project.task', 'id': task_id, 'name': rows[task_id]['name']})
            return key

        def resource_ref(resource_id, name):
            key = 'R%d' % resource_id
            records.setdefault(key, {'model': 'resource.resource', 'id': resource_id, 'name': name})
            return key

        parents = {row['parent_id'] for row in rows.values() if row['parent_id']}
        done = lambda row: row['state'] == '1_done' or bool(row['tk_actual_finish'])
        open_leaves = {task_id: row for task_id, row in rows.items()
                       if task_id not in parents and not done(row) and row['tk_start'] and row['tk_end']}
        float_days = {task_id: (row['tk_total_float_hours'] or 0.0) / (calendar.hours_per_day or 8.0)
                      for task_id, row in open_leaves.items()}
        values = list(float_days.values())

        def task_line(task_id):
            row = rows[task_id]
            return {'ref': task_ref(task_id), 'name': row['name'], 'start': local(epoch(row['tk_start'])),
                    'finish': local(epoch(row['tk_end'])), 'float_days': round(float_days.get(task_id, 0.0), 1),
                    'progress': round(row['tk_progress'] or 0.0)}

        critical = sorted((task_id for task_id, row in open_leaves.items() if row['tk_is_critical']),
                          key=lambda task_id: rows[task_id]['tk_start'])
        near = [task_id for task_id, value in float_days.items()
                if 0 < value <= NEAR_CRITICAL_DAYS and not rows[task_id]['tk_is_critical']]
        negative = sorted((task_id for task_id, value in float_days.items() if value < 0),
                          key=lambda task_id: float_days[task_id])
        late = [task_id for task_id, row in open_leaves.items() if row['deadline'] and row['tk_end'] > row['deadline']]
        moment = kpis['status_date']
        overdue = [task_id for task_id, row in open_leaves.items() if epoch(row['tk_end']) < moment]

        facts = {
            'project': {
                'name': project.display_name,
                'status_date': local(moment),
                'start': local(kpis['start']),
                'finish': local(kpis['finish']),
                'deadline': project.date and fields.Date.to_string(project.date),
                'baseline': kpis['baseline'] or None,
                'baseline_finish': local(kpis['baseline_finish']),
                'slip_working_days': kpis['slip_days'],
                'hours_per_day': calendar.hours_per_day,
            },
            'progress': {
                'tasks': kpis['tasks'], 'done': kpis['done'], 'in_progress': kpis['in_progress'],
                'unscheduled': kpis['unscheduled'], 'percent_done': kpis['progress'],
                'percent_planned': kpis['planned_progress'], 'schedule_index': kpis['schedule_index'],
            },
            'float': {
                'open_tasks': len(open_leaves),
                'min_days': round(min(values), 1) if values else None,
                'median_days': round(percentile(values, 0.5), 1) if values else None,
                'p90_days': round(percentile(values, 0.9), 1) if values else None,
                'critical': len(critical),
                'near_critical': len(near),
                'near_critical_threshold_days': NEAR_CRITICAL_DAYS,
                'negative': len(negative),
            },
            'critical_path': [task_line(task_id) for task_id in critical[:LIST_LIMIT]],
            'negative_float': [task_line(task_id) for task_id in negative[:LIST_LIMIT]],
            'late_against_deadline': [task_line(task_id) for task_id in late[:LIST_LIMIT]],
            'overdue': [task_line(task_id) for task_id in overdue[:LIST_LIMIT]],
            'milestones': [dict(task_line(milestone['id']), critical=milestone['critical'])
                           for milestone in kpis['milestones'] if milestone['id'] in rows],
            'over_allocated': [{'ref': resource_ref(row['id'], row['name']), 'name': row['name'],
                                'hours_over': row['hours']} for row in kpis['over_allocated']],
            'variance': self._tk_variance(project, task_ref, rows),
            'records': records,
        }
        if kpis.get('evm'):
            evm = kpis['evm']
            facts['earned_value'] = {key: evm.get(key) for key in (
                'bac', 'pv', 'ev', 'ac', 'sv', 'cv', 'spi', 'cpi', 'eac', 'etc', 'vac', 'tcpi')}
            facts['earned_value']['currency'] = evm.get('currency', {}).get('code')
        if with_risk:
            facts['risk'] = self._tk_risk(project, built, kpis, task_ref, local)
        return facts

    @api.model
    def _tk_variance(self, project, task_ref, rows):
        baseline = project.tk_current_baseline_id
        if not baseline:
            return []
        lines = baseline.line_ids.filtered(lambda line: line.task_id.id in rows and line.var_finish_days)
        lines = lines.sorted(lambda line: -abs(line.var_finish_days))[:LIST_LIMIT]
        return [{'ref': task_ref(line.task_id.id), 'name': line.task_id.name,
                 'start_days': round(line.var_start_days, 1), 'finish_days': round(line.var_finish_days, 1)}
                for line in lines]

    @api.model
    def _tk_risk(self, project, built, kpis, task_ref, local):
        """Monte Carlo on the engine: P50 / P80 / P95 finishes, the chance of the target, the drivers."""
        data = built.data
        varied = self._tk_varied(data)
        evm = kpis.get('evm') or {}
        performance = evm.get('spi') if evm.get('spi') is not None else kpis['schedule_index']
        spread = spread_for(performance)
        # the target: the latest deadline of an open task (the contractual date, usually on the last
        # milestone), else the project's end date, else the baseline finish
        target, target_label, target_task = None, None, None
        deadlines = [(row['deadline'], task_id) for task_id, row in built.rows.items()
                     if row['deadline'] and not row['tk_actual_finish'] and row['state'] != '1_done'
                     and task_id in data.tasks]
        if deadlines:
            moment, target_task = max(deadlines)
            target, target_label = epoch(moment), 'task_deadline'
        elif project.date:
            zone = self._tk_zone(project)
            end_of_day = zone.localize(datetime.combine(project.date, datetime.max.time().replace(microsecond=0)))
            target, target_label = int(end_of_day.timestamp()), 'project_end'
        elif kpis['baseline_finish']:
            target, target_label = kpis['baseline_finish'], 'baseline_finish'
        try:
            result = monte_carlo(data, varied, runs_for(len(data.tasks)), seed=project.id, spread=spread,
                                 target=target, target_task=target_task)
        except CycleError:
            return None
        drivers = sorted(result['criticality'].items(), key=lambda item: -item[1])[:8]
        return {
            'runs': result['runs'],
            'worst_case_extra_percent': round(spread * 100),
            'p50_finish': local(result['p50']),
            'p80_finish': local(result['p80']),
            'p95_finish': local(result['p95']),
            'target': target_label,
            'target_date': local(target),
            'target_task': ({'ref': task_ref(target_task), 'name': built.rows[target_task]['name']}
                            if target_task else None),
            'on_time_percent': round(result['on_time'] * 100) if result['on_time'] is not None else None,
            'drivers': [{'ref': task_ref(task_id), 'name': built.rows[task_id]['name'],
                         'critical_in_percent_of_runs': round(share * 100)} for task_id, share in drivers if share > 0],
        }

    @api.model
    def _tk_delay_facts(self, project, limit=60):
        """Date changes since the active baseline was captured, from the change log, the largest first."""
        baseline = project.tk_current_baseline_id
        zone = self._tk_zone(project)
        calendar = self._tk_built(project).calendars[False]
        day = (calendar.hours_per_day or 8.0) * HOUR
        domain = [('project_id', '=', project.id), ('field_name', 'in', DATE_FIELDS),
                  ('old_datetime', '!=', False), ('new_datetime', '!=', False)]
        if baseline:
            # the baseline's own create_date: the log's clock (a transaction's start), not the wall clock
            domain.append(('create_date', '>=', baseline.create_date))
        events = []
        for entry in self.env['tk.gantt.change.log'].sudo().search(domain, order='id', limit=5000):
            shift = calendar.working_between(epoch(entry.old_datetime), epoch(entry.new_datetime)) / day
            if abs(shift) < 0.01:
                continue
            events.append({
                'date': self._tk_local(epoch(entry.create_date), zone),
                'task': entry.task_name,
                'ref': 'T%d' % entry.task_id.id if entry.task_id else None,
                'change': entry.field_label,
                'before': self._tk_local(epoch(entry.old_datetime), zone),
                'after': self._tk_local(epoch(entry.new_datetime), zone),
                'shift_working_days': round(shift, 1),
                'by': entry.user_id.name or '',
                'source': entry.source,
            })
        kept = sorted(events, key=lambda event: -abs(event['shift_working_days']))[:limit]
        return {
            'baseline': baseline.name if baseline else None,
            'baseline_captured': self._tk_local(epoch(baseline.capture_date), zone) if baseline else None,
            'events_total': len(events),
            'events': sorted(kept, key=lambda event: event['date']),
        }

    # ------------------------------------------------------------------
    # what-if (the AI's tool, plan 7 point 2)
    # ------------------------------------------------------------------

    @api.model
    def _tk_simulate(self, project, changes):
        """The schedule recomputed with changes, nothing saved: finish before and after, the new
        critical path. changes: [{'kind': duration|add_people|delay|remove_link, 'task': 'T12',
        'value': number, 'predecessor': 'T9' (remove_link)}]."""
        built = self._tk_built(project)
        data, rows = built.data, built.rows
        zone = self._tk_zone(project)
        local = lambda moment: self._tk_local(moment, zone)
        try:
            before = schedule(data)
        except CycleError as error:
            raise UserError(_("The plan has a dependency loop: it cannot be simulated.")) from error
        tasks, links, applied = dict(data.tasks), list(data.links), []
        children = {}
        for node in data.tasks.values():
            if node.parent:
                children.setdefault(node.parent, []).append(node.id)

        def resolve(reference):
            text = str(reference or '').strip().lstrip('[').rstrip(']')
            task_id = int(text[1:]) if text[:1] in 'Tt' and text[1:].isdigit() else None
            if task_id not in rows:
                matches = [key for key, row in rows.items() if row['name'].strip().lower() == text.lower()]
                task_id = matches[0] if len(matches) == 1 else None
            if task_id is None:
                raise UserError(_("No task “%s” in this project: use a reference such as T12.", reference))
            return task_id

        def leaves_under(task_id):
            stack, found = [task_id], []
            while stack:
                current = stack.pop()
                if current in children:
                    stack.extend(children[current])
                elif current in tasks:
                    found.append(current)
            return found

        def hours_per_day(node):
            index = built.calendars.get(node.calendar) or built.calendars[False]
            return index.hours_per_day or 8.0

        for change in changes or []:
            kind = change.get('kind')
            task_id = resolve(change.get('task'))
            value = float(change.get('value') or 0.0)
            name = rows[task_id]['name']
            if kind == 'duration':
                node = tasks[task_id]
                if task_id in children:
                    raise UserError(_("“%s” is a summary task: change the duration of its sub-tasks.", name))
                tasks[task_id] = replace(node, duration=int(max(0.0, value) * hours_per_day(node) * HOUR))
                applied.append(_("%(task)s lasts %(days)s working days", task=name, days=value))
            elif kind == 'add_people':
                if value <= 0:
                    raise UserError(_("Add at least one person."))
                units = self._tk_units(leaves_under(task_id))
                for leaf in leaves_under(task_id):
                    node = tasks[leaf]
                    if node.done or node.actual_finish is not None or node.milestone:
                        continue
                    now = units.get(leaf) or 100.0
                    tasks[leaf] = replace(node, duration=int(node.duration * now / (now + value * 100.0)))
                applied.append(_("%(count)s more people on %(task)s (the work is shared: durations shrink)",
                                 count=value, task=name))
            elif kind == 'delay':
                node = tasks[task_id]
                calendar = built.calendars.get(node.calendar) or built.calendars[False]
                start = before.tasks[task_id].early_start if task_id in before.tasks else node.start
                moment = calendar.add_working(start, int(value * hours_per_day(node) * HOUR))
                tasks[task_id] = replace(node, constraint='snet', constraint_date=moment)
                applied.append(_("%(task)s starts %(days)s working days later", task=name, days=value))
            elif kind == 'remove_link':
                predecessor = resolve(change.get('predecessor'))
                kept = [link for link in links if not (link.predecessor == predecessor and link.successor == task_id)]
                if len(kept) == len(links):
                    raise UserError(_("There is no link from %(predecessor)s to %(task)s.",
                                      predecessor=rows[predecessor]['name'], task=name))
                links = kept
                applied.append(_("no link from %(predecessor)s to %(task)s",
                                 predecessor=rows[predecessor]['name'], task=name))
            else:
                raise UserError(_("Unknown change “%s”.", kind))
        try:
            after = schedule(replace(data, tasks=tasks, links=links))
        except CycleError as error:
            raise UserError(_("These changes make a dependency loop.")) from error
        calendar = built.calendars[False]
        day = (calendar.hours_per_day or 8.0) * HOUR
        critical = lambda result: [task_id for task_id, outcome in result.tasks.items()
                                   if outcome.critical and not outcome.summary and task_id in rows]
        deadline = None
        if project.date:
            deadline = int(zone.localize(datetime.combine(project.date, datetime.max.time().replace(
                microsecond=0))).timestamp())
        return {
            'changes': applied,
            'finish_before': local(before.project_finish),
            'finish_after': local(after.project_finish),
            'shift_working_days': round(calendar.working_between(before.project_finish, after.project_finish) / day, 1),
            'deadline': project.date and fields.Date.to_string(project.date),
            'meets_deadline_before': before.project_finish <= deadline if deadline else None,
            'meets_deadline_after': after.project_finish <= deadline if deadline else None,
            'critical_after': [{'ref': 'T%d' % task_id, 'name': rows[task_id]['name']}
                               for task_id in sorted(critical(after), key=lambda key: after.tasks[key].early_start)
                               ][:LIST_LIMIT],
            'saved': False,
        }

    @api.model
    def _tk_units(self, task_ids):
        """{task id: total units % of its people} (no assignment: one person, 100 %)."""
        totals = {}
        for assignment in self.env['tk.gantt.assignment'].sudo().search([('task_id', 'in', task_ids)]):
            totals[assignment.task_id.id] = totals.get(assignment.task_id.id, 0.0) + (assignment.units or 0.0)
        return totals
