# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models

ISO_READER = "tk_iso_compliance.group_iso_reader"


class ResPartner(models.Model):
    _inherit = "res.partner"

    tk_iso_supplier_approval_ids = fields.One2many("tk.iso.supplier.approval", "partner_id",
                                                   string="Supplier Approvals", groups=ISO_READER)
    tk_iso_supplier_state = fields.Selection([
        ("none", "Not evaluated"),
        ("evaluating", "Being Evaluated"),
        ("approved", "Approved"),
        ("conditional", "Approved with Conditions"),
        ("probation", "On Probation"),
        ("disqualified", "Disqualified"),
    ], string="ISO Supplier Status", compute="_compute_tk_iso_supplier", groups=ISO_READER)
    tk_iso_complaint_count = fields.Integer(string="Complaints", compute="_compute_tk_iso_counts",
                                            groups="tk_iso_compliance.group_iso_user")
    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_counts",
                                     groups="tk_iso_compliance.group_iso_user")

    @api.depends("commercial_partner_id.tk_iso_supplier_approval_ids.state")
    @api.depends_context("company")
    def _compute_tk_iso_supplier(self):
        for partner in self:
            approval = partner.commercial_partner_id.tk_iso_supplier_approval_ids.filtered(
                lambda approval: approval.company_id == self.env.company)[:1]
            partner.tk_iso_supplier_state = approval.state or "none"

    @api.depends_context("company")
    def _compute_tk_iso_counts(self):
        for partner in self:
            domain = [("partner_id", "child_of", partner.commercial_partner_id.id),
                      ("company_id", "=", self.env.company.id)]
            partner.tk_iso_complaint_count = self.env["tk.iso.complaint"].search_count(domain) if partner.id else 0
            partner.tk_iso_nc_count = self.env["tk.iso.nonconformity"].search_count(domain) if partner.id else 0

    def _tk_iso_supplier_approval(self):
        self.ensure_one()
        return self.commercial_partner_id.tk_iso_supplier_approval_ids.filtered(
            lambda approval: approval.company_id == self.env.company)[:1]

    def action_tk_iso_supplier_approval(self):
        self.ensure_one()
        approval = self._tk_iso_supplier_approval()
        action = {"type": "ir.actions.act_window", "res_model": "tk.iso.supplier.approval", "view_mode": "form"}
        if approval:
            return {**action, "res_id": approval.id}
        return {**action, "context": {"default_partner_id": self.commercial_partner_id.id}}

    def action_tk_iso_complaints(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.complaint", "view_mode": "list,form",
                "domain": [("partner_id", "child_of", self.commercial_partner_id.id)],
                "context": {"default_partner_id": self.commercial_partner_id.id}}

    def action_tk_iso_nonconformities(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.nonconformity", "view_mode": "list,form",
                "domain": [("partner_id", "child_of", self.commercial_partner_id.id)],
                "context": {"default_partner_id": self.commercial_partner_id.id}}
