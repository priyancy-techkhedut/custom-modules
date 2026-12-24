# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Edits from the Gantt screen (plan 6.4 - 6.6).

The browser applies a command at once (its own preview of the scheduler) and
sends it here. One call applies a batch of commands in one transaction, runs
the scheduler, and answers with every task and link that changed, so the
browser can correct its guess.

Conflicts (plan 6.6, ADR-004): each command carries the schedule version of
its task as the browser last saw it. The rows are locked and compared first;
when someone else changed a task since, nothing is applied and the answer
names who, with the current rows. The browser then offers Reload or Keep mine
(the same batch again with `force`).
"""
import uuid

from odoo import _, api, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import SQL

from .engine.calendar import epoch, to_datetime
from .tk_gantt_payload import SCHEMA

TASK_OPS = ('move', 'span', 'resize', 'progress', 'schedule', 'set')
LINK_OPS = ('link_add', 'link_update', 'link_remove')
ASSIGN_OPS = ('assign_add', 'assign_update', 'assign_remove')
# what a "set" command may write, by the names the browser uses
SET_FIELDS = {
    'name': 'name',
    'duration': 'tk_duration',
    'uom': 'tk_duration_uom',
    'hours': None,               # read only: the browser sends it back with the rest, it is ignored
    'mode': 'tk_schedule_mode',
    'constraint': 'tk_constraint_type',
    'constraint_date': 'tk_constraint_date',
    'start': 'tk_start',
    'end': 'tk_end',
    'progress': 'tk_progress',
    'milestone': 'tk_is_milestone',
    'deadline': 'deadline',      # the edition's deadline field (_tk_gantt_date_fields)
    'level_start': 'tk_level_start',
    'effort_driven': 'tk_effort_driven',
}
DATE_KEYS = ('start', 'end', 'constraint_date', 'deadline', 'level_start')
LINK_FIELDS = {'type': 'link_type', 'lag': 'lag_value', 'uom': 'lag_uom', 'mode': 'lag_calendar_mode'}


def _moment(value):
    """Epoch seconds from the browser -> naive UTC datetime (False when empty)."""
    return to_datetime(int(value)) if value not in (None, False, '') else False


class TkGanttPayload(models.AbstractModel):
    _inherit = 'tk.gantt.payload'

    # ------------------------------------------------------------------
    # public (RPC)
    # ------------------------------------------------------------------

    @api.model
    def gantt_neo_write(self, project_ids, commands, options=None):
        """Apply a batch of commands; return what changed.

        options: {'versions': {task id: schedule version seen}, 'payload_versions': {project id:
        payload version seen}, 'touched': [task ids the browser changed], 'force': bool}
        """
        options = options or {}
        self._tk_check_planner()
        projects = self.env['project.project'].search([('id', 'in', list(project_ids or []))])
        if not projects:
            raise AccessError(_("You cannot open this project in Gantt Master."))
        commands = [self._tk_check_command(command) for command in commands or []]
        task_ids = sorted({command['task'] for command in commands if 'task' in command and command['op'] in TASK_OPS})
        link_ids = sorted({command['link'] for command in commands if command.get('link', 0) > 0})
        assignment_ids = sorted({command['assignment'] for command in commands if command.get('assignment', 0) > 0})

        conflict = self._tk_find_conflicts(projects, task_ids, link_ids, options, assignment_ids)
        if conflict:
            return conflict
        seen = options.get('payload_versions')
        reload = seen is not None and seen != self._tk_payload_versions(projects)
        links_before = self._tk_link_states(projects)

        refs, link_ends, assignment_refs, assignment_tasks = self._tk_apply_commands(commands)
        outcomes = self.env['tk.gantt.scheduler']._tk_run_queue()

        changed = set(task_ids) | link_ends | assignment_tasks
        for outcome in outcomes.values():
            changed.update(outcome['changes'])
        changed.update(int(task_id) for task_id in options.get('touched') or () if task_id)
        links_after = self._tk_link_states(projects)
        new_links = {link_id for link_id, driving in links_after.items() if links_before.get(link_id) != driving}
        new_links.update(refs.values())
        new_links.update(link_id for link_id in link_ids if link_id in links_after)
        return {
            'schema': SCHEMA,
            'tasks': self._tk_delta_rows(projects, changed),
            'links': self._tk_link_rows(self.env['tk.gantt.link'].search([('id', 'in', list(new_links))]).ids),
            'removed_links': sorted(links_before.keys() - links_after.keys()),
            'link_refs': refs,
            'versions': self._tk_payload_versions(projects),
            'reload': reload,
            **self._tk_assignment_delta(assignment_tasks, assignment_refs),
        }

    @api.model
    def gantt_neo_history(self, task_id, limit=8):
        """The last changes of a task, newest first (the details panel). Planners read the change log."""
        self._tk_check_planner()
        task = self.env['project.task'].search([('id', '=', task_id)])
        if not task:
            return []
        logs = self.env['tk.gantt.change.log'].search([('task_id', '=', task.id)], limit=min(int(limit), 50))
        sources = dict(self.env['tk.gantt.change.log']._fields['source']._description_selection(self.env))
        return [{
            'id': log.id, 'date': epoch(log.create_date), 'user': log.user_id.name or '', 'field': log.field_label,
            'old': log.old_value or '', 'new': log.new_value or '', 'source': sources.get(log.source, log.source),
            'batch': log.batch_uid or '',
        } for log in logs]

    # ------------------------------------------------------------------
    # checks
    # ------------------------------------------------------------------

    def _tk_check_planner(self):
        if not self.env.user.has_group('tk_gantt_neo.group_gantt_planner'):
            raise AccessError(_("You need Gantt Master Planner rights to change the schedule."))

    @api.model
    def _tk_check_command(self, command):
        op = isinstance(command, dict) and command.get('op')
        if op not in TASK_OPS + LINK_OPS + ASSIGN_OPS:
            raise UserError(_("Gantt Master does not know this change: %s", op or command))
        for key in ('task', 'link', 'pred', 'succ', 'assignment', 'resource'):
            if key in command:
                command[key] = int(command[key])
        if op in TASK_OPS and not command.get('task'):
            raise UserError(_("Gantt Master: a task change without a task."))
        return command

    @api.model
    def _tk_payload_versions(self, projects):
        projects.invalidate_recordset(['tk_payload_version'])
        return {str(project.id): project.tk_payload_version for project in projects}

    @api.model
    def _tk_find_conflicts(self, projects, task_ids, link_ids, options, assignment_ids=()):
        """Lock the target rows and compare versions (plan 6.6). None when all is well."""
        current = {}
        if task_ids:
            self.env['project.task'].flush_model(['tk_schedule_version'])
            # in REPEATABLE READ a row changed by a transaction that committed meanwhile makes this
            # fail with a serialization error: Odoo retries the call and the retry sees the new version
            self.env.cr.execute(SQL(
                "SELECT id, tk_schedule_version FROM project_task WHERE id = ANY(%s) AND active FOR UPDATE",
                task_ids))
            current = dict(self.env.cr.fetchall())
        gone = [task_id for task_id in task_ids if task_id not in current]
        gone_links = []
        if link_ids:
            self.env.cr.execute(SQL("SELECT id FROM tk_gantt_link WHERE id = ANY(%s)", link_ids))
            existing = {row[0] for row in self.env.cr.fetchall()}
            gone_links = [link_id for link_id in link_ids if link_id not in existing]
        if assignment_ids:
            self.env.cr.execute(SQL("SELECT id FROM tk_gantt_assignment WHERE id = ANY(%s)", list(assignment_ids)))
            existing = {row[0] for row in self.env.cr.fetchall()}
            gone_links = gone_links + [assignment_id for assignment_id in assignment_ids if assignment_id not in existing]
        stale = []
        if not options.get('force'):
            seen = {str(key): value for key, value in (options.get('versions') or {}).items()}
            stale = [task_id for task_id in task_ids
                     if task_id in current and str(task_id) in seen and (current[task_id] or 0) != seen[str(task_id)]]
        if not (stale or gone or gone_links):
            return None
        return {
            'schema': SCHEMA,
            'conflict': {
                'tasks': stale,
                'gone': gone,
                'gone_links': gone_links,
                'users': self._tk_who_changed(stale),
            },
            'tasks': self._tk_delta_rows(projects, set(stale)),
            'versions': self._tk_payload_versions(projects),
        }

    @api.model
    def _tk_who_changed(self, task_ids):
        """Names of the people who made the last change of each of these tasks."""
        if not task_ids:
            return []
        # sudo: the change log is for planners; a name is all that is shown
        Log = self.env['tk.gantt.change.log'].sudo()
        latest = {task: Log.browse(last_id) for task, last_id in Log._read_group(
            [('task_id', 'in', task_ids)], ['task_id'], ['id:max'])}
        users = self.env['res.users']
        for task in self.env['project.task'].sudo().browse(task_ids):
            users |= latest[task].user_id if task in latest else task.write_uid
        return users.mapped('name')

    # ------------------------------------------------------------------
    # applying
    # ------------------------------------------------------------------

    @api.model
    def _tk_apply_commands(self, commands):
        """Write the commands as the user (ACLs and record rules apply).
        Returns ({client ref: new link id}, {ids of the tasks at both ends of changed links})."""
        context = {'tk_gantt_source': 'gantt', 'tk_gantt_batch': uuid.uuid4().hex}
        Task = self.env['project.task'].with_context(**context)
        Link = self.env['tk.gantt.link'].with_context(**context)
        Assignment = self.env['tk.gantt.assignment'].with_context(**context)
        refs, ends = {}, set()
        assignment_refs, assignment_tasks = {}, set()

        def link_id(value):
            return refs.get(str(value), value)

        for command in commands:
            op = command['op']
            if op in ASSIGN_OPS:
                if op == 'assign_add':
                    assignment = Assignment.create({'task_id': command['task'], 'resource_id': command['resource'],
                                                    'units': float(command.get('units') or 100.0)})
                    if command.get('ref') is not None:
                        assignment_refs[str(command['ref'])] = assignment.id
                else:
                    assignment = Assignment.browse(assignment_refs.get(str(command['assignment']),
                                                                       command['assignment'])).exists()
                    if not assignment:
                        continue
                    if op == 'assign_update':
                        assignment.write({'units': float(command['units'])})
                    else:
                        assignment_tasks.add(assignment.task_id.id)
                        assignment.unlink()
                        continue
                assignment_tasks.add(assignment.task_id.id)
            elif op in TASK_OPS:
                task = Task.browse(command['task']).with_context(tk_gantt_command=op)
                raw = op == 'set' and command.get('raw')
                vals = self._tk_task_vals(task, command)
                if raw:
                    # an undo puts back exactly what was there: no "typed date" meaning (5.5)
                    task.with_context(tk_gantt_dates_translated=True).write(Task._tk_to_native(vals))
                else:
                    task.write(vals)
            elif op == 'link_add':
                link = Link.with_context(tk_gantt_command=op).create({
                    'predecessor_task_id': command['pred'],
                    'successor_task_id': command['succ'],
                    **self._tk_link_vals(command),
                })
                if command.get('ref') is not None:
                    refs[str(command['ref'])] = link.id
                ends.update((command['pred'], command['succ']))
            else:
                link = Link.browse(link_id(command['link'])).exists()
                if not link:
                    continue  # removed in this batch already
                ends.update((link.predecessor_task_id.id, link.successor_task_id.id))
                if op == 'link_update':
                    link.with_context(tk_gantt_command=op).write(self._tk_link_vals(command.get('values') or {}))
                else:
                    link.with_context(tk_gantt_command=op).unlink()
        return refs, ends, assignment_refs, assignment_tasks

    @api.model
    def _tk_assignment_delta(self, task_ids, refs):
        """Assignments of the tasks whose staffing changed (all of them: the browser replaces
        the task's list), the resources behind them, and the names of new assignees."""
        if not task_ids:
            return {}
        tasks = self.env['project.task'].browse(task_ids).exists()
        rows = self._tk_assignment_rows(tasks)
        resources = self.env['resource.resource'].sudo().with_context(active_test=False).browse(
            {row[2] for row in rows})
        users = tasks.user_ids.sudo()
        return {
            'assignments': rows,
            'assignment_tasks': sorted(tasks.ids),
            'assignment_refs': refs,
            'resources': [[resource.id, resource.name, resource.resource_type, resource.user_id.id or False,
                           resource.calendar_id.id or False] for resource in resources],
            'users': {user.id: user.name for user in users},
        }

    @api.model
    def _tk_task_vals(self, task, command):
        op = command['op']
        if op == 'move':
            return {'tk_start': _moment(command['start'])}
        if op == 'span':
            return {'tk_start': _moment(command['start']), 'tk_end': _moment(command['end'])}
        if op == 'resize':
            return {'tk_end': _moment(command['end'])}
        if op == 'progress':
            return {'tk_progress': min(max(float(command.get('value') or 0.0), 0.0), 100.0)}
        if op == 'schedule':
            vals = {'tk_start': _moment(command['start'])}
            if command.get('duration'):
                vals['tk_duration'] = float(command['duration'])
            return vals
        vals = {}
        for key, value in (command.get('values') or {}).items():
            if key not in SET_FIELDS:
                raise UserError(_("Gantt Master cannot change \"%s\" from the Gantt.", key))
            fname = SET_FIELDS[key]
            if fname is None:
                continue
            if fname == 'deadline':
                fname = task._tk_gantt_date_fields()['deadline']
            vals[fname] = _moment(value) if key in DATE_KEYS else value
        return vals

    @api.model
    def _tk_link_vals(self, values):
        return {LINK_FIELDS[key]: value for key, value in values.items() if key in LINK_FIELDS}

    # ------------------------------------------------------------------
    # what changed
    # ------------------------------------------------------------------

    @api.model
    def _tk_link_states(self, projects):
        """{link id: driving} of the links of these projects (both directions)."""
        self.env['tk.gantt.link'].flush_model()
        self.env.cr.execute(SQL(
            "SELECT id, is_driving FROM tk_gantt_link WHERE project_id = ANY(%s) OR predecessor_project_id = ANY(%s)",
            projects.ids, projects.ids))
        return {link_id: bool(driving) for link_id, driving in self.env.cr.fetchall()}

    @api.model
    def _tk_delta_rows(self, projects, task_ids):
        """Rows (TASK_COLUMNS) of these tasks, as the payload has them; wbs None = unchanged."""
        if not task_ids:
            return []
        Task = self.env['project.task']
        tasks = Task.search([('id', 'in', list(task_ids)), ('project_id', 'in', projects.ids),
                             ('is_template', '=', False), ('state', '!=', '1_canceled')])
        if not tasks:
            return []
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        data = self._tk_task_data(tasks, deadline_field)
        parents = {parent.id for (parent,) in Task._read_group(
            [('parent_id', 'in', tasks.ids), ('is_template', '=', False), ('state', '!=', '1_canceled')],
            ['parent_id'])}
        extras = self._tk_extra_values(tasks, self._tk_gantt_extra_fields(self._tk_columns(projects)))
        users = self._tk_users(tasks)
        hours_per_day = self._tk_hours_per_day(data)
        return [self._tk_task_row(data[task_id], None, task_id in parents, deadline_field, users, extras,
                                  hours_per_day)
                for task_id in sorted(data)]
