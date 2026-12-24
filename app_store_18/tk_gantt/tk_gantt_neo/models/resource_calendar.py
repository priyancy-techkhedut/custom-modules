# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""When working time changes, the cached calendar intervals go and the projects
that use the calendar are rescheduled (plan 5.1: leaves do not touch the calendar)."""
from odoo import api, fields, models
from odoo.tools import float_round

SCHEDULE_FIELDS = {'attendance_ids', 'tz', 'hours_per_day', 'two_weeks_calendar', 'flexible_hours', 'leave_ids',
                   'global_leave_ids', 'full_time_required_hours'}


def _reschedule_users_of(env, calendars):
    env['tk.gantt.scheduler']._tk_clear_calendar_cache()
    if not calendars:
        return
    # sudo: which projects use a calendar is not a user question
    groups = env['project.task'].sudo()._read_group(
        [('tk_calendar_effective_id', 'in', calendars.ids), ('project_id', '!=', False)], ['project_id'])
    env['tk.gantt.scheduler']._tk_queue([project.id for (project,) in groups])


class ResourceCalendar(models.Model):
    _inherit = 'resource.calendar'

    # Odoo 19's resource module has this field; on 18 Gantt Master adds it, computed the same way
    # (a flexible calendar's week is its full-time hours).
    hours_per_week = fields.Float(string='Hours per Week', compute='_compute_hours_per_week', store=True,
                                  readonly=False, copy=False)

    @api.depends('attendance_ids', 'attendance_ids.hour_from', 'attendance_ids.hour_to', 'two_weeks_calendar',
                 'flexible_hours', 'full_time_required_hours')
    def _compute_hours_per_week(self):
        for calendar in self:
            if calendar.flexible_hours:
                calendar.hours_per_week = calendar.full_time_required_hours
                continue
            hours = sum(attendance.hour_to - attendance.hour_from for attendance in calendar._get_global_attendances())
            calendar.hours_per_week = float_round(hours / 2 if calendar.two_weeks_calendar else hours,
                                                  precision_digits=2)

    def write(self, vals):
        res = super().write(vals)
        if SCHEDULE_FIELDS & vals.keys():
            _reschedule_users_of(self.env, self)
        return res


class ResourceCalendarAttendance(models.Model):
    _inherit = 'resource.calendar.attendance'

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        _reschedule_users_of(self.env, records.calendar_id)
        return records

    def write(self, vals):
        calendars = self.calendar_id
        res = super().write(vals)
        _reschedule_users_of(self.env, calendars | self.calendar_id)
        return res

    def unlink(self):
        calendars = self.calendar_id
        res = super().unlink()
        _reschedule_users_of(self.env, calendars)
        return res


class ResourceCalendarLeaves(models.Model):
    _inherit = 'resource.calendar.leaves'

    def _tk_scheduling_calendars(self):
        """Global leaves move tasks; a person's time off only changes their capacity."""
        global_leaves = self.filtered(lambda leave: not leave.resource_id)
        calendars = global_leaves.calendar_id
        if global_leaves.filtered(lambda leave: not leave.calendar_id):
            calendars |= self.env['resource.calendar'].sudo().search(
                [('company_id', 'in', global_leaves.company_id.ids + [False])])
        return calendars

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        _reschedule_users_of(self.env, records._tk_scheduling_calendars())
        return records

    def write(self, vals):
        calendars = self._tk_scheduling_calendars()
        res = super().write(vals)
        _reschedule_users_of(self.env, calendars | self._tk_scheduling_calendars())
        return res

    def unlink(self):
        calendars = self._tk_scheduling_calendars()
        res = super().unlink()
        _reschedule_users_of(self.env, calendars)
        return res
