# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The resort map: the property's own site plan (an image the resort uploads; no map service) with a shape
drawn on each unit, coloured live by its status. Points are stored relative to the image (0–1), so the plan
can be shown at any size."""
import base64
import io
import json

from PIL import Image

from odoo import api, fields, models
from odoo.exceptions import ValidationError

BLOCK_KINDS = ('out_of_order', 'out_of_service')


class TkResortMap(models.Model):
    _name = 'tk.resort.map'
    _description = 'Resort Map'
    _order = 'sequence, id'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    property_id = fields.Many2one('tk.resort.property', required=True, ondelete='cascade', check_company=True,
                                  default=lambda self: self.env['tk.resort.property'].search([], limit=1))
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    image = fields.Image(string='Site Plan', required=True, max_width=4096, max_height=4096,
                         help="Your site plan, a drawing or an aerial photo (PNG, JPEG or WebP).")
    shape_ids = fields.One2many('tk.resort.map.shape', 'map_id', string='Units on the Map')
    shape_count = fields.Integer(compute='_compute_shape_count')

    def _compute_shape_count(self):
        for site_map in self:
            site_map.shape_count = len(site_map.shape_ids)

    def action_open(self):
        self.ensure_one()
        return {'type': 'ir.actions.client', 'tag': 'tk_resort.resort_map', 'name': self.name,
                'params': {'map_id': self.id}}

    # ------------------------------------------------------------------ the map's data

    @api.model
    def tk_maps(self):
        """The maps the user may see (for the switcher)."""
        return [{'id': site_map.id, 'name': site_map.name, 'property': site_map.property_id.name}
                for site_map in self.search([])]

    @api.model
    def _tk_unmapped_properties(self):
        """Properties without a map yet: listed in the switcher, not selectable, so it is clear why."""
        mapped = self.search([]).property_id
        return [prop.name for prop in self.env['tk.resort.property'].search([]) - mapped]

    @api.model
    def tk_map_data(self, map_id):
        site_map = self.browse(map_id).exists() if map_id else self.search([], limit=1)
        if not site_map:
            return {'map': False, 'maps': self.tk_maps(), 'unmapped': self._tk_unmapped_properties()}
        site_map.check_access('read')
        prop = site_map.property_id
        units = self.env['tk.resort.unit'].search([('property_id', '=', prop.id)], order='sequence, name')
        status = site_map._tk_unit_status(units)
        return {
            'map': {'id': site_map.id, 'name': site_map.name, 'property': prop.name, 'ratio': site_map._tk_ratio(),
                    'business_date': fields.Date.to_string(prop.business_date),
                    'image': f'/web/image/tk.resort.map/{site_map.id}/image?unique={site_map.write_date and site_map.write_date.timestamp()}'},
            'maps': self.tk_maps(),
            'unmapped': self._tk_unmapped_properties(),
            'shapes': [{'id': shape.id, 'unit_id': shape.unit_id.id, 'points': shape._tk_points()}
                       for shape in site_map.shape_ids],
            'units': [{'id': unit.id, 'name': unit.name, 'type': unit.unit_type_id.name, **status[unit.id]}
                      for unit in units],
            'can_edit': self.env.user.has_group('tk_resort.group_tk_resort_manager'),
            'can_clean': any(self.env.user.has_group(f'tk_resort.group_tk_resort_{role}')
                             for role in ('housekeeping', 'front_desk', 'maintenance')),
        }

    def _tk_ratio(self):
        """Height / width of the plan, so the drawing on it keeps its proportions."""
        self.ensure_one()
        try:
            width, height = Image.open(io.BytesIO(base64.b64decode(self.image))).size
            return round(height / width, 4) if width else 1.0
        except (OSError, ValueError, TypeError):
            return 1.0

    def _tk_unit_status(self, units):
        """{unit id: occupancy, housekeeping, block, the stay now and the arrival of the day} in a few queries."""
        self.ensure_one()
        day = self.property_id.business_date
        lines = self.env['tk.resort.reservation.line'].sudo().search([
            ('unit_id', 'in', units.ids), ('tk_blocking', '=', True), ('date_from', '<=', day),
            ('date_to', '>=', day), ('state', 'in', ('hold', 'confirmed', 'checked_in'))])
        blocks = self.env['tk.resort.unit.block'].sudo().search([
            ('unit_id', 'in', units.ids), ('state', '=', 'active'), ('kind', 'in', BLOCK_KINDS),
            ('date_from', '<=', day), ('date_to', '>', day)])
        block_of = {block.unit_id.id: block for block in blocks}
        repairs = self.env['maintenance.request'].sudo().search([
            ('tk_unit_id', 'in', units.ids), ('done', '=', False), ('archive', '=', False)], order='id')
        result = {}
        for unit in units:
            mine = lines.filtered(lambda line: line.unit_id == unit)
            arriving = mine.filtered(lambda line: line.date_from == day and line.state in ('hold', 'confirmed'))[:1]
            departing = mine.filtered(lambda line: line.date_to == day and line.state == 'checked_in')[:1]
            staying = mine.filtered(lambda line: line.date_from <= day < line.date_to and line.state == 'checked_in')[:1]
            if arriving and departing:
                occupancy = 'turnover'
            elif departing:
                occupancy = 'departing'
            elif arriving:
                occupancy = 'arriving'
            elif staying:
                occupancy = 'occupied'
            else:
                occupancy = 'vacant'
            block = block_of.get(unit.id)
            stay = (staying or departing).reservation_id
            result[unit.id] = {
                'occupancy': occupancy, 'hk_state': unit.hk_state, 'ready': unit.hk_ready,
                'block': block.kind if block else False, 'block_reason': block.reason or '' if block else '',
                'stay': {'id': stay.id, 'name': stay.name, 'guest': stay.partner_id.name,
                         'partner_id': stay.partner_id.id, 'date_from': fields.Date.to_string(stay.date_from),
                         'date_to': fields.Date.to_string(stay.date_to)}
                if stay else False,
                'arrival': {'id': arriving.reservation_id.id, 'name': arriving.reservation_id.name,
                            'guest': arriving.reservation_id.partner_id.name}
                if arriving else False,
                # open repairs: what the maintenance view of the map shows
                'repairs': [{'id': repair.id, 'name': repair.name}
                            for repair in repairs if repair.tk_unit_id == unit],
            }
        return result

    @api.model
    def tk_report_issue(self, unit_id, description):
        """Something broken in a unit, from the map: a repair request (Maintenance)."""
        unit = self.env['tk.resort.unit'].browse(int(unit_id)).exists()
        if not unit or not (description or '').strip():
            raise ValidationError(self.env._("Describe the issue."))
        unit._tk_report_issue(description.strip())
        return True

    def tk_save_shapes(self, shapes):
        """Replace the map's shapes: [{'unit_id', 'points': [[x, y], …]}] (managers)."""
        self.ensure_one()
        self.check_access('write')
        commands = [(5, 0, 0)]
        for shape in shapes or []:
            commands.append((0, 0, {'unit_id': int(shape['unit_id']), 'points': json.dumps(shape['points'])}))
        self.shape_ids = commands
        return True


class TkResortMapShape(models.Model):
    _name = 'tk.resort.map.shape'
    _description = 'Unit on a Resort Map'

    map_id = fields.Many2one('tk.resort.map', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='map_id.company_id', store=True)
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', required=True, ondelete='cascade')
    points = fields.Text(required=True, help="The outline, as [[x, y], …] relative to the plan (0 to 1).")

    _sql_constraints = [
        ('one_shape', 'UNIQUE(map_id, unit_id)', 'A unit is drawn once on a map.'),
    ]

    def _tk_points(self):
        self.ensure_one()
        try:
            return json.loads(self.points)
        except ValueError:
            return []

    @api.constrains('points', 'unit_id', 'map_id')
    def _check_shape(self):
        for shape in self:
            points = shape._tk_points()
            valid = isinstance(points, list) and len(points) >= 3 and all(
                isinstance(point, list) and len(point) == 2
                and all(isinstance(value, (int, float)) and -0.01 <= value <= 1.01 for value in point)
                for point in points)
            if not valid:
                raise ValidationError(self.env._("A shape has at least three points inside the plan."))
            if shape.unit_id.property_id != shape.map_id.property_id:
                raise ValidationError(self.env._("%(unit)s is not a unit of %(property)s.", unit=shape.unit_id.name,
                                                 property=shape.map_id.property_id.name))
