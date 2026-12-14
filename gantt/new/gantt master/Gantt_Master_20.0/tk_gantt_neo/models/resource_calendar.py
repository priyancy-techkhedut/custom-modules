# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""When working time changes, the cached calendar intervals go and the projects
that use the calendar are rescheduled (plan 5.1: leaves do not touch the calendar).

Odoo 20 took the time zone off the working schedule (its intervals follow the company's or the
resource's zone). Gantt Master keeps one per schedule, as on 19: a site in another country than the
company works its own hours, and an imported MS Project calendar keeps the file's zone."""
from datetime import timedelta, timezone
from zoneinfo import ZoneInfo

from odoo import api, fields, models
from odoo.addons.base.models.res_partner import _tz_get

SCHEDULE_FIELDS = {'attendance_ids', 'tz', 'hours_per_day', 'hours_per_week', 'calendar_type', 'leave_ids',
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

    tz = fields.Selection(
        _tz_get, string='Timezone', required=True,
        default=lambda self: self.env.company.tz or self.env.user.tz or 'UTC',
        help="The working hours of this schedule are read in this time zone (Gantt Master).")

    def _tk_zone(self):
        """The schedule's time zone for working-time computations (pytz name)."""
        self.ensure_one()
        return self.tz or self.company_id.tz or self.env.company.tz or 'UTC'

    def _tk_local(self, moment):
        """A moment (naive = UTC, as Odoo stores it) in the schedule's own zone."""
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(ZoneInfo(self._tk_zone()))

    def _tk_work_hours(self, start, end, compute_leaves=True):
        """Working hours between two moments, read in the schedule's zone (Odoo 20's
        get_work_hours_count reads naive datetimes in the company's)."""
        self.ensure_one()
        return self.get_work_hours_count(self._tk_local(start), self._tk_local(end), compute_leaves=compute_leaves)

    def _tk_plan_hours(self, hours, moment, compute_leaves=True):
        """The moment `hours` of working time after (before, if negative) `moment`, in the schedule's
        zone, naive UTC in and out: Odoo 19's plan_hours (Odoo 20's always uses the company's zone)."""
        self.ensure_one()
        start_at = self._tk_local(moment)
        if compute_leaves:
            def intervals(lo, hi):
                return self._work_intervals_batch(lo, hi)[False]
        else:
            def intervals(lo, hi):
                return self._attendance_intervals_batch(lo, hi)[False]

        def utc(value):
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        step = timedelta(days=14)
        if hours >= 0:
            for n in range(100):
                lo = start_at + step * n
                for start, stop, _records in intervals(lo, lo + step):
                    length = (stop - start).total_seconds() / 3600
                    if hours <= length:
                        return utc(start + timedelta(hours=hours))
                    hours -= length
            return False
        hours = -hours
        for n in range(100):
            hi = start_at - step * n
            for start, stop, _records in reversed(intervals(hi - step, hi)):
                length = (stop - start).total_seconds() / 3600
                if hours <= length:
                    return utc(stop - timedelta(hours=hours))
                hours -= length
        return False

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
