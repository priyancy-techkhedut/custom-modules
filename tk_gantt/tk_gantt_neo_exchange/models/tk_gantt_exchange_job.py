# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Import a plan: upload, map, preview (a dry run), import, undo (plan 8).

The import never touches a live project: it creates a new one. The preview runs the
whole import, the scheduler included, inside a savepoint and rolls it back; the
import runs the same code and keeps the result. Any error rolls everything back.
"""
import base64
import logging
import re
import time
from collections import Counter
from datetime import datetime, timedelta
from datetime import time as day_time

import pytz
from babel.dates import get_day_names

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import SQL, escape_psql, plaintext2html, split_every
from odoo.tools.misc import babel_locale_parse

from odoo.addons.base.models.res_partner import _tz_get
from odoo.addons.tk_gantt_neo.models.engine.calendar import epoch

from .formats import mspdi, xer
from .formats.plan import ExchangeError

_logger = logging.getLogger(__name__)

MAX_BYTES = 64 * 1024 * 1024
MAX_DIFFERENCES = 50
LINK_CHUNK = 40                      # task states computed at once (see _tk_mirror_links)
OLE_MAGIC = b'\xd0\xcf\x11\xe0'      # binary Office files: .mpp
IMPORT_CONTEXT = {
    'tk_gantt_source': 'import',
    'tk_gantt_skip_log': True,
    'tk_gantt_no_schedule': True,     # scheduled once, at the end (plan 5.4)
    'mail_create_nolog': True,
    'mail_create_nosubscribe': True,
    'mail_notrack': True,
    'tracking_disable': True,
}


class _DryRun(Exception):
    """Leaves the savepoint of a preview: everything it created is rolled back."""

    def __init__(self, report):
        super().__init__('dry run')
        self.report = report


def _subtract(periods, worked):
    """The parts of `periods` that `worked` does not cover (minutes)."""
    out = []
    for start, end in periods:
        pieces = [(start, end)]
        for work_start, work_end in worked:
            remaining = []
            for piece_start, piece_end in pieces:
                if work_end <= piece_start or work_start >= piece_end:
                    remaining.append((piece_start, piece_end))
                    continue
                if piece_start < work_start:
                    remaining.append((piece_start, work_start))
                if work_end < piece_end:
                    remaining.append((work_end, piece_end))
            pieces = remaining
        out.extend(pieces)
    return out


def _at(day, minute):
    """Naive datetime of a day and a minute of it (1440: the end of the day, 23:59:59)."""
    if minute >= 1440:
        return datetime.combine(day, day_time(23, 59, 59))
    return datetime.combine(day, day_time(minute // 60, minute % 60))


class TkGanttExchangeJob(models.Model):
    _name = 'tk.gantt.exchange.job'
    _description = 'Gantt Master Import / Export'
    _order = 'id desc'

    name = fields.Char(required=True, default=lambda self: _("New Import"))
    direction = fields.Selection([
        ('import', 'Import'),
        ('export', 'Export'),
    ], default='import', required=True, readonly=True)
    file_format = fields.Selection([
        ('mspdi', 'MS Project XML'),
        ('xer', 'Primavera P6 XER'),
        ('ical', 'iCalendar'),
    ], string='Format', readonly=True)
    state = fields.Selection([
        ('upload', 'Upload'),
        ('map', 'Mapping'),
        ('preview', 'Preview'),
        ('done', 'Done'),
        ('failed', 'Failed'),
        ('undone', 'Undone'),
    ], default='upload', required=True, readonly=True, copy=False)
    file = fields.Binary(string='File', attachment=True, copy=False)
    filename = fields.Char(string='File Name', copy=False)
    company_id = fields.Many2one('res.company', string='Company', required=True, index=True,
                                 default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', string='Run By', readonly=True, default=lambda self: self.env.user)
    tz = fields.Selection(_tz_get, string='Time Zone of the File', required=True,
                          default=lambda self: self.env.user.tz or 'UTC',
                          help="The dates in the file are wall-clock times of this time zone.")
    project_name = fields.Char(string='New Project')
    project_id = fields.Many2one('project.project', string='Project', readonly=True, index='btree_not_null',
                                 ondelete='set null')
    source_ids = fields.One2many('tk.gantt.exchange.source', 'job_id', string='Projects in the File')
    source_id = fields.Many2one('tk.gantt.exchange.source', string='Project to Import',
                                domain="[('job_id', '=', id)]")
    source_count = fields.Integer(compute='_compute_source_count')
    calendar_ids = fields.One2many('tk.gantt.exchange.calendar', 'job_id', string='Calendars')
    resource_ids = fields.One2many('tk.gantt.exchange.resource', 'job_id', string='Resources')
    task_count = fields.Integer(string='Tasks', readonly=True)
    summary_count = fields.Integer(string='Summary Tasks', readonly=True)
    milestone_count = fields.Integer(string='Milestones', readonly=True)
    link_count = fields.Integer(string='Links', readonly=True)
    assignment_count = fields.Integer(string='Assignments', readonly=True)
    log = fields.Text(string='Notes', readonly=True)
    error = fields.Text(readonly=True, copy=False)
    preview_data = fields.Json(readonly=True, copy=False)
    preview_html = fields.Html(string='Result', compute='_compute_preview_html', sanitize=False)
    created_data = fields.Json(readonly=True, copy=False)
    date_done = fields.Datetime(string='Done On', readonly=True, copy=False)

    @api.depends('source_ids')
    def _compute_source_count(self):
        for job in self:
            job.source_count = len(job.source_ids)

    @api.depends('preview_data')
    def _compute_preview_html(self):
        for job in self:
            report = job.preview_data
            if not report:
                job.preview_html = False
                continue
            # whole sentences, in the reader's language: the report is stored as figures
            sentences = []
            if report.get('compared'):
                sentences.append(_("%(same)s of %(compared)s tasks get the same dates in Gantt Master as in the file.",
                                   same=report['same'], compared=report['compared']))
            if report.get('finish'):
                sentences.append(_("Project finish: %(file)s in the file, %(ours)s in Gantt Master.",
                                   file=report.get('file_finish') or '—', ours=report['finish']))
            if report.get('calendars_created'):
                sentences.append(_("New working times: %s", ', '.join(report['calendars_created'])))
            if report.get('resources_created'):
                sentences.append(_("New resources: %s", ', '.join(report['resources_created'])))
            job.preview_html = self.env['ir.qweb']._render('tk_gantt_neo_exchange.exchange_report', {
                'report': report,
                'job': job,
                'sentences': sentences,
                'more': _("… and %s more.", report['more']) if report.get('more') else '',
                'seconds': _("%s s", report['seconds']) if report.get('seconds') is not None else '',
            })

    def write(self, vals):
        if 'file' in vals and 'state' not in vals:
            if any(job.state in ('done', 'undone') for job in self):
                raise UserError(_("This import is finished: start a new one for another file."))
            # another file: read it again
            self.source_ids.unlink()
            self.calendar_ids.unlink()
            self.resource_ids.unlink()
            vals = dict(vals, state='upload', file_format=False, preview_data=False, error=False, log=False,
                        source_id=False)
        return super().write(vals)

    # ------------------------------------------------------------------
    # steps
    # ------------------------------------------------------------------

    def action_analyse(self):
        """Read the file: projects in it, counts, notes, and a first mapping."""
        self.ensure_one()
        file_format, plan = self._tk_read_plan()
        if plan.projects and not self.source_ids:
            self.source_ids = [Command.create({'key': key or '', 'name': name or key or '?', 'task_count': count})
                               for key, name, count in plan.projects]
        self.calendar_ids.unlink()
        self.resource_ids.unlink()
        stem = re.sub(r'\.(xml|xer)$', '', self.filename or '', flags=re.IGNORECASE)
        values = {
            'file_format': file_format,
            'state': 'map',
            'error': False,
            'preview_data': False,
            'source_id': self.source_ids.filtered(lambda source: source.key == plan.project_key)[:1].id,
            'project_name': plan.name or stem,
            'task_count': len(plan.tasks),
            'summary_count': sum(1 for task in plan.tasks if task.summary),
            'milestone_count': sum(1 for task in plan.tasks if task.milestone),
            'link_count': len(plan.links),
            'assignment_count': len(plan.assignments),
            'log': '\n'.join('• %s' % line for line in self._tk_note_lines(plan.notes)) or False,
            'calendar_ids': [Command.create(line) for line in self._tk_calendar_lines(plan)],
            'resource_ids': [Command.create(line) for line in self._tk_resource_lines(plan)],
        }
        if self.name == _("New Import") and (self.filename or plan.name):
            values['name'] = self.filename or plan.name
        self.write(values)
        return True

    def action_preview(self):
        """The whole import, scheduler included, rolled back: what it would create and how the dates compare."""
        self.ensure_one()
        self._tk_check_mapping()
        report = self._tk_run(dry_run=True)
        if report.get('error'):
            self.write({'state': 'map', 'error': report['error'], 'preview_data': False})
        else:
            self.write({'state': 'preview', 'error': False, 'preview_data': report})
        return True

    def action_import(self):
        self.ensure_one()
        if self.state != 'preview':
            raise UserError(_("Preview the import first: it shows what the import creates."))
        self._tk_check_mapping()
        report = self._tk_run(dry_run=False)
        if report.get('error'):
            self.write({'state': 'failed', 'error': report['error']})
            return True
        self.write({
            'state': 'done',
            'error': False,
            'preview_data': report,
            'project_id': report['project_id'],
            'created_data': report['created'],
            'date_done': fields.Datetime.now(),
        })
        return True

    def action_back(self):
        self.write({'state': 'map', 'error': False})
        return True

    def action_open_gantt(self):
        self.ensure_one()
        return self.project_id.action_tk_open_gantt()

    def action_open_project(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'project.project',
            'res_id': self.project_id.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
        }

    def action_undo(self):
        """Delete the imported project, and the calendars and resources the import created
        that nothing else uses since."""
        self.ensure_one()
        if self.state != 'done':
            raise UserError(_("Only a finished import can be undone."))
        created = self.created_data or {}
        if self.project_id:
            self.project_id.unlink()
        Leave = self.env['resource.calendar.leaves'].sudo().with_context(active_test=False)
        resources = self.env['resource.resource'].sudo().browse(created.get('resources') or []).exists()
        unused = resources - self.env['tk.gantt.assignment'].sudo().search(
            [('resource_id', 'in', resources.ids)]).resource_id
        # their time off first: left without a resource, it would become time off for everyone
        Leave.search([('resource_id', 'in', unused.ids)]).unlink()
        unused.unlink()
        calendars = self.env['resource.calendar'].sudo().browse(created.get('calendars') or []).exists()
        for calendar in calendars:
            used = (self.env['project.project'].sudo().with_context(active_test=False).search_count(
                        [('tk_calendar_id', '=', calendar.id)], limit=1)
                    or self.env['project.task'].sudo().with_context(active_test=False).search_count(
                        [('tk_calendar_id', '=', calendar.id)], limit=1)
                    or self.env['resource.resource'].sudo().with_context(active_test=False).search_count(
                        [('calendar_id', '=', calendar.id)], limit=1)
                    or self.env['res.company'].sudo().search_count(
                        [('resource_calendar_id', '=', calendar.id)], limit=1))
            if not used:
                # its time off first: left without a calendar, it would become time off for the whole company
                Leave.search([('calendar_id', '=', calendar.id)]).unlink()
                calendar.unlink()
        self.write({'state': 'undone', 'project_id': False})
        return True

    # ------------------------------------------------------------------
    # reading the file
    # ------------------------------------------------------------------

    def _tk_read_plan(self):
        """(format, Plan) of the uploaded file."""
        self.ensure_one()
        if not self.file:
            raise UserError(_("Choose the file to import first."))
        data = base64.b64decode(self.file)
        if len(data) > MAX_BYTES:
            raise UserError(_("The file is larger than %s MB.", MAX_BYTES // (1024 * 1024)))
        if data[:4] == OLE_MAGIC:
            raise UserError(_("This is a binary MS Project file (.mpp). Open it in MS Project, save it with "
                              "File > Save As > XML Format, and import the .xml file."))
        try:
            if xer.is_xer(data):
                return 'xer', xer.read(data, project=self.source_id.key or None)
            if data.lstrip(b'\xef\xbb\xbf \t\r\n')[:1] == b'<':
                return 'mspdi', mspdi.read(data)
        except ExchangeError as error:
            raise UserError(self._tk_error_text(error)) from error
        raise UserError(_("Gantt Master imports MS Project XML files (.xml) and Primavera P6 files (.xer). "
                          "In MS Project: File > Save As > XML Format. In Primavera P6: File > Export > XER."))

    @api.model
    def _tk_error_text(self, error):
        values = error.values
        if error.code == 'bad_xml':
            return _("The XML file cannot be read: %s", values.get('error'))
        if error.code == 'not_mspdi':
            return _("This XML file is not an MS Project file. In MS Project, use File > Save As > XML Format.")
        if error.code == 'no_project':
            return _("This XER file holds no project.")
        if error.code == 'bad_calendar':
            return _("A calendar of this XER file cannot be read.")
        if error.code == 'too_many_tasks':
            return _("The file has %(count)s tasks: Gantt Master imports up to %(limit)s.",
                     count=values.get('count'), limit=values.get('limit'))
        return error.code

    def _tk_calendar_lines(self, plan):
        Calendar = self.env['resource.calendar']
        lines = []
        for calendar in plan.calendars.values():
            if calendar.base:
                continue  # a resource's calendar: its days off go to the resource, its week is its base calendar's
            match = Calendar.search([('name', '=ilike', escape_psql(calendar.name)),
                                     ('company_id', 'in', [self.company_id.id, False])], limit=1)
            lines.append({
                'key': calendar.key,
                'name': calendar.name,
                'summary': self._tk_calendar_summary(calendar),
                'is_project': calendar.key == plan.calendar,
                'action': 'existing' if match else 'create',
                'calendar_id': match.id,
            })
        return lines

    def _tk_calendar_summary(self, calendar):
        names = get_day_names('abbreviated', locale=babel_locale_parse(self.env.lang or 'en_US'))
        groups = []
        for day in calendar.working_days():
            if groups and groups[-1][-1] == day - 1:
                groups[-1].append(day)
            else:
                groups.append([day])
        days = ', '.join(names[group[0]] if len(group) == 1 else '%s–%s' % (names[group[0]], names[group[-1]])
                         for group in groups)
        return _("%(days)s · %(hours)s h a week · %(count)s exceptions",
                 days=days or _("no working day"), hours='%g' % round(calendar.hours_per_week(), 2),
                 count=len(calendar.exceptions))

    def _tk_resource_lines(self, plan):
        counts = Counter(assignment.resource for assignment in plan.assignments)
        lines = []
        for resource in plan.resources.values():
            action, user, record = self._tk_match_resource(resource)
            lines.append({
                'key': resource.key,
                'name': resource.name,
                'kind': resource.kind,
                'email': resource.email or False,
                'assignment_count': counts.get(resource.key, 0),
                'action': action,
                'user_id': user.id,
                'resource_id': record.id,
                'resource_type': 'material' if resource.kind in ('equipment', 'material') else 'user',
            })
        return lines

    def _tk_match_resource(self, resource):
        """(action, user, resource): a user by e-mail, else by name; a resource by name; else create one.
        Materials and costs are left out: they are not planned in working time."""
        Users = self.env['res.users']
        Resource = self.env['resource.resource']
        if resource.kind in ('material', 'cost'):
            return 'skip', Users, Resource
        if resource.kind == 'work':
            if resource.email:
                users = Users.search([('share', '=', False), '|',
                                      ('email', '=ilike', escape_psql(resource.email)),
                                      ('login', '=ilike', escape_psql(resource.email))], limit=2)
                if len(users) == 1:
                    return 'user', users, Resource
            users = Users.search([('share', '=', False), ('name', '=ilike', escape_psql(resource.name))], limit=2)
            if len(users) == 1:
                return 'user', users, Resource
        found = Resource.search([('name', '=ilike', escape_psql(resource.name)),
                                 ('company_id', 'in', [self.company_id.id, False])], limit=2)
        if len(found) == 1:
            return 'resource', Users, found
        return 'create', Users, Resource

    def _tk_check_mapping(self):
        self.ensure_one()
        if self.state not in ('map', 'preview', 'failed'):
            raise UserError(_("Read the file first."))
        if not (self.project_name or '').strip():
            raise UserError(_("Name the project to create."))
        if not self.env['project.project'].has_access('create'):
            raise UserError(_("An import creates a project: it needs the right to create projects "
                              "(Project: Administrator)."))
        for line in self.calendar_ids:
            if line.action == 'existing' and not line.calendar_id:
                raise UserError(_("Choose the working time to use for the calendar \"%s\".", line.name))
        for line in self.resource_ids:
            if line.action == 'user' and not line.user_id:
                raise UserError(_("Choose the user for the resource \"%s\".", line.name))
            if line.action == 'resource' and not line.resource_id:
                raise UserError(_("Choose the resource for \"%s\".", line.name))

    # ------------------------------------------------------------------
    # running the import
    # ------------------------------------------------------------------

    def _tk_run(self, dry_run):
        """Import inside a savepoint. Returns the report, or {'error': message} (nothing imported)."""
        self.ensure_one()
        _file_format, plan = self._tk_read_plan()
        started = time.monotonic()
        try:
            with self.env.cr.savepoint():
                result = self._tk_create(plan)
                report = self._tk_report(plan, result)
                if dry_run:
                    raise _DryRun(report)
        except _DryRun as done:
            report = done.report
            # like base_import's test import: what the rolled-back records left in the caches goes too
            self.env.registry.clear_all_caches()
            self.env.registry.reset_changes()
        except UserError as error:
            return {'error': error.args[0]}
        except Exception as error:  # noqa: BLE001 - never half a project: the savepoint is rolled back
            _logger.exception("Gantt Master import %s failed", self.id)
            return {'error': str(error) or error.__class__.__name__}
        report['seconds'] = round(time.monotonic() - started, 1)
        _logger.info("Gantt Master %s of %s: %s tasks in %.1f s", 'preview' if dry_run else 'import',
                     self.filename or self.name, report.get('tasks'), report['seconds'])
        return report

    def _tk_create(self, plan):
        """Calendars, resources, the project, its tasks, links, assignments and baseline; then
        the whole project is scheduled, inside the import transaction (plan 5.4)."""
        job = self.with_context(**IMPORT_CONTEXT)
        env = job.env
        company = job.company_id
        zone = pytz.timezone(job.tz or 'UTC')

        def utc(moment):
            if not moment:
                return False
            return zone.localize(moment).astimezone(pytz.utc).replace(tzinfo=None)

        created = {'calendars': [], 'resources': [], 'leaves': [], 'project': False, 'baseline': False}

        # 1. calendars (sudo: working times are technical records; only Gantt Master administrators import)
        Calendar = env['resource.calendar'].sudo()
        calendars = {}
        for line in job.calendar_ids:
            source = plan.calendars.get(line.key)
            if line.action == 'existing' or not source:
                calendars[line.key] = line.calendar_id.sudo()
                continue
            calendar = Calendar.create(job._tk_calendar_values(plan, source, zone))
            created['calendars'].append(calendar.id)
            calendars[line.key] = calendar

        def calendar_of(key):
            seen = set()
            while key and key not in calendars and key not in seen:
                seen.add(key)
                key = plan.calendars[key].base if key in plan.calendars else None
            return calendars.get(key, Calendar) if key else Calendar

        project_calendar = calendar_of(plan.calendar) or company.resource_calendar_id.sudo()

        # 2. resources
        Resource = env['resource.resource'].sudo()
        Leave = env['resource.calendar.leaves'].sudo()
        resources = {}
        for line in job.resource_ids:
            if line.action == 'skip':
                continue
            if line.action == 'user':
                resources[line.key] = env['tk.gantt.assignment']._tk_resource_for_user(line.user_id, company)
                continue
            if line.action == 'resource':
                resources[line.key] = line.resource_id
                continue
            source = plan.resources.get(line.key)
            calendar = (calendar_of(source.calendar) if source and source.calendar else Calendar) or project_calendar
            values = {'name': line.name, 'resource_type': line.resource_type, 'company_id': company.id,
                      'calendar_id': calendar.id, 'tz': job.tz}
            if source and source.rate:
                values['tk_hourly_cost'] = source.rate
            resource = Resource.create(values)
            created['resources'].append(resource.id)
            resources[line.key] = resource
            own = plan.calendars.get(source.calendar) if source and source.calendar else None
            if own and own.base:
                # MS Project: a resource's own calendar is its days off on top of a base calendar
                leaves = Leave.create(job._tk_leave_values(plan, own, calendar, zone, resource))
                created['leaves'] += leaves.ids

        # 3. the project
        starts = [task.start for task in plan.tasks if task.start]
        finishes = [task.finish for task in plan.tasks if task.finish]
        start = plan.start or (min(starts) if starts else None)
        finish = plan.finish or (max(finishes) if finishes else None)
        project_values = {
            'name': job.project_name.strip(),
            'company_id': company.id,
            'tk_calendar_id': project_calendar.id,
            'allow_task_dependencies': True,
            'user_id': env.user.id,
        }
        if start:
            project_values['date_start'] = start.date()
            project_values['date'] = max((finish or start).date(), start.date())
        if plan.status_date:
            project_values['tk_status_date'] = utc(plan.status_date)
        project = env['project.project'].create(project_values)
        created['project'] = project.id

        # 4. tasks, a level of the outline at a time (parents first)
        Task = env['project.task']
        deadline_field = Task._tk_gantt_date_fields()['deadline']
        tasks = plan.task_map()
        depth, effective, ids = {}, {}, {}
        for task in plan.tasks:
            depth[task.key] = depth[task.parent] + 1 if task.parent in depth else 0
        levels = {}
        for sequence, task in enumerate(plan.tasks):
            levels.setdefault(depth[task.key], []).append((sequence, task))
        for level in sorted(levels):
            values = []
            for sequence, task in levels[level]:
                calendar = calendar_of(task.calendar) if task.calendar else Calendar
                if calendar == project_calendar:
                    calendar = Calendar
                effective[task.key] = calendar or project_calendar
                values.append(job._tk_task_values(task, sequence, project, ids, calendar, effective[task.key], utc,
                                                  deadline_field))
            records = Task.create(values)
            ids.update(zip((task.key for _sequence, task in levels[level]), records.ids))

        # 5. links (lags in the unit of the file, on the successor's calendar)
        link_values = []
        for link in plan.links_in_order():
            calendar = effective[link.successor]
            if link.lag_uom == 'percent':
                value = link.lag
            elif link.elapsed:
                value = link.lag / {'hour': 1.0, 'day': 24.0, 'week': 168.0}.get(link.lag_uom, 1.0)
            else:
                value = link.lag / (Task._tk_hours_per_unit_for(calendar, link.lag_uom) or 1.0)
            link_values.append({
                'predecessor_task_id': ids[link.predecessor],
                'successor_task_id': ids[link.successor],
                'link_type': link.type,
                'lag_value': round(value, 4),
                'lag_uom': link.lag_uom if link.lag_uom in ('hour', 'day', 'week', 'percent') else 'day',
                'lag_calendar_mode': 'elapsed' if link.elapsed else 'working',
            })
        if link_values:
            env['tk.gantt.link'].with_context(tk_gantt_syncing=True).create(link_values)
            job._tk_mirror_links(link_values)

        # 6. assignments: one per task and resource, never on summary tasks
        assignment_values, pairs, left_out = [], set(), 0
        for assignment in plan.assignments:
            resource = resources.get(assignment.resource)
            task = tasks[assignment.task]
            if not resource:
                left_out += 1
                continue
            if task.summary:
                plan.note('summary_assignment', task=task.name)
                continue
            pair = (ids[task.key], resource.id)
            if pair in pairs:
                plan.note('assignment_merged', task=task.name)
                continue
            pairs.add(pair)
            assignment_values.append({'task_id': pair[0], 'resource_id': pair[1], 'units': assignment.units})
        if left_out:
            plan.note('assignment_left_out', count=left_out)
        if assignment_values:
            env['tk.gantt.assignment'].create(assignment_values)
        # effort-driven tasks: flagged once their people are on them, so the file's durations stay
        driven = [ids[task.key] for task in plan.tasks if task.effort_driven and not task.summary]
        if driven:
            Task.browse(driven).write({'tk_effort_driven': True})

        # 7. the file's baseline
        lines = [(ids[task.key], task.baseline) for task in plan.tasks
                 if task.baseline and (task.baseline.start or task.baseline.finish)]
        if lines:
            baseline = env['tk.gantt.baseline'].create({
                'name': _("Baseline from %s", job.filename or job.name),
                'project_id': project.id,
                'baseline_type': 'full' if any(line.cost for _task_id, line in lines) else 'schedule',
                'is_current': True,
                'line_ids': [Command.create({
                    'task_id': task_id,
                    'bl_start': utc(line.start),
                    'bl_end': utc(line.finish),
                    'bl_duration_hours': line.duration_hours,
                    'bl_effort_hours': line.work_hours,
                    'bl_cost': line.cost,
                }) for task_id, line in lines],
            })
            created['baseline'] = baseline.id

        # 8. the whole project, scheduled in this transaction
        env['tk.gantt.scheduler']._tk_schedule_projects(project)
        return {
            'project': project, 'ids': ids, 'effective': effective, 'created': created, 'zone': zone, 'utc': utc,
            'assignments': len(assignment_values), 'resources': resources,
        }

    def _tk_mirror_links(self, link_values):
        """Core "Blocked By" for the new links, in bulk.

        Written task by task (as an edit does), each link costs a task write and core's own loop
        check, which walks the whole chain: minutes for a long plan. The links passed Gantt Master's loop
        check already, so the pairs go into core's table in one insert. Then core computes the task
        states (waiting for an open task) in dependency order, a few tasks at a time: it computes them
        recursively along the chain, and a long chain at once overflows Python's stack.
        """
        Task = self.env['project.task']
        field = Task._fields['depend_on_ids']
        Task.flush_model(['depend_on_ids', 'dependent_ids'])
        successors = [values['successor_task_id'] for values in link_values]
        predecessors = [values['predecessor_task_id'] for values in link_values]
        self.env.cr.execute(SQL(
            "INSERT INTO %s (%s, %s) SELECT * FROM unnest(%s::int[], %s::int[]) ON CONFLICT DO NOTHING",
            SQL.identifier(field.relation), SQL.identifier(field.column1), SQL.identifier(field.column2),
            successors, predecessors,
        ))
        blocked = Task.browse(list(dict.fromkeys(successors)))   # dependency order (links_in_order)
        blocking = Task.browse(list(dict.fromkeys(predecessors)))
        Task.invalidate_model(['depend_on_ids', 'dependent_ids'])
        blocked.modified(['depend_on_ids'])
        blocking.modified(['dependent_ids'])
        for chunk in split_every(LINK_CHUNK, blocked.ids):
            Task.browse(chunk)._recompute_recordset(['state'])
        self.env.flush_all()

    def _tk_task_values(self, task, sequence, project, ids, calendar, effective, utc, deadline_field):
        Task = self.env['project.task']
        start, finish = utc(task.start), utc(task.finish)
        hours = task.duration_hours
        if task.elapsed and start and finish:
            # no elapsed durations in Odoo: the working time between the file's dates
            hours = effective.get_work_hours_count(start, finish, compute_leaves=True)
        uom = task.duration_uom if task.duration_uom in ('hour', 'day', 'week') else 'day'
        per_unit = Task._tk_hours_per_unit_for(effective, uom) or 1.0
        values = {
            'name': task.name,
            'project_id': project.id,
            'parent_id': ids.get(task.parent, False),
            'sequence': sequence,
            'tk_duration': 0.0 if task.milestone or task.summary else round(hours / per_unit, 4),
            'tk_duration_uom': uom,
            'tk_is_milestone': task.milestone,
            'tk_schedule_mode': 'manual' if task.manual else 'auto',
            'tk_constraint_type': task.constraint,
            'tk_constraint_date': utc(task.constraint_date),
            'tk_progress_mode': 'subtask' if task.summary else 'manual',
            'tk_calendar_id': calendar.id,
            deadline_field: utc(task.deadline),
            # nobody by default (core assigns the creator): the file's assignments say who works on it.
            # An empty list, not a clear command: that would stamp an assignment date on every task
            'user_ids': [],
        }
        if not task.summary:
            values.update({
                'tk_progress': task.progress,
                'tk_actual_start': utc(task.actual_start),
                'tk_actual_finish': utc(task.actual_finish),
            })
            if start and finish and finish >= start:
                values.update(tk_start=start, tk_end=finish)
            if task.progress >= 100 and task.actual_finish:
                values['state'] = '1_done'
        if task.notes:
            values['description'] = plaintext2html(task.notes)
        if task.fixed_cost:
            values['tk_fixed_cost'] = task.fixed_cost
        return values

    def _tk_calendar_values(self, plan, calendar, zone):
        """A file calendar as an Odoo working time: its week, and its exceptions as time off."""
        days = dict(self.env['resource.calendar.attendance']._fields['dayofweek']._description_selection(self.env))
        week = calendar.week if calendar.working_days() else {day: ((480, 720), (780, 1020)) for day in range(5)}
        attendances = []
        for day in range(7):
            for start, end in week.get(day, ()):
                attendances.append(Command.create({
                    'name': '%s %02d:%02d–%02d:%02d' % (days[str(day)], start // 60, start % 60, end // 60, end % 60),
                    'dayofweek': str(day),
                    'hour_from': start / 60.0,
                    'hour_to': end / 60.0,
                    'day_period': 'morning' if start < 720 else 'afternoon',
                }))
        return {
            'name': calendar.name,
            'tz': zone.zone,
            'company_id': self.company_id.id,
            'attendance_ids': attendances,
            # the file's days off, not the company's (which a new calendar copies)
            'global_leave_ids': [Command.create(values)
                                 for values in self._tk_leave_values(plan, calendar, None, zone, None)],
        }

    def _tk_leave_values(self, plan, calendar, odoo_calendar, zone, resource):
        """Time off of a file calendar's exceptions: whole days off, and the hours a shorter day
        does not work. Extra working time (on a day off) cannot be time off: noted."""
        out = []

        def add(day_from, minute_from, day_to, minute_to, name):
            local_from = zone.localize(_at(day_from, minute_from))
            local_to = zone.localize(_at(day_to, minute_to))
            values = {
                'name': name or _("Day off"),
                'date_from': local_from.astimezone(pytz.utc).replace(tzinfo=None),
                'date_to': local_to.astimezone(pytz.utc).replace(tzinfo=None),
                'time_type': 'leave',
                'company_id': self.company_id.id,
            }
            if odoo_calendar is not None:
                values['calendar_id'] = odoo_calendar.id
            if resource is not None:
                values['resource_id'] = resource.id
            out.append(values)

        extra = False
        for exception in calendar.exceptions:
            if not exception.periods:
                add(exception.start, 0, exception.end, 1440, exception.name)
                continue
            day = exception.start
            while day <= exception.end:
                normal = calendar.week.get(day.weekday(), ())
                if _subtract(exception.periods, normal):
                    extra = True
                for start, end in _subtract(normal, exception.periods):
                    add(day, start, day, end, exception.name)
                day += timedelta(days=1)
        if extra:
            plan.note('working_exception', calendar=calendar.name)
        return out

    # ------------------------------------------------------------------
    # the report
    # ------------------------------------------------------------------

    def _tk_report(self, plan, result):
        """What the import creates and how Gantt Master's dates compare with the file's (in working days)."""
        project, ids, utc, zone = result['project'], result['ids'], result['utc'], result['zone']
        records = self.env['project.task'].sudo().browse(list(ids.values()))
        dates = {row['id']: row for row in records.read(['tk_start', 'tk_end'])}
        Scheduler = self.env['tk.gantt.scheduler']
        settings = Scheduler._tk_settings()
        around = epoch(utc(plan.start)) if plan.start else epoch(fields.Datetime.now())
        indexes = {}

        def local(value):
            if not value:
                return ''
            return pytz.utc.localize(value).astimezone(zone).strftime('%Y-%m-%d %H:%M')

        compared = same = 0
        rows = []
        for task in plan.tasks:
            if task.summary or not (task.start and task.finish):
                continue
            row = dates.get(ids[task.key])
            if not (row and row['tk_start'] and row['tk_end']):
                continue
            compared += 1
            calendar = result['effective'][task.key]
            if calendar.id not in indexes:
                indexes[calendar.id] = Scheduler._tk_calendar_index(calendar, around, settings)
            index = indexes[calendar.id]
            shifts = []
            for theirs, ours in ((utc(task.start), row['tk_start']), (utc(task.finish), row['tk_end'])):
                if abs((ours - theirs).total_seconds()) <= 60:
                    shifts.append(0.0)
                else:
                    shifts.append(index.working_between(epoch(theirs), epoch(ours)) / 3600.0)
            if all(abs(shift) < 1 / 60.0 for shift in shifts):
                same += 1
                continue
            hours_per_day = index.hours_per_day or 8.0
            rows.append({
                'wbs': task.code,
                'name': task.name,
                'file_start': task.start.strftime('%Y-%m-%d %H:%M'),
                'start': local(row['tk_start']),
                'file_finish': task.finish.strftime('%Y-%m-%d %H:%M'),
                'finish': local(row['tk_end']),
                'start_shift': round(shifts[0] / hours_per_day, 2),
                'finish_shift': round(shifts[1] / hours_per_day, 2),
            })
        rows.sort(key=lambda item: -max(abs(item['start_shift']), abs(item['finish_shift'])))
        finishes = [row['tk_end'] for row in dates.values() if row['tk_end']]
        created = result['created']
        return {
            'project': project.display_name,
            'project_id': project.id,
            'tasks': len(plan.tasks),
            'summaries': sum(1 for task in plan.tasks if task.summary),
            'milestones': sum(1 for task in plan.tasks if task.milestone),
            'links': len(plan.links),
            'assignments': result['assignments'],
            'calendars_created': self.env['resource.calendar'].sudo().browse(created['calendars']).mapped('name'),
            'resources_created': self.env['resource.resource'].sudo().browse(created['resources']).mapped('name'),
            'baseline': bool(created['baseline']),
            'compared': compared,
            'same': same,
            'file_finish': plan.finish.strftime('%Y-%m-%d %H:%M') if plan.finish else '',
            'finish': local(max(finishes)) if finishes else '',
            'differences': rows[:MAX_DIFFERENCES],
            'more': max(0, len(rows) - MAX_DIFFERENCES),
            'notes': self._tk_note_lines(plan.notes),
            'created': created,
        }

    @api.model
    def _tk_note_lines(self, notes):
        """One readable line per kind of note, with a count and a few examples."""
        grouped = {}
        for code, values in notes:
            grouped.setdefault(code, []).append(values)
        lines = []
        for code, items in grouped.items():
            count = sum(item.get('count', 1) for item in items)
            examples = []
            for item in items:
                if 'predecessor' in item and code in ('link_parent', 'link_duplicate'):
                    example = '%s → %s' % (item['predecessor'], item['successor'])
                elif code == 'recurring_exception':
                    example = '%s, %s' % (item.get('name') or '?', item.get('calendar'))
                else:
                    example = item.get('task') or item.get('calendar') or item.get('name') or ''
                if example and example not in examples:
                    examples.append(example)
            text = ', '.join(examples[:3]) + ('…' if len(examples) > 3 else '')
            lines.append(self._tk_note_message(code, count, text))
        return lines

    @api.model
    def _tk_note_message(self, code, count, examples):
        _ = self.env._  # the lambdas below have no `self` to find the language with
        messages = {
            'from_finish': lambda: _("The file is scheduled back from its finish date. Gantt Master schedules from "
                                     "the start: tasks keep their durations and links, their dates can move."),
            'recurring_exception': lambda: _("Recurring calendar exceptions left out (yearly, monthly, weekly): "
                                             "%(count)s (%(examples)s). Add those days off to the working time.",
                                             count=count, examples=examples),
            'work_weeks': lambda: _("Calendars that change their working week during the year keep their default "
                                    "week: %s", examples),
            'resource_week': lambda: _("Resources with a working week of their own use their calendar's week: %s",
                                       examples),
            'working_exception': lambda: _("Extra working time on days off is left out (Odoo working times only "
                                           "take time off): %s", examples),
            'inactive_task': lambda: _("Inactive tasks left out: %(count)s (%(examples)s)",
                                       count=count, examples=examples),
            'external_task': lambda: _("Tasks of other projects left out: %(count)s (%(examples)s)",
                                       count=count, examples=examples),
            'subproject': lambda: _("Inserted projects imported as summary tasks: %(count)s (%(examples)s)",
                                    count=count, examples=examples),
            'milestone_duration': lambda: _("Milestones with a duration imported as tasks: %(count)s (%(examples)s)",
                                            count=count, examples=examples),
            'elapsed_duration': lambda: _("Tasks with an elapsed duration, now lasting the working time between "
                                          "their dates: %(count)s (%(examples)s)", count=count, examples=examples),
            'link_cross_project': lambda: _("Links to other projects left out: %s", count),
            'link_outside': lambda: _("Links to tasks that are not in the file left out: %s", count),
            'link_self': lambda: _("Links of a task to itself left out: %s", count),
            'link_parent': lambda: _("Links between a summary task and its own sub-task left out: %(count)s "
                                     "(%(examples)s)", count=count, examples=examples),
            'link_duplicate': lambda: _("Extra links between the same two tasks left out (one link per pair: the "
                                        "one with the largest lag stays): %(count)s (%(examples)s)",
                                        count=count, examples=examples),
            'empty_wbs': lambda: _("WBS elements without activities left out: %s", count),
            'physical_percent': lambda: _("Activities with a physical %% complete, imported with their duration %% "
                                          "complete so the remaining work stays: %(count)s (%(examples)s)",
                                          count=count, examples=examples),
            'secondary_constraint': lambda: _("Secondary constraints left out (one constraint per task): %(count)s "
                                              "(%(examples)s)", count=count, examples=examples),
            'mandatory_constraint': lambda: _("Mandatory constraints imported as Must Start On / Must Finish On: "
                                              "%(count)s (%(examples)s)", count=count, examples=examples),
            'level_of_effort': lambda: _("Level of effort and WBS summary activities imported as tasks with their "
                                         "own duration: %(count)s (%(examples)s)", count=count, examples=examples),
            'summary_assignment': lambda: _("Assignments on summary tasks left out (assign the sub-tasks): "
                                            "%(count)s (%(examples)s)", count=count, examples=examples),
            'assignment_merged': lambda: _("Assignments of the same resource to the same task merged: %(count)s "
                                           "(%(examples)s)", count=count, examples=examples),
            'assignment_left_out': lambda: _("Assignments of resources left out: %s", count),
        }
        message = messages.get(code)
        return message() if message else code
