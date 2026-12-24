# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkResortBookingSource(models.Model):
    _name = 'tk.resort.booking.source'
    _description = 'Booking Source'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True, help="Direct, phone, walk-in, website, travel agent…")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    color = fields.Integer()
