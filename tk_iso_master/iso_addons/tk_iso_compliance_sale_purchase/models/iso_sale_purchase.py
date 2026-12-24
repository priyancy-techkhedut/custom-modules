# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError

ISO_USER = "tk_iso_compliance.group_iso_user"


def _reference_count(env, record):
    """Nonconformities pointing at ``record`` through their Related Document."""
    NC = env["tk.iso.nonconformity"]
    if not NC.has_access("read"):
        return 0
    return NC.search_count([("reference", "=", f"{record._name},{record.id}")])


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    @api.model
    def _tk_iso_reference_models(self):
        return super()._tk_iso_reference_models() + [("sale.order", _("Sales Order")),
                                                      ("purchase.order", _("Purchase Order"))]


class TkIsoComplaint(models.Model):
    _inherit = "tk.iso.complaint"

    sale_order_id = fields.Many2one("sale.order", string="Sales Order", check_company=True, index="btree_not_null")

    @api.onchange("sale_order_id")
    def _onchange_sale_order_id(self):
        if self.sale_order_id:
            self.partner_id = self.sale_order_id.partner_id.commercial_partner_id
            self.order_ref = self.sale_order_id.client_order_ref or self.sale_order_id.name


class TkIsoSupplierEvaluation(models.Model):
    _inherit = "tk.iso.supplier.evaluation"

    def action_use_on_time_rate(self):
        """The delivery score from Odoo's on-time delivery rate (needs Inventory with Purchase)."""
        for evaluation in self:
            partner = evaluation.partner_id.sudo()
            if "on_time_rate" not in partner._fields:
                raise UserError(_("The on-time delivery rate comes with Inventory: install it to use it here."))
            rate = partner.on_time_rate
            if rate < 0:
                raise UserError(_("No receipts of %(supplier)s yet to measure on-time delivery.",
                                  supplier=partner.display_name))
            evaluation.delivery_score = round(rate, 1)
        return True


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_iso_po_supplier_check = fields.Selection([
        ("off", "Do not check"),
        ("warn", "Record a warning on the order"),
        ("block", "Block the confirmation"),
    ], string="Unapproved Suppliers on Purchase Orders", default="warn",
        help="When a purchase order is confirmed for a disqualified supplier, or one overdue for re-evaluation.")


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tk_iso_po_supplier_check = fields.Selection(related="company_id.tk_iso_po_supplier_check", readonly=False)


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    tk_iso_supplier_state = fields.Selection(selection=lambda self: self.env["res.partner"]._fields[
        "tk_iso_supplier_state"].selection, string="Supplier Approval", compute="_compute_tk_iso_supplier")
    tk_iso_supplier_issue = fields.Char(string="Supplier Warning", compute="_compute_tk_iso_supplier")
    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_nc_count")

    @api.depends("partner_id", "company_id")
    def _compute_tk_iso_supplier(self):
        for order in self:
            approval = order.partner_id.sudo().with_company(order.company_id)._tk_iso_supplier_approval() \
                if order.partner_id else self.env["tk.iso.supplier.approval"]
            order.tk_iso_supplier_state = approval.state or "none"
            order.tk_iso_supplier_issue = order._tk_iso_supplier_issue(approval)

    def _tk_iso_supplier_issue(self, approval):
        """Why the supplier should not get an order, or False."""
        if not approval:
            return False
        if approval.state == "disqualified":
            return _("%(supplier)s is disqualified on the approved supplier list.",
                     supplier=approval.partner_id.display_name)
        if approval.valid_until and approval.valid_until < fields.Date.context_today(self):
            return _("%(supplier)s was due for re-evaluation on %(date)s.", supplier=approval.partner_id.display_name,
                     date=approval.valid_until)
        return False

    def _compute_tk_iso_nc_count(self):
        for order in self:
            order.tk_iso_nc_count = _reference_count(self.env, order) if order.id else 0

    def button_confirm(self):
        warned = self.browse()
        for order in self:
            issue = order.tk_iso_supplier_issue
            mode = order.company_id.tk_iso_po_supplier_check
            if issue and mode == "block":
                raise UserError(_("%(order)s cannot be confirmed: %(issue)s", order=order.name, issue=issue))
            if issue and mode == "warn":
                warned |= order
        result = super().button_confirm()
        for order in warned:
            order.message_post(body=Markup("<p><strong>%s</strong> %s</p>") % (
                _("Confirmed for a supplier that is not approved:"), order.tk_iso_supplier_issue))
        return result

    def action_tk_iso_raise_ncr(self):
        self.ensure_one()
        nc, action = self.env["tk.iso.nonconformity"]._tk_iso_raise("supplier", self, {
            "title": _("Supplier problem: %(order)s", order=self.name), "partner_id": self.partner_id.id,
            "nc_type": "product", "reference": f"{self._name},{self.id}", "owner_id": self.env.uid,
        })
        return action

    def action_tk_iso_open_ncs(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Nonconformities: %(order)s", order=self.name),
                "res_model": "tk.iso.nonconformity", "view_mode": "list,form",
                "domain": [("reference", "=", f"{self._name},{self.id}")]}


class SaleOrder(models.Model):
    _inherit = "sale.order"

    tk_iso_complaint_ids = fields.One2many("tk.iso.complaint", "sale_order_id", string="Complaints",
                                           groups=ISO_USER)
    tk_iso_complaint_count = fields.Integer(string="Complaint Count", compute="_compute_tk_iso_counts")
    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_counts")

    def _compute_tk_iso_counts(self):
        Complaint = self.env["tk.iso.complaint"]
        can_read = Complaint.has_access("read")
        counts = dict(Complaint._read_group([("sale_order_id", "in", self.ids)], ["sale_order_id"], ["__count"])) \
            if can_read and self.ids else {}
        for order in self:
            order.tk_iso_complaint_count = counts.get(order, 0)
            order.tk_iso_nc_count = _reference_count(self.env, order) if order.id else 0

    def action_tk_iso_register_complaint(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.complaint", "view_mode": "form",
                "views": [(False, "form")],
                "context": {"default_sale_order_id": self.id, "default_company_id": self.company_id.id,
                            "default_partner_id": self.partner_id.commercial_partner_id.id,
                            "default_order_ref": self.client_order_ref or self.name}}

    def action_tk_iso_open_complaints(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Complaints: %(order)s", order=self.name),
                "res_model": "tk.iso.complaint", "view_mode": "list,form", "domain": [("sale_order_id", "=", self.id)],
                "context": {"default_sale_order_id": self.id}}

    def action_tk_iso_open_ncs(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Nonconformities: %(order)s", order=self.name),
                "res_model": "tk.iso.nonconformity", "view_mode": "list,form",
                "domain": [("reference", "=", f"{self._name},{self.id}")]}
