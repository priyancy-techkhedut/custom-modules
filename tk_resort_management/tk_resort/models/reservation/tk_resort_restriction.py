# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError

NEUTRAL = {'min_stay': 0, 'max_stay': 0, 'closed_arrival': False, 'closed_departure': False, 'stop_sell': False}


class TkResortRestriction(models.Model):
    """What may be sold on one date, like a channel manager's daily restrictions.

    Empty unit type or plan: the row applies to every type or plan of the property. When several rows
    apply, the strictest wins: the highest minimum stay, the lowest maximum, any closure or stop-sell.
    Minimum and maximum stays are read on the arrival date."""
    _name = 'tk.resort.restriction'
    _description = 'Restriction per Date'
    _order = 'date, property_id, unit_type_id, rate_plan_id'
    _check_company_auto = True

    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='cascade', check_company=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', ondelete='cascade',
                                   domain="[('property_id', '=', property_id)]", help="Empty: every unit type.")
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Rate Plan', ondelete='cascade',
                                   domain="[('property_id', '=', property_id)]", help="Empty: every rate plan.")
    date = fields.Date(required=True, index=True)
    min_stay = fields.Integer(string='Min. Stay', help="Nights, for arrivals on this date. 0: no minimum.")
    max_stay = fields.Integer(string='Max. Stay', help="Nights, for arrivals on this date. 0: no maximum.")
    closed_arrival = fields.Boolean(string='Closed to Arrival')
    closed_departure = fields.Boolean(string='Closed to Departure')
    stop_sell = fields.Boolean(help="Nothing can be sold for this night.")

    _sql_constraints = [
        ('positive', 'CHECK(min_stay >= 0 AND max_stay >= 0)', 'Stays cannot be negative.'),
    ]

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_unique_scope_idx" ON "%s" ' % (self._table, self._table)
            + '(property_id, COALESCE(unit_type_id, 0), COALESCE(rate_plan_id, 0), date)')

    @api.constrains('min_stay', 'max_stay', 'unit_type_id', 'rate_plan_id')
    def _check_values(self):
        for row in self:
            if row.max_stay and row.min_stay > row.max_stay:
                raise ValidationError(self.env._("On %(date)s the minimum stay is longer than the maximum.",
                                                 date=row.date))
            for record in (row.unit_type_id, row.rate_plan_id):
                if record and record.property_id != row.property_id:
                    raise ValidationError(self.env._("%(name)s does not belong to %(property)s.",
                                                     name=record.display_name, property=row.property_id.name))

    def _tk_is_neutral(self):
        self.ensure_one()
        return all(self[field] == value for field, value in NEUTRAL.items())

    @api.model
    def _tk_check(self, rate_plan, unit_type, date_from, date_to, business_date=None):
        """Reasons why this stay cannot be sold on this plan (empty list: it can)."""
        reasons = []
        nights = (date_to - date_from).days
        prop = unit_type.property_id
        business_date = business_date or prop.business_date
        if not rate_plan._tk_sells(unit_type):
            reasons.append(self.env._("%(plan)s does not sell %(type)s.", plan=rate_plan.name, type=unit_type.name))
        lead = (date_from - business_date).days
        if rate_plan.min_lead_days and lead < rate_plan.min_lead_days:
            reasons.append(self.env._("%(plan)s must be booked at least %(days)s days before arrival.",
                                      plan=rate_plan.name, days=rate_plan.min_lead_days))
        if rate_plan.max_lead_days and lead > rate_plan.max_lead_days:
            reasons.append(self.env._("%(plan)s can be booked at most %(days)s days before arrival.",
                                      plan=rate_plan.name, days=rate_plan.max_lead_days))
        if rate_plan.date_start and date_from < rate_plan.date_start:
            reasons.append(self.env._("%(plan)s sells stays from %(date)s.", plan=rate_plan.name,
                                      date=rate_plan.date_start))
        if rate_plan.date_end and date_to - timedelta(days=1) > rate_plan.date_end:
            reasons.append(self.env._("%(plan)s sells stays until %(date)s.", plan=rate_plan.name,
                                      date=rate_plan.date_end))
        rows = self.sudo().search([
            ('property_id', '=', prop.id),
            ('date', '>=', date_from), ('date', '<=', date_to),
            ('unit_type_id', 'in', [unit_type.id, False]),
            ('rate_plan_id', 'in', rate_plan._tk_restriction_plans().ids + [False]),
        ])
        arrival = rows.filtered(lambda row: row.date == date_from)
        min_stay = max(arrival.mapped('min_stay') or [0])
        if nights < min_stay:
            reasons.append(self.env._("Arrivals on %(date)s need at least %(min)s nights.", date=date_from, min=min_stay))
        max_stays = [value for value in arrival.mapped('max_stay') if value]
        if max_stays and nights > min(max_stays):
            reasons.append(self.env._("Arrivals on %(date)s can stay at most %(max)s nights.", date=date_from,
                                      max=min(max_stays)))
        if any(arrival.mapped('closed_arrival')):
            reasons.append(self.env._("No arrivals on %(date)s.", date=date_from))
        if any(rows.filtered(lambda row: row.date == date_to).mapped('closed_departure')):
            reasons.append(self.env._("No departures on %(date)s.", date=date_to))
        stopped = sorted({row.date for row in rows if row.stop_sell and row.date < date_to})
        if stopped:
            reasons.append(self.env._("Not for sale on %(dates)s.", dates=', '.join(str(day) for day in stopped)))
        return reasons

    @api.model
    def _tk_demo_restrictions(self):
        """Demo data: Cedar Ridge takes no arrivals on Sundays (8 weeks) and its Stay 3 plan needs 3 nights."""
        prop = self.env.ref('tk_resort.property_crl', raise_if_not_found=False)
        plan = self.env.ref('tk_resort.rate_plan_crl_s3', raise_if_not_found=False)
        if not prop or not plan:
            return
        start = prop.business_date
        days = [start + timedelta(days=i) for i in range(56)]
        self.create([{'property_id': prop.id, 'date': day, 'closed_arrival': True} for day in days if day.weekday() == 6]
                    + [{'property_id': prop.id, 'rate_plan_id': plan.id, 'date': day, 'min_stay': 3} for day in days[:45]])
