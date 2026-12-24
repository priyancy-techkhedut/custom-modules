# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError

MAX_DAYS = 62


class TkResortRateGrid(models.AbstractModel):
    """Data and edits of the Rates & Availability grid: unit types × dates, free units, prices per plan,
    stop-sell and minimum stay per type."""
    _name = 'tk.resort.rate.grid'
    _description = 'Rates and Availability Grid'

    @api.model
    def tk_load(self, property_id=None, date_from=None, days=14):
        Property = self.env['tk.resort.property']
        prop = Property.browse(property_id).exists() if property_id else Property._tk_default_property()
        if not prop:
            return {'property': False, 'properties': []}
        prop.check_access('read')
        days = max(1, min(int(days or 14), MAX_DAYS))
        start = fields.Date.to_date(date_from) if date_from else prop.business_date
        dates = [start + timedelta(days=i) for i in range(days)]
        end = start + timedelta(days=days)
        types = self.env['tk.resort.unit.type'].search([('property_id', '=', prop.id)])
        plans = self.env['tk.resort.rate.plan'].search([('property_id', '=', prop.id), ('tk_internal', '=', False)])
        free = self.env['tk.resort.availability']._tk_free(types, start, end)
        unit_counts = dict(self.env['tk.resort.unit']._read_group(
            [('unit_type_id', 'in', types.ids)], ['unit_type_id'], ['__count']))
        restrictions = self.env['tk.resort.restriction'].search([
            ('property_id', '=', prop.id), ('date', '>=', start), ('date', '<', end), ('rate_plan_id', '=', False)])
        overrides = {(rate.rate_plan_id.id, rate.unit_type_id.id, rate.date) for rate in self.env['tk.resort.rate'].search([
            ('rate_plan_id', 'in', plans.ids), ('date', '>=', start), ('date', '<', end)])}
        currency = prop.currency_id
        result_types = []
        for unit_type in types:
            rows = restrictions.filtered(lambda row: row.unit_type_id in (unit_type, self.env['tk.resort.unit.type']))
            own = restrictions.filtered(lambda row: row.unit_type_id == unit_type)
            by_day = {day: rows.filtered(lambda row, day=day: row.date == day) for day in dates}
            own_by_day = {row.date: row for row in own}
            plan_rows = []
            for plan in plans.filtered(lambda plan: plan._tk_sells(unit_type)):
                prices = plan._tk_prices(unit_type, dates)
                base = plan._tk_base_plan()
                plan_rows.append({
                    'id': plan.id,
                    'name': plan.name,
                    'code': plan.code,
                    'derived': plan.plan_type == 'derived',
                    # a derived plan's rule, as the grid shows it: "−10 % of Best Available Rate"
                    'parent': plan.parent_id.name if plan.plan_type == 'derived' else False,
                    'adjustment': {'type': plan.adjustment_type, 'value': plan.adjustment_value}
                    if plan.plan_type == 'derived' else False,
                    'prices': [prices[day][0] if day in prices else None for day in dates],
                    'overridden': [(base.id, unit_type.id, day) in overrides for day in dates],
                })
            result_types.append({
                'id': unit_type.id,
                'name': unit_type.name,
                'code': unit_type.code,
                'total': unit_counts.get(unit_type, 0),
                'free': free.get(unit_type.id, []),
                'stop_sell': [any(by_day[day].mapped('stop_sell')) for day in dates],
                'own_stop_sell': [bool(own_by_day.get(day) and own_by_day[day].stop_sell) for day in dates],
                'min_stay': [max(by_day[day].mapped('min_stay') or [0]) for day in dates],
                'closed_arrival': [any(by_day[day].mapped('closed_arrival')) for day in dates],
                'closed_departure': [any(by_day[day].mapped('closed_departure')) for day in dates],
                'plans': plan_rows,
            })
        return {
            'property': {'id': prop.id, 'name': prop.name},
            'properties': [{'id': p.id, 'name': p.name} for p in Property.search([])],
            'dates': [fields.Date.to_string(day) for day in dates],
            'today': fields.Date.to_string(prop.business_date),
            'days': days,
            'currency': {'symbol': currency.symbol, 'position': currency.position,
                         'digits': currency.decimal_places},
            'types': result_types,
            'can_edit': self.env.user.has_group('tk_resort.group_tk_resort_revenue'),
        }

    @api.model
    def tk_write(self, property_id, changes, date_from=None, days=14):
        """changes: [{'kind': 'price', 'plan_id', 'type_id', 'date', 'value'}
                     | {'kind': 'stop_sell' | 'min_stay', 'type_id', 'date', 'value'}]"""
        if not self.env.user.has_group('tk_resort.group_tk_resort_revenue'):
            raise UserError(self.env._("Only revenue managers change rates and restrictions."))
        prop = self.env['tk.resort.property'].browse(property_id)
        Rate = self.env['tk.resort.rate']
        Restriction = self.env['tk.resort.restriction']
        for change in changes:
            day = fields.Date.to_date(change['date'])
            unit_type = self.env['tk.resort.unit.type'].browse(change['type_id'])
            if unit_type.property_id != prop:
                raise UserError(self.env._("%(type)s is not a unit type of %(property)s.", type=unit_type.name,
                                           property=prop.name))
            if change['kind'] == 'price':
                plan = self.env['tk.resort.rate.plan'].browse(change['plan_id'])
                if plan.plan_type != 'base':
                    raise UserError(self.env._("%(plan)s is derived: change %(parent)s instead.", plan=plan.name,
                                               parent=plan._tk_base_plan().name))
                value = float(change['value'])
                rate = Rate.search([('rate_plan_id', '=', plan.id), ('unit_type_id', '=', unit_type.id),
                                    ('date', '=', day)])
                if rate:
                    rate.price = value
                else:
                    default = plan.price_ids.filtered(lambda line: line.unit_type_id == unit_type)[:1]
                    Rate.create({'rate_plan_id': plan.id, 'unit_type_id': unit_type.id, 'date': day, 'price': value,
                                 'extra_adult_price': default.extra_adult_price,
                                 'extra_child_price': default.extra_child_price})
            elif change['kind'] in ('stop_sell', 'min_stay'):
                value = bool(change['value']) if change['kind'] == 'stop_sell' else max(int(change['value'] or 0), 0)
                row = Restriction.search([('property_id', '=', prop.id), ('unit_type_id', '=', unit_type.id),
                                          ('rate_plan_id', '=', False), ('date', '=', day)])
                if row:
                    row[change['kind']] = value
                    if row._tk_is_neutral():
                        row.unlink()
                elif value:
                    Restriction.create({'property_id': prop.id, 'unit_type_id': unit_type.id, 'date': day,
                                        change['kind']: value})
            else:
                raise UserError(self.env._("Unknown change: %(kind)s", kind=change['kind']))
        return self.tk_load(prop.id, date_from, days)
