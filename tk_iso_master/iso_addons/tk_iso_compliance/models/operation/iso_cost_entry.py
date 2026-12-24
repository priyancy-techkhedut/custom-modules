# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

COST_CATEGORIES = [
    ("prevention", "Prevention"),
    ("appraisal", "Appraisal"),
    ("internal_failure", "Internal failure"),
    ("external_failure", "External failure"),
]
COST_SOURCES = {
    "tk.iso.nonconformity": "nonconformity",
    "tk.iso.complaint": "complaint",
    "tk.iso.scar": "scar",
    "tk.iso.capa": "capa",
}


class TkIsoCostEntry(models.Model):
    """One cost of quality (prevention, appraisal, internal or external failure), on a record or on its own."""
    _name = "tk.iso.cost.entry"
    _description = "Cost of Quality Entry"
    _inherit = ["tk.iso.audited.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True

    _iso_audited_fields = ("date", "category", "description", "amount", "res_model", "res_id")

    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    currency_id = fields.Many2one(related="company_id.currency_id")
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today, index=True)
    category = fields.Selection(COST_CATEGORIES, string="Category", required=True, default="internal_failure")
    description = fields.Char(string="What", required=True, help="e.g. rework labour, scrapped material, freight")
    amount = fields.Monetary(string="Amount", required=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    res_model = fields.Char(string="Record Model", index=True, readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", index=True, readonly=True)
    res_name = fields.Char(string="Record", compute="_compute_res_name")
    source = fields.Selection([
        ("nonconformity", "Nonconformity"),
        ("complaint", "Complaint"),
        ("scar", "Supplier corrective action"),
        ("capa", "Corrective action"),
        ("other", "Other"),
    ], string="Source", compute="_compute_source", store=True)

    @api.model_create_multi
    def create(self, vals_list):
        entries = super().create(vals_list)
        entries._invalidate_record_totals()
        return entries

    def write(self, vals):
        self._invalidate_record_totals()
        result = super().write(vals)
        self._invalidate_record_totals()
        return result

    def unlink(self):
        self._invalidate_record_totals()
        return super().unlink()

    def _invalidate_record_totals(self):
        """The records' totals are computed from the entries, not stored: drop them from the cache."""
        for entry in self.filtered("res_model"):
            if entry.res_model in self.env:
                self.env[entry.res_model].browse(entry.res_id).invalidate_recordset(["cost_total", "cost_count"])

    @api.depends("res_model")
    def _compute_source(self):
        for entry in self:
            entry.source = COST_SOURCES.get(entry.res_model, "other")

    @api.depends("res_model", "res_id")
    def _compute_res_name(self):
        for entry in self:
            record = entry.res_model in self.env and self.env[entry.res_model].browse(entry.res_id).exists()
            entry.res_name = record.sudo().display_name if record else False

    @api.constrains("res_model", "res_id")
    def _check_record(self):
        for entry in self:
            if bool(entry.res_model) != bool(entry.res_id):
                raise ValidationError(_("A cost entry belongs to a record (model and id) or to none."))
            if entry.res_model and (entry.res_model not in self.env
                                    or "cost_waived" not in self.env[entry.res_model]._fields):
                raise ValidationError(_("Costs cannot be recorded on %(model)s.", model=entry.res_model))

    @api.constrains("amount")
    def _check_amount(self):
        for entry in self:
            if entry.amount < 0:
                raise ValidationError(_("Record a cost as a positive amount."))

    def action_open_record(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self.res_model, "res_id": self.res_id,
                "view_mode": "form"}
