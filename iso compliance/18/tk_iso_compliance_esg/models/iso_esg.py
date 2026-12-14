# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models

EMISSIONS = "tk.iso.emission"

SCOPES = [
    ("direct", "Scope 1 · Direct"),
    ("indirect", "Scope 2 · Purchased energy"),
    ("indirect_others", "Scope 3 · Other indirect"),
]


class TkIsoEmission(models.Model):
    """A carbon emission entry: an activity (fuel burned, electricity bought, goods shipped) times its emission
    factor, in tonnes of CO2e. Odoo 18 has no ESG app, so the entries are kept here; the KPIs below read them."""
    _name = "tk.iso.emission"
    _description = "Carbon Emission"
    _order = "date desc, id desc"

    name = fields.Char(string="Activity", required=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today, index=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    scope = fields.Selection(SCOPES, string="Scope", required=True, default="direct", index=True)
    quantity = fields.Float(string="Quantity", required=True, digits=(16, 3))
    unit = fields.Char(string="Unit", help="What the quantity is measured in: litres, kWh, km, kg.")
    factor = fields.Float(string="Emission Factor (kg CO2e per unit)", required=True, digits=(16, 4))
    emissions_t = fields.Float(string="Emissions (t CO2e)", compute="_compute_emissions_t", store=True,
                               digits=(16, 3))
    note = fields.Text(string="Note")

    _sql_constraints = [
        ("quantity_positive", "CHECK(quantity >= 0)", "The quantity cannot be negative."),
        ("factor_positive", "CHECK(factor >= 0)", "The emission factor cannot be negative."),
    ]

    @api.depends("quantity", "factor")
    def _compute_emissions_t(self):
        for entry in self:
            entry.emissions_t = entry.quantity * entry.factor / 1000.0


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _tk_iso_esg_install(self):
        self.sudo().search([])._tk_iso_esg_setup()
        return True

    def _tk_iso_setup_company(self):
        super()._tk_iso_setup_company()
        self._tk_iso_esg_setup()

    def _tk_iso_esg_setup(self):
        """The emission entries in the KPI allowlist, and four KPIs to approve (t CO2e per month)."""
        self._tk_iso_extend_kpi_models((EMISSIONS,), companies=self)
        IrModel, IrField = self.env["ir.model"].sudo(), self.env["ir.model.fields"].sudo()
        Kpi = self.env["tk.iso.kpi"].sudo().with_context(active_test=False)
        kpis = (("CO2E_SCOPE1", _("Emissions, scope 1 (t CO2e)"), "direct"),
                ("CO2E_SCOPE2", _("Emissions, scope 2 (t CO2e)"), "indirect"),
                ("CO2E_SCOPE3", _("Emissions, scope 3 (t CO2e)"), "indirect_others"),
                ("CO2E_TOTAL", _("Emissions, total (t CO2e)"), None))
        for company in self.sudo():
            for sequence, (code, name, scope) in enumerate(kpis, start=95):
                if Kpi.search_count([("company_id", "=", company.id), ("code", "=", code)]):
                    continue
                domain = [("scope", "=", scope)] if scope else []
                Kpi.create({
                    "code": code, "name": name, "company_id": company.id, "owner_id": False,
                    "model_id": IrModel._get_id(EMISSIONS), "date_field_id": IrField._get(EMISSIONS, "date").id,
                    "domain": repr(domain), "measure": "sum",
                    "field_id": IrField._get(EMISSIONS, "emissions_t").id,
                    "direction": "decrease", "period": "month", "unit": "t CO2e", "sequence": sequence,
                })
