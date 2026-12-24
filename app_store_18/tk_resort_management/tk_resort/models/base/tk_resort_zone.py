# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class TkResortZone(models.Model):
    _name = 'tk.resort.zone'
    _description = 'Resort Zone'
    _order = 'property_id, complete_name, id'
    _parent_store = True
    _rec_name = 'complete_name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    complete_name = fields.Char(compute='_compute_complete_name', recursive=True, store=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', required=True, index=True,
                                  ondelete='cascade', check_company=True,
                                  default=lambda self: self.env['tk.resort.property']._tk_default_property())
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    parent_id = fields.Many2one('tk.resort.zone', string='Inside', index=True, ondelete='cascade',
                                domain="[('property_id', '=', property_id)]",
                                help="A floor inside a building, a wing inside an island…")
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many('tk.resort.zone', 'parent_id', string='Sub-zones')
    unit_ids = fields.One2many('tk.resort.unit', 'zone_id', string='Units')
    unit_count = fields.Integer(compute='_compute_unit_count')
    description = fields.Text(translate=True)

    @api.depends('name', 'parent_id.complete_name')
    def _compute_complete_name(self):
        for zone in self:
            zone.complete_name = f'{zone.parent_id.complete_name} / {zone.name}' if zone.parent_id else zone.name

    @api.depends('unit_ids')
    def _compute_unit_count(self):
        zones = self._origin
        counts = dict(self.env['tk.resort.unit']._read_group([('zone_id', 'child_of', zones.ids)], ['zone_id'],
                                                             ['__count'])) if zones else {}
        for zone in self:
            path = zone._origin.parent_path
            zone.unit_count = sum(count for sub, count in counts.items() if path and sub.parent_path.startswith(path))

    @api.constrains('parent_id')
    def _check_parent(self):
        if self._has_cycle():
            raise ValidationError(self.env._("A zone cannot be inside itself."))
        for zone in self:
            if zone.parent_id and zone.parent_id.property_id != zone.property_id:
                raise ValidationError(self.env._(
                    "Zone %(zone)s and the zone it is inside (%(parent)s) must belong to the same property.",
                    zone=zone.name, parent=zone.parent_id.name))
