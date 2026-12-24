# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The pictures of the booking site: a gallery per property and unit type, after their cover image."""
from odoo import api, fields, models
from odoo.tools import is_html_empty


class TkResortPhoto(models.Model):
    _name = 'tk.resort.photo'
    _description = 'Resort Photo'
    _inherit = ['image.mixin']
    _order = 'sequence, id'

    name = fields.Char(string='Caption', translate=True,
                       help="What the picture shows, for guests who cannot see it. Empty: the name of the resort or "
                            "unit type.")
    sequence = fields.Integer(default=10)
    image_1920 = fields.Image(required=True)
    property_id = fields.Many2one('tk.resort.property', ondelete='cascade', index=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', ondelete='cascade', index=True)
    company_id = fields.Many2one('res.company', compute='_compute_company_id', store=True, index=True)

    _one_parent = models.Constraint(
        'CHECK((property_id IS NULL) != (unit_type_id IS NULL))',
        'A photo belongs to a property or to a unit type.',
    )

    @api.depends('property_id.company_id', 'unit_type_id.company_id')
    def _compute_company_id(self):
        for photo in self:
            photo.company_id = photo.property_id.company_id or photo.unit_type_id.company_id

    def _tk_web_visible(self):
        self.ensure_one()
        return (self.unit_type_id or self.property_id)._tk_web_visible()

    def _tk_gallery(self):
        return [(f'/resort/media/photo/{photo.id}', photo.name or (photo.unit_type_id or photo.property_id).name)
                for photo in self]


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    photo_ids = fields.One2many('tk.resort.photo', 'property_id', string='Photos')

    def _tk_web_visible(self):
        self.ensure_one()
        return self.tk_web_published

    def _tk_gallery(self):
        """[(url, caption)] of the booking site: the cover, then the photos."""
        self.ensure_one()
        cover = [(f'/resort/media/property/{self.id}', self.name)] if self.image_1024 else []
        return cover + self.photo_ids._tk_gallery()

    def _tk_web_address(self):
        self.ensure_one()
        return ', '.join(part for part in (self.street, self.city, self.zip, self.country_id.name) if part)

    def _tk_web_amenities(self, limit=9):
        """What the unit types sold online offer, highlights first."""
        self.ensure_one()
        amenities = self.unit_type_ids.filtered('tk_web_published').amenity_ids
        return amenities.sorted(lambda amenity: (not amenity.is_highlight, amenity.sequence))[:limit]


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    photo_ids = fields.One2many('tk.resort.photo', 'unit_type_id', string='Photos')

    def _tk_web_visible(self):
        self.ensure_one()
        return self.tk_web_published and self.property_id.tk_web_published

    def _tk_gallery(self):
        """[(url, caption)] of the booking site: the cover, then the photos."""
        self.ensure_one()
        cover = [(f'/resort/media/type/{self.id}', self.name)] if self.image_1024 else []
        return cover + self.photo_ids._tk_gallery()

    def _tk_web_description(self):
        self.ensure_one()
        return self.short_description if is_html_empty(self.description) else self.description

    def _tk_web_amenities(self, limit=None):
        """The amenities of the unit type, highlights first."""
        self.ensure_one()
        return self.amenity_ids.sorted(lambda amenity: (not amenity.is_highlight, amenity.sequence))[:limit]
