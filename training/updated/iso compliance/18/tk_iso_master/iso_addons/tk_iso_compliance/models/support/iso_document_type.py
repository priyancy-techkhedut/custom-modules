# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkIsoDocumentType(models.Model):
    """Kind of controlled document: numbering prefix, approval route, review period, retention."""
    _name = "tk.iso.document.type"
    _description = "Document Type"
    _order = "sequence, name"
    _check_company_auto = True

    name = fields.Char(string="Type", required=True, translate=True)
    prefix = fields.Char(string="Prefix", required=True, help="Start of the document number, e.g. QP for QP-PUR-004")
    sequence = fields.Integer(default=10)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    sequence_id = fields.Many2one("ir.sequence", string="Numbering", readonly=True, copy=False)
    approval_route_id = fields.Many2one("tk.iso.approval.route", string="Approval Route", check_company=True)
    review_months = fields.Integer(string="Review Every (Months)", default=24)
    retention_years = fields.Integer(string="Keep Obsolete Versions (Years)", default=10)
    requires_change_request = fields.Boolean(
        string="Needs a Change Request",
        help="A new version can only go to approval with an approved change request.")
    training_required = fields.Boolean(string="Readers Must Acknowledge",
                                       help="When a version becomes effective, its audience must confirm they read it.")
    external = fields.Boolean(string="External Documents",
                              help="Standards, customer specifications, laws: registered by edition, not approved here.")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("company_prefix_uniq", "unique(company_id, prefix)", "Document prefixes are unique per company."),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        types = super().create(vals_list)
        for doc_type in types:
            doc_type.sequence_id = self.env["ir.sequence"].sudo().create({
                "name": _("ISO documents %(prefix)s", prefix=doc_type.prefix),
                "padding": 3,
                "implementation": "no_gap",         # a document register has no holes
                "company_id": doc_type.company_id.id,
            })
        return types

    @api.constrains("review_months", "retention_years")
    def _check_periods(self):
        for doc_type in self:
            if doc_type.review_months < 0 or doc_type.retention_years < 0:
                raise ValidationError(_("Review and retention periods cannot be negative."))

    def _next_code(self, process):
        """QP-PUR-004: prefix, process code (when there is one), number per type."""
        self.ensure_one()
        number = self.sequence_id.sudo().next_by_id()
        return "-".join(part for part in (self.prefix, process.code if process else None, number) if part)
