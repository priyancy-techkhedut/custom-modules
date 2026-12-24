# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""ORM <-> engine adapter: the only engine file that knows Odoo (plan 5)."""
import logging
import uuid
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytz

from odoo import _, api, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import SQL

from .calendar import DAY, HOUR, CalendarError, CalendarIndex, ElapsedCalendar, LocalDays, epoch, to_datetime
from .cpm import schedule
from .leveller import level
from .types import CycleError, LinkEdge, ScheduleInput, TaskNode

_logger = logging.getLogger(__name__)

BLOCK = 91 * DAY                      # calendar intervals are cached per ~3-month block
QUEUE_KEY = 'tk_gantt_neo.schedule'   # key in cr.precommit.data
ANALYSIS_FIELDS = ('tk_early_start', 'tk_early_finish', 'tk_late_start', 'tk_late_finish',
                   'tk_total_float_hours', 'tk_free_float_hours', 'tk_is_critical')
# what the scheduler reads of each task, in one query (no ORM read per task: Phase 7)
TASK_COLUMNS = ('name', 'project_id', 'company_id', 'parent_id', 'state', 'priority', 'tk_start', 'tk_end',
                'tk_duration', 'tk_duration_uom', 'tk_duration_hours', 'tk_calendar_effective_id', 'tk_schedule_mode',
                'tk_constraint_type', 'tk_constraint_date', 'tk_actual_start', 'tk_actual_finish', 'tk_progress',
                'tk_progress_mode', 'tk_is_milestone', 'tk_locked', 'tk_level_start') + ANALYSIS_FIELDS
LINK_COLUMNS = ('id', 'predecessor_task_id', 'successor_task_id', 'link_type', 'lag_value', 'lag_uom',
                'lag_calendar_mode')
# what the scheduler writes on a task that moves (with the analysis fields)
DATE_FIELDS = ('tk_start', 'tk_end', 'tk_duration', 'tk_progress')


class Built:
    """What one project run needs: engine input plus the rows behind it."""

    __slots__ = ('project', 'data', 'rows', 'external_ids', 'link_ids', 'calendars', '_tasks')

    def __init__(self, project, data, rows, external_ids, link_ids, calendars):
        self.project = project
        self.data = data
        self.rows = rows                    # {id: {column: value}} of the tasks in scope
        self.external_ids = external_ids    # ids of tasks of other projects (fixed)
        self.link_ids = link_ids
        self.calendars = calendars          # {key: CalendarIndex}
        self._tasks = None

    @property
    def tasks(self):
        """{id: project.task (sudo)} in scope: the records, browsed on demand (wizards, messages)."""
        if self._tasks is None:
            records = self.project.env['project.task'].sudo().browse(list(self.rows))
            self._tasks = {record.id: record for record in records}
        return self._tasks


class TkGanttScheduler(models.AbstractModel):
    _name = 'tk.gantt.scheduler'
    _description = 'Gantt Master Scheduler'

    # ------------------------------------------------------------------
    # settings and calendars
    # ------------------------------------------------------------------

    @api.model
    def _tk_settings(self):
        icp = self.env['ir.config_parameter'].sudo()
        return {
            'lag_calendar': icp.get_str('tk_gantt_neo.lag_calendar', 'successor') or 'successor',
            'critical_float_days': icp.get_float('tk_gantt_neo.critical_float_days', 0.0),
            'honor_constraints': icp.get_bool('tk_gantt_neo.honor_constraints', True),
            'horizon_before': icp.get_int('tk_gantt_neo.horizon_days_before', 30) or 30,
            'horizon_after': icp.get_int('tk_gantt_neo.horizon_days_after', 365) or 365,
            'hours_per_day': icp.get_float('tk_gantt_neo.default_hours_per_day', 8.0) or 8.0,
        }

    @api.model
    @api.ormcache('calendar_id', 'resource_id', 'block')
    def _tk_calendar_block(self, calendar_id, resource_id, block):
        """Working intervals of one block, from Odoo's own calendar logic (attendances,
        global leaves, time off). Cached until working time changes (see resource models)."""
        # sudo: working time is not sensitive, and other people's time off must count
        calendar = self.env['resource.calendar'].sudo().browse(calendar_id)
        start = datetime.fromtimestamp(block * BLOCK, tz=timezone.utc)
        end = start + timedelta(seconds=BLOCK)
        if resource_id:
            # a person or machine: their own zone and time off (Odoo 20 groups resources by zone)
            resources = self.env['resource.resource'].sudo().browse(resource_id)
            intervals = calendar._work_intervals_batch(
                start, end, resources_per_tz=resources._get_resources_per_tz())[resource_id]
        else:
            # the schedule alone: Odoo 20 reads it in the zone of the bounds, so pass its own zone
            zone = ZoneInfo(calendar._tk_zone())
            intervals = calendar._work_intervals_batch(start.astimezone(zone), end.astimezone(zone))[False]
        return tuple((int(interval_start.timestamp()), int(interval_end.timestamp()))
                     for interval_start, interval_end, _records in intervals)

    @api.model
    def _tk_calendar_index(self, calendar, around, settings, resource=None):
        if not calendar:
            return ElapsedCalendar()
        resource_id = resource.id if resource else False

        def loader(lo, hi):
            intervals = []
            for block in range(lo // BLOCK, hi // BLOCK + 1):
                intervals.extend(self._tk_calendar_block(calendar.id, resource_id, block))
            return intervals

        hours_per_day = calendar.hours_per_day or settings['hours_per_day']
        return CalendarIndex(loader, around - settings['horizon_before'] * DAY, around + settings['horizon_after'] * DAY,
                             hours_per_day=hours_per_day, hours_per_week=calendar.hours_per_week or hours_per_day * 5,
                             key=calendar.id)

    @api.model
    def _tk_calendar_intervals(self, calendar, lo, hi):
        """Merged working intervals [[start, end], ...] of a calendar between two moments."""
        raw = []
        for block in range(lo // BLOCK, hi // BLOCK + 1):
            raw.extend(self._tk_calendar_block(calendar.id, False, block))
        merged = []
        for start, end in sorted(raw):
            start, end = max(start, lo), min(end, hi)
            if end <= start:
                continue
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        return merged

    @api.model
    def _tk_clear_calendar_cache(self):
        self.env.transaction.invalidate_ormcache()

    # ------------------------------------------------------------------
    # building the engine input
    # ------------------------------------------------------------------

    @api.model
    def _tk_task_rows(self, project):
        """{id: row} of the project's tasks the scheduler may consider: active, not cancelled,
        not templates. One SQL read: the ORM reads 10,000 tasks field by field in seconds."""
        Task = self.env['project.task']
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        columns = TASK_COLUMNS + (deadline_field,)
        Task.flush_model(columns + ('active', 'is_template'))
        self.env.cr.execute(SQL(
            "SELECT id, %s FROM project_task WHERE project_id = %s AND active AND state != '1_canceled' "
            "AND is_template IS NOT TRUE ORDER BY id",
            SQL(', ').join(SQL.identifier(column) for column in columns), project.id,
        ))
        defaults = {column: self._tk_null(Task._fields[column]) for column in columns}
        rows = {}
        for record in self.env.cr.fetchall():
            row = {column: value if value is not None else defaults[column]
                   for column, value in zip(columns, record[1:])}
            for column in ('tk_duration', 'tk_duration_hours', 'tk_progress', 'tk_total_float_hours',
                           'tk_free_float_hours'):
                row[column] = float(row[column])
            row['deadline'] = row[deadline_field]
            rows[record[0]] = row
        return rows

    @staticmethod
    def _tk_null(field):
        """What the ORM reads for an empty column of this field."""
        if field.type in ('float', 'integer', 'monetary'):
            return 0
        return False

    @api.model
    def _tk_scope(self, rows):
        """Tasks the engine schedules: dated, with a duration, a milestone, or a summary of such tasks."""
        has_children = {row['parent_id'] for row in rows.values()} & set(rows)
        planned = lambda row: row['tk_start'] or row['tk_duration'] or row['tk_is_milestone']
        scheduled = {task_id for task_id, row in rows.items() if task_id not in has_children and planned(row)}
        for task_id in list(scheduled):
            parent_id = rows[task_id]['parent_id']
            while parent_id and parent_id in rows and parent_id not in scheduled:
                scheduled.add(parent_id)
                parent_id = rows[parent_id]['parent_id']
        # a parent whose children are all unscheduled is scheduled like any task
        for task_id in has_children - scheduled:
            if planned(rows[task_id]):
                scheduled.add(task_id)
        return {task_id: rows[task_id] for task_id in sorted(scheduled)}

    @api.model
    def _tk_link_rows(self, task_ids):
        """Links touching these tasks, as rows, in the order the ORM gave them: successors in
        scope first. Two queries, never one OR over thousands of ids (pitfall 38), and never
        NOT ... = ANY(): PostgreSQL 14 compares each row with the whole array (pitfall 46)."""
        self.env['tk.gantt.link'].flush_model(LINK_COLUMNS[1:])
        select = SQL(', ').join(SQL.identifier(column) for column in LINK_COLUMNS)
        ids = set(task_ids)
        self.env.cr.execute(SQL(
            "SELECT %s FROM tk_gantt_link WHERE successor_task_id = ANY(%s) "
            "ORDER BY successor_task_id, predecessor_task_id, id", select, list(ids)))
        rows = self.env.cr.dictfetchall()
        self.env.cr.execute(SQL(
            "SELECT %s FROM tk_gantt_link WHERE predecessor_task_id = ANY(%s) "
            "ORDER BY successor_task_id, predecessor_task_id, id", select, list(ids)))
        return rows + [row for row in self.env.cr.dictfetchall() if row['successor_task_id'] not in ids]

    @api.model
    def _tk_build(self, project, settings):
        rows = self._tk_scope(self._tk_task_rows(project))
        if not rows:
            return None
        links = self._tk_link_rows(rows)
        ends = {link[end] for link in links for end in ('predecessor_task_id', 'successor_task_id')} - set(rows)
        external = {}
        if ends:
            self.env['project.task'].flush_model(['tk_start', 'tk_end', 'tk_calendar_effective_id', 'project_id'])
            self.env.cr.execute(SQL(
                "SELECT id, tk_start, tk_end, tk_calendar_effective_id FROM project_task "
                "WHERE id = ANY(%s) AND project_id IS DISTINCT FROM %s AND tk_start IS NOT NULL AND tk_end IS NOT NULL",
                list(ends), project.id))
            external = {row['id']: row for row in self.env.cr.dictfetchall()}
        in_graph = set(rows) | set(external)

        project_calendar = project._tk_calendar()
        around = self._tk_project_start(project, rows)
        # the reschedule preview can try another status date without saving it
        status_date = self.env.context.get('tk_gantt_status_date', project.tk_status_date)
        calendars = {False: self._tk_calendar_index(project_calendar, around, settings)}
        Calendar = self.env['resource.calendar'].sudo()
        for calendar_id in {row['tk_calendar_effective_id'] for row in rows.values()}:
            if calendar_id and calendar_id not in calendars:
                calendars[calendar_id] = self._tk_calendar_index(Calendar.browse(calendar_id), around, settings)
        if project_calendar:
            calendars.setdefault(project_calendar.id, calendars[False])

        moment = lambda value: epoch(value) if value else None
        nodes = {}
        for task_id, row in rows.items():
            parent_id = row['parent_id']
            nodes[task_id] = TaskNode(
                id=task_id,
                duration=int(round(row['tk_duration_hours'] * HOUR)),
                calendar=row['tk_calendar_effective_id'] or False,
                mode=row['tk_schedule_mode'],
                constraint=row['tk_constraint_type'],
                constraint_date=moment(row['tk_constraint_date']),
                start=moment(row['tk_start']),
                finish=moment(row['tk_end']),
                actual_start=moment(row['tk_actual_start']),
                actual_finish=moment(row['tk_actual_finish']),
                progress=row['tk_progress'],
                milestone=bool(row['tk_is_milestone']),
                locked=bool(row['tk_locked']),
                done=row['state'] == '1_done',
                deadline=moment(row['deadline']),
                parent=parent_id if parent_id in rows else None,
                level_start=moment(row['tk_level_start']),
            )
        for task_id, row in external.items():
            nodes[task_id] = TaskNode(id=task_id, calendar=row['tk_calendar_effective_id'] or False,
                                      start=epoch(row['tk_start']), finish=epoch(row['tk_end']), external=True)
        edges = [
            LinkEdge(id=link['id'], predecessor=link['predecessor_task_id'], successor=link['successor_task_id'],
                     type=link['link_type'], lag=link['lag_value'] or 0.0, lag_uom=link['lag_uom'],
                     lag_mode=link['lag_calendar_mode'])
            for link in links
            if link['predecessor_task_id'] in in_graph and link['successor_task_id'] in in_graph
        ]
        data = ScheduleInput(
            tasks=nodes, links=edges, calendars=calendars,
            project_start=around,
            project_calendar=False,
            status_date=epoch(status_date) if status_date else None,
            lag_calendar=settings['lag_calendar'],
            critical_float_days=settings['critical_float_days'],
            deadlines_drive_float=project.tk_deadlines_drive_float,
            honor_constraints=settings['honor_constraints'],
        )
        return Built(project, data, rows, set(external), [edge.id for edge in edges], calendars)

    @api.model
    def _tk_project_start(self, project, rows):
        """Project start date at midnight in the project's time zone, else the earliest start, else now.

        Core Odoo keeps date_start only together with the end date (date): one range.
        """
        if project.date_start:
            calendar = project._tk_calendar()
            zone = pytz.timezone(calendar._tk_zone()) if calendar else pytz.utc
            local = zone.localize(datetime.combine(project.date_start, time(0, 0)))
            return int(local.astimezone(pytz.utc).timestamp())
        starts = [epoch(row['tk_start']) for row in rows.values() if row['tk_start']]
        if starts:
            return min(starts)
        if project.tk_status_date:
            return epoch(project.tk_status_date)
        return epoch(datetime.now().replace(microsecond=0))

    # ------------------------------------------------------------------
    # running
    # ------------------------------------------------------------------

    @api.model
    def _tk_schedule_projects(self, projects, write=True, float_only=False):
        """Schedule projects, then projects downstream of moved tasks (cross-project links).

        Returns {project id: outcome} for the last run of each project.
        """
        queue = list(projects)
        outcomes = {}
        budget = 4 * len(queue) + 20
        while queue and budget:
            budget -= 1
            project = queue.pop(0)
            outcome = outcomes[project.id] = self._tk_schedule_project(project, write=write, float_only=float_only)
            if write and not float_only:
                for downstream in outcome['downstream']:
                    if downstream not in queue:
                        queue.append(downstream)
        return outcomes

    @api.model
    def _tk_schedule_project(self, project, write=True, float_only=False):
        settings = self._tk_settings()
        built = self._tk_build(project, settings)
        empty = {'changes': {}, 'result': None, 'built': None, 'downstream': self.env['project.project']}
        if not built:
            return empty
        try:
            result = schedule(built.data)
        except CycleError as error:
            names = self.env['project.task'].sudo().browse(error.path).mapped('name')
            raise UserError(_("Gantt Master cannot schedule %(project)s: the dependencies form a loop (%(loop)s).",
                              project=project.display_name, loop=' → '.join(names + names[:1]))) from error
        except CalendarError as error:
            raise UserError(_("Gantt Master cannot schedule %(project)s: %(error)s",
                              project=project.display_name, error=error)) from error
        changes = self._tk_changes(built, result, float_only)
        downstream = self.env['project.project']
        moved = {task_id for task_id, change in changes.items() if change['dates']}
        if moved:
            links = self.env['tk.gantt.link'].sudo().search([
                ('predecessor_task_id', 'in', list(moved)), ('project_id', '!=', project.id)])
            downstream = links.project_id
        if write:
            self._tk_apply(built, changes, result)
        return {'changes': changes, 'result': result, 'built': built, 'downstream': downstream}

    @api.model
    def _tk_changes(self, built, result, float_only=False):
        """{task id: {'dates': {...}, 'analysis': {...}, 'old': {...}}} of values that differ."""
        Task = self.env['project.task']
        Calendar = self.env['resource.calendar'].sudo()
        per_unit = {}

        def hours_per_unit(row):
            key = (row['tk_calendar_effective_id'], row['tk_duration_uom'] or 'day')
            if key not in per_unit:
                per_unit[key] = Task._tk_hours_per_unit_for(Calendar.browse(key[0] or []), key[1])
            return per_unit[key]

        changes = {}
        for task_id, task_result in result.tasks.items():
            row = built.rows.get(task_id)
            if row is None:  # external task: never written
                continue
            dates, old = {}, {}
            # manual and locked tasks keep their dates; finished tasks show their actual dates
            if not float_only and task_result.kind in ('auto', 'started', 'done', 'summary'):
                wanted = {'tk_start': to_datetime(task_result.early_start),
                          'tk_end': to_datetime(task_result.early_finish)}
                if task_result.summary:
                    wanted['tk_duration'] = round(task_result.duration / HOUR / hours_per_unit(row), 2)
                    if row['tk_progress_mode'] == 'subtask' and task_result.progress is not None:
                        wanted['tk_progress'] = round(task_result.progress, 2)
                for fname, value in wanted.items():
                    if row[fname] != value:
                        dates[fname], old[fname] = value, row[fname]
                if 'tk_duration' in dates:
                    dates['tk_duration_hours'] = dates['tk_duration'] * hours_per_unit(row)
            analysis = {}
            wanted = {
                'tk_early_start': to_datetime(task_result.early_start),
                'tk_early_finish': to_datetime(task_result.early_finish),
                'tk_late_start': to_datetime(task_result.late_start),
                'tk_late_finish': to_datetime(task_result.late_finish),
                'tk_total_float_hours': round(task_result.total_float / HOUR, 2),
                'tk_free_float_hours': round(task_result.free_float / HOUR, 2),
                'tk_is_critical': task_result.critical,
            }
            for fname, value in wanted.items():
                current = row[fname]
                if isinstance(value, float):
                    current = round(current or 0.0, 2)
                if current != value:
                    analysis = wanted  # the whole row is written in one bulk update
                    break
            if dates or analysis:
                changes[task_id] = {'dates': dates, 'analysis': analysis, 'old': old}
        return changes

    @api.model
    def _tk_apply(self, built, changes, result):
        """Write what the scheduler worked out (ADR-012): new dates, float and critical path,
        schedule versions, in one bulk UPDATE; then the change log in one INSERT and what
        depends on the dates is recomputed (assignment hours; allocated hours on Enterprise).

        Not an ORM write per task: on 10,000 tasks that took 80 s, and each extra UPDATE of
        the same rows in one transaction made the next one slower (dead row versions). The
        engine's dates are derived data, like the float: write() overrides of other modules
        do not run for them; the person's own edits still go through write()."""
        if not changes:
            self._tk_update_driving(built, result)
            return
        Task = self.env['project.task']
        moved = [task_id for task_id, change in changes.items() if change['dates']]
        if moved and not self.env.su:
            refused = Task.browse(moved)._check_access('write')
            if refused:
                task = refused[0][:1].sudo()
                raise UserError(_("Gantt Master needs to move \"%(task)s\" (%(project)s), but you are not allowed "
                                  "to edit it. Ask a project manager to reschedule.",
                                  task=task.name, project=task.project_id.display_name))
        aliases = Task._tk_gantt_log_aliases()
        versioned = {aliases.get(fname, fname) for fname in Task._tk_gantt_version_fields()}
        # the same moment in the native field too (Enterprise: planned_date_begin, date_deadline)
        mirrors = {fname: [fname] + [native for native, target in aliases.items() if target == fname]
                   for fname in ('tk_start', 'tk_end')}
        columns = {fname: [column for column in names if Task._fields[column].store]
                   for fname, names in mirrors.items()}
        written = [column for names in columns.values() for column in names] + [
            'tk_duration', 'tk_duration_hours', 'tk_progress', *ANALYSIS_FIELDS,
            'tk_schedule_version', 'write_date', 'write_uid']
        Task.flush_model(written)
        self._tk_fresh_statistics(len(changes))
        now, uid = self.env.cr.now(), self.env.uid
        items = list(changes.items())
        for chunk_start in range(0, len(items), 5000):
            chunk = items[chunk_start:chunk_start + 5000]
            values = {name: [] for name in ('id', 'start', 'finish', 'duration', 'hours', 'progress', 'bump', 'moved',
                                            *ANALYSIS_FIELDS)}
            for task_id, change in chunk:
                dates, analysis = change['dates'], change['analysis']
                values['id'].append(task_id)
                values['start'].append(dates.get('tk_start'))
                values['finish'].append(dates.get('tk_end'))
                values['duration'].append(dates.get('tk_duration'))
                values['hours'].append(dates.get('tk_duration_hours'))
                values['progress'].append(dates.get('tk_progress'))
                values['bump'].append(bool(versioned & dates.keys()))
                values['moved'].append(bool(dates))
                for fname in ANALYSIS_FIELDS:
                    values[fname].append(analysis.get(fname))
            keep = lambda column, source: SQL("%s = COALESCE(row.%s, task.%s)", SQL.identifier(column),
                                              SQL.identifier(source), SQL.identifier(column))
            assignments = [keep(column, 'start') for column in columns['tk_start']]
            assignments += [keep(column, 'finish') for column in columns['tk_end']]
            assignments += [keep('tk_duration', 'duration'), keep('tk_duration_hours', 'hours'),
                            keep('tk_progress', 'progress')]
            assignments += [keep(fname, fname) for fname in ANALYSIS_FIELDS]
            self.env.cr.execute(SQL(
                """UPDATE project_task AS task SET %s,
                       tk_schedule_version = COALESCE(task.tk_schedule_version, 0) + CASE WHEN row.bump THEN 1 ELSE 0 END,
                       write_date = CASE WHEN row.moved THEN %s ELSE task.write_date END,
                       write_uid = CASE WHEN row.moved THEN %s ELSE task.write_uid END
                   FROM unnest(%s::int4[], %s::timestamp[], %s::timestamp[], %s::float8[], %s::float8[], %s::float8[],
                               %s::bool[], %s::bool[], %s::timestamp[], %s::timestamp[], %s::timestamp[],
                               %s::timestamp[], %s::float8[], %s::float8[], %s::bool[])
                        AS row(id, start, finish, duration, hours, progress, bump, moved, %s)
                   WHERE task.id = row.id""",
                SQL(', ').join(assignments), now, uid,
                *(values[name] for name in values),
                SQL(', ').join(SQL.identifier(fname) for fname in ANALYSIS_FIELDS),
            ))
        Task.invalidate_model(written + ['tk_total_float_days', 'tk_free_float_days'])
        if moved:
            records = Task.sudo().browse(moved)
            # what depends on the dates is recomputed as after write(); not the fields written here
            records.modified([column for names in mirrors.values() for column in names]
                             + ['tk_duration', 'tk_progress'])
            for fname in [column for names in columns.values() for column in names] + ['tk_duration_hours']:
                if Task._fields[fname].compute:
                    self.env.remove_to_compute(Task._fields[fname], records)
            self._tk_log_moves(built, {task_id: changes[task_id] for task_id in moved})
            self.env['project.project']._tk_bump_payload_version(built.project.ids)
        self._tk_update_driving(built, result)

    @api.model
    def _tk_fresh_statistics(self, count):
        """Analyze the task table when its statistics know fewer tasks than are updated now:
        tasks created in this transaction (an import, a copied project, the demo) and
        scheduled before it commits. On such rows PostgreSQL checks every foreign key again,
        and with statistics of a nearly empty table it looks each parent task up with a scan
        of the whole table: 25 s instead of 0.1 s for 10,000 tasks (pitfall 47)."""
        if count < 1000:
            return
        self.env.cr.execute("SELECT reltuples FROM pg_class WHERE oid = 'project_task'::regclass")
        known = self.env.cr.fetchone()[0]
        if known < count:
            self.env.cr.execute("ANALYZE project_task")

    @api.model
    def _tk_log_moves(self, built, moves):
        """One change-log row per date the scheduler changed (the same rows write() would log)."""
        if self.env.context.get('tk_gantt_skip_log'):
            return
        Task = self.env['project.task']
        Log = self.env['tk.gantt.change.log']
        ctx = self.env.context
        common = {
            'batch_uid': ctx.get('tk_gantt_batch') or uuid.uuid4().hex,
            'source': ctx.get('tk_gantt_source') or 'engine',
            'command': 'reschedule',
            'user_id': self.env.uid,
        }
        company = (built.project.company_id or self.env.company).id
        entries = []
        for task_id, change in moves.items():
            row = built.rows[task_id]
            base = dict(common, task_id=task_id, task_name=row['name'], project_id=row['project_id'],
                        company_id=row['company_id'] or company)
            for fname, new in change['dates'].items():
                if fname in change['old']:
                    entries.append(dict(base, **Log._tk_value_fields(Task._fields[fname], change['old'][fname], new)))
        Log._tk_log(entries)

    @api.model
    def _tk_update_driving(self, built, result):
        if not built.link_ids:
            return
        self.env['tk.gantt.link'].flush_model(['is_driving'])
        # a join on (id, driving) pairs: "id = ANY(array)" inside an expression is a scan of
        # the array for every row (3 s on 25,000 links)
        self.env.cr.execute(SQL(
            "UPDATE tk_gantt_link AS link SET is_driving = row.driving "
            "FROM unnest(%s::int4[], %s::bool[]) AS row(id, driving) "
            "WHERE link.id = row.id AND link.is_driving IS DISTINCT FROM row.driving",
            built.link_ids, [link_id in result.driving for link_id in built.link_ids],
        ))
        self.env['tk.gantt.link'].invalidate_model(['is_driving'])

    # ------------------------------------------------------------------
    # resource levelling (plan 5.3): preview only, see the levelling wizard
    # ------------------------------------------------------------------

    @api.model
    def _tk_level_project(self, project, within_float=False):
        """Level a project without writing anything. Returns (LevelResult, Built) or (None, None)."""
        settings = self._tk_settings()
        built = self._tk_build(project, settings)
        if not built:
            return None, None
        self.env['tk.gantt.assignment'].flush_model(['task_id', 'resource_id', 'units'])
        self.env.cr.execute(SQL(
            "SELECT task_id, resource_id, units FROM tk_gantt_assignment WHERE task_id = ANY(%s)", list(built.rows)))
        assignments = {}
        for task_id, resource_id, units in self.env.cr.fetchall():
            assignments.setdefault(task_id, []).append((resource_id, units or 0.0))
        around = built.data.project_start
        # sudo: working time of people and equipment, other people's time off included
        resources = self.env['resource.resource'].sudo().with_context(active_test=False).browse(
            {resource_id for rows in assignments.values() for resource_id, _units in rows})
        capacities = {resource.id: self._tk_calendar_index(resource.calendar_id, around, settings, resource=resource)
                      if resource.calendar_id else None for resource in resources}
        bases = {resource.id: self._tk_calendar_index(resource.calendar_id, around, settings)
                 for resource in resources if resource.calendar_id}
        lo, hi = around - 30 * DAY, around + 1100 * DAY
        other, _calendar_ids = self.env['tk.gantt.payload']._tk_other_load(resources, set(built.rows), lo, hi)
        indexes = {}
        other_load = []
        for resource_id, rows in other.items():
            for start, finish, units, calendar_id in rows:
                if calendar_id not in indexes:
                    calendar = self.env['resource.calendar'].sudo().browse(calendar_id) if calendar_id else None
                    indexes[calendar_id] = self._tk_calendar_index(calendar, around, settings)
                other_load.append((resource_id, start, finish, units, indexes[calendar_id]))
        priorities = {task_id: int(row['priority'] or 0) for task_id, row in built.rows.items()}
        days = LocalDays(project._tk_calendar().tz or 'UTC')
        try:
            outcome = level(built.data, assignments, capacities, days, other_load=other_load,
                            priorities=priorities, within_float=within_float, bases=bases)
        except CycleError as error:
            names = self.env['project.task'].sudo().browse(error.path).mapped('name')
            raise UserError(_("Gantt Master cannot level %(project)s: the dependencies form a loop (%(loop)s).",
                              project=project.display_name, loop=' → '.join(names + names[:1]))) from error
        except CalendarError as error:
            raise UserError(_("Gantt Master cannot level %(project)s: %(error)s",
                              project=project.display_name, error=error)) from error
        return outcome, built

    @api.model
    def _tk_apply_levelling(self, project, level_starts):
        """Write the levelling delays of a project (and remove the ones it no longer needs)."""
        Task = self.env['project.task'].with_context(tk_gantt_source='engine', tk_gantt_command='level',
                                                     tk_gantt_batch=uuid.uuid4().hex)
        current = Task.search([('project_id', '=', project.id), ('tk_level_start', '!=', False)])
        current.filtered(lambda task: task.id not in level_starts).write({'tk_level_start': False})
        for task_id, moment in level_starts.items():
            task = Task.browse(task_id)
            if task.tk_level_start != to_datetime(moment):
                task.write({'tk_level_start': to_datetime(moment)})
        # the writes queued a reschedule: run it now (and only once)
        return self._tk_run_queue()

    # ------------------------------------------------------------------
    # deferred run at commit (plan 5.4)
    # ------------------------------------------------------------------

    @api.model
    def _tk_queue(self, project_ids):
        """Reschedule these projects once, just before the transaction commits."""
        ctx = self.env.context
        project_ids = {project_id for project_id in project_ids or () if project_id}
        if not project_ids or ctx.get('tk_gantt_engine') or ctx.get('tk_gantt_no_schedule'):
            return
        icp = self.env['ir.config_parameter'].sudo()
        if not icp.get_bool('tk_gantt_neo.auto_reschedule', True):
            return
        precommit = self.env.cr.precommit
        if QUEUE_KEY not in precommit.data:
            precommit.data[QUEUE_KEY] = set()
            env = self.env
            precommit.add(lambda: env['tk.gantt.scheduler']._tk_run_queue())
        precommit.data[QUEUE_KEY].update(project_ids)

    @api.model
    def _tk_run_queue(self):
        """Run the queued reschedule now (at commit, or when the Gantt needs the result
        in the same request). Returns {project id: outcome}."""
        project_ids = self.env.cr.precommit.data.pop(QUEUE_KEY, set())
        projects = self.env['project.project'].browse(sorted(project_ids)).exists()
        if projects:
            return self._tk_schedule_projects(projects)
        return {}

    # ------------------------------------------------------------------
    # nightly float
    # ------------------------------------------------------------------

    @api.model
    def _cron_tk_recompute_float(self):
        """Float and critical path of every scheduled project; dates are not moved."""
        groups = self.env['project.task'].sudo()._read_group(
            [('project_id', '!=', False), ('tk_start', '!=', False)], ['project_id'])
        for (project,) in groups:
            try:
                with self.env.cr.savepoint():
                    self.sudo()._tk_schedule_project(project, float_only=True)
            except UserError as error:
                _logger.warning("Gantt Master: float of %s not recomputed: %s", project.display_name, error)
