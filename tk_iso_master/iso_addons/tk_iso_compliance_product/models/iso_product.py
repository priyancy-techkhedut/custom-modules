# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models


def _product_values(product, vals):
    """Reference and description from the product, unless they were given."""
    values = {}
    if not vals.get("item_ref"):
        values["item_ref"] = product.default_code or product.display_name
    if not vals.get("item_description"):
        values["item_description"] = product.display_name
    return values


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    product_id = fields.Many2one("product.product", string="Product", check_company=True, index="btree_not_null",
                                 tracking=True)

    @api.onchange("product_id")
    def _onchange_product_id(self):
        if self.product_id:
            self.item_ref = self.product_id.default_code or self.product_id.display_name
            self.uom_id = self.product_id.uom_id
            if not self.item_description:
                self.item_description = self.product_id.display_name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("product_id"):
                product = self.env["product.product"].browse(vals["product_id"])
                vals.update(_product_values(product, vals))
                vals.setdefault("uom_id", product.uom_id.id)
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("product_id") and "item_ref" not in vals:
            product = self.env["product.product"].browse(vals["product_id"])
            vals = {**vals, "item_ref": product.default_code or product.display_name}
        return super().write(vals)


class TkIsoNcDisposition(models.Model):
    _inherit = "tk.iso.nc.disposition"

    product_id = fields.Many2one("product.product", string="Product", check_company=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("product_id") and vals.get("nc_id"):
                vals["product_id"] = self.env["tk.iso.nonconformity"].browse(vals["nc_id"]).product_id.id
            if vals.get("product_id") and not vals.get("uom_id"):
                vals["uom_id"] = self.env["product.product"].browse(vals["product_id"]).uom_id.id
        return super().create(vals_list)


class TkIsoComplaint(models.Model):
    _inherit = "tk.iso.complaint"

    product_id = fields.Many2one("product.product", string="Product", check_company=True, index="btree_not_null")

    @api.onchange("product_id")
    def _onchange_product_id(self):
        if self.product_id:
            self.item_ref = self.product_id.default_code or self.product_id.display_name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("product_id") and not vals.get("item_ref"):
                product = self.env["product.product"].browse(vals["product_id"])
                vals["item_ref"] = product.default_code or product.display_name
        return super().create(vals_list)

    def action_raise_ncr(self):
        # an NCR raised from the complaint carries its product
        result = super().action_raise_ncr()
        for complaint in self.filtered(lambda record: record.product_id and record.nc_id
                                       and not record.nc_id.product_id):
            complaint.nc_id.product_id = complaint.product_id
        return result


class TkIsoSupplierApproval(models.Model):
    _inherit = "tk.iso.supplier.approval"

    product_categ_ids = fields.Many2many("product.category", "tk_iso_supplier_approval_categ_rel", "approval_id",
                                         "categ_id", string="Approved Categories",
                                         help="Product categories we may buy from this supplier.")


class ProductTemplate(models.Model):
    _inherit = "product.template"

    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_counts")
    tk_iso_complaint_count = fields.Integer(string="Complaints", compute="_compute_tk_iso_counts")

    def _compute_tk_iso_counts(self):
        counts = {}
        for model in ("tk.iso.nonconformity", "tk.iso.complaint"):
            Model = self.env[model]
            per_template = {}
            if Model.has_access("read"):
                # group by the product, then add the products up per template (Odoo 18 cannot group on a dotted path)
                for product, count in Model._read_group([("product_id.product_tmpl_id", "in", self.ids)],
                                                        ["product_id"], ["__count"]):
                    template = product.product_tmpl_id
                    per_template[template] = per_template.get(template, 0) + count
            counts[model] = per_template
        for template in self:
            template.tk_iso_nc_count = counts["tk.iso.nonconformity"].get(template, 0)
            template.tk_iso_complaint_count = counts["tk.iso.complaint"].get(template, 0)

    def _tk_iso_open(self, model, name):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("%(what)s: %(product)s", what=name, product=self.display_name),
                "res_model": model, "view_mode": "list,form",
                "domain": [("product_id.product_tmpl_id", "=", self.id)],
                "context": {"default_product_id": self.product_variant_id.id}}

    def action_tk_iso_open_ncs(self):
        return self._tk_iso_open("tk.iso.nonconformity", _("Nonconformities"))

    def action_tk_iso_open_complaints(self):
        return self._tk_iso_open("tk.iso.complaint", _("Complaints"))
    
class ProductProduct(models.Model):
    _inherit = "product.product"

    def action_tk_iso_open_ncs(self):
        return self._tk_iso_open_variant(self.product_tmpl_id.action_tk_iso_open_ncs())

    def action_tk_iso_open_complaints(self):
        return self._tk_iso_open_variant(self.product_tmpl_id.action_tk_iso_open_complaints())

    def _tk_iso_open_variant(self, action):
        # the same list as on the template (all its variants), a new record starts on this variant
        self.ensure_one()
        action["context"] = {"default_product_id": self.id}
        return action
