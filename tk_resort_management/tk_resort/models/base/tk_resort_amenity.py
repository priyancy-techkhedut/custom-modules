# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkResortAmenityCategory(models.Model):
    _name = 'tk.resort.amenity.category'
    _description = 'Amenity Category'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    amenity_ids = fields.One2many('tk.resort.amenity', 'category_id', string='Amenities')


class TkResortAmenity(models.Model):
    _name = 'tk.resort.amenity'
    _description = 'Amenity'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    category_id = fields.Many2one('tk.resort.amenity.category', string='Category', ondelete='restrict')
    image_128 = fields.Image(string='Icon', max_width=128, max_height=128)
    icon = fields.Char(string='Icon Class', default='check',
                       help="Material Symbols icon name shown on the booking site when no icon image is set, e.g. wifi.")
    is_highlight = fields.Boolean(string='Highlight',
                                  help="Shown first on unit cards, on the booking site and in confirmations.")
    description = fields.Char(translate=True)
