# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Packages: services sold with the nights of a rate plan (breakfast, dinner, drinks, a transfer…).

A component is either *included* in the rate (the night price does not change; at posting, its share goes to
its own product instead of accommodation) or *added* on top (the night price grows). Either way the frozen night
keeps the whole services part in `services_amount`, out of the tourist tax base."""
from odoo import api, fields, models
from odoo.exceptions import ValidationError

BASES = [
    ('person_night', 'Per Guest per Night'),
    ('unit_night', 'Per Unit per Night'),
    ('person_stay', 'Per Guest per Stay'),
    ('unit_stay', 'Per Unit per Stay'),
]


class TkResortPackage(models.Model):
    _name = 'tk.resort.package'
    _description = 'Package'
    _inherit = ['mail.thread']
    _order = 'sequence, id'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True, tracking=True)
    code = fields.Char(help="Short code for channels and reports.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company, index=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    meal_plan_id = fields.Many2one('tk.resort.meal.plan', string='Meal Plan', tracking=True,
                                   help="Board basis of the package, shown on bookings and used for kitchen counts.")
    component_ids = fields.One2many('tk.resort.package.component', 'package_id', string='Components', copy=True)
    description = fields.Text(translate=True, help="What the guest gets, for confirmations and the website.")
    rate_plan_ids = fields.One2many('tk.resort.rate.plan', 'package_id', string='Rate Plans')

    def _tk_services(self, index, nights, adults, children):
        """[(component, amount)] of night number `index` (0: the arrival night) of a stay of `nights` nights.
        Per-stay components fall on the arrival night."""
        self.ensure_one()
        currency = self.currency_id
        result = []
        for component in self.component_ids:
            if component.basis in ('person_stay', 'unit_stay') and index != 0:
                continue
            if component.basis in ('person_night', 'person_stay'):
                amount = component.amount * adults + component.child_amount * children
            else:
                amount = component.amount
            amount = currency.round(amount)
            if amount:
                result.append((component, amount))
        return result


class TkResortPackageComponent(models.Model):
    _name = 'tk.resort.package.component'
    _description = 'Package Component'
    _order = 'sequence, id'

    package_id = fields.Many2one('tk.resort.package', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='package_id.company_id', store=True)
    currency_id = fields.Many2one(related='package_id.currency_id')
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True, translate=True)
    product_id = fields.Many2one(
        'product.product', string='Posted As', required=True, ondelete='restrict', check_company=True,
        domain="[('sale_ok', '=', True)]",
        help="Its income account and taxes are used when the night is posted (breakfast to food revenue…). Give it "
             "taxes of the same kind as the room's (price included or not).")
    basis = fields.Selection(BASES, required=True, default='person_night')
    amount = fields.Monetary(string='Amount', required=True,
                             help="Per adult (per guest bases) or per unit.")
    child_amount = fields.Monetary(string='Per Child', help="Per guest bases only.")
    included = fields.Boolean(
        string='Included in the Rate', default=True,
        help="Included: the night price stays as the rate plan gives it; this share of it is posted to the "
             "component's product. Not included: added to the night price.")

    @api.constrains('amount', 'child_amount')
    def _check_amounts(self):
        for component in self:
            if component.amount < 0 or component.child_amount < 0:
                raise ValidationError(self.env._("A package component cannot cost less than nothing."))


class TkResortRatePlan(models.Model):
    _inherit = 'tk.resort.rate.plan'

    package_id = fields.Many2one('tk.resort.package', string='Package', ondelete='restrict', tracking=True,
                                 index='btree_not_null',
                                 help="Services sold with every night of this plan (board, extras). A derived "
                                      "plan without its own package uses its parent's.")
    meal_plan_id = fields.Many2one('tk.resort.meal.plan', string='Meal Plan', compute='_compute_meal_plan_id')

    @api.depends('package_id.meal_plan_id', 'parent_id.package_id.meal_plan_id')
    def _compute_meal_plan_id(self):
        for plan in self:
            plan.meal_plan_id = plan._tk_package().meal_plan_id

    def _tk_package(self):
        self.ensure_one()
        plan, seen = self, set()
        while plan and plan.id not in seen:
            if plan.package_id:
                return plan.package_id
            seen.add(plan.id)
            plan = plan.parent_id
        return self.env['tk.resort.package']


class TkResortPricing(models.AbstractModel):
    _inherit = 'tk.resort.pricing'

    @api.model
    def _tk_add_services(self, rate_plan, unit_type, nights, adults, children):
        reasons = super()._tk_add_services(rate_plan, unit_type, nights, adults, children)
        package = rate_plan._tk_package()
        if not package:
            return reasons
        currency = unit_type.property_id.currency_id
        for index, night in enumerate(nights):
            services = package._tk_services(index, len(nights), adults, children)
            included = sum(amount for component, amount in services if component.included)
            added = sum(amount for component, amount in services if not component.included)
            if currency.compare_amounts(included, night['amount']) > 0:
                reasons.append(self.env._(
                    "%(package)s includes %(included)s of services, more than the night of %(date)s costs.",
                    package=package.name, included=currency.format(included), date=night['date']))
            night['amount'] = currency.round(night['amount'] + added)
            night['services_amount'] = currency.round(night['services_amount'] + included + added)
        return reasons


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    def _tk_night_services(self, line, night, services_amount):
        """The package's components for this night, scaled to the frozen services amount (the package may
        have changed since the booking). A night moved to another unit keeps its frozen amount: per-stay
        components are counted only when the frozen amount holds them."""
        services = super()._tk_night_services(line, night, services_amount)
        if services:
            return services
        currency = line.currency_id
        package = line.rate_plan_id._tk_package()
        index = (night - line.date_from).days
        nightly = package._tk_services(max(index, 1), line.nights, line.adults, line.children) if package else []
        with_stay = package._tk_services(0, line.nights, line.adults, line.children) if package else []
        candidates = [with_stay, nightly] if index == 0 else [nightly, with_stay]
        chosen = next((c for c in candidates if not currency.compare_amounts(sum(a for _c, a in c), services_amount)),
                      candidates[0])
        if not chosen:
            return [{'product': self._tk_package_product(), 'name': self.env._("Package services"),
                     'amount': services_amount}]
        total = sum(amount for _component, amount in chosen)
        result, left = [], services_amount
        for position, (component, amount) in enumerate(chosen):
            share = left if position == len(chosen) - 1 else currency.round(services_amount * amount / total)
            left -= share
            result.append({'product': component.product_id, 'name': component.name, 'amount': share})
        return result

    def _tk_package_product(self):
        """Services frozen in a night whose package is gone: posted to one generic service."""
        company = self.company_id or self.env.company
        product = self.env['product.product'].sudo().search([
            ('default_code', '=', 'TK-RESORT-PACKAGE'), ('company_id', 'in', (company.id, False))], limit=1)
        return product or self.env['product.product'].sudo().create({
            'name': self.env._("Package Services"), 'default_code': 'TK-RESORT-PACKAGE', 'type': 'service',
            'sale_ok': True, 'purchase_ok': False, 'company_id': company.id,
        })
