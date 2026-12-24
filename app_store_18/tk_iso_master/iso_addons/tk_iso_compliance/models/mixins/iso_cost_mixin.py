# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models

COST_GROUPS = "tk_iso_compliance.group_iso_top_management,tk_iso_compliance.group_iso_manager"


class TkIsoCostMixin(models.AbstractModel):
    """Cost of quality per record: entries live in ``tk.iso.cost.entry`` (res_model / res_id), rolled up here.

    Costs stay addable after the record is closed (a warranty claim arrives late), so they are not
    fields of the record itself."""
    _name = "tk.iso.cost.mixin"
    _description = "ISO Cost of Quality"

    cost_total = fields.Monetary(string="Cost of Quality", compute="_compute_cost_total",
                                 currency_field="cost_currency_id", groups=COST_GROUPS)
    cost_count = fields.Integer(string="Cost Entries", compute="_compute_cost_total", groups=COST_GROUPS)
    cost_currency_id = fields.Many2one("res.currency", string="Cost Currency", compute="_compute_cost_currency_id")
    cost_waived = fields.Boolean(string="No Costs to Record", groups=COST_GROUPS,
                                 help="Tick when this record caused no cost worth recording.")

    # the concrete model owns ``company_id``; the mixin cannot name it statically
    @api.depends(lambda self: ["company_id"] if "company_id" in self._fields else [])
    def _compute_cost_currency_id(self):
        for record in self:
            company = record.company_id if "company_id" in record._fields else self.env.company
            record.cost_currency_id = (company or self.env.company).currency_id

    def _compute_cost_total(self):
        totals = {}
        if self.ids:
            for res_id, amount, count in self.env["tk.iso.cost.entry"].sudo()._read_group(
                    [("res_model", "=", self._name), ("res_id", "in", self.ids)], ["res_id"],
                    ["amount:sum", "__count"]):
                totals[res_id] = (amount, count)
        for record in self:
            record.cost_total, record.cost_count = totals.get(record.id, (0.0, 0))

    def _iso_costs_settled(self):
        """Costs entered, or explicitly waived (the close guard of NCRs and complaints)."""
        self.ensure_one()
        record = self.sudo()
        record.invalidate_recordset(["cost_total", "cost_count"])
        return bool(record.cost_count or record.cost_waived)

    def action_open_costs(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Costs: %(record)s", record=self.display_name),
            "res_model": "tk.iso.cost.entry",
            "view_mode": "list,form",
            "domain": [("res_model", "=", self._name), ("res_id", "=", self.id)],
            "context": {"default_res_model": self._name, "default_res_id": self.id,
                        "default_company_id": self.company_id.id},
        }
