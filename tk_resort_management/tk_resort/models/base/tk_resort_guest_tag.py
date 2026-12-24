# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkResortVipLevel(models.Model):
    _name = 'tk.resort.vip.level'
    _description = 'VIP Level'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10, help="Higher levels come later.")
    active = fields.Boolean(default=True)
    color = fields.Integer()
    description = fields.Text(translate=True, help="What the level means for the team: welcome amenity, upgrade…")


class TkResortGuestTag(models.Model):
    _name = 'tk.resort.guest.tag'
    _description = 'Guest Preference'
    _order = 'name, id'

    name = fields.Char(required=True, translate=True, help="Quiet room, high floor, vegetarian, early riser…")
    color = fields.Integer()
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('unique_name', 'UNIQUE(name)', 'This preference exists already.'),
    ]
