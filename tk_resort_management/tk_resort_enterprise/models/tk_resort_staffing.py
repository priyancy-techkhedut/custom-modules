# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Staffing from the forecast (plan 15.2, item 1), on Odoo Planning.

Each property has staffing rules: a role, what drives it (units occupied, minutes of cleaning, arrivals and
departures, or a fixed number), how much one shift covers, the shift's hours, a minimum and a maximum. Every night,
after the forecast, the next days get the open shifts they need; managers give them to people on Planning's Gantt.
Shifts already given to someone are never touched; open shifts made here that are no longer needed are removed.
Activity sessions and spa bookings give shifts to their guide or therapist directly."""
import math
from datetime import datetime, time, timedelta

import pytz

from odoo import Command, api, fields, models

from odoo.addons.tk_resort.models.housekeeping.tk_resort_hk_rounds import DEFAULT_MINUTES

BASES = [('occupied', 'Units Occupied'), ('cleaning', 'Minutes of Cleaning'), ('movements', 'Arrivals and Departures'),
         ('fixed', 'Fixed Number')]
DAYS_AHEAD = 14


class TkResortStaffingRule(models.Model):
    _name = 'tk.resort.staffing.rule'
    _description = 'Staffing Rule'
    _order = 'property_id, sequence, id'

    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='property_id.company_id', store=True)
    role_id = fields.Many2one('planning.role', string='Role', required=True, ondelete='restrict')
    basis = fields.Selection(BASES, string='Driven By', required=True, default='occupied')
    per_shift = fields.Float(string='One Shift Covers', default=15.0,
                             help="Units occupied, minutes of cleaning or arrivals and departures one shift handles.")
    minimum = fields.Integer(string='Minimum Shifts', default=1)
    maximum = fields.Integer(string='Maximum Shifts', default=0, help="0: no maximum.")
    hour_from = fields.Float(string='From', default=8.0, required=True)
    hour_to = fields.Float(string='To', default=16.0, required=True)

    _hours = models.Constraint('CHECK(hour_to > hour_from AND hour_from >= 0 AND hour_to <= 24)',
                               'A shift ends after it starts, within the day.')
    _per_shift = models.Constraint("CHECK(basis = 'fixed' OR per_shift > 0)", 'A shift covers something.')

    def _tk_needed(self, demand):
        """Shifts this rule needs for a day's demand {'occupied', 'cleaning', 'movements'}."""
        self.ensure_one()
        count = self.minimum if self.basis == 'fixed' else math.ceil(demand.get(self.basis, 0) / self.per_shift)
        count = max(count, self.minimum)
        return min(count, self.maximum) if self.maximum else count

    def _tk_shift(self, day):
        """(start, end) of the rule's shift on `day`, in UTC (naive, as Odoo stores datetimes)."""
        self.ensure_one()
        tz = pytz.timezone(self.property_id.tz or 'UTC')

        def at(hours):
            local = tz.localize(datetime.combine(day, time()) + timedelta(hours=hours))
            return local.astimezone(pytz.utc).replace(tzinfo=None)
        return at(self.hour_from), at(self.hour_to)


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_staffing_rule_ids = fields.One2many('tk.resort.staffing.rule', 'property_id', string='Staffing Rules')

    def _tk_staffing_demand(self, days):
        """{day: {'occupied', 'cleaning', 'movements'}}: the forecast (or the books, when higher), the movements on
        the books, the minutes of cleaning they mean."""
        self.ensure_one()
        forecast = {row.date: max(row.forecast, row.on_books) for row in self.env['tk.resort.forecast'].sudo().search(
            [('property_id', '=', self.id), ('unit_type_id', '=', False), ('date', 'in', days)])}
        Reservation = self.env['tk.resort.reservation'].sudo()
        live = ('confirmed', 'checked_in', 'checked_out')
        arrivals = dict(Reservation._read_group([('property_id', '=', self.id), ('state', 'in', live),
                                                 ('date_from', 'in', days)], ['date_from:day'], ['__count']))
        departures = dict(Reservation._read_group([('property_id', '=', self.id), ('state', 'in', live),
                                                   ('date_to', 'in', days)], ['date_to:day'], ['__count']))

        def count(groups, day):
            return next((n for key, n in groups.items() if (key.date() if hasattr(key, 'date') else key) == day), 0)
        demand = {}
        for day in days:
            occupied = forecast.get(day, 0)
            arriving, leaving = count(arrivals, day), count(departures, day)
            staying = max(occupied - arriving, 0)
            demand[day] = {
                'occupied': occupied, 'movements': arriving + leaving,
                'cleaning': leaving * DEFAULT_MINUTES['departure'] + staying * DEFAULT_MINUTES['stayover'],
            }
        return demand

    @api.model
    def _tk_default_staffing(self):
        """Starting rules for properties without any: the resort adjusts the numbers to its own ways."""
        role = lambda name: self.env.ref(f'tk_resort_enterprise.planning_role_{name}', raise_if_not_found=False)
        defaults = [
            ('housekeeping', 'cleaning', 420.0, 1, 0, 8.0, 16.0),
            ('front_desk', 'movements', 30.0, 1, 3, 7.0, 15.0),
            ('front_desk', 'movements', 40.0, 1, 2, 15.0, 23.0),
            ('fb', 'occupied', 20.0, 1, 0, 7.0, 15.0),
        ]
        for prop in self.search([]):
            if prop.tk_staffing_rule_ids or not all(role(name) for name, *_rest in defaults):
                continue
            self.env['tk.resort.staffing.rule'].create([{
                'property_id': prop.id, 'role_id': role(name).id, 'basis': basis, 'per_shift': per_shift,
                'minimum': minimum, 'maximum': maximum, 'hour_from': hour_from, 'hour_to': hour_to,
                'sequence': index,
            } for index, (name, basis, per_shift, minimum, maximum, hour_from, hour_to) in enumerate(defaults)])
        return True

    def action_tk_plan_shifts(self):
        self.check_access('write')
        for prop in self:
            self.env['planning.slot']._tk_plan_property(prop)
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'type': 'success', 'message': self.env._("Shifts planned for the next %(days)s days.", days=DAYS_AHEAD)}}


class PlanningSlot(models.Model):
    _inherit = 'planning.slot'

    tk_property_id = fields.Many2one('tk.resort.property', string='Resort Property', index='btree_not_null')
    tk_rule_id = fields.Many2one('tk.resort.staffing.rule', string='Staffing Rule', ondelete='set null',
                                 index='btree_not_null')
    tk_session_id = fields.Many2one('tk.resort.activity.session', string='Activity Session', ondelete='cascade',
                                    index='btree_not_null')
    tk_spa_booking_id = fields.Many2one('tk.resort.spa.booking', string='Spa Booking', ondelete='cascade',
                                        index='btree_not_null')

    @api.model
    def default_get(self, fields_list):
        """A shift added on Front Desk > Team > Staff Shifts is a resort shift: without its property it was saved
        and then hidden by that screen's filter."""
        res = super().default_get(fields_list)
        if self.env.context.get('tk_staff_shifts') and 'tk_property_id' in fields_list and not res.get('tk_property_id'):
            res['tk_property_id'] = self.env['tk.resort.property']._tk_default_property().id
        return res

    @api.model
    def _tk_plan_property(self, prop, date_from=None, days=DAYS_AHEAD):
        """Open shifts from the rules, shifts of guides and therapists from the bookings, for the coming days."""
        start = date_from or prop.business_date or fields.Date.context_today(self)
        day_list = [start + timedelta(days=i) for i in range(days)]
        demand = prop._tk_staffing_demand(day_list)
        Slot = self.sudo()
        created = Slot.browse()
        for rule in prop.tk_staffing_rule_ids.filtered('active'):
            for day in day_list:
                shift_start, shift_end = rule._tk_shift(day)
                existing = Slot.search([('tk_rule_id', '=', rule.id), ('start_datetime', '=', shift_start)])
                needed = rule._tk_needed(demand[day])
                still_open = existing.filtered(lambda s: not s.resource_ids)
                missing = needed - len(existing)
                if missing > 0:
                    created |= Slot.create([{
                        'tk_rule_id': rule.id, 'tk_property_id': prop.id, 'role_id': rule.role_id.id,
                        'start_datetime': shift_start, 'end_datetime': shift_end,
                        'company_id': prop.company_id.id,
                        'name': self.env._("%(property)s: %(what)s", property=prop.name,
                                           what=self._tk_reason(rule, demand[day])),
                    } for _index in range(missing)])
                elif missing < 0:
                    # fewer needed: open shifts made here go first, given shifts stay
                    still_open[:min(-missing, len(still_open))].unlink()
        created |= self._tk_plan_people(prop, day_list)
        return created

    @api.model
    def _tk_reason(self, rule, demand):
        if rule.basis == 'occupied':
            return self.env._("%(units)s units occupied", units=demand['occupied'])
        if rule.basis == 'cleaning':
            return self.env._("%(minutes)s minutes of cleaning", minutes=demand['cleaning'])
        if rule.basis == 'movements':
            return self.env._("%(moves)s arrivals and departures", moves=demand['movements'])
        return rule.role_id.name

    @api.model
    def _tk_plan_people(self, prop, day_list):
        """A shift for each guide of each activity session and each therapist of each spa booking of these days."""
        Slot = self.sudo()
        start = datetime.combine(day_list[0], time()) - timedelta(days=1)
        end = datetime.combine(day_list[-1], time()) + timedelta(days=2)
        created = Slot.browse()
        guide_role = self.env.ref('tk_resort_enterprise.planning_role_guide', raise_if_not_found=False)
        therapist_role = self.env.ref('tk_resort_enterprise.planning_role_therapist', raise_if_not_found=False)
        sessions = self.env['tk.resort.activity.session'].sudo().search([
            ('property_id', '=', prop.id), ('state', '=', 'scheduled'), ('start', '>=', start), ('start', '<', end)])
        # a guide taken off a session, a session or a booking cancelled: their shifts go
        Slot.search([('tk_property_id', '=', prop.id), ('start_datetime', '>=', start), ('start_datetime', '<', end),
                     '|', ('tk_session_id.state', '=', 'cancelled'),
                     ('tk_spa_booking_id.state', 'in', ('cancelled', 'no_show'))]).unlink()
        for session in sessions:
            have = Slot.search([('tk_session_id', '=', session.id)])
            have.filtered(lambda slot: not slot.resource_ids.employee_id & session.guide_ids).unlink()  # 20.0: resource_ids
            have = have.exists()
            for guide in session.guide_ids - have.resource_ids.employee_id:
                created |= Slot.create({
                    'tk_session_id': session.id, 'tk_property_id': prop.id, 'resource_ids': [Command.set(guide.resource_id.ids)],
                    'role_id': guide_role.id if guide_role else False, 'start_datetime': session.start,
                    'end_datetime': session.end, 'name': session.display_name})
        bookings = self.env['tk.resort.spa.booking'].sudo().search([
            ('property_id', '=', prop.id), ('state', '=', 'confirmed'), ('start', '>=', start), ('start', '<', end)])
        for booking in bookings:
            if not Slot.search_count([('tk_spa_booking_id', '=', booking.id)]):
                created |= Slot.create({
                    'tk_spa_booking_id': booking.id, 'tk_property_id': prop.id,
                    'resource_ids': [Command.set(booking.therapist_id.resource_id.ids)],
                    'role_id': therapist_role.id if therapist_role else False, 'start_datetime': booking.start,
                    'end_datetime': booking.end, 'name': booking.display_name})
        return created


class TkResortForecast(models.Model):
    _inherit = 'tk.resort.forecast'

    @api.model
    def _tk_nightly(self, prop):
        super()._tk_nightly(prop)
        if prop.tk_staffing_rule_ids:
            self.env['planning.slot']._tk_plan_property(prop)
