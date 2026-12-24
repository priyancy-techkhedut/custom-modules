# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models

from odoo.addons.tk_iso_compliance_stock.models.iso_stock import _open_ncs, _raise_ncr, _set_nc_counts


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_nc_count")

    def _compute_tk_iso_nc_count(self):
        _set_nc_counts(self)

    def action_tk_iso_raise_ncr(self):
        self.ensure_one()
        return _raise_ncr(self, "process", {
            "title": _("Nonconforming production: %(order)s", order=self.name), "product_id": self.product_id.id,
            "lot_id": self.lot_producing_ids[:1].id, "qty_affected": self.product_qty, "nc_type": "process"})

    def action_tk_iso_open_ncs(self):
        return _open_ncs(self)


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    @api.model
    def _tk_iso_reference_models(self):
        return super()._tk_iso_reference_models() + [("mrp.production", _("Manufacturing Order"))]
