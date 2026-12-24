# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, models


class TkResortPricing(models.AbstractModel):
    """Prices a stay: nightly prices of a rate plan, extra guests, tourist tax, and whether it can be sold."""
    _name = 'tk.resort.pricing'
    _description = 'Pricing Service'

    @api.model
    def _tk_guest_split(self, unit_type, adults, children):
        """(extra adults, extra children) above the guests included in the price. Adults fill the included
        places first."""
        included = unit_type.standard_occupancy
        extra_adults = max(adults - included, 0)
        extra_children = max(children - max(included - adults, 0), 0)
        return extra_adults, extra_children

    @api.model
    def _tk_capacity_reasons(self, unit_type, adults, children):
        reasons = []
        if adults < 1:
            reasons.append(self.env._("A stay needs at least one adult."))
        if adults > unit_type.max_adults:
            reasons.append(self.env._("%(type)s takes at most %(max)s adults.", type=unit_type.name,
                                      max=unit_type.max_adults))
        if children > unit_type.max_children:
            reasons.append(self.env._("%(type)s takes at most %(max)s children.", type=unit_type.name,
                                      max=unit_type.max_children))
        if adults + children > unit_type.max_occupancy:
            reasons.append(self.env._("%(type)s takes at most %(max)s guests.", type=unit_type.name,
                                      max=unit_type.max_occupancy))
        return reasons

    @api.model
    def _tk_quote(self, rate_plan, unit_type, date_from, date_to, adults=2, children=0):
        """{'nights': [{'date', 'base_amount', 'extra_amount', 'amount'}], 'room_total', 'tourist_tax', 'total',
            'reasons': [why it cannot be sold], 'hard_reasons': [the ones no override lifts], 'bookable'}

        Hard: no price, too many guests, a day-use unit for more than a day. The others (minimum stay,
        closures, stop-sell, lead time, plan window) are restrictions a revenue manager may override."""
        rate_plan, unit_type = rate_plan.sudo(), unit_type.sudo()
        currency = unit_type.property_id.currency_id
        reasons = []
        if not date_from or not date_to or date_to <= date_from:
            reasons.append(self.env._("The departure must be after the arrival."))
            return {'nights': [], 'room_total': 0.0, 'tourist_tax': 0.0, 'total': 0.0, 'reasons': reasons,
                    'hard_reasons': reasons, 'bookable': False}
        if unit_type.booking_mode == 'day' and (date_to - date_from).days != 1:
            reasons.append(self.env._("%(type)s is booked for one day at a time.", type=unit_type.name))
        days = [date_from + timedelta(days=i) for i in range((date_to - date_from).days)]
        prices = rate_plan._tk_prices(unit_type, days)
        missing = [day for day in days if day not in prices]
        if missing:
            reasons.append(self.env._("%(plan)s has no price for %(type)s on %(dates)s.", plan=rate_plan.name,
                                      type=unit_type.name, dates=', '.join(str(day) for day in missing[:5])))
        reasons += self._tk_capacity_reasons(unit_type, adults, children)
        hard_reasons = list(reasons)
        reasons += self.env['tk.resort.restriction']._tk_check(rate_plan, unit_type, date_from, date_to)
        extra_adults, extra_children = self._tk_guest_split(unit_type, adults, children)
        nights = []
        for day in days:
            price, extra_adult, extra_child = prices.get(day, (0.0, 0.0, 0.0))
            extra = currency.round(extra_adults * extra_adult + extra_children * extra_child)
            nights.append({'date': day, 'base_amount': price, 'extra_amount': extra,
                           'amount': currency.round(price + extra), 'services_amount': 0.0})
        services_reasons = self._tk_add_services(rate_plan, unit_type, nights, adults, children)
        reasons += services_reasons
        hard_reasons += services_reasons
        room_total = currency.round(sum(night['amount'] for night in nights))
        tourist_tax = self.env['tk.resort.tourist.tax']._tk_compute(
            unit_type, [(night['date'], night['amount'] - night['services_amount']) for night in nights],
            adults, children)
        return {
            'nights': nights, 'room_total': room_total, 'tourist_tax': tourist_tax,
            'services_total': currency.round(sum(night['services_amount'] for night in nights)),
            'total': currency.round(room_total + tourist_tax), 'reasons': reasons, 'hard_reasons': hard_reasons,
            'bookable': not reasons,
        }

    @api.model
    def _tk_add_services(self, rate_plan, unit_type, nights, adults, children):
        """Hook: services sold with the nights (board, package). Adds what is charged on top to each night's
        `amount` and the whole services part to its `services_amount`; returns the reasons the stay cannot
        be sold with them. Here: none."""
        return []
