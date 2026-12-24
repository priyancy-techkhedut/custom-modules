# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Exports: a project as an MS Project XML file, its milestones as an iCalendar (plan 8)."""
import base64
from datetime import datetime, timedelta, timezone

import pytz
from zoneinfo import ZoneInfo

from odoo import _, api, fields, models
from odoo.tools import html2plaintext

from .formats import ical, mspdi
from .formats.plan import Assignment, Baseline, Calendar, CalendarException, Link, Plan, Resource, Task

WINDOW_BEFORE = timedelta(days=14)    # days off written around the plan
WINDOW_AFTER = timedelta(days=90)
WINDOW_MAX = timedelta(days=6 * 366)


def _merge(periods):
    out = []
    for start, end in sorted(periods):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return tuple(out)


class TkGanttExchange(models.AbstractModel):
    _name = 'tk.gantt.exchange'
    _description = 'Gantt Master Exchange'

    # ------------------------------------------------------------------
    # RPC: the Gantt's export menu
    # ------------------------------------------------------------------

    @api.model
    def gantt_neo_export_mspdi(self, project_id):
        """The project as MS Project XML. Returns {filename, data (base64)}."""
        Export = self.env['tk.gantt.export']
        project = Export._tk_project(project_id)
        plan = self._tk_plan(project)
        data = mspdi.write(plan, now=self._tk_local_now(project))
        filename = Export._tk_filename(project, 'xml')
        self._tk_log_export(project, 'mspdi', filename, plan)
        return {'filename': filename, 'data': base64.b64encode(data).decode()}

    @api.model
    def gantt_neo_export_ical(self, project_id):
        """The project's milestones as an iCalendar file. Returns {filename, data (base64)}."""
        Export = self.env['tk.gantt.export']
        project = Export._tk_project(project_id)
        text = self._tk_ical(project)
        filename = Export._tk_filename(project, 'ics')
        self._tk_log_export(project, 'ical', filename, None)
        return {'filename': filename, 'data': base64.b64encode(text.encode()).decode()}

    @api.model
    def _tk_log_export(self, project, file_format, filename, plan):
        # sudo: every Gantt Master user may export, only administrators read the log
        self.env['tk.gantt.exchange.job'].sudo().create({
            'name': _("Export of %s", project.display_name),
            'direction': 'export',
            'file_format': file_format,
            'state': 'done',
            'filename': filename,
            'project_id': project.id,
            'company_id': (project.company_id or self.env.company).id,
            'user_id': self.env.user.id,
            'task_count': len(plan.tasks) if plan else 0,
            'link_count': len(plan.links) if plan else 0,
            'assignment_count': len(plan.assignments) if plan else 0,
            'date_done': fields.Datetime.now(),
        })

    # ------------------------------------------------------------------
    # a project as a Plan
    # ------------------------------------------------------------------

    @api.model
    def _tk_zone(self, project):
        return pytz.timezone(project._tk_calendar().tz or self.env.user.tz or 'UTC')

    @api.model
    def _tk_local_now(self, project):
        return datetime.now(timezone.utc).astimezone(self._tk_zone(project)).replace(tzinfo=None, microsecond=0)

    @api.model
    def _tk_plan(self, project):
        """The project as a Plan, in the wall-clock time of its calendar."""
        Payload = self.env['tk.gantt.payload']
        Tasks = self.env['project.task']
        tasks = Tasks.search([('project_id', '=', project.id), ('is_template', '=', False),
                             ('state', '!=', '1_canceled')])
        deadline_field = Tasks._tk_gantt_date_fields()['deadline']
        data = Payload._tk_task_data(tasks, deadline_field)
        ordered = Payload._tk_outline(data, project)
        # sudo: working times are not sensitive
        project_calendar = project._tk_calendar().sudo()
        zone = self._tk_zone(project)

        def local(value):
            if not value:
                return None
            return value.replace(tzinfo=timezone.utc).astimezone(zone).replace(tzinfo=None, microsecond=0)

        starts = [row['tk_start'] for row in data.values() if row['tk_start']]
        finishes = [row['tk_end'] for row in data.values() if row['tk_end']]
        plan = Plan(
            name=project.name,
            currency=(project.company_id or self.env.company).currency_id.name or '',
            status_date=local(project.tk_status_date),
            hours_per_day=Tasks._tk_hours_per_unit_for(project_calendar, 'day'),
            hours_per_week=Tasks._tk_hours_per_unit_for(project_calendar, 'week'),
        )
        if project.date_start:
            plan.start = datetime.combine(project.date_start, datetime.min.time())
        elif starts:
            plan.start = local(min(starts))
        plan.finish = local(max(finishes)) if finishes else None
        first = min(starts) if starts else fields.Datetime.now()
        last = max(finishes) if finishes else first
        window = (first.replace(tzinfo=timezone.utc) - WINDOW_BEFORE,
                  min(last, first + WINDOW_MAX).replace(tzinfo=timezone.utc) + WINDOW_AFTER)

        Calendars = self.env['resource.calendar'].sudo()
        calendar_ids = {project_calendar.id} | {row['tk_calendar_effective_id'] for row in data.values()
                                                if row['tk_calendar_effective_id']}
        calendars = {calendar.id: calendar for calendar in Calendars.browse(sorted(calendar_ids))}
        for calendar in calendars.values():
            plan.calendars['c%d' % calendar.id] = self._tk_plan_calendar('c%d' % calendar.id, calendar.name,
                                                                         calendar, window, zone)
        plan.calendar = 'c%d' % project_calendar.id

        notes = {task.id: html2plaintext(task.description).strip() for task in tasks if task.description}
        fixed_costs = {task.id: task.tk_fixed_cost for task in tasks}
        baseline = {line.task_id.id: line for line in project.tk_current_baseline_id.line_ids}
        for row, code, has_children in ordered:
            calendar_id = row['tk_calendar_effective_id']
            done = row['state'] == '1_done'
            start, finish = local(row['tk_start']), local(row['tk_end'])
            task = Task(
                key=str(row['id']),
                name=row['name'] or '',
                parent=str(row['parent_id']) if row['parent_id'] in data else None,
                code=code,
                summary=has_children,
                milestone=bool(row['tk_is_milestone']) and not has_children,
                manual=row['tk_schedule_mode'] == 'manual',
                start=start,
                finish=finish,
                duration_hours=row['tk_duration_hours'] or 0.0,
                duration_uom=row['tk_duration_uom'] or 'day',
                constraint=row['tk_constraint_type'] or 'asap',
                constraint_date=local(row['tk_constraint_date']),
                deadline=local(row[deadline_field]),
                progress=100.0 if done else row['tk_progress'] or 0.0,
                actual_start=local(row['tk_actual_start']) or (start if done else None),
                actual_finish=local(row['tk_actual_finish']) or (finish if done else None),
                calendar='c%d' % calendar_id if calendar_id and calendar_id != project_calendar.id else None,
                notes=notes.get(row['id'], ''),
                effort_driven=bool(row['tk_effort_driven']),
                fixed_cost=fixed_costs.get(row['id']) or 0.0,
            )
            line = baseline.get(row['id'])
            if line:
                task.baseline = Baseline(start=local(line.bl_start), finish=local(line.bl_end),
                                         duration_hours=line.bl_duration_hours or 0.0,
                                         work_hours=line.bl_effort_hours or 0.0, cost=line.bl_cost or 0.0)
            plan.tasks.append(task)

        for link in self.env['tk.gantt.link']._tk_touching(list(data)):
            predecessor, successor = link.predecessor_task_id.id, link.successor_task_id.id
            if predecessor not in data or successor not in data:
                continue
            elapsed = link.lag_calendar_mode == 'elapsed'
            if link.lag_uom == 'percent':
                lag = link.lag_value
            elif elapsed:
                lag = link.lag_value * {'hour': 1.0, 'day': 24.0, 'week': 168.0}.get(link.lag_uom, 1.0)
            else:
                calendar = calendars.get(data[successor]['tk_calendar_effective_id']) or project_calendar
                lag = link.lag_value * Tasks._tk_hours_per_unit_for(calendar, link.lag_uom)
            plan.links.append(Link(predecessor=str(predecessor), successor=str(successor), type=link.link_type,
                                   lag=lag, lag_uom=link.lag_uom, elapsed=elapsed))

        for assignment in self.env['tk.gantt.assignment'].search([('task_id', 'in', list(data))]):
            resource = assignment.resource_id.sudo()
            key = 'r%d' % resource.id
            if key not in plan.resources:
                base = resource.calendar_id or project_calendar
                base_key = 'c%d' % base.id
                if base_key not in plan.calendars:
                    plan.calendars[base_key] = self._tk_plan_calendar(base_key, base.name, base, window, zone)
                own_key = 'rc%d' % resource.id
                own = self._tk_plan_calendar(own_key, resource.name, base, window, zone, resource=resource)
                own.base = base_key
                plan.calendars[own_key] = own
                plan.resources[key] = Resource(
                    key=key,
                    name=resource.name,
                    kind='equipment' if resource.resource_type == 'material' else 'work',
                    email=resource.user_id.email or '',
                    initials=''.join(part[:1] for part in (resource.name or '').split()[:3]).upper(),
                    calendar=own_key,
                    rate=resource.tk_hourly_cost or None,
                )
            plan.assignments.append(Assignment(task=str(assignment.task_id.id), resource=key,
                                               units=assignment.units, work_hours=assignment.planned_hours))
        return plan

    @api.model
    def _tk_plan_calendar(self, key, name, calendar, window, zone, resource=None):
        """An Odoo working time as a plan calendar: its week, and every day in the window that
        differs from it (days off, shorter days, dated attendances of a variable schedule)."""
        # Odoo 20: the weekly pattern is the attendances without a date (dated ones are one-off days)
        attendances = calendar.attendance_ids.filtered(
            lambda attendance: not attendance.date)
        week = {day: [] for day in range(7)}
        for attendance in attendances:
            week[int(attendance.dayofweek)].append((int(round(attendance.hour_from * 60)),
                                                    int(round(attendance.hour_to * 60))))
        result = Calendar(key=key, name=name, week={day: _merge(periods) for day, periods in week.items()})
        # Odoo 20 reads a schedule in the zone of the bounds (a ZoneInfo: it builds datetimes with
        # replace(tzinfo=...)), and a resource in the zone it is grouped under: both in the plan's zone
        local = ZoneInfo(zone.zone)
        start, end = (moment.astimezone(local) for moment in window)
        if resource:
            per_tz = {local: resource}
            expected = calendar._work_intervals_batch(start, end)[False]
            actual = calendar._work_intervals_batch(start, end, resources_per_tz=per_tz)[resource.id]
            leaves = calendar._leave_intervals_batch(start, end, resources_per_tz=per_tz)[resource.id]
        else:
            expected = calendar._attendance_intervals_batch(start, end)[False]
            actual = calendar._work_intervals_batch(start, end)[False]
            leaves = calendar._leave_intervals_batch(start, end)[False]
        expected_days, actual_days, names = self._tk_days(expected), self._tk_days(actual), {}
        for leave_start, leave_end, records in leaves:
            day = leave_start.date()
            while day <= leave_end.date():
                names.setdefault(day, (records[:1].name or '').strip())
                day += timedelta(days=1)
        first, last = start.astimezone(zone).date() + timedelta(days=1), end.astimezone(zone).date() - timedelta(days=1)
        exceptions, day = [], first
        while day <= last:
            periods = actual_days.get(day, ())
            if periods != expected_days.get(day, ()):
                previous = exceptions[-1] if exceptions else None
                name = names.get(day, '')
                if previous and previous.periods == periods and previous.name == name \
                        and previous.end + timedelta(days=1) == day:
                    previous.end = day
                else:
                    exceptions.append(CalendarException(day, day, name, periods))
            day += timedelta(days=1)
        result.exceptions = exceptions
        return result

    @api.model
    def _tk_days(self, intervals):
        """{local date: ((from minute, to minute), ...)} of intervals (split at midnight)."""
        days = {}
        for start, end, _records in intervals:
            # all in the same zone: wall-clock arithmetic
            moment, end = start.replace(tzinfo=None), end.replace(tzinfo=None)
            while moment < end:
                midnight = datetime.combine(moment.date() + timedelta(days=1), datetime.min.time())
                stop = min(end, midnight)
                from_minute = moment.hour * 60 + moment.minute
                to_minute = 1440 if stop == midnight else stop.hour * 60 + stop.minute
                if to_minute > from_minute:
                    days.setdefault(moment.date(), []).append((from_minute, to_minute))
                moment = stop
        return {day: _merge(periods) for day, periods in days.items()}

    # ------------------------------------------------------------------
    # milestones as a calendar
    # ------------------------------------------------------------------

    @api.model
    def _tk_ical(self, project):
        milestones = self.env['project.task'].search([('project_id', '=', project.id), ('tk_is_milestone', '=', True),
                                  ('is_template', '=', False), ('state', '!=', '1_canceled')])
        zone = self._tk_zone(project)
        database = self.env['ir.config_parameter'].sudo().get_str('database.uuid', '')
        events = []
        for task in milestones.sorted(lambda item: (item.tk_start or item.tk_end or datetime.max, item.id)):
            moment = task.tk_start or task.tk_end
            if not moment:
                continue
            lines = [_("Project: %s", project.display_name), _("WBS: %s", task.tk_wbs_code)]
            if task.state == '1_done':
                lines.append(_("Done"))
            elif task.tk_is_critical:
                lines.append(_("On the critical path"))
            events.append(ical.Event(
                uid='tk-gantt-neo-%s-task-%s@techkhedut.com' % (database, task.id),
                day=moment.replace(tzinfo=timezone.utc).astimezone(zone).date(),
                summary=task.name,
                description='\n'.join(lines),
            ))
        return ical.write(_("%s – Milestones", project.display_name), events, fields.Datetime.now())
