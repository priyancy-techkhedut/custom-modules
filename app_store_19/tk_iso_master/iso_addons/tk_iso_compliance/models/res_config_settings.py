# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo import _, api, fields, models
from odoo.fields import Command

from ..tools import notify
from .res_company import TK_ISO_SETTING_FIELDS, weakens

# connections to Odoo Enterprise apps (AI included): only looked for on an Enterprise database
TK_ISO_ENTERPRISE_CONNECTIONS = {
    "tk_iso_compliance_quality", "tk_iso_compliance_helpdesk", "tk_iso_compliance_documents",
    "tk_iso_compliance_knowledge", "tk_iso_compliance_sign", "tk_iso_compliance_esg", "tk_iso_compliance_planning",
    "tk_iso_compliance_gantt",
}


class ResConfigSettings(models.TransientModel):
    """The integrity controls are not related fields: a related field writes the company as soon as Settings is
    saved. Here Settings applies what tightens a control at once, and turns what weakens one into a change that
    an ISO administrator must sign first."""
    _inherit = "res.config.settings"

    tk_iso_signature_meaning_ids = fields.Many2many(
        "tk.iso.signature.meaning", "tk_iso_settings_meaning_rel", "settings_id", "meaning_id",
        string="Signature Required For", compute="_compute_tk_iso_controls", store=True, readonly=False)
    tk_iso_signer_totp = fields.Boolean(string="Authenticator Code for Signers", compute="_compute_tk_iso_controls",
                                        store=True, readonly=False)
    tk_iso_lockout_attempts = fields.Integer(string="Failed Signatures Before Lockout",
                                             compute="_compute_tk_iso_controls", store=True, readonly=False)
    tk_iso_lockout_minutes = fields.Integer(string="Lockout Window (Minutes)", compute="_compute_tk_iso_controls",
                                            store=True, readonly=False)
    tk_iso_reopen_group_id = fields.Many2one("res.groups", string="Who May Reopen", compute="_compute_tk_iso_controls",
                                             store=True, readonly=False)
    tk_iso_audit_profile = fields.Selection([
        ("minimal", "Minimal: status changes and signatures"),
        ("standard", "Standard: key fields of each record"),
        ("regulated", "Regulated: every stored field"),
    ], string="Field History", compute="_compute_tk_iso_controls", store=True, readonly=False)
    tk_iso_anchor_email = fields.Char(string="Anchor Email", compute="_compute_tk_iso_controls", store=True,
                                      readonly=False)
    tk_iso_kpi_model_ids = fields.Many2many(
        "ir.model", "tk_iso_settings_kpi_model_rel", "settings_id", "model_id", string="KPI Models",
        compute="_compute_tk_iso_controls", store=True, readonly=False)
    tk_iso_pending_change_id = fields.Many2one("tk.iso.settings.change", string="Pending Settings Change", readonly=True)
    tk_iso_verify_at = fields.Datetime(related="company_id.tk_iso_verify_at")
    tk_iso_verify_ok = fields.Boolean(related="company_id.tk_iso_verify_ok")
    tk_iso_verify_message = fields.Text(related="company_id.tk_iso_verify_message")
    tk_iso_recurrence_days = fields.Integer(related="company_id.tk_iso_recurrence_days", readonly=False)
    tk_iso_complaint_ack_hours = fields.Integer(related="company_id.tk_iso_complaint_ack_hours", readonly=False)
    tk_iso_complaint_answer_days = fields.Integer(related="company_id.tk_iso_complaint_answer_days", readonly=False)
    tk_iso_scar_response_days = fields.Integer(related="company_id.tk_iso_scar_response_days", readonly=False)
    tk_iso_supplier_weight_quality = fields.Integer(related="company_id.tk_iso_supplier_weight_quality",
                                                    readonly=False)
    tk_iso_supplier_weight_delivery = fields.Integer(related="company_id.tk_iso_supplier_weight_delivery",
                                                     readonly=False)
    tk_iso_supplier_weight_responsiveness = fields.Integer(
        related="company_id.tk_iso_supplier_weight_responsiveness", readonly=False)
    tk_iso_supplier_min_score = fields.Integer(related="company_id.tk_iso_supplier_min_score", readonly=False)

    # management systems beyond quality: each switch shows its menus (D88)
    group_iso_ems = fields.Boolean(string="Environmental Management (ISO 14001)",
                                   implied_group="tk_iso_compliance.group_iso_ems")
    group_iso_ohs = fields.Boolean(string="Occupational Health and Safety (ISO 45001)",
                                   implied_group="tk_iso_compliance.group_iso_ohs")
    # connections: ticking one installs the Odoo app and its ISO connection; they also install by themselves.
    # Labels end in "Connection": Odoo's own Settings use the bare app names (module_quality_control...)
    module_tk_iso_compliance_product = fields.Boolean(string="Products Connection")
    module_tk_iso_compliance_sale_purchase = fields.Boolean(string="Sales and Purchase Connection")
    module_tk_iso_compliance_stock = fields.Boolean(string="Inventory Connection")
    module_tk_iso_compliance_mrp = fields.Boolean(string="Manufacturing Connection")
    module_tk_iso_compliance_hr = fields.Boolean(string="Employees and Skills Connection")
    module_tk_iso_compliance_maintenance = fields.Boolean(string="Maintenance Connection")
    module_tk_iso_compliance_survey = fields.Boolean(string="Surveys Connection")
    module_tk_iso_compliance_website = fields.Boolean(string="Website Connection")
    module_tk_iso_compliance_spreadsheet = fields.Boolean(string="Dashboards Connection")
    module_tk_iso_compliance_quality = fields.Boolean(string="Quality Connection")
    module_tk_iso_compliance_helpdesk = fields.Boolean(string="Helpdesk Connection")
    module_tk_iso_compliance_documents = fields.Boolean(string="Documents Connection")
    module_tk_iso_compliance_knowledge = fields.Boolean(string="Knowledge Connection")
    module_tk_iso_compliance_sign = fields.Boolean(string="Sign Connection")
    module_tk_iso_compliance_esg = fields.Boolean(string="ESG Connection")
    module_tk_iso_compliance_planning = fields.Boolean(string="Planning Connection")
    module_tk_iso_compliance_gantt = fields.Boolean(string="Gantt Schedules Connection")
    tk_iso_missing_connections = fields.Char(string="Connections Not on the Server",
                                             compute="_compute_tk_iso_missing_connections")

    @api.model
    def _get_classified_fields(self, fnames=None):
        # base refuses to delete a group a Settings switch implies; uninstalling the app deletes its own switches' groups
        uninstalling = self.env["ir.module.module"].sudo().search_count([
            ("name", "=", "tk_iso_compliance"),
            ("state", "=", "to remove"),
        ])

        if uninstalling:
            fnames = [name for name in (fnames or self._fields) if name not in ("group_iso_ems", "group_iso_ohs") ]
        return super()._get_classified_fields(fnames)

    # @api.model
    # def _get_classified_fields(self, fnames=None):
    #     # base refuses to delete a group a Settings switch implies; uninstalling the app deletes its own switches' groups
    #     if "tk_iso_compliance" in self.pool.uninstalling_modules:
    #         fnames = [name for name in (fnames or self._fields) if name not in ("group_iso_ems", "group_iso_ohs")]
    #     return super()._get_classified_fields(fnames)

    @api.depends("company_id")
    def _compute_tk_iso_missing_connections(self):
        """Settings can only install a connection whose module is on the server (in the addons path)."""
        enterprise = self.env["ir.module.module"].sudo().search_count(
            [("name", "=", "web_enterprise"), ("state", "=", "installed")])
        names = [name[7:] for name in self._fields if name.startswith("module_tk_iso_compliance_")
                 and (enterprise or name[7:] not in TK_ISO_ENTERPRISE_CONNECTIONS)]
        found = set(self.env["ir.module.module"].sudo().search([("name", "in", names)]).mapped("name"))
        missing = ", ".join(self._fields[f"module_{name}"].string for name in names if name not in found)
        for settings in self:
            settings.tk_iso_missing_connections = missing

    def _tk_iso_notify(self, message, kind="success"):
        return notify(message, kind)

    def action_tk_iso_seal_now(self):
        sealed = self.env["tk.iso.audit.seal"].sudo()._cron_seal()
        return self._tk_iso_notify(_("%(count)s trail entries sealed.", count=sealed))

    def action_tk_iso_verify_now(self):
        Seal = self.env["tk.iso.audit.seal"].sudo()
        Seal._seal_company(self.company_id)
        result = Seal._verify_and_record(self.company_id)
        if result["ok"]:
            return self._tk_iso_notify(_("Audit trail verified: %(entries)s entries in %(seals)s seals.",
                                         entries=result["entries"], seals=result["seals"]))
        return self._tk_iso_notify(_("Audit trail check FAILED. See the last check result."), "danger")

    @api.depends("company_id")
    def _compute_tk_iso_controls(self):
        for settings in self:
            for name in TK_ISO_SETTING_FIELDS:
                settings[name] = settings.company_id[name]

    def set_values(self):
        super().set_values()
        for settings in self:
            company = settings.company_id
            now, pending, weakened = {}, {}, []
            for company_field in TK_ISO_SETTING_FIELDS:
                field = company._fields[company_field]
                old, new = company[company_field], settings[company_field]
                if field.type == "many2many":
                    changed, value = set(old.ids) != set(new.ids), [Command.set(new.ids)]
                elif field.type == "many2one":
                    changed, value = old != new, new.id
                else:
                    changed, value = (old or False) != (new or False), new
                if not changed:
                    continue
                if weakens(company_field, old, new):
                    pending[company_field] = value
                    weakened.append(field.string)
                else:
                    now[company_field] = value
            if now:
                company.write(now)
            if pending:
                settings.tk_iso_pending_change_id = self.env["tk.iso.settings.change"].sudo().create({
                    "company_id": company.id, "values_json": json.dumps(pending),
                    "description": _("Weakened: %(controls)s", controls=", ".join(weakened)),
                })

    def execute(self):
        result = super().execute()
        change = self.tk_iso_pending_change_id
        if change:
            # applied only once an ISO administrator signs it
            return change.with_env(self.env).action_apply()
        return result
