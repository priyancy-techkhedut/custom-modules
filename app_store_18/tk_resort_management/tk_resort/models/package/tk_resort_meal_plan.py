# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkResortMealPlan(models.Model):
    """A board basis: Room Only, Bed and Breakfast, Half Board… Records, so every resort uses its own names and
    codes (RO/BB/HB/FB/AI, or EP/CP/MAP/AP)."""
    _name = 'tk.resort.meal.plan'
    _description = 'Meal Plan'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, help="Short code shown on bookings, the tape chart and kitchen counts.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    description = fields.Text(translate=True, help="What the plan includes, for guests.")
    meal_ids = fields.Many2many('tk.resort.meal', 'tk_resort_meal_plan_meal_rel', 'plan_id', 'meal_id',
                                string='Meals Included', help="Used for the kitchen's daily counts.")
    color = fields.Integer()

    _sql_constraints = [
        ('unique_code', 'UNIQUE(code)', 'Another meal plan already has this code.'),
    ]


class TkResortMeal(models.Model):
    """A meal service of the day (breakfast, lunch, dinner), in serving order."""
    _name = 'tk.resort.meal'
    _description = 'Meal'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    on_arrival_day = fields.Boolean(default=True, help="Served on the day the guest arrives (dinner: yes).")
    on_departure_day = fields.Boolean(default=True, help="Served on the day the guest leaves (breakfast: yes).")
