# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class TkResortRate(models.Model):
    """A price for one night: overrides the plan's default price on that date."""
    _name = 'tk.resort.rate'
    _description = 'Rate per Night'
    _order = 'date, rate_plan_id, unit_type_id'

    rate_plan_id = fields.Many2one('tk.resort.rate.plan', required=True, ondelete='cascade', index=True,
                                   domain="[('plan_type', '=', 'base')]")
    property_id = fields.Many2one(related='rate_plan_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='rate_plan_id.company_id', store=True)
    currency_id = fields.Many2one(related='rate_plan_id.currency_id')
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', required=True, ondelete='cascade',
                                   domain="[('property_id', '=', property_id)]")
    date = fields.Date(required=True)
    price = fields.Monetary(string='Price per Night', required=True)
    extra_adult_price = fields.Monetary(string='Extra Adult')
    extra_child_price = fields.Monetary(string='Extra Child')

    _sql_constraints = [
        ('unique_night', 'UNIQUE(rate_plan_id, unit_type_id, date)', 'There is already a price for this plan, unit type and night.'),
        ('positive', 'CHECK(price >= 0 AND extra_adult_price >= 0 AND extra_child_price >= 0)', 'Prices cannot be negative.'),
    ]

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE INDEX IF NOT EXISTS "%s_type_date_idx_idx" ON "%s" ' % (self._table, self._table)
            + '(unit_type_id, date)')

    @api.constrains('rate_plan_id', 'unit_type_id')
    def _check_plan(self):
        for rate in self:
            if rate.rate_plan_id.plan_type != 'base':
                raise ValidationError(self.env._(
                    "%(plan)s is derived: set the prices on %(parent)s.",
                    plan=rate.rate_plan_id.name, parent=rate.rate_plan_id._tk_base_plan().name))
            if rate.unit_type_id.property_id != rate.rate_plan_id.property_id:
                raise ValidationError(self.env._("%(type)s is not a unit type of %(property)s.",
                                                 type=rate.unit_type_id.name, property=rate.property_id.name))
