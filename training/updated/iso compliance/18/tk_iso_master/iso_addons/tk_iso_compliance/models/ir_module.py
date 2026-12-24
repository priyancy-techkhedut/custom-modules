# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class IrModuleModule(models.Model):
    _inherit = "ir.module.module"

    def _load_module_terms(self, modules, langs, overwrite=False, imported_module=False):
        # a language installed now also reaches the KPIs and document types made by code at install
        result = super()._load_module_terms(modules, langs, overwrite=overwrite)
        if "tk_iso_compliance" in modules and "tk.iso.kpi" in self.env:
            self.env["res.company"].sudo().search([])._tk_iso_translate_defaults(langs)
        return result
