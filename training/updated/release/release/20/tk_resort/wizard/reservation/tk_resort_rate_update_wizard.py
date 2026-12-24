# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

WEEKDAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
FLAG = [('keep', 'Keep'), ('set', 'Set'), ('clear', 'Clear')]


class TkResortRateUpdateWizard(models.TransientModel):
    """Prices and restrictions over a date range and some weekdays, in one go."""
    _name = 'tk.resort.rate.update.wizard'
    _description = 'Update Rates and Restrictions'

    property_id = fields.Many2one('tk.resort.property', string='Property', required=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    currency_id = fields.Many2one(related='property_id.currency_id')
    date_from = fields.Date(string='From', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='Until', required=True, default=fields.Date.context_today,
                          help="Last night changed (included).")
    mon = fields.Boolean(string='Mon', default=True)
    tue = fields.Boolean(string='Tue', default=True)
    wed = fields.Boolean(string='Wed', default=True)
    thu = fields.Boolean(string='Thu', default=True)
    fri = fields.Boolean(string='Fri', default=True)
    sat = fields.Boolean(string='Sat', default=True)
    sun = fields.Boolean(string='Sun', default=True)
    unit_type_ids = fields.Many2many('tk.resort.unit.type', string='Unit Types',
                                     domain="[('property_id', '=', property_id)]",
                                     help="Empty: prices for every type the plans sell; restrictions for all types.")
    # prices
    rate_plan_ids = fields.Many2many('tk.resort.rate.plan', string='Rate Plans',
                                     domain="[('property_id', '=', property_id), ('plan_type', '=', 'base'), ('tk_internal', '=', False)]",
                                     help="Plans with their own prices; derived plans follow them.")
    set_price = fields.Boolean(string='Price')
    price = fields.Monetary(string='New Price')
    set_extra_adult = fields.Boolean(string='Extra Adult')
    extra_adult_price = fields.Monetary(string='New Extra Adult')
    set_extra_child = fields.Boolean(string='Extra Child')
    extra_child_price = fields.Monetary(string='New Extra Child')
    # restrictions
    restriction_plan_id = fields.Many2one('tk.resort.rate.plan', string='Restrict Plan',
                                          domain="[('property_id', '=', property_id)]",
                                          help="Empty: the restrictions apply to every plan.")
    set_min_stay = fields.Boolean(string='Min. Stay')
    min_stay = fields.Integer(string='New Min. Stay')
    set_max_stay = fields.Boolean(string='Max. Stay')
    max_stay = fields.Integer(string='New Max. Stay')
    closed_arrival = fields.Selection(FLAG, string='Closed to Arrival', default='keep', required=True)
    closed_departure = fields.Selection(FLAG, string='Closed to Departure', default='keep', required=True)
    stop_sell = fields.Selection(FLAG, string='Stop-sell', default='keep', required=True)

    def _tk_dates(self):
        self.ensure_one()
        if self.date_to < self.date_from:
            raise UserError(self.env._("The last night is before the first."))
        if (self.date_to - self.date_from).days > 731:
            raise UserError(self.env._("Update at most two years at a time."))
        days = [self.date_from + timedelta(days=i) for i in range((self.date_to - self.date_from).days + 1)]
        return [day for day in days if self[WEEKDAYS[day.weekday()]]]

    def action_apply(self):
        self.ensure_one()
        days = self._tk_dates()
        if not days:
            raise UserError(self.env._("No date matches the chosen weekdays."))
        changed_prices = self._tk_apply_prices(days)
        changed_rows = self._tk_apply_restrictions(days)
        if not changed_prices and not changed_rows:
            raise UserError(self.env._("Nothing to change: tick a price or a restriction to set."))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'type': 'success',
                'message': self.env._("%(prices)s prices and %(rows)s restriction days updated.",
                                      prices=changed_prices, rows=changed_rows),
                'next': {'type': 'ir.actions.act_window_close'},
            },
        }

    def _tk_apply_prices(self, days):
        if not (self.set_price or self.set_extra_adult or self.set_extra_child):
            return 0
        if not self.rate_plan_ids:
            raise UserError(self.env._("Choose the rate plans whose prices change."))
        Rate = self.env['tk.resort.rate']
        values = {}
        if self.set_price:
            values['price'] = self.price
        if self.set_extra_adult:
            values['extra_adult_price'] = self.extra_adult_price
        if self.set_extra_child:
            values['extra_child_price'] = self.extra_child_price
        count = 0
        for plan in self.rate_plan_ids:
            types = self.unit_type_ids.filtered(plan._tk_sells) or self.env['tk.resort.unit.type'].search(
                [('property_id', '=', self.property_id.id)]).filtered(plan._tk_sells)
            for unit_type in types:
                existing = {rate.date: rate for rate in Rate.search([
                    ('rate_plan_id', '=', plan.id), ('unit_type_id', '=', unit_type.id), ('date', 'in', days)])}
                for rate in existing.values():
                    rate.write(values)
                missing = [day for day in days if day not in existing]
                if missing:
                    default = plan.price_ids.filtered(lambda line: line.unit_type_id == unit_type)[:1]
                    if not default and 'price' not in values:
                        raise UserError(self.env._(
                            "%(type)s has no default price on %(plan)s: set the price too.",
                            type=unit_type.name, plan=plan.name))
                    base = {'price': default.price, 'extra_adult_price': default.extra_adult_price,
                            'extra_child_price': default.extra_child_price}
                    Rate.create([{**base, **values, 'rate_plan_id': plan.id, 'unit_type_id': unit_type.id,
                                  'date': day} for day in missing])
                count += len(days)
        return count

    def _tk_apply_restrictions(self, days):
        values = {}
        if self.set_min_stay:
            values['min_stay'] = self.min_stay
        if self.set_max_stay:
            values['max_stay'] = self.max_stay
        for field in ('closed_arrival', 'closed_departure', 'stop_sell'):
            if self[field] != 'keep':
                values[field] = self[field] == 'set'
        if not values:
            return 0
        Restriction = self.env['tk.resort.restriction']
        scopes = self.unit_type_ids or [self.env['tk.resort.unit.type']]
        count = 0
        for unit_type in scopes:
            domain = [('property_id', '=', self.property_id.id), ('date', 'in', days),
                      ('unit_type_id', '=', unit_type.id or False),
                      ('rate_plan_id', '=', self.restriction_plan_id.id or False)]
            existing = {row.date: row for row in Restriction.search(domain)}
            for row in existing.values():
                row.write(values)
            Restriction.create([{**values, 'property_id': self.property_id.id, 'unit_type_id': unit_type.id or False,
                                 'rate_plan_id': self.restriction_plan_id.id or False, 'date': day}
                                for day in days if day not in existing])
            Restriction.search(domain).filtered(lambda row: row._tk_is_neutral()).unlink()
            count += len(days)
        return count
