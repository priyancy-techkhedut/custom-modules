# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkResortUnitCategory(models.Model):
    _name = 'tk.resort.unit.category'
    _description = 'Unit Category'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True, help="Room, Suite, Villa, Cottage, Tent, Cabana…")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    description = fields.Char(translate=True)
