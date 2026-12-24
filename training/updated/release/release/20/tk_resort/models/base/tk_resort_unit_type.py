# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class TkResortUnitType(models.Model):
    _name = 'tk.resort.unit.type'
    _description = 'Unit Type'
    _inherit = ['mail.thread', 'image.mixin']
    _order = 'property_id, sequence, name, id'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True, tracking=True)
    code = fields.Char(required=True, tracking=True, help="Short code, unique in the property (tape chart, reports).")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True, tracking=True)
    color = fields.Integer(help="Colour of the type's rows on the tape chart.")
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='restrict', check_company=True, tracking=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    category_id = fields.Many2one('tk.resort.unit.category', string='Category', ondelete='restrict')
    booking_mode = fields.Selection(
        [('night', 'Overnight'), ('day', 'Day Use')], required=True, default='night', tracking=True,
        help="Overnight: booked by the night (rooms, villas, tents). Day Use: booked for the day only (cabanas, "
             "day rooms); no night audit charge.")

    standard_occupancy = fields.Integer(
        default=2, tracking=True,
        help="Guests included in the price of the unit. More guests pay the extra-person rate (up to the maximum).")
    max_adults = fields.Integer(string='Max. Adults', default=2, tracking=True)
    max_children = fields.Integer(string='Max. Children', default=0, tracking=True)
    max_occupancy = fields.Integer(string='Max. Guests', default=2, tracking=True,
                                   help="Adults and children together.")
    max_extra_beds = fields.Integer(string='Max. Extra Beds', default=0)
    bed_setup = fields.Char(translate=True, help="For example: 1 King bed + 1 sofa bed.")
    area = fields.Float(digits=(10, 1))
    area_uom = fields.Selection(related='property_id.area_uom')

    amenity_ids = fields.Many2many('tk.resort.amenity', 'tk_resort_unit_type_amenity_rel', 'unit_type_id',
                                   'amenity_id', string='Amenities')
    short_description = fields.Text(translate=True, help="One or two sentences for unit cards and the booking site.")
    description = fields.Html(translate=True)

    unit_ids = fields.One2many('tk.resort.unit', 'unit_type_id', string='Units')
    unit_count = fields.Integer(compute='_compute_unit_count')

    _unique_code = models.Constraint(
        'UNIQUE(property_id, code)',
        'Another unit type of this property already uses this code.',
    )
    _positive_capacity = models.Constraint(
        'CHECK(max_occupancy >= 1 AND standard_occupancy >= 1 AND max_adults >= 1 AND max_children >= 0 '
        'AND max_extra_beds >= 0 AND area >= 0)',
        'A unit type takes at least one guest, and capacities, extra beds and area cannot be negative.',
    )

    @api.depends('unit_ids')
    def _compute_unit_count(self):
        counts = dict(self.env['tk.resort.unit']._read_group([('unit_type_id', 'in', self._origin.ids)],
                                                             ['unit_type_id'], ['__count']))
        for unit_type in self:
            unit_type.unit_count = counts.get(unit_type._origin, 0)

    @api.constrains('standard_occupancy', 'max_adults', 'max_children', 'max_occupancy')
    def _check_capacity(self):
        for unit_type in self:
            if unit_type.standard_occupancy > unit_type.max_occupancy:
                raise ValidationError(self.env._(
                    "%(type)s: the guests included in the price (%(standard)s) cannot exceed the maximum (%(max)s).",
                    type=unit_type.name, standard=unit_type.standard_occupancy, max=unit_type.max_occupancy))
            if unit_type.max_adults > unit_type.max_occupancy:
                raise ValidationError(self.env._(
                    "%(type)s: the maximum of adults (%(adults)s) cannot exceed the maximum of guests (%(max)s).",
                    type=unit_type.name, adults=unit_type.max_adults, max=unit_type.max_occupancy))

    def write(self, vals):
        if 'property_id' in vals:
            moved = self.filtered(lambda unit_type: unit_type.property_id.id != vals['property_id']
                                  and unit_type.with_context(active_test=False).unit_ids)
            if moved:
                # the units' zones, keys and connecting rooms belong to the old property
                raise ValidationError(self.env._(
                    "%(types)s already has units: it cannot move to another property.",
                    types=', '.join(moved.mapped('name'))))
        return super().write(vals)

    def action_open_units(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Units"),
            'res_model': 'tk.resort.unit',
            'view_mode': 'list,form',
            'domain': [('unit_type_id', '=', self.id)],
            'context': {'default_unit_type_id': self.id},
        }
