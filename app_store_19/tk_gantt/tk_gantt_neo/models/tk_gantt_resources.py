# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Resources, capacity and demand (plan 4.5, Phase 5).

capacity(r, d) = working time of r on day d: its calendar, minus global leaves and its
                 own time off (Odoo's _work_intervals_batch for the resource);
demand(r, d)   = SUM over its assignments of units % x working time of the task's
                 calendar on day d, inside the task's dates.

The payload sends what the browser needs to compute both for any period while tasks
move: assignments, each resource's calendar plus the gaps its time off makes in it,
and the work it already has in other projects (dates and units only, no names).
_tk_workload computes the same numbers on the server, per local day (reports, tests).
"""
from collections import defaultdict

from odoo import api, models
from odoo.tools import SQL

from .engine.calendar import HOUR, ElapsedCalendar, LocalDays, epoch
from .engine.service import BLOCK



def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if end <= start:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def minus(intervals, holes):
    """intervals - holes, both sorted and merged: [[start, end], ...]."""
    out = []
    j = 0
    for start, end in intervals:
        cursor = start
        while j < len(holes) and holes[j][1] <= cursor:
            j += 1
        k = j
        while k < len(holes) and holes[k][0] < end:
            if holes[k][0] > cursor:
                out.append([cursor, holes[k][0]])
            cursor = max(cursor, holes[k][1])
            k += 1
        if cursor < end:
            out.append([cursor, end])
    return out


class TkGanttPayload(models.AbstractModel):
    _inherit = 'tk.gantt.payload'

    @api.model
    def _tk_assignment_rows(self, tasks):
        """[[id, task, resource, units]] of the assignments of these tasks (record rules apply)."""
        assignments = self.env['tk.gantt.assignment'].search([('task_id', 'in', tasks.ids)])
        if not assignments:
            return []
        self.env['tk.gantt.assignment'].flush_model(['task_id', 'resource_id', 'units'])
        self.env.cr.execute(SQL(
            "SELECT id, task_id, resource_id, units FROM tk_gantt_assignment WHERE id = ANY(%s) ORDER BY id",
            assignments.ids))
        return [list(row) for row in self.env.cr.fetchall()]

    @api.model
    def _tk_resources(self, tasks, lo, hi):
        """(resources, assignments, resource times, other load, calendar ids) for the payload.

        resource times: {resource id: {'gaps': [[s, e]]}} = time off, holes in the calendar's
        working time; or {'intervals': [[s, e]]} when the resource's time zone makes its working
        time differ from its calendar's (sent whole then).
        """
        assignments = self._tk_assignment_rows(tasks)
        # sudo: names and calendars of the people and equipment on tasks the user can read
        resources = self.env['resource.resource'].sudo().with_context(active_test=False).browse(
            {row[2] for row in assignments})
        rows = [[resource.id, resource.name, resource.resource_type, resource.user_id.id or False,
                 resource.calendar_id.id or False] for resource in resources.sorted(lambda r: (r.resource_type != 'user', r.name or ''))]
        Scheduler = self.env['tk.gantt.scheduler']
        times = {}
        for resource in resources.filtered('calendar_id'):
            calendar_time = Scheduler._tk_calendar_intervals(resource.calendar_id, lo, hi)
            own = merge([max(start, lo), min(end, hi)] for block in range(lo // BLOCK, hi // BLOCK + 1)
                        for start, end in Scheduler._tk_calendar_block(resource.calendar_id.id, resource.id, block))
            if minus(own, calendar_time):
                times[resource.id] = {'intervals': own}  # another time zone than its calendar
                continue
            holes = minus(calendar_time, own)  # time off: the calendar's working time it does not have
            if holes:
                times[resource.id] = {'gaps': holes}
        other, calendar_ids = self._tk_other_load(resources, set(tasks.ids), lo, hi)
        calendar_ids |= set(resources.calendar_id.ids)
        return rows, assignments, times, other, calendar_ids

    @api.model
    def _tk_other_load(self, resources, task_ids, lo, hi):
        """{resource id: [[start, finish, units, calendar]]}: their work on other tasks (no names).

        sudo: the load counts even when the user cannot open the other project; only dates
        and units leave the server.
        """
        if not resources:
            return {}, set()
        Assignment = self.env['tk.gantt.assignment'].sudo()
        Assignment.flush_model()
        self.env['project.task'].flush_model(['tk_start', 'tk_end', 'state', 'active', 'tk_calendar_effective_id'])
        # the project's own tasks are left out in Python: NOT (task_id = ANY(array)) compares each
        # row with the whole array on PostgreSQL 14 (pitfall 46)
        self.env.cr.execute(SQL("""
            SELECT a.task_id, a.resource_id, t.tk_start, t.tk_end, a.units, t.tk_calendar_effective_id
              FROM tk_gantt_assignment a JOIN project_task t ON t.id = a.task_id
             WHERE a.resource_id = ANY(%s)
               AND t.active AND t.state != '1_canceled' AND t.tk_start IS NOT NULL AND t.tk_end IS NOT NULL
               AND t.tk_end > to_timestamp(%s) AT TIME ZONE 'UTC' AND t.tk_start < to_timestamp(%s) AT TIME ZONE 'UTC'
        """, resources.ids, lo, hi))
        own = set(task_ids)
        other = defaultdict(list)
        calendar_ids = set()
        for task_id, resource_id, start, end, units, calendar_id in self.env.cr.fetchall():
            if task_id in own:
                continue
            other[resource_id].append([epoch(start), epoch(end), units, calendar_id or False])
            if calendar_id:
                calendar_ids.add(calendar_id)
        return dict(other), calendar_ids

    # ------------------------------------------------------------------
    # the same numbers on the server, per local day
    # ------------------------------------------------------------------

    @api.model
    def _tk_workload(self, projects, lo, hi, tz=None):
        """{resource id: {date: {'capacity': h, 'demand': h, 'tasks': {task id: h}, 'other': h}}}.

        Days are local days in `tz` (default: the first project's calendar). Capacity is None
        for a resource without a calendar (no limit).
        """
        settings = self.env['tk.gantt.scheduler']._tk_settings()
        project = projects[:1]
        days = LocalDays(tz or project._tk_calendar().tz or 'UTC')
        Task = self.env['project.task']
        tasks = Task.search([('project_id', 'in', projects.ids), ('is_template', '=', False),
                             ('state', '!=', '1_canceled')])
        Scheduler = self.env['tk.gantt.scheduler']
        indexes = {}

        def index(calendar, resource=None):
            key = (calendar.id, resource.id if resource else False)
            if key not in indexes:
                indexes[key] = Scheduler._tk_calendar_index(calendar, lo, settings, resource=resource) \
                    if calendar else ElapsedCalendar()
            return indexes[key]

        table = defaultdict(lambda: defaultdict(lambda: {'capacity': 0.0, 'demand': 0.0, 'tasks': {}, 'other': 0.0}))
        assignments = self.env['tk.gantt.assignment'].search([('task_id', 'in', tasks.ids)])
        resources = assignments.resource_id.sudo()
        for resource in resources:
            calendar = index(resource.calendar_id, resource) if resource.calendar_id else None
            for day_start, day_end in days.between(lo, hi):
                cell = table[resource.id][days.date(day_start)]
                cell['capacity'] = calendar.working_between(day_start, day_end) / HOUR if calendar else None

        def spread(resource_id, start, end, units, calendar, task_id=None):
            for day_start, day_end in days.between(max(start, lo), min(end, hi)):
                hours = calendar.working_between(max(start, day_start), min(end, day_end)) / HOUR * units / 100.0
                if hours <= 0:
                    continue
                cell = table[resource_id][days.date(day_start)]
                cell['demand'] += hours
                if task_id:
                    cell['tasks'][task_id] = cell['tasks'].get(task_id, 0.0) + hours
                else:
                    cell['other'] += hours

        for assignment in assignments:
            task = assignment.task_id
            if task.tk_start and task.tk_end:
                spread(assignment.resource_id.id, epoch(task.tk_start), epoch(task.tk_end), assignment.units,
                       index(task.tk_calendar_effective_id), task.id)
        other, _calendar_ids = self._tk_other_load(resources, set(tasks.ids), lo, hi)
        calendars = self.env['resource.calendar'].browse({row[3] for rows in other.values() for row in rows if row[3]})
        by_id = {calendar.id: calendar for calendar in calendars}
        for resource_id, rows in other.items():
            for start, end, units, calendar_id in rows:
                spread(resource_id, start, end, units, index(by_id.get(calendar_id, self.env['resource.calendar'])))
        return {resource_id: dict(cells) for resource_id, cells in table.items()}
