# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_round


class TkResortRatePlan(models.Model):
    _name = 'tk.resort.rate.plan'
    _description = 'Rate Plan'
    _inherit = ['mail.thread']
    _order = 'property_id, sequence, name, id'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True, tracking=True)
    code = fields.Char(required=True, tracking=True, help="Short code, unique in the property (grid, channels, reports).")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True, tracking=True)
    color = fields.Integer()
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='restrict', check_company=True, tracking=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    plan_type = fields.Selection(
        [('base', 'Own Prices'), ('derived', 'Derived')], string='Prices', required=True, default='base', tracking=True,
        help="Own Prices: you enter the prices. Derived: the prices follow another plan, plus or minus a percentage "
             "or an amount (non-refundable, breakfast included…).")
    parent_id = fields.Many2one('tk.resort.rate.plan', string='Derived From', index=True, ondelete='restrict',
                                domain="[('property_id', '=', property_id), ('id', '!=', id)]", tracking=True)
    adjustment_type = fields.Selection([('percent', 'Percentage'), ('amount', 'Amount per Night')],
                                       default='percent', required=True)
    adjustment_value = fields.Float(
        string='Adjustment', tracking=True,
        help="-10 with Percentage: 10 % below the parent plan. 25 with Amount per Night: 25 more per night.")
    rounding = fields.Float(string='Round To', help="Round derived prices to this step (1.00, 5.00…). 0: the "
                                                    "currency's own rounding.")
    inherit_restrictions = fields.Boolean(
        default=True, help="The parent plan's minimum stays, closures and stop-sells also apply to this plan.")
    unit_type_ids = fields.Many2many(
        'tk.resort.unit.type', 'tk_resort_rate_plan_unit_type_rel', 'rate_plan_id', 'unit_type_id',
        string='Unit Types Sold', domain="[('property_id', '=', property_id)]",
        help="Leave empty to sell every unit type of the property on this plan.")
    cancel_policy_id = fields.Many2one('tk.resort.cancel.policy', string='Cancellation Policy', ondelete='restrict')
    min_lead_days = fields.Integer(string='Book At Least',
                                   help="Days before arrival. 30: bookable only for arrivals 30 days or more ahead.")
    max_lead_days = fields.Integer(string='Book At Most', help="Days before arrival. 0: no limit.")
    date_start = fields.Date(string='Stays From', help="First night this plan can be sold for.")
    date_end = fields.Date(string='Stays Until', help="Last night this plan can be sold for.")
    description = fields.Text(translate=True, help="What the plan includes, for guests: breakfast, transfers…")
    price_ids = fields.One2many('tk.resort.rate.plan.price', 'rate_plan_id', string='Default Prices', copy=True)
    tk_internal = fields.Boolean(string='Internal', copy=False,
                                 help="For the resort's own use (owners, staff, complimentary stays): never sold by "
                                      "channels or on the website.")

    _unique_code = models.Constraint('UNIQUE(property_id, code)',
                                     'Another rate plan of this property already uses this code.')
    _positive_lead = models.Constraint('CHECK(min_lead_days >= 0 AND max_lead_days >= 0 AND rounding >= 0)',
                                       'Lead days and rounding cannot be negative.')

    @api.constrains('plan_type', 'parent_id', 'property_id')
    def _check_derivation(self):
        for plan in self:
            if plan.plan_type == 'derived' and not plan.parent_id:
                raise ValidationError(self.env._("%(plan)s is derived: choose the plan it follows.", plan=plan.name))
            if plan.plan_type == 'base' and plan.parent_id:
                raise ValidationError(self.env._("%(plan)s has its own prices: it cannot follow another plan.",
                                                 plan=plan.name))
            if plan.parent_id and plan.parent_id.property_id != plan.property_id:
                raise ValidationError(self.env._("%(plan)s and the plan it follows must belong to the same property.",
                                                 plan=plan.name))
            if plan.plan_type == 'derived' and plan.price_ids:
                raise ValidationError(self.env._("%(plan)s is derived: its prices come from %(parent)s, remove its "
                                                 "own prices first.", plan=plan.name, parent=plan.parent_id.name))
        if self._has_cycle():
            raise ValidationError(self.env._("A rate plan cannot follow itself, even through other plans."))

    @api.constrains('date_start', 'date_end', 'min_lead_days', 'max_lead_days')
    def _check_windows(self):
        for plan in self:
            if plan.date_start and plan.date_end and plan.date_start > plan.date_end:
                raise ValidationError(self.env._("%(plan)s: the stay window ends before it starts.", plan=plan.name))
            if plan.max_lead_days and plan.min_lead_days > plan.max_lead_days:
                raise ValidationError(self.env._("%(plan)s: 'Book At Least' is more than 'Book At Most'.",
                                                 plan=plan.name))

    @api.onchange('plan_type')
    def _onchange_plan_type(self):
        if self.plan_type == 'base':
            self.parent_id = False

    # ------------------------------------------------------------------ chain

    def _tk_chain(self):
        """[self, parent, …, base plan]."""
        self.ensure_one()
        chain = [self]
        while chain[-1].plan_type == 'derived' and chain[-1].parent_id:
            chain.append(chain[-1].parent_id)
        return chain

    def _tk_base_plan(self):
        return self._tk_chain()[-1]

    def _tk_restriction_plans(self):
        """Plans whose restrictions apply to this plan (itself, then its parents while it inherits)."""
        self.ensure_one()
        plans = self
        plan = self
        while plan.plan_type == 'derived' and plan.inherit_restrictions and plan.parent_id:
            plan = plan.parent_id
            plans |= plan
        return plans

    def _tk_sells(self, unit_type):
        self.ensure_one()
        return unit_type.property_id == self.property_id and (not self.unit_type_ids or unit_type in self.unit_type_ids)

    # ------------------------------------------------------------------ prices

    def _tk_round(self, value):
        self.ensure_one()
        if self.rounding:
            return float_round(value, precision_rounding=self.rounding)
        return self.currency_id.round(value)

    def _tk_adjust(self, prices):
        """Apply this derived plan's adjustment to (price, extra adult, extra child)."""
        self.ensure_one()
        price, extra_adult, extra_child = prices
        if self.adjustment_type == 'percent':
            factor = 1 + self.adjustment_value / 100.0
            price, extra_adult, extra_child = price * factor, extra_adult * factor, extra_child * factor
        else:
            price += self.adjustment_value
        return tuple(max(self._tk_round(value), 0.0) for value in (price, extra_adult, extra_child))

    def _tk_prices(self, unit_type, dates):
        """{date: (price, extra adult, extra child)} for the dates that have a price on this plan."""
        self.ensure_one()
        chain = self._tk_chain()
        base = chain[-1]
        default = base.price_ids.filtered(lambda line: line.unit_type_id == unit_type)[:1]
        dated = {
            rate.date: (rate.price, rate.extra_adult_price, rate.extra_child_price)
            for rate in self.env['tk.resort.rate'].search([
                ('rate_plan_id', '=', base.id), ('unit_type_id', '=', unit_type.id), ('date', 'in', list(dates)),
            ])
        }
        result = {}
        for day in dates:
            prices = dated.get(day)
            if prices is None and default:
                prices = (default.price, default.extra_adult_price, default.extra_child_price)
            if prices is None:
                continue
            for plan in reversed(chain[:-1]):
                prices = plan._tk_adjust(prices)
            result[day] = prices
        return result


class TkResortRatePlanPrice(models.Model):
    _name = 'tk.resort.rate.plan.price'
    _description = 'Rate Plan Default Price'
    _order = 'rate_plan_id, unit_type_id'

    rate_plan_id = fields.Many2one('tk.resort.rate.plan', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='rate_plan_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='rate_plan_id.company_id', store=True)
    currency_id = fields.Many2one(related='rate_plan_id.currency_id')
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', required=True, ondelete='cascade',
                                   domain="[('property_id', '=', property_id)]")
    price = fields.Monetary(string='Price per Night', required=True,
                            help="For the guests included in the price of the unit type.")
    extra_adult_price = fields.Monetary(string='Extra Adult')
    extra_child_price = fields.Monetary(string='Extra Child')

    _unique_type = models.Constraint('UNIQUE(rate_plan_id, unit_type_id)',
                                     'A plan has one default price per unit type.')
    _positive = models.Constraint('CHECK(price >= 0 AND extra_adult_price >= 0 AND extra_child_price >= 0)',
                                  'Prices cannot be negative.')

    @api.constrains('unit_type_id', 'rate_plan_id')
    def _check_property(self):
        for line in self:
            if line.unit_type_id.property_id != line.rate_plan_id.property_id:
                raise ValidationError(self.env._("%(type)s is not a unit type of %(property)s.",
                                                 type=line.unit_type_id.name, property=line.property_id.name))
