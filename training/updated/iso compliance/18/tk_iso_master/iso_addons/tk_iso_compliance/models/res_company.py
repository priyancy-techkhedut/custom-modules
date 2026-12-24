# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime
from zoneinfo import ZoneInfo

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tools.translate import code_translations

from ..tools.integrity import trail_value
from ..tools.permits import has_permit, iso_permit

# integrity settings: every change is written to the trail
TK_ISO_SETTING_FIELDS = (
    "tk_iso_signature_meaning_ids",
    "tk_iso_signer_totp",
    "tk_iso_lockout_attempts",
    "tk_iso_lockout_minutes",
    "tk_iso_reopen_group_id",
    "tk_iso_audit_profile",
    "tk_iso_anchor_email",
    "tk_iso_kpi_model_ids",
)
PROFILE_RANK = {"minimal": 0, "standard": 1, "regulated": 2}
# models never offered to KPIs by default: the integrity records themselves
KPI_EXCLUDED_MODELS = ("tk.iso.audit.log", "tk.iso.audit.seal", "tk.iso.anchor", "tk.iso.signature",
                       "tk.iso.signature.attempt", "tk.iso.kpi.snapshot", "tk.iso.settings.change", "tk.iso.job")


def weakens(name, old, new):
    """True when changing control ``name`` from ``old`` to ``new`` makes the system less strict."""
    if name == "tk_iso_signature_meaning_ids":
        return bool(set(old.ids) - set(new.ids))
    if name == "tk_iso_signer_totp":
        return bool(old) and not new
    if name == "tk_iso_lockout_attempts":
        return (new or 0) > (old or 0) or not new
    if name == "tk_iso_lockout_minutes":
        return (new or 0) < (old or 0)
    if name == "tk_iso_audit_profile":
        return PROFILE_RANK.get(new, 1) < PROFILE_RANK.get(old, 1)
    if name == "tk_iso_anchor_email":
        return bool(old) and not new
    if name == "tk_iso_reopen_group_id":
        return old != new and bool(old)
    if name == "tk_iso_kpi_model_ids":
        return bool(set(new.ids) - set(old.ids))
    return False


class ResCompany(models.Model):
    _inherit = "res.company"

    def _default_tk_iso_signature_meanings(self):
        return self.env["tk.iso.signature.meaning"].search([])

    def _default_tk_iso_reopen_group(self):
        return self.env.ref("tk_iso_compliance.group_iso_admin", raise_if_not_found=False)

    tk_iso_signature_meaning_ids = fields.Many2many(
        "tk.iso.signature.meaning", "tk_iso_company_signature_meaning_rel", "company_id", "meaning_id",
        string="Signature Required For", default=_default_tk_iso_signature_meanings)
    tk_iso_signer_totp = fields.Boolean(string="Authenticator Code for Signers")
    tk_iso_lockout_attempts = fields.Integer(string="Failed Signatures Before Lockout", default=3)
    tk_iso_lockout_minutes = fields.Integer(string="Lockout Window (Minutes)", default=15)
    tk_iso_reopen_group_id = fields.Many2one("res.groups", string="Who May Reopen",
                                             default=_default_tk_iso_reopen_group)
    tk_iso_audit_profile = fields.Selection([
        ("minimal", "Minimal: status changes and signatures"),
        ("standard", "Standard: key fields of each record"),
        ("regulated", "Regulated: every stored field"),
    ], string="Field History", default="standard", required=True)
    tk_iso_anchor_email = fields.Char(string="Anchor Email")
    tk_iso_verify_at = fields.Datetime(string="Last Integrity Check", readonly=True)
    tk_iso_verify_ok = fields.Boolean(string="Last Check Passed", readonly=True)
    tk_iso_verify_message = fields.Text(string="Last Check Result", readonly=True)
    tk_iso_project_id = fields.Many2one("project.project", string="ISO Project",
                                        help="Project holding the tasks created from risks, changes and transitions.")
    # Operation (Phase 3)
    tk_iso_recurrence_days = fields.Integer(string="Repeat Window (Days)", default=180,
                                            help="A nonconformity is a repeat when a similar one was raised within "
                                                 "this many days.")
    tk_iso_complaint_ack_hours = fields.Integer(string="Acknowledge Complaints Within (Hours)", default=24)
    tk_iso_complaint_answer_days = fields.Integer(string="Answer Complaints Within (Days)", default=10)
    tk_iso_scar_response_days = fields.Integer(string="Supplier Answer Time (Days)", default=14)
    tk_iso_supplier_weight_quality = fields.Integer(string="Quality Weight (%)", default=50)
    tk_iso_supplier_weight_delivery = fields.Integer(string="Delivery Weight (%)", default=30)
    tk_iso_supplier_weight_responsiveness = fields.Integer(string="Responsiveness Weight (%)", default=20)
    tk_iso_supplier_min_score = fields.Integer(string="Minimum Supplier Score", default=60,
                                               help="Below this score an evaluation suggests probation.")
    # Check (Phase 4)
    tk_iso_kpi_model_ids = fields.Many2many(
        "ir.model", "tk_iso_company_kpi_model_rel", "company_id", "model_id", string="KPI Models",
        help="Records KPIs may count (F6). Adding a model is a signed change.")
    tk_iso_onboarding_done = fields.Boolean(string="Onboarding Dismissed")

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        companies._tk_iso_setup_company()
        return companies

    def _tk_iso_setup_company(self):
        """Per-company records every ISO company needs: the risk matrix and the ISO project."""
        Matrix = self.env["tk.iso.risk.matrix"]
        for company in self:
            Matrix._ensure_company_matrix(company)
            company._tk_iso_project()
            company._tk_iso_document_defaults()
            company._tk_iso_kpi_defaults()
        self._tk_iso_translate_defaults([code for code, _name in self.env["res.lang"].get_installed()])

    def _tk_iso_document_defaults(self):
        """A standard approval route and the usual document types, for a company that has none yet."""
        self.ensure_one()
        DocumentType = self.env["tk.iso.document.type"].sudo().with_context(active_test=False)
        if DocumentType.search_count([("company_id", "=", self.id)]):
            return
        route = self.env["tk.iso.approval.route"].sudo().create({
            "name": _("Standard approval"),
            "company_id": self.id,
            "step_ids": [Command.create({"name": _("ISO Manager"), "sequence": 10, "quorum": 1,
                                         "group_id": self.env.ref("tk_iso_compliance.group_iso_manager").id})],
        })
        types = [
            (_("Manual"), "QM", 10, True, False),
            (_("Procedure"), "QP", 20, True, False),
            (_("Work Instruction"), "WI", 30, True, False),
            (_("Form"), "F", 40, False, False),
            (_("Policy"), "POL", 50, True, False),
            (_("External Document"), "EXT", 90, False, True),
        ]
        DocumentType.create([{
            "name": name, "prefix": prefix, "sequence": sequence, "company_id": self.id,
            "training_required": training, "external": external,
            "approval_route_id": False if external else route.id,
        } for name, prefix, sequence, training, external in types])

    def _tk_iso_default_kpi_models(self):
        return self.env["ir.model"].sudo().search([("model", "=like", "tk.iso.%"), ("transient", "=", False),
                                                   ("model", "not in", KPI_EXCLUDED_MODELS)])

    def _tk_iso_kpi_defaults(self):
        """The KPI allowlist and a starting set of KPIs (to be approved by an ISO manager before they are measured)."""
        self.ensure_one()
        if not self.tk_iso_kpi_model_ids:
            with iso_permit("settings", self):
                self.sudo().tk_iso_kpi_model_ids = [Command.set(self._tk_iso_default_kpi_models().ids)]
        Kpi = self.env["tk.iso.kpi"].sudo().with_context(active_test=False)
        if Kpi.search_count([("company_id", "=", self.id)]):
            return
        IrModel, IrField = self.env["ir.model"].sudo(), self.env["ir.model.fields"].sudo()

        def spec(code, name, model, date_field, measure="count", domain="[]", numerator="[]", field=None,
                 direction="decrease", target=0.0, period="month", unit="", sequence=10):
            return {
                "code": code, "name": name, "company_id": self.id, "model_id": IrModel._get_id(model),
                "date_field_id": IrField._get(model, date_field).id, "measure": measure, "domain": domain,
                "numerator_domain": numerator, "field_id": IrField._get(model, field).id if field else False,
                "direction": direction, "target": target, "period": period, "unit": unit, "sequence": sequence,
                "owner_id": False,          # created at install: the ISO manager who adopts it becomes the owner
            }
        Kpi.create([
            spec("NCR_RAISED", _("Nonconformities raised"), "tk.iso.nonconformity", "detected_on", target=5,
                 sequence=10),
            spec("NCR_REPEAT", _("Repeat nonconformities"), "tk.iso.nonconformity", "detected_on",
                 domain="[('recurrence_of_id', '!=', False)]", target=0, sequence=20),
            spec("CAPA_FIRST_TIME", _("Actions effective at the first check"), "tk.iso.capa", "implemented_on",
                 measure="ratio", domain="[('state', 'in', ('effective', 'not_effective'))]",
                 numerator="[('state', '=', 'effective'), ('iteration', '=', 1)]", direction="increase",
                 target=80, period="quarter", unit="%", sequence=30),
            spec("CMP_RECEIVED", _("Customer complaints"), "tk.iso.complaint", "received_at", target=3, sequence=40),
            spec("CMP_ON_TIME", _("Complaints acknowledged in time"), "tk.iso.complaint", "received_at",
                 measure="ratio", numerator="[('deadline_missed', '=', False)]", direction="increase", target=95,
                 unit="%", sequence=50),
            spec("COPQ", _("Cost of poor quality"), "tk.iso.cost.entry", "date", measure="sum",
                 domain="[('category', 'in', ('internal_failure', 'external_failure'))]", field="amount",
                 target=5000, unit=self.currency_id.symbol or "", sequence=60),
            spec("AUDIT_NC", _("Audit nonconformities"), "tk.iso.audit.finding", "create_date",
                 domain="[('grade', 'in', ('major', 'minor'))]", target=2, period="quarter", sequence=70),
            spec("CONCERNS", _("Concerns raised (speak-up)"), "tk.iso.concern", "create_date", direction="increase",
                 target=1, sequence=80),
        ])

    def _tk_iso_translate_defaults(self, langs):
        """Records created by code at install (the starting KPIs, the document types) hold only the language active
        then. Fill the other languages from this module's translations, unless someone translated them already."""
        langs = [lang for lang in langs if lang != "en_US"]
        for model in ("tk.iso.kpi", "tk.iso.document.type"):
            records = self.env[model].sudo().with_context(active_test=False, lang="en_US").search(
                [("company_id", "in", self.ids)])
            for lang in langs:
                terms = code_translations.get_python_translations("tk_iso_compliance", lang)
                for record in records:
                    translated = terms.get(record.name)
                    if translated and record.with_context(lang=lang).name == record.name:
                        record.update_field_translations("name", {lang: translated})

    @api.model
    def _tk_iso_extend_kpi_models(self, model_names, companies=None):
        """An add-on adds its models to the companies' KPI allowlist when it is installed (the installer chose the
        add-on; the change is a settings event in the trail)."""
        models_ = self.env["ir.model"].sudo().search([("model", "in", list(model_names))])
        for company in (companies or self.sudo().search([])).sudo():
            missing = models_ - company.tk_iso_kpi_model_ids
            if missing:
                with iso_permit("settings", company):
                    company.tk_iso_kpi_model_ids = [Command.link(model.id) for model in missing]
        return True

    def _tk_iso_load_process_template(self):
        """A typical process map for a manufacturing or service company; existing codes are kept."""
        self.ensure_one()
        Process = self.env["tk.iso.process"].sudo()
        existing = set(Process.search([("company_id", "=", self.id)]).mapped("code"))
        template = [
            ("MGT", _("Management and planning"), "management"),
            ("SAL", _("Sales and customer service"), "core"),
            ("DES", _("Design and development"), "core"),
            ("PRD", _("Production or service delivery"), "core"),
            ("QC", _("Inspection and testing"), "core"),
            ("PUR", _("Purchasing and suppliers"), "support"),
            ("HRM", _("People and competence"), "support"),
            ("MNT", _("Maintenance and infrastructure"), "support"),
            ("IMP", _("Audits, nonconformities and improvement"), "management"),
        ]
        return Process.create([{"code": code, "name": name, "kind": kind, "company_id": self.id}
                               for code, name, kind in template if code not in existing])

    def _tk_iso_project(self):
        self.ensure_one()
        if not self.tk_iso_project_id:
            self.sudo().tk_iso_project_id = self.env["project.project"].sudo().create({
                "name": _("ISO Management System"),
                "company_id": self.id,
            })
        return self.tk_iso_project_id

    def _tk_iso_today(self):
        """Today in the company's time zone: effective dates and other ISO day boundaries follow it (F10)."""
        self.ensure_one()
        # Odoo 18 has no time zone on the company: its working hours carry one
        tz = self.resource_calendar_id.tz or self.env.context.get("tz") or self.env.user.tz or "UTC"
        return datetime.now(ZoneInfo(tz)).date()
    

    def _tk_iso_concern_managers(self):
        self.ensure_one()
        managers = self.env.ref("tk_iso_compliance.group_iso_manager").sudo().users
        return managers.filtered(lambda user: user.active and not user.share and self in user.company_ids)

    def write(self, vals):
        names = [name for name in TK_ISO_SETTING_FIELDS if name in vals]
        if not names:
            return super().write(vals)
        raw_before = {company.id: {name: company[name] for name in names} for company in self}
        before = {company.id: {name: trail_value(company._fields[name], company[name]) for name in names}
                  for company in self}
        result = super().write(vals)
        for company in self:
            weakened = [company._fields[name].string for name in names
                        if weakens(name, raw_before[company.id][name], company[name])]
            # turning a control off is a signed event: Settings creates the request, its signature applies it
            if weakened and not has_permit("settings", company):
                raise UserError(_("Turning a control off needs an administrator's signature (Settings asks for it): "
                                  "%(controls)s.", controls=", ".join(weakened)))
        payloads = {}
        for company in self:
            after = {name: trail_value(company._fields[name], company[name]) for name in names}
            changes = {name: [before[company.id][name], after[name]]
                       for name in names if before[company.id][name] != after[name]}
            if changes:
                payloads[company.id] = {"changes": changes}
        if payloads:
            self.env["tk.iso.audit.log"]._append(self.browse(list(payloads)), "settings", payloads=payloads)
        return result

    @api.model
    def _tk_iso_init_defaults(self):
        """Install-time defaults for companies that existed before the module (data function)."""
        meanings = self.env["tk.iso.signature.meaning"].search([])
        admin_group = self.env.ref("tk_iso_compliance.group_iso_admin")
        for company in self.search([]):
            vals = {}
            if not company.tk_iso_signature_meaning_ids:
                vals["tk_iso_signature_meaning_ids"] = [Command.set(meanings.ids)]
            if not company.tk_iso_reopen_group_id:
                vals["tk_iso_reopen_group_id"] = admin_group.id
            if vals:
                company.write(vals)
        self.search([])._tk_iso_setup_company()

    def _tk_iso_admins(self):
        self.ensure_one()
        admins = self.env.ref("tk_iso_compliance.group_iso_admin").sudo().users
        return admins.filtered(lambda user: user.active and not user.share and self in user.company_ids)

    def _tk_iso_send_integrity_alert(self):
        self.ensure_one()
        emails = [user.email for user in self._tk_iso_admins() if user.email]
        if emails:
            self.env.ref("tk_iso_compliance.mail_template_tk_iso_integrity_alert").sudo().send_mail(
                self.id, email_values={"email_to": ",".join(emails)})
