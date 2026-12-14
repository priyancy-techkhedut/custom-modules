# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, models
from odoo.exceptions import UserError


class TkResortUnit(models.Model):
    """Units and the availability ledger: totals follow the active units of each type."""
    _inherit = 'tk.resort.unit'

    @api.model_create_multi
    def create(self, vals_list):
        units = super().create(vals_list)
        self.env['tk.resort.availability']._tk_refresh_totals(units.unit_type_id)
        return units

    def write(self, vals):
        if not {'active', 'unit_type_id', 'parent_id'} & vals.keys():
            return super().write(vals)
        Availability = self.env['tk.resort.availability']
        leaving = self.filtered(
            lambda unit: ('active' in vals and not vals['active'] and unit.active)
            or ('unit_type_id' in vals and unit.unit_type_id.id != vals['unit_type_id'])
            or ('parent_id' in vals and unit.parent_id.id != (vals['parent_id'] or False)))
        taken = Availability._tk_unit_has_future_nights(leaving) if leaving else False
        if taken:
            raise UserError(self.env._(
                "%(unit)s has bookings from today on: move them to another unit before archiving it, changing its "
                "type or its villa.", unit=taken))
        types = self.unit_type_id
        res = super().write(vals)
        Availability._tk_refresh_totals(types | self.unit_type_id)
        return res

    def unlink(self):
        Availability = self.env['tk.resort.availability']
        taken = Availability._tk_unit_has_future_nights(self)
        if taken:
            raise UserError(self.env._("%(unit)s has bookings from today on: it cannot be deleted.", unit=taken))
        types = self.unit_type_id
        res = super().unlink()
        Availability._tk_refresh_totals(types)
        return res


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    def _tk_assign_on_booking(self):
        """Types of multi-key villas (the villas or their keys) need a unit at booking time."""
        self.ensure_one()
        return bool(self.env['tk.resort.unit'].sudo().search_count(
            [('unit_type_id', '=', self.id), '|', ('parent_id', '!=', False), ('child_ids', '!=', False)], limit=1))
