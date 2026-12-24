# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from collections import defaultdict

from odoo import Command, _, api, fields, models
from odoo.exceptions import ValidationError

from .engine.calendar import HOUR, epoch


class TkGanttAssignment(models.Model):
    _name = 'tk.gantt.assignment'
    _description = 'Gantt Resource Assignment'
    _order = 'task_id, resource_id, id'

    task_id = fields.Many2one('project.task', string='Task', required=True, ondelete='cascade', index=True)
    resource_id = fields.Many2one(
        'resource.resource', string='Resource', required=True, ondelete='restrict', index=True,
        domain="[('company_id', 'in', (company_id, False))]",
        help="A person or a piece of equipment.")
    resource_type = fields.Selection(related='resource_id.resource_type', store=True, string='Resource Type')
    user_id = fields.Many2one(related='resource_id.user_id', store=True, index=True, string='User')
    units = fields.Float(string='Units (%)', default=100.0,
                         help="Share of this resource's working time committed to the task.")
    planned_hours = fields.Float(
        string='Planned Hours', compute='_compute_planned_hours', store=True,
        help="Units % x working hours of the task window on the task calendar.")
    cost_rate = fields.Monetary(string='Hourly Cost', currency_field='currency_id',
                                help="Empty = the resource's default cost (timesheet bridge).")
    company_id = fields.Many2one(related='task_id.company_id', store=True, index=True)
    currency_id = fields.Many2one('res.currency', compute='_compute_currency_id', string='Currency')
    project_id = fields.Many2one(related='task_id.project_id', store=True, index=True, string='Project')
    task_start = fields.Datetime(related='task_id.tk_start', string='Start')
    task_end = fields.Datetime(related='task_id.tk_end', string='Finish')

    _unique_task_resource = models.Constraint(
        'UNIQUE(task_id, resource_id)',
        'This resource is already assigned to the task.',
    )
    _units_positive = models.Constraint(
        'CHECK(units > 0)',
        'Units must be greater than 0 %.',
    )

    @api.depends('company_id')
    def _compute_currency_id(self):
        for assignment in self:
            # a task may have no company (shared project)
            assignment.currency_id = (assignment.company_id or self.env.company).currency_id

    @api.depends('units', 'task_id.tk_start', 'task_id.tk_end', 'task_id.tk_calendar_effective_id')
    def _compute_planned_hours(self):
        """Working hours of the task on its calendar, public holidays out, times the units.
        Through the engine's calendar index (one per calendar, cached by blocks): the same
        hours as calendar.get_work_hours_count(), which took ~3 ms per assignment (Phase 7)."""
        Scheduler = self.env['tk.gantt.scheduler']
        settings = Scheduler._tk_settings()
        indexes = {}
        for assignment in self:
            task = assignment.task_id
            if not (task.tk_start and task.tk_end) or task.tk_end <= task.tk_start:
                assignment.planned_hours = 0.0
                continue
            start, end = epoch(task.tk_start), epoch(task.tk_end)
            calendar = task.tk_calendar_effective_id
            if calendar:
                if calendar.id not in indexes:
                    indexes[calendar.id] = Scheduler._tk_calendar_index(calendar, start, settings)
                hours = indexes[calendar.id].working_between(start, end) / HOUR
            else:
                hours = (end - start) / HOUR
            assignment.planned_hours = hours * (assignment.units or 0.0) / 100.0

    def _tk_hourly_rates(self):
        """{assignment id: hourly cost}: the rate set on the assignment. Hook: the EVM add-on falls
        back to the resource's rate, the timesheet bridge to the employee's."""
        return {assignment.id: assignment.cost_rate or 0.0 for assignment in self}

    @api.depends('resource_id.name', 'task_id.name', 'units')
    def _compute_display_name(self):
        for assignment in self:
            assignment.display_name = '%s – %s (%g %%)' % (
                assignment.resource_id.name or '?', assignment.task_id.name or '?', assignment.units)

    @api.constrains('resource_id', 'task_id')
    def _check_tk_resource_company(self):
        for assignment in self:
            resource_company = assignment.resource_id.company_id
            task_company = assignment.task_id.company_id
            if resource_company and task_company and resource_company != task_company:
                raise ValidationError(_("%(resource)s belongs to another company than the task %(task)s.",
                                        resource=assignment.resource_id.name, task=assignment.task_id.name))

    @api.model
    def _tk_resource_for_user(self, user, company):
        """The user's resource in this company; created when missing, as the hr app does.

        sudo: resources are technical records the user cannot always create.
        """
        Resource = self.env['resource.resource'].sudo().with_context(active_test=False)
        resources = Resource.search([('user_id', '=', user.id)])
        resource = (resources.filtered(lambda r: r.company_id == company)
                    or resources.filtered(lambda r: not r.company_id))[:1]
        if resource:
            return resource
        calendar = company.resource_calendar_id
        return Resource.create({
            'name': user.name,
            'user_id': user.id,
            'resource_type': 'user',
            'company_id': company.id,
            'calendar_id': calendar.id,
            'tz': user.tz or calendar.tz or 'UTC',
        })

    # ------------------------------------------------------------------
    # CRUD: two-way sync with core assignees (ADR-003)
    # ------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        effort = self._tk_effort_before(self.env['project.task'].browse(
            {vals['task_id'] for vals in vals_list if vals.get('task_id')}))
        assignments = super().create(vals_list)
        if not self.env.context.get('tk_gantt_syncing'):
            self._tk_push_users_to_core(add=assignments._tk_user_pairs())
        self.env['project.project']._tk_bump_payload_version(assignments.project_id.ids)
        self._tk_effort_after(effort)
        return assignments

    def write(self, vals):
        moves = {'task_id', 'resource_id'} & vals.keys()
        old_pairs = self._tk_user_pairs() if moves else set()
        projects_before = self.project_id
        effort = {}
        if {'task_id', 'units'} & vals.keys():
            effort = self._tk_effort_before(self.task_id | self.env['project.task'].browse(vals.get('task_id') or []))
        res = super().write(vals)
        if moves and not self.env.context.get('tk_gantt_syncing'):
            new_pairs = self._tk_user_pairs()
            self._tk_push_users_to_core(add=new_pairs - old_pairs, remove=old_pairs - new_pairs)
        self.env['project.project']._tk_bump_payload_version((projects_before | self.project_id).ids)
        self._tk_effort_after(effort)
        return res

    def unlink(self):
        pairs = self._tk_user_pairs()
        project_ids = self.project_id.ids
        effort = self._tk_effort_before(self.task_id)
        res = super().unlink()
        if not self.env.context.get('tk_gantt_syncing'):
            self._tk_push_users_to_core(remove=pairs)
        self.env['project.project']._tk_bump_payload_version(project_ids)
        self._tk_effort_after(effort)
        return res

    # ------------------------------------------------------------------
    # Effort-driven tasks (Phase 5): the work stays, the duration follows the people
    # ------------------------------------------------------------------

    @api.model
    def _tk_effort_before(self, tasks):
        """{task id: (duration hours, total units %)} of the effort-driven tasks among these."""
        if self.env.context.get('tk_gantt_no_effort'):
            return {}
        tasks = tasks.exists().filtered(lambda task: task.tk_effort_driven and not task.tk_is_milestone
                                        and not task.tk_is_summary)
        return {task.id: (task.tk_duration_hours, sum(task.tk_assignment_ids.mapped('units'))) for task in tasks}

    @api.model
    def _tk_effort_after(self, before):
        """Work = duration x units: more people (or more units) make an effort-driven task shorter.
        The first assignment sets the work; removing the last one leaves the duration alone."""
        for task_id, (hours, units_before) in before.items():
            task = self.env['project.task'].browse(task_id).exists()
            if not task:
                continue
            units_after = sum(task.tk_assignment_ids.mapped('units'))
            if not units_before or not units_after or abs(units_after - units_before) < 1e-6:
                continue
            work = hours * units_before / 100.0
            # 6 decimals: adding then removing a person gives the first duration back exactly
            duration = round(work / (units_after / 100.0) / task._tk_hours_per_unit(), 6)
            task.with_context(tk_gantt_command='effort').write({'tk_duration': duration})

    def _tk_user_pairs(self):
        """{(task_id, user_id)} for assignments of people; equipment never touches assignees."""
        return {(a.task_id.id, a.user_id.id) for a in self if a.user_id and a.task_id.project_id}

    @api.model
    def _tk_push_users_to_core(self, add=(), remove=()):
        """Mirror people into core user_ids as the current user (you may only staff tasks you may edit)."""
        commands = defaultdict(list)
        for task_id, user_id in remove:
            commands[task_id].append(Command.unlink(user_id))
        for task_id, user_id in add:
            commands[task_id].append(Command.link(user_id))
        Task = self.env['project.task'].with_context(tk_gantt_syncing=True)
        for task_id, task_commands in commands.items():
            task = Task.browse(task_id).exists()
            if task:
                task.write({'user_ids': task_commands})
