# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import uuid
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.fields import Domain
from odoo.exceptions import AccessError, ValidationError
from odoo.tools import SQL

from .project_project import CALENDAR_DOMAIN

CONSTRAINT_TYPES = [
    ('asap', 'As Soon As Possible'),
    ('alap', 'As Late As Possible'),
    ('snet', 'Start No Earlier Than'),
    ('snlt', 'Start No Later Than'),
    ('fnet', 'Finish No Earlier Than'),
    ('fnlt', 'Finish No Later Than'),
    ('mso', 'Must Start On'),
    ('mfo', 'Must Finish On'),
]
DATED_CONSTRAINTS = ('snet', 'snlt', 'fnet', 'fnlt', 'mso', 'mfo')
# while the scheduler writes many tasks, log rows and version bumps are collected
# here (cr.cache is per transaction) and written once at the end
LOG_BUFFER = 'tk_gantt_neo.log_buffer'
VERSION_BUFFER = 'tk_gantt_neo.version_buffer'


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # --- Schedule (ADR-001). Written by the engine: never tracked in chatter ---
    tk_start = fields.Datetime(string='Scheduled Start', index=True, copy=False)
    tk_end = fields.Datetime(string='Scheduled Finish', index=True, copy=False)
    tk_duration = fields.Float(string='Duration', help="Working time, in the unit next to it.")
    tk_duration_uom = fields.Selection([
        ('hour', 'Hours'),
        ('day', 'Days'),
        ('week', 'Weeks'),
    ], string='Duration Unit', default='day', required=True)
    tk_duration_hours = fields.Float(
        string='Duration (h)', compute='_compute_tk_duration_hours', store=True,
        help="Duration in working hours on the effective calendar. The scheduler uses this.")

    # --- Scheduling behaviour (user choices) ---
    tk_schedule_mode = fields.Selection([
        ('auto', 'Auto Scheduled'),
        ('manual', 'Manually Scheduled'),
    ], string='Schedule Mode', default='auto', required=True, tracking=True)
    tk_constraint_type = fields.Selection(
        CONSTRAINT_TYPES, string='Constraint', default='asap', required=True, tracking=True)
    tk_constraint_date = fields.Datetime(string='Constraint Date', copy=False)
    tk_effort_driven = fields.Boolean(
        string='Effort Driven', help="Duration changes when resource units change (Allocated Time stays).")
    tk_locked = fields.Boolean(string='Locked', help="Excluded from auto-reschedule and levelling.")
    tk_level_start = fields.Datetime(
        string='Levelling Delay Until', copy=False,
        help="Set by resource levelling: the task does not start before this moment, so its people are not "
             "over-allocated. Moving the task yourself, or Clear Levelling, removes it.")

    # --- Links (ADR-002) ---
    tk_predecessor_link_ids = fields.One2many('tk.gantt.link', 'successor_task_id', string='Predecessors')
    tk_successor_link_ids = fields.One2many('tk.gantt.link', 'predecessor_task_id', string='Successors')

    # --- Calendar: task, else project, else company ---
    tk_calendar_id = fields.Many2one(
        'resource.calendar', string='Task Calendar',
        domain=CALENDAR_DOMAIN,
        help="Overrides the project's scheduling calendar for this task only.")
    tk_calendar_effective_id = fields.Many2one(
        'resource.calendar', string='Effective Calendar',
        compute='_compute_tk_calendar_effective_id', store=True)

    # --- Network analysis: engine output (Phase 2), stored, never tracked ---
    tk_early_start = fields.Datetime(string='Early Start', readonly=True, copy=False)
    tk_early_finish = fields.Datetime(string='Early Finish', readonly=True, copy=False)
    tk_late_start = fields.Datetime(string='Late Start', readonly=True, copy=False)
    tk_late_finish = fields.Datetime(string='Late Finish', readonly=True, copy=False)
    tk_total_float_hours = fields.Float(
        string='Total Float (h)', readonly=True, copy=False, index=True,
        help="Signed working hours the task can slip without moving the project finish.")
    tk_free_float_hours = fields.Float(
        string='Free Float (h)', readonly=True, copy=False,
        help="Working hours the task can slip without moving any successor.")
    tk_total_float_days = fields.Float(string='Total Float (d)', compute='_compute_tk_float_days')
    tk_free_float_days = fields.Float(string='Free Float (d)', compute='_compute_tk_float_days')
    tk_is_critical = fields.Boolean(string='Critical', readonly=True, copy=False, index=True)

    # --- Structure ---
    tk_wbs_code = fields.Char(
        string='WBS', compute='_compute_tk_outline',
        help="Outline number, from the order of tasks and sub-tasks (sequence, then creation).")
    tk_level = fields.Integer(string='Outline Level', compute='_compute_tk_outline')
    tk_is_summary = fields.Boolean(string='Summary Task', compute='_compute_tk_is_summary', store=True)
    tk_is_milestone = fields.Boolean(
        string='Schedule Milestone',
        help="A zero-duration event in the schedule. Not the same as a Project milestone.")

    # --- Progress and actuals (ADR-005) ---
    tk_progress = fields.Float(string='% Complete', aggregator='avg', copy=False)
    tk_progress_mode = fields.Selection([
        ('manual', 'Manual'),
        ('subtask', 'Rolled up from Sub-tasks'),
    ], string='Progress From', default='manual', required=True)
    tk_actual_start = fields.Datetime(string='Actual Start', copy=False)
    tk_actual_finish = fields.Datetime(string='Actual Finish', copy=False)

    # --- Resources (ADR-003) ---
    tk_assignment_ids = fields.One2many('tk.gantt.assignment', 'task_id', string='Resource Assignments')

    # --- Housekeeping ---
    tk_can_plan = fields.Boolean(string='Can Plan in Gantt Master', compute='_compute_tk_can_plan',
                                 help="The current user may edit the schedule in Gantt Master screens.")
    tk_color_override = fields.Char(string='Bar Colour')
    tk_schedule_version = fields.Integer(
        string='Schedule Version', readonly=True, copy=False,
        help="Bumped on every change of start, finish or duration. Used to detect concurrent edits.")

    _tk_duration_positive = models.Constraint(
        'CHECK(tk_duration IS NULL OR tk_duration >= 0)',
        'The duration cannot be negative.',
    )
    _tk_progress_range = models.Constraint(
        'CHECK(tk_progress IS NULL OR (tk_progress >= 0 AND tk_progress <= 100))',
        'The % complete must be between 0 and 100.',
    )

    # ------------------------------------------------------------------
    # Hooks: bridges override these instead of hardcoding field names
    # ------------------------------------------------------------------

    @api.model
    def _tk_gantt_date_fields(self):
        """Which fields hold the schedule (ADR-001). The Enterprise bridge overrides it."""
        return {'start': 'tk_start', 'end': 'tk_end', 'deadline': 'date_deadline'}

    @api.model
    def _tk_gantt_version_fields(self):
        """A change of these fields bumps tk_schedule_version (ADR-004)."""
        return {'tk_start', 'tk_end', 'tk_duration', 'tk_duration_uom'}

    @api.model
    def _tk_gantt_logged_fields(self):
        """A change of these fields is written to the change log."""
        return self._tk_gantt_version_fields() | {
            'tk_schedule_mode', 'tk_constraint_type', 'tk_constraint_date', 'tk_progress',
            'tk_actual_start', 'tk_actual_finish', 'tk_locked', 'tk_level_start',
        }

    @api.model
    def _tk_gantt_schedule_fields(self):
        """A change of these fields reschedules the project when the transaction commits."""
        return self._tk_gantt_logged_fields() | {
            'tk_calendar_id', 'tk_is_milestone', 'parent_id', 'project_id', 'active', 'state',
            'depend_on_ids', 'dependent_ids', self._tk_gantt_date_fields()['deadline'],
        }

    @api.model
    def _tk_date_keys(self, vals):
        """(start key, end key) present in vals, native aliases included (Enterprise Gantt)."""
        aliases = self._tk_gantt_log_aliases()
        start_keys = ['tk_start'] + [key for key, target in aliases.items() if target == 'tk_start']
        end_keys = ['tk_end'] + [key for key, target in aliases.items() if target == 'tk_end']
        return (next((key for key in start_keys if key in vals), None),
                next((key for key in end_keys if key in vals), None))

    @api.model
    def _tk_to_native(self, vals):
        """Where the dates live in native fields (Enterprise), write those directly:
        one write, one version bump, one log row (a related field would write twice)."""
        aliases = self._tk_gantt_log_aliases()
        if not aliases:
            return vals
        out = dict(vals)
        for native, target in aliases.items():
            if target in out and native not in out:
                out[native] = out.pop(target)
        return out

    @api.model
    def _tk_gantt_log_aliases(self):
        """{native field: Gantt Master field}: log a native field under the field it
        stands for, so the log reads the same on every edition. Bridges fill it."""
        return {}

    @api.model
    def _tk_default_hours_per_day(self):
        return self.env['ir.config_parameter'].sudo().get_float('tk_gantt_neo.default_hours_per_day', 8.0) or 8.0

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------

    @api.depends_context('uid')
    def _compute_tk_can_plan(self):
        can_plan = self.env.user.has_group('tk_gantt_neo.group_gantt_planner')
        for task in self:
            task.tk_can_plan = can_plan

    @api.depends('tk_calendar_id', 'project_id.tk_calendar_id', 'company_id.resource_calendar_id',
                 'project_id.company_id.resource_calendar_id')
    def _compute_tk_calendar_effective_id(self):
        for task in self:
            # a project may have no company (shared): fall back to the current company
            company = task.company_id or task.project_id.company_id or self.env.company
            task.tk_calendar_effective_id = (
                task.tk_calendar_id or task.project_id.tk_calendar_id or company.resource_calendar_id
            )

    @api.depends('tk_duration', 'tk_duration_uom', 'tk_is_milestone',
                 'tk_calendar_effective_id.hours_per_day', 'tk_calendar_effective_id.hours_per_week')
    def _compute_tk_duration_hours(self):
        for task in self:
            if task.tk_is_milestone:
                task.tk_duration_hours = 0.0
                continue
            task.tk_duration_hours = (task.tk_duration or 0.0) * task._tk_hours_per_unit()

    def _tk_hours_per_unit(self, uom=None):
        """Working hours in one hour / day / week of this task's calendar."""
        self.ensure_one()
        return self._tk_hours_per_unit_for(self.tk_calendar_effective_id, uom or self.tk_duration_uom)

    @api.model
    def _tk_hours_per_unit_for(self, calendar, uom):
        icp = self.env['ir.config_parameter'].sudo()
        hours_per_day = calendar.hours_per_day or (icp.get_float('tk_gantt_neo.default_hours_per_day', 8.0) or 8.0)
        if uom == 'hour':
            return 1.0
        if uom == 'week':
            return calendar.hours_per_week or hours_per_day * (
                icp.get_float('tk_gantt_neo.default_days_per_week', 5.0) or 5.0)
        return hours_per_day

    @api.depends('tk_total_float_hours', 'tk_free_float_hours', 'tk_calendar_effective_id.hours_per_day')
    def _compute_tk_float_days(self):
        default_hpd = self._tk_default_hours_per_day()
        for task in self:
            hours_per_day = task.tk_calendar_effective_id.hours_per_day or default_hpd
            task.tk_total_float_days = task.tk_total_float_hours / hours_per_day
            task.tk_free_float_days = task.tk_free_float_hours / hours_per_day

    @api.depends('child_ids')
    def _compute_tk_is_summary(self):
        for task in self:
            task.tk_is_summary = bool(task.child_ids)

    @api.depends('parent_id', 'sequence', 'project_id')
    def _compute_tk_outline(self):
        """Outline number "1.2.3" from the task tree, ordered by (sequence, id).

        Not stored: a stored outline would recompute every sibling on each
        kanban reorder. The Gantt payload builds it in one pass instead.
        """
        siblings_cache = {}

        def position(node):
            key = (node.parent_id.id, node.project_id.id)
            if key not in siblings_cache:
                domain = [('parent_id', '=', node.parent_id.id)]
                if not node.parent_id:
                    domain.append(('project_id', '=', node.project_id.id))
                # sudo: the outline number must be the same for every user
                siblings = self.sudo().search(domain).sorted(lambda t: (t.sequence, t.id))
                siblings_cache[key] = siblings.ids
            ids = siblings_cache[key]
            return ids.index(node.id) + 1 if node.id in ids else 0

        for task in self:
            if not task.id or not task.project_id:
                task.tk_wbs_code = False
                task.tk_level = 0
                continue
            numbers = []
            node = task
            while node:
                numbers.append(position(node))
                node = node.parent_id
            task.tk_wbs_code = '.'.join(str(n) for n in reversed(numbers))
            task.tk_level = len(numbers)

    # ------------------------------------------------------------------
    # Constraints and onchanges
    # ------------------------------------------------------------------

    @api.constrains('tk_start', 'tk_end')
    def _check_tk_dates(self):
        for task in self:
            if task.tk_start and task.tk_end and task.tk_end < task.tk_start:
                raise ValidationError(_("Task \"%s\": the scheduled finish is before the scheduled start.", task.name))

    @api.constrains('tk_actual_start', 'tk_actual_finish')
    def _check_tk_actual_dates(self):
        for task in self:
            if task.tk_actual_start and task.tk_actual_finish and task.tk_actual_finish < task.tk_actual_start:
                raise ValidationError(_("Task \"%s\": the actual finish is before the actual start.", task.name))

    @api.constrains('tk_constraint_type', 'tk_constraint_date')
    def _check_tk_constraint_date(self):
        for task in self:
            if task.tk_constraint_type in DATED_CONSTRAINTS and not task.tk_constraint_date:
                raise ValidationError(_("Task \"%s\": the constraint \"%s\" needs a constraint date.",
                                        task.name, dict(CONSTRAINT_TYPES)[task.tk_constraint_type]))

    @api.onchange('tk_is_milestone')
    def _onchange_tk_is_milestone(self):
        if self.tk_is_milestone:
            self.tk_duration = 0.0

    @api.onchange('tk_constraint_type')
    def _onchange_tk_constraint_type(self):
        if self.tk_constraint_type not in DATED_CONSTRAINTS:
            self.tk_constraint_date = False

    # ------------------------------------------------------------------
    # CRUD: keep core and Gantt Master in sync, log and version schedule changes
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        ctx = self.env.context
        if not (ctx.get('tk_gantt_engine') or ctx.get('tk_gantt_syncing')):
            vals_list = [self._tk_to_native(self._tk_user_date_vals_create(vals)) for vals in vals_list]
        tasks = super().create(vals_list)
        self.env['tk.gantt.scheduler']._tk_queue(tasks.project_id.ids)
        if not self.env.context.get('tk_gantt_syncing'):
            in_project = tasks.filtered('project_id')
            with_deps = in_project.filtered(lambda t: t.depend_on_ids or t.dependent_ids)
            if with_deps:
                (with_deps | with_deps.with_context(active_test=False).dependent_ids)._tk_sync_links_from_core()
            in_project.filtered('user_ids')._tk_sync_assignments_from_users()
        self.env['project.project']._tk_bump_payload_version(tasks.project_id.ids)
        return tasks

    def _tk_viewer_only(self):
        user = self.env.user
        return (not self.env.su and user.has_group('tk_gantt_neo.group_gantt_viewer')
                and not user.has_group('tk_gantt_neo.group_gantt_planner'))

    def _access_domain(self, operation):
        """Gantt Master Viewers look at plans: they may not create tasks or sub-tasks (nor duplicate one),
        although the Project / User right their role includes would let them. Odoo 20 asks the model's
        access domain whether "New" shows, so a false domain hides it in the views too."""
        domain = super()._access_domain(operation)
        if operation == 'create' and self._tk_viewer_only():
            return Domain.FALSE
        return domain

    def check_access(self, operation):
        if operation == 'create' and self._tk_viewer_only():
            raise self._tk_viewer_create_error()
        return super().check_access(operation)

    def _tk_viewer_create_error(self):
        return AccessError(_("Gantt Master Viewers cannot create tasks or sub-tasks. "
                             "Ask an administrator for the Gantt Master Planner role."))

    def write(self, vals):
        ctx = self.env.context
        if (not (ctx.get('tk_gantt_engine') or ctx.get('tk_gantt_syncing') or ctx.get('tk_gantt_actuals_translated'))
                and {'tk_actual_start', 'tk_actual_finish'} & vals.keys() and 'tk_duration' not in vals):
            translated = [(task, task._tk_actual_duration_vals(vals)) for task in self]
            if any(task_vals != vals for _task, task_vals in translated):
                for task, task_vals in translated:
                    task.with_context(tk_gantt_actuals_translated=True).write(task_vals)
                return True
        if (not (ctx.get('tk_gantt_engine') or ctx.get('tk_gantt_syncing') or ctx.get('tk_gantt_dates_translated'))
                and any(self._tk_date_keys(vals))):
            translated = [(task, task._tk_to_native(task._tk_user_date_vals(vals))) for task in self]
            if any(task_vals != vals for _task, task_vals in translated):
                for task, task_vals in translated:
                    task.with_context(tk_gantt_dates_translated=True).write(task_vals)
                return True
        syncing = ctx.get('tk_gantt_syncing')
        logged = [fname for fname in self._tk_gantt_logged_fields() if fname in vals]
        versioned = self._tk_gantt_version_fields() & vals.keys()
        old_values = {}
        if logged and not ctx.get('tk_gantt_skip_log'):
            old_values = {task.id: {fname: task[fname] for fname in logged} for task in self}
        dependents_before = self.env['project.task']
        if not syncing and 'dependent_ids' in vals:
            dependents_before = self.with_context(active_test=False).dependent_ids
        projects_before = self.project_id

        res = super().write(vals)

        if not syncing:
            if {'depend_on_ids', 'dependent_ids', 'project_id'} & vals.keys():
                affected = self | dependents_before
                if {'dependent_ids', 'project_id'} & vals.keys():
                    affected |= self.with_context(active_test=False).dependent_ids
                affected._tk_sync_links_from_core()
            if {'user_ids', 'project_id'} & vals.keys():
                self._tk_sync_assignments_from_users()
        if old_values:
            changed = self._tk_log_changes(old_values)
            versioned_tasks = self.filtered(lambda t: set(changed.get(t.id, ())) & versioned)
        else:
            versioned_tasks = self if versioned else self.browse()
        versioned_tasks._tk_bump_schedule_version()
        if 'project_id' in vals:
            self.env['project.project']._tk_bump_payload_version((projects_before | self.project_id).ids)
        if self._tk_gantt_schedule_fields() & vals.keys():
            self.env['tk.gantt.scheduler']._tk_queue((projects_before | self.project_id).ids)
        return res

    def unlink(self):
        project_ids = self.project_id.ids
        res = super().unlink()
        self.env['project.project']._tk_bump_payload_version(project_ids)
        self.env['tk.gantt.scheduler']._tk_queue(project_ids)
        return res

    # ------------------------------------------------------------------
    # What a person means by typing dates (MS Project behaviour)
    # ------------------------------------------------------------------

    def _tk_user_date_vals(self, vals):
        """A new start on an auto-scheduled task means "not before": a Start No Earlier
        Than constraint, or the scheduler would move it straight back. A new finish
        changes the duration (like dragging the end of a bar)."""
        self.ensure_one()
        start_key, end_key = self._tk_date_keys(vals)
        if not (start_key or end_key) or self.tk_is_summary:
            return vals
        start = fields.Datetime.to_datetime(vals[start_key]) if start_key else self.tk_start
        end = fields.Datetime.to_datetime(vals[end_key]) if end_key else self.tk_end
        if start_key and end_key and start and end and end < start:
            # refused here with a clear message, before any database check (Enterprise has one)
            raise ValidationError(_("Task \"%s\": the scheduled finish is before the scheduled start.", self.name))
        calendar = self.env['resource.calendar'].browse(vals['tk_calendar_id']) if vals.get(
            'tk_calendar_id') else self.tk_calendar_effective_id
        uom = vals.get('tk_duration_uom', self.tk_duration_uom)
        duration_hours = (vals['tk_duration'] * self._tk_hours_per_unit_for(calendar, uom)
                          if 'tk_duration' in vals else self.tk_duration_hours)
        return self._tk_date_vals(vals, start_key and start, end_key and end, start, calendar,
                                  vals.get('tk_schedule_mode', self.tk_schedule_mode),
                                  vals.get('tk_is_milestone', self.tk_is_milestone), uom, duration_hours)

    def _tk_actual_duration_vals(self, vals):
        """A task with an actual start and an actual finish took that long: its duration becomes the
        working time between them (MS Project's actual duration), so it matches its bar."""
        self.ensure_one()
        start = fields.Datetime.to_datetime(vals['tk_actual_start']) if 'tk_actual_start' in vals \
            else self.tk_actual_start
        finish = fields.Datetime.to_datetime(vals['tk_actual_finish']) if 'tk_actual_finish' in vals \
            else self.tk_actual_finish
        if not (start and finish) or finish < start or self.tk_is_summary \
                or vals.get('tk_is_milestone', self.tk_is_milestone):
            return vals
        calendar = self.tk_calendar_effective_id
        uom = vals.get('tk_duration_uom', self.tk_duration_uom) or 'day'
        if calendar:
            hours = calendar._tk_work_hours(start, finish)
        else:
            hours = (finish - start).total_seconds() / 3600.0
        return dict(vals, tk_duration=round(hours / self._tk_hours_per_unit_for(calendar, uom), 4))

    @api.model
    def _tk_user_date_vals_create(self, vals):
        start_key, end_key = self._tk_date_keys(vals)
        if not (start_key or end_key):
            return vals
        start = fields.Datetime.to_datetime(vals[start_key]) if start_key else False
        end = fields.Datetime.to_datetime(vals[end_key]) if end_key else False
        project = self.env['project.project'].browse(vals.get('project_id') or self.env.context.get('default_project_id'))
        calendar = (self.env['resource.calendar'].browse(vals['tk_calendar_id']) if vals.get('tk_calendar_id')
                    else project._tk_calendar() if project else self.env.company.resource_calendar_id)
        uom = vals.get('tk_duration_uom', 'day')
        return self._tk_date_vals(vals, start, end, start, calendar, vals.get('tk_schedule_mode', 'auto'),
                                  vals.get('tk_is_milestone', False), uom,
                                  (vals.get('tk_duration') or 0.0) * self._tk_hours_per_unit_for(calendar, uom))

    @api.model
    def _tk_date_vals(self, vals, new_start, new_end, start, calendar, mode, milestone, uom, duration_hours):
        out = dict(vals)
        if new_start and mode == 'auto' and 'tk_constraint_type' not in vals:
            out.update(tk_constraint_type='snet', tk_constraint_date=new_start)
        if new_start and 'tk_level_start' not in vals:
            out['tk_level_start'] = False  # placed by hand: the levelling delay no longer applies
        if new_start and not new_end:
            # the bar moves: the finish follows, the duration stays
            hours = 0.0 if milestone else duration_hours
            if hours and calendar:
                out['tk_end'] = calendar._tk_plan_hours(hours, new_start)
            else:
                out['tk_end'] = new_start + timedelta(hours=hours)
        if new_end and start and new_end >= start and not milestone and 'tk_duration' not in vals:
            if calendar:
                hours = calendar._tk_work_hours(start, new_end)
            else:
                hours = (new_end - start).total_seconds() / 3600.0
            # 4 decimals: 13 h is 1.625 days, not 1.63 (2 decimals would move the finish by minutes)
            out['tk_duration'] = round(hours / self._tk_hours_per_unit_for(calendar, uom or 'day'), 4)
        return out

    def _resolve_copied_dependencies(self, copied_tasks):
        """Copies keep their links, with type and lag, on the right tasks (ADR-002).

        Core pairs originals and copies by position in child_ids, which is
        sorted "id desc" last: sub-tasks with equal priority, sequence and
        deadline come out swapped, and core then copies "Blocked By" onto the
        wrong copies. We pair by creation order instead and repair the links
        (which also repairs "Blocked By" through the sync).
        """
        res = super()._resolve_copied_dependencies(copied_tasks)
        mapping = self._tk_copy_mapping(copied_tasks)
        copies = self.browse([task.id for task in mapping.values()])
        # sudo: the user may copy these tasks, so the copies' links follow them
        # even for a Project user without Gantt Master rights
        Link = self.env['tk.gantt.link'].sudo()
        originals = list(mapping)
        expected = {}
        for old in Link._tk_touching(originals):
            predecessor = mapping.get(old.predecessor_task_id.id, old.predecessor_task_id)
            successor = mapping.get(old.successor_task_id.id, old.successor_task_id)
            expected[(predecessor.id, successor.id)] = old
        current = {
            (link.predecessor_task_id.id, link.successor_task_id.id): link
            for link in Link._tk_touching(copies.ids)
        }
        Link.browse([link.id for pair, link in current.items() if pair not in expected]).unlink()
        to_create = []
        for pair, old in expected.items():
            if pair in current:
                current[pair].with_context(tk_gantt_syncing=True).write(old._tk_copy_values())
            else:
                to_create.append(dict(old._tk_copy_values(), predecessor_task_id=pair[0], successor_task_id=pair[1]))
        if to_create:
            Link.create(to_create)
        return res

    def _tk_copy_mapping(self, copied_tasks):
        """{original id: copy}. Sub-task copies are created in the order of the
        original child_ids, so sorting the copies by id gives the same order."""
        mapping = {}
        for original, copy in zip(self, copied_tasks):
            mapping[original.id] = copy
            if original.child_ids:
                mapping.update(original.child_ids._tk_copy_mapping(copy.child_ids.sorted('id')))
        return mapping

    def _tk_log_changes(self, old_values):
        """Write one change-log row per changed field. Returns {task_id: [fnames]}."""
        ctx = self.env.context
        batch_uid = ctx.get('tk_gantt_batch') or uuid.uuid4().hex
        source = ctx.get('tk_gantt_source') or 'form'
        aliases = self._tk_gantt_log_aliases()
        entries, changed = [], {}
        for task in self:
            for fname, old in old_values.get(task.id, {}).items():
                new = task[fname]
                if old == new:
                    continue
                changed.setdefault(task.id, []).append(fname)
                entries.append(dict(
                    task._tk_log_base_values(),
                    batch_uid=batch_uid,
                    source=source,
                    command=ctx.get('tk_gantt_command') or 'write',
                    **self.env['tk.gantt.change.log']._tk_value_fields(
                        task._fields[aliases.get(fname, fname)], old, new),
                ))
        if entries:
            buffer = self.env.cr.cache.get(LOG_BUFFER)
            if buffer is not None:
                buffer.extend(entries)
            else:
                self.env['tk.gantt.change.log']._tk_log(entries)
        return changed

    def _tk_log_base_values(self):
        self.ensure_one()
        return {
            'task_id': self.id,
            'task_name': self.name,
            'project_id': self.project_id.id,
            'company_id': (self.company_id or self.project_id.company_id or self.env.company).id,
        }

    def _tk_bump_schedule_version(self):
        """Plain SQL counter (ADR-004): not a user edit, no write_date, no recompute."""
        if not self:
            return
        buffer = self.env.cr.cache.get(VERSION_BUFFER)
        if buffer is not None:
            buffer.update(self.ids)
            return
        self.env.cr.execute(SQL(
            "UPDATE project_task SET tk_schedule_version = COALESCE(tk_schedule_version, 0) + 1 WHERE id = ANY(%s)",
            self.ids,
        ))
        self.invalidate_recordset(['tk_schedule_version'])
        self.env['project.project']._tk_bump_payload_version(self.project_id.ids)

    # ------------------------------------------------------------------
    # Two-way sync with core (ADR-002, ADR-003)
    # ------------------------------------------------------------------

    def _tk_sync_links_from_core(self):
        """Make tk.gantt.link match core "Blocked By" for these tasks as successors.

        Reads the relation table directly so archived predecessors are not
        mistaken for removed ones.
        sudo: a Project user editing "Blocked By" already passed core access
        checks and must not be stopped by Gantt Master rights.
        """
        tasks = self.filtered('project_id')
        if not tasks:
            return
        field = self._fields['depend_on_ids']
        self.env['project.task'].flush_model(['depend_on_ids'])
        self.env.cr.execute(SQL(
            "SELECT %s, %s FROM %s WHERE %s = ANY(%s)",
            SQL.identifier(field.column2), SQL.identifier(field.column1), SQL.identifier(field.relation),
            SQL.identifier(field.column1), tasks.ids,
        ))
        wanted = set(self.env.cr.fetchall())  # {(predecessor_id, successor_id)}
        Link = self.env['tk.gantt.link'].sudo().with_context(tk_gantt_syncing=True)
        have = {
            (link.predecessor_task_id.id, link.successor_task_id.id): link
            for link in Link.search([('successor_task_id', 'in', tasks.ids)])
        }
        stale = Link.browse([link.id for pair, link in have.items() if pair not in wanted])
        stale.unlink()
        missing = sorted(wanted - have.keys())
        if missing:
            Link.create(Link._tk_filter_syncable_pairs(missing))

    def _tk_sync_assignments_from_users(self):
        """Make person assignments match core assignees (tasks in a project only).

        sudo: same reason as links; assignees were set through core rights.
        """
        tasks = self.sudo().with_context(active_test=False).filtered('project_id')
        if not tasks:
            return
        Assignment = self.env['tk.gantt.assignment'].sudo().with_context(tk_gantt_syncing=True)
        have = {}
        for assignment in Assignment.search([('task_id', 'in', tasks.ids), ('user_id', '!=', False)]):
            have.setdefault(assignment.task_id.id, {})[assignment.user_id.id] = assignment
        resources = {}
        to_create, to_remove = [], Assignment.browse()
        for task in tasks:
            current = have.get(task.id, {})
            for user in task.user_ids:
                if user.id in current:
                    continue
                company = task.company_id or task.project_id.company_id or user.company_id
                key = (user.id, company.id)
                if key not in resources:
                    resources[key] = Assignment._tk_resource_for_user(user, company)
                to_create.append({'task_id': task.id, 'resource_id': resources[key].id})
            for user_id, assignment in current.items():
                if user_id not in task.user_ids.ids:
                    to_remove |= assignment
        to_remove.unlink()
        if to_create:
            Assignment.create(to_create)
