# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models


class TkIsoCapa(models.Model):
    _inherit = "tk.iso.capa"

    drill_id = fields.Many2one("tk.iso.emergency.drill", string="Emergency Drill", check_company=True,
                               index="btree_not_null")


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    source = fields.Selection(selection_add=[("compliance", "Compliance evaluation")],
                              ondelete={"compliance": "set default"})

    @api.model
    def _tk_iso_reference_models(self):
        return super()._tk_iso_reference_models() + [("tk.iso.compliance.obligation", _("Compliance Obligation"))]
