# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Everything the Gantt screen needs, in one call (plan 6.5).

Positional arrays, epoch seconds (UTC), a flags bitmask. No server-side cache
(ADR-006): the payload is read with the user's own record rules, and the
client sends back the project versions it has to get {'unchanged': True}.
"""
from odoo import _, api, fields, models
from odoo.exceptions import AccessError
from odoo.tools import SQL, str2bool

from .engine.calendar import DAY, epoch

SCHEMA = 1
# columns are named, so the client decodes by name: adding one does not change the schema
TASK_COLUMNS = ['id', 'parent', 'wbs', 'name', 'start', 'end', 'duration', 'uom', 'hours', 'progress', 'flags',
                'color', 'users', 'tf', 'ff', 'deadline', 'calendar', 'project', 'es', 'lf',
                'constraint', 'constraint_date', 'actual_start', 'actual_finish', 'version', 'level_start',
                'extra']
# raw task columns read in one query (record rules are applied by the search that picks the ids)
SQL_TASK_COLUMNS = ['id', 'parent_id', 'project_id', 'sequence', 'name', 'tk_start', 'tk_end', 'tk_duration',
                    'tk_duration_uom', 'tk_duration_hours', 'tk_progress', 'tk_is_milestone', 'tk_is_critical',
                    'tk_locked', 'tk_schedule_mode', 'tk_actual_start', 'tk_actual_finish', 'state',
                    'tk_total_float_hours', 'tk_free_float_hours', 'tk_calendar_effective_id', 'tk_early_start',
                    'tk_late_finish', 'tk_constraint_type', 'tk_constraint_date', 'tk_color_override',
                    'tk_schedule_version', 'tk_level_start', 'tk_effort_driven']
LINK_COLUMNS = ['id', 'pred', 'succ', 'type', 'lag', 'uom', 'driving', 'mode']
EXTERNAL_COLUMNS = ['id', 'start', 'end', 'calendar', 'name']
RESOURCE_COLUMNS = ['id', 'name', 'type', 'user', 'calendar']
ASSIGNMENT_COLUMNS = ['id', 'task', 'resource', 'units']
# keep in sync with static/src/core/gantt_store.js
FLAGS = {
    'summary': 1, 'milestone': 2, 'critical': 4, 'late': 8, 'unscheduled': 16,
    'locked': 32, 'manual': 64, 'done': 128, 'started': 256, 'negative': 512, 'effort': 1024,
}
# task fields the grid shows from the task arrays; other columns come in "extra"
BASE_FIELDS = {'name', 'tk_start', 'tk_end', 'tk_progress', 'user_ids', 'tk_total_float_days',
               'tk_free_float_days', 'tk_is_critical', 'tk_early_start', 'tk_late_finish', 'tk_constraint_date'}
VIEW_KEYS = {'zoom', 'group_by', 'show_critical', 'show_links', 'show_baseline', 'show_float', 'show_workload',
             'theme_id', 'ui_state'}


def _ts(value):
    return epoch(value) if value else None


class TkGanttPayload(models.AbstractModel):
    _name = 'tk.gantt.payload'
    _description = 'Gantt Master Payload'

    # ------------------------------------------------------------------
    # public (RPC)
    # ------------------------------------------------------------------

    @api.model
    def gantt_neo_projects(self):
        """Projects this user can open, most tasks first: the project picker."""
        self._tk_check_viewer()
        groups = self.env['project.task']._read_group(
            [('project_id', '!=', False), ('is_template', '=', False), ('project_id.is_template', '=', False)],
            ['project_id'], ['__count'])
        projects = sorted(groups, key=lambda group: group[0].display_name.lower())
        return [{'id': project.id, 'name': project.display_name, 'tasks': count} for project, count in projects]

    @api.model
    def gantt_neo_payload(self, project_ids, options=None):
        options = options or {}
        self._tk_check_viewer()
        projects = self.env['project.project'].search([('id', 'in', list(project_ids or []))])
        if not projects:
            raise AccessError(_("You cannot open this project in Gantt Master."))
        versions = {str(project.id): project.tk_payload_version for project in projects}
        if options.get('versions') == versions:
            return {'schema': SCHEMA, 'unchanged': True, 'versions': versions}
        Task = self.env['project.task']
        tasks = Task.search([('project_id', 'in', projects.ids), ('is_template', '=', False),
                             ('state', '!=', '1_canceled')])
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        data = self._tk_task_data(tasks, deadline_field)
        ordered = self._tk_outline(data, projects)
        span = self._tk_span(projects, [row for row, _wbs, _is_parent in ordered])
        columns = self._tk_columns(projects)
        extra_fields = self._tk_gantt_extra_fields(columns)
        extras = self._tk_extra_values(tasks, extra_fields)
        users = self._tk_users(tasks)
        hours_per_day = self._tk_hours_per_day(data)
        rows = [self._tk_task_row(row, wbs, is_parent, deadline_field, users, extras, hours_per_day)
                for row, wbs, is_parent in ordered]
        links, external_links, externals = self._tk_links(tasks)
        user_names = {}
        if users:
            all_user_ids = {user_id for ids in users.values() for user_id in ids}
            # sudo: names of assignees shown on tasks the user can read
            user_names = {user.id: user.name for user in self.env['res.users'].sudo().browse(all_user_ids)}
        view = self.env['tk.gantt.view.config']._tk_get_for(projects[:1] if len(projects) == 1 else None)
        themes = self.env['tk.gantt.theme'].search([])
        project = projects[:1]
        project_calendar = project._tk_calendar()
        Scheduler = self.env['tk.gantt.scheduler']
        settings = Scheduler._tk_settings()
        # the engine plans from the project start date at midnight (project time zone); without one, from
        # the earliest task start, which the client works out itself (plan 5.2, service._tk_project_start)
        schedule_start = Scheduler._tk_project_start(project, {}) if project.date_start else None
        calendar_span = (min(filter(None, [span[0], schedule_start, _ts(project.tk_status_date)])), span[1])
        lo, hi = int(calendar_span[0] - 120 * DAY), int(calendar_span[1] + 400 * DAY)
        resources, assignments, resource_times, other_load, resource_calendar_ids = self._tk_resources(tasks, lo, hi)
        return {
            'schema': SCHEMA,
            'versions': versions,
            'task_columns': TASK_COLUMNS,
            'tasks': rows,
            'link_columns': LINK_COLUMNS,
            'links': links,
            'external_columns': EXTERNAL_COLUMNS,
            'externals': externals,
            'external_links': external_links,
            'baseline': self._tk_baseline(projects, set(tasks.ids)),
            'calendars': self._tk_calendars(tasks, project_calendar, (lo, hi), externals, settings,
                                            resource_calendar_ids),
            # workload (Phase 5): who works on what, their own working time, their work elsewhere
            'resource_columns': RESOURCE_COLUMNS,
            'resources': resources,
            'assignment_columns': ASSIGNMENT_COLUMNS,
            'assignments': assignments,
            'resource_times': resource_times,
            'other_load': other_load,
            'users': user_names,
            'columns': columns,
            'extra_columns': list(extra_fields),
            'themes': [{'id': theme.id, 'name': theme.name, 'code': theme.code, 'dark': theme.is_dark,
                        'tokens': {token.name: token.value for token in theme.token_ids}} for theme in themes],
            'default_theme_id': themes.filtered('is_default')[:1].id or (themes[:1].id if themes else False),
            'view': self._tk_view_values(view),
            'meta': {
                'projects': [[project.id, project.display_name] for project in projects],
                'project_start': span[0],
                'project_finish': span[1],
                'status_date': _ts(projects[:1].tk_status_date),
                'now': epoch(fields.Datetime.now()),
                'calendar': project_calendar.id or False,
                'critical_float_days': float(self.env['ir.config_parameter'].sudo().get_param(
                    'tk_gantt_neo.critical_float_days', 0) or 0),
                'can_plan': self.env.user.has_group('tk_gantt_neo.group_gantt_planner'),
                'can_manage': self.env.user.has_group('tk_gantt_neo.group_gantt_manager'),
                'deadline_field': deadline_field,
                # what the in-browser preview of the scheduler needs (Phase 4)
                'schedule_start': schedule_start,
                'auto_reschedule': self._tk_auto_reschedule(),
                'lag_calendar': settings['lag_calendar'],
                'honor_constraints': settings['honor_constraints'],
                'deadlines_drive_float': project.tk_deadlines_drive_float,
                'hours_per_day': settings['hours_per_day'],
                # amounts in the grid (cost columns): the project's currency
                'currency': {'code': project.currency_id.name or self.env.company.currency_id.name,
                             'digits': (project.currency_id or self.env.company.currency_id).decimal_places},
            },
        }

    @api.model
    def gantt_neo_save_view(self, project_id, values):
        """Remember zoom, toggles, theme and layout for this user and project."""
        self._tk_check_viewer()
        values = {key: value for key, value in (values or {}).items() if key in VIEW_KEYS}
        Config = self.env['tk.gantt.view.config']
        project = self.env['project.project'].browse(project_id).exists() if project_id else None
        config = Config.search([('user_id', '=', self.env.uid), ('project_id', '=', project.id if project else False)],
                               limit=1)
        if config:
            config.write(values)
        else:
            config = Config.create(dict(values, project_id=project.id if project else False))
        return config.id

    # ------------------------------------------------------------------
    # building blocks
    # ------------------------------------------------------------------

    def _tk_check_viewer(self):
        if not self.env.user.has_group('tk_gantt_neo.group_gantt_viewer'):
            raise AccessError(_("You need Gantt Master access (Viewer or more) to open the Gantt."))

    @api.model
    def _tk_auto_reschedule(self):
        icp = self.env['ir.config_parameter'].sudo()
        return str2bool(icp.get_param('tk_gantt_neo.auto_reschedule', 'True') or 'True')

    @api.model
    def _tk_link_rows(self, link_ids):
        if not link_ids:
            return []
        self.env['tk.gantt.link'].flush_model()
        self.env.cr.execute(SQL(
            "SELECT id, predecessor_task_id, successor_task_id, link_type, lag_value, lag_uom, is_driving, "
            "lag_calendar_mode FROM tk_gantt_link WHERE id = ANY(%s) ORDER BY id", list(link_ids)))
        return [list(row) for row in self.env.cr.fetchall()]

    @api.model
    def _tk_links(self, tasks):
        """(links between the tasks, links to tasks of other projects, those other tasks).

        The scheduler treats tasks of other projects as fixed (plan 5.2): the browser preview
        needs their dates to predict the same result. Record rules apply: a link is only
        visible when both of its tasks are.
        """
        task_ids = set(tasks.ids)
        links = self.env['tk.gantt.link']._tk_touching(tasks.ids)
        rows = self._tk_link_rows(links.ids)
        inside = [row for row in rows if row[1] in task_ids and row[2] in task_ids]
        across = [row for row in rows if not (row[1] in task_ids and row[2] in task_ids)]
        other_ids = {task_id for row in across for task_id in row[1:3] if task_id not in task_ids}
        externals = []
        if other_ids:
            # as the scheduler: only dated tasks of other projects (a cancelled task of this one is not "other")
            projects = tasks.project_id
            others = self.env['project.task'].browse(other_ids).filtered(
                lambda task: task.project_id not in projects and task.tk_start and task.tk_end)
            externals = [[task.id, _ts(task.tk_start), _ts(task.tk_end), task.tk_calendar_effective_id.id or False,
                          task.display_name] for task in others]
        known = {row[0] for row in externals}
        across = [row for row in across if (row[1] in known or row[1] in task_ids) and (row[2] in known or row[2] in task_ids)]
        return inside, across, externals

    @api.model
    def _tk_task_data(self, tasks, deadline_field):
        """{id: {column: value}} of the raw task columns, in one query."""
        if not tasks:
            return {}
        tasks.flush_recordset()
        columns = SQL_TASK_COLUMNS + [deadline_field]
        self.env.cr.execute(SQL("SELECT %s FROM project_task WHERE id = ANY(%s)",
                                SQL(", ").join(SQL.identifier(column) for column in columns), tasks.ids))
        return {row[0]: dict(zip(columns, row)) for row in self.env.cr.fetchall()}

    @api.model
    def _tk_outline(self, data, projects):
        """[(row, wbs, has children)] in outline order: projects, then parents before
        children, siblings by (sequence, id). One pass, no query."""
        by_parent = {}
        for row in data.values():
            parent = row['parent_id'] if row['parent_id'] in data else False
            by_parent.setdefault((row['project_id'], parent), []).append(row)
        order = lambda row: (row['sequence'] or 0, row['id'])
        ordered = []
        for project in projects:
            roots = sorted(by_parent.get((project.id, False), []), key=order)
            stack = [(row, str(index)) for index, row in reversed(list(enumerate(roots, start=1)))]
            while stack:
                row, wbs = stack.pop()
                children = sorted(by_parent.get((project.id, row['id']), []), key=order)
                ordered.append((row, wbs, bool(children)))
                for index in range(len(children), 0, -1):
                    stack.append((children[index - 1], '%s.%s' % (wbs, index)))
        return ordered

    @api.model
    def _tk_users(self, tasks):
        """{task id: [user ids]} straight from the assignee relation table."""
        field = self.env['project.task']._fields['user_ids']
        self.env.cr.execute(SQL("SELECT %s, %s FROM %s WHERE %s = ANY(%s)",
                                SQL.identifier(field.column1), SQL.identifier(field.column2),
                                SQL.identifier(field.relation), SQL.identifier(field.column1), tasks.ids))
        users = {}
        for task_id, user_id in self.env.cr.fetchall():
            users.setdefault(task_id, []).append(user_id)
        return users

    @api.model
    def _tk_hours_per_day(self, data):
        calendar_ids = {row['tk_calendar_effective_id'] for row in data.values() if row['tk_calendar_effective_id']}
        default = float(self.env['ir.config_parameter'].sudo().get_param('tk_gantt_neo.default_hours_per_day', 8) or 8)
        # sudo: hours per day of a working calendar are not sensitive
        calendars = self.env['resource.calendar'].sudo().browse(calendar_ids)
        hours = {calendar.id: calendar.hours_per_day or default for calendar in calendars}
        hours[None] = default
        return hours

    @api.model
    def _tk_span(self, projects, rows):
        starts = [epoch(row['tk_start']) for row in rows if row['tk_start'] and row['tk_end']]
        ends = [epoch(row['tk_end']) for row in rows if row['tk_start'] and row['tk_end']]
        project = projects[:1]
        start = min(starts) if starts else None
        if project.date_start and project.date:
            start = min(filter(None, [start, epoch(fields.Datetime.to_datetime(project.date_start))]))
        end = max(ends) if ends else None
        if start is None:
            start = epoch(fields.Datetime.now())
        return start, end or start + 30 * DAY

    @api.model
    def _tk_task_row(self, row, wbs, is_parent, deadline_field, users, extras, hours_per_day):
        """One task as a positional array (TASK_COLUMNS). wbs None: "keep yours" (edit deltas)."""
        flags = 0
        done = bool(row['tk_actual_finish']) or row['state'] == '1_done'
        deadline = row[deadline_field]
        for name, test in (
            ('summary', is_parent),
            ('milestone', row['tk_is_milestone']),
            ('critical', row['tk_is_critical']),
            ('late', bool(deadline and row['tk_end'] and row['tk_end'] > deadline)),
            ('unscheduled', not is_parent and not (row['tk_start'] and row['tk_end'])),
            ('locked', row['tk_locked']),
            ('manual', row['tk_schedule_mode'] == 'manual'),
            ('done', done),
            ('started', bool(row['tk_actual_start']) and not done),
            ('negative', (row['tk_total_float_hours'] or 0) < 0),
            ('effort', row['tk_effort_driven']),
        ):
            if test:
                flags |= FLAGS[name]
        per_day = hours_per_day.get(row['tk_calendar_effective_id']) or hours_per_day[None]
        return [
            row['id'],
            row['parent_id'] or False,
            wbs,
            row['name'],
            _ts(row['tk_start']),
            _ts(row['tk_end']),
            row['tk_duration'] or 0,
            row['tk_duration_uom'],
            row['tk_duration_hours'] or 0,
            # not rounded: the browser's scheduler must see what the server's sees (83.333 %, not 83.33 %)
            100.0 if done else row['tk_progress'] or 0.0,
            flags,
            row['tk_color_override'] or '',
            users.get(row['id'], []),
            round((row['tk_total_float_hours'] or 0) / per_day, 2),
            round((row['tk_free_float_hours'] or 0) / per_day, 2),
            _ts(deadline),
            row['tk_calendar_effective_id'] or False,
            row['project_id'],
            _ts(row['tk_early_start']),
            _ts(row['tk_late_finish']),
            row['tk_constraint_type'],
            _ts(row['tk_constraint_date']),
            _ts(row['tk_actual_start']),
            _ts(row['tk_actual_finish']),
            row['tk_schedule_version'] or 0,
            _ts(row['tk_level_start']),
            extras.get(row['id'], []),
        ]

    @api.model
    def _tk_gantt_extra_fields(self, columns):
        """{column code: task field} of visible grid columns not already in the task arrays
        (a column shown later reloads the payload). Bridge modules extend this hook (plan 10)."""
        return {column['code']: column['field'] for column in columns
                if column['visible'] and column['source'] == 'field' and column['field'] not in BASE_FIELDS
                and column['field'] in self.env['project.task']._fields}

    @api.model
    def _tk_extra_values(self, tasks, extra_fields):
        """{task id: [values in extra_fields order]}: field by field, labels looked up once."""
        if not extra_fields:
            return {}
        fnames = list(dict.fromkeys(extra_fields.values()))
        records = tasks.read(fnames, load=None)
        Task = self.env['project.task']
        formatters = {fname: self._tk_formatter(Task._fields[fname], [record[fname] for record in records])
                      for fname in fnames}
        return {record['id']: [formatters[fname](record[fname]) for fname in extra_fields.values()]
                for record in records}

    @api.model
    def _tk_formatter(self, field, values):
        """A function turning a raw read() value into what the grid shows."""
        if field.type in ('datetime', 'date'):
            return lambda value: epoch(fields.Datetime.to_datetime(value)) if value else None
        if field.type == 'selection':
            labels = dict(field._description_selection(self.env))
            return lambda value: labels.get(value, value) if value else ''
        if field.type in ('many2one', 'many2many', 'one2many'):
            ids = set()
            for value in values:
                ids.update(value if isinstance(value, (list, tuple)) else [value] if value else [])
            names = dict(self.env[field.comodel_name].browse(ids).exists().mapped(lambda r: (r.id, r.display_name)))
            if field.type == 'many2one':
                return lambda value: names.get(value, '') if value else ''
            return lambda value: ', '.join(names.get(item, '') for item in value or [])
        if field.type in ('float', 'integer', 'monetary', 'boolean'):
            return lambda value: value
        return lambda value: value or ''

    @api.model
    def _tk_columns(self, projects):
        view = self.env['tk.gantt.view.config']._tk_get_for(projects[:1] if len(projects) == 1 else None)
        chosen = set(view.column_ids.mapped('code')) if view.column_ids else None
        return [{
            'code': column.code, 'name': column.name, 'source': column.source, 'field': column.field_name,
            'formatter': column.formatter, 'width': column.width, 'min_width': column.min_width,
            'align': column.align, 'group': column.group,
            'visible': column.code in chosen if chosen is not None else column.visible_default,
        } for column in self.env['tk.gantt.column'].search([])]

    @api.model
    def _tk_baseline(self, projects, task_ids):
        lines = self.env['tk.gantt.baseline.line'].search([
            ('baseline_id.project_id', 'in', projects.ids), ('baseline_id.is_current', '=', True)])
        return [[line.task_id.id, _ts(line.bl_start), _ts(line.bl_end)] for line in lines if line.task_id.id in task_ids]

    @api.model
    def _tk_calendars(self, tasks, project_calendar, window, externals=(), settings=None, extra_ids=()):
        """Working intervals over `window` (the plan plus margins): shading, drag snapping,
        the scheduler preview, workload. Past it the browser repeats the last weeks."""
        Scheduler = self.env['tk.gantt.scheduler']
        settings = settings or Scheduler._tk_settings()
        lo, hi = window
        # sudo: working calendars of resources and of other projects' tasks are not sensitive
        others = self.env['resource.calendar'].sudo().browse(
            {row[3] for row in externals if row[3]} | set(extra_ids or ()))
        calendars = tasks.tk_calendar_effective_id | project_calendar | others
        result = {}
        for calendar in calendars:
            # same hours as the scheduler (service._tk_calendar_index)
            hours_per_day = calendar.hours_per_day or settings['hours_per_day']
            result[calendar.id] = {
                'name': calendar.name,
                'tz': calendar.tz,
                'hours_per_day': hours_per_day,
                'hours_per_week': calendar.hours_per_week or hours_per_day * 5,
                'lo': lo,
                'hi': hi,
                'intervals': Scheduler._tk_calendar_intervals(calendar, lo, hi),
            }
        return result

    @api.model
    def _tk_view_values(self, view):
        if not view:
            return {}
        return {
            'id': view.id, 'zoom': view.zoom, 'group_by': view.group_by, 'show_critical': view.show_critical,
            'show_links': view.show_links, 'show_baseline': view.show_baseline, 'show_float': view.show_float,
            'show_workload': view.show_workload, 'theme_id': view.theme_id.id or False,
            'ui_state': view.ui_state or {},
        }
