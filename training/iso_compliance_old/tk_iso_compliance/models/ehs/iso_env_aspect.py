# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

SCALE = [("1", "1 - Very low"), ("2", "2 - Low"), ("3", "3 - Medium"), ("4", "4 - High"), ("5", "5 - Very high")]
DEFAULT_THRESHOLD = 12


class TkIsoEnvAspect(models.Model):
    """An environmental aspect of an activity, product or service and its impact (ISO 14001 6.1.2), seen across
    the life cycle and under normal, abnormal and emergency conditions.

    Significance: severity × frequency against the company's threshold, and always significant when a compliance
    obligation applies or interested parties are concerned. A significant aspect needs its operational controls
    (8.1) before it is evaluated."""
    _name = "tk.iso.env.aspect"
    _description = "Environmental Aspect"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.review.mixin"]
    _order = "significant desc, significance_score desc, id desc"
    _check_company_auto = True
    _rec_names_search = ("name", "title", "activity")

    _iso_initial_state = "identified"
    _iso_transitions = {"identified": ("evaluated", "obsolete"), "evaluated": ("obsolete",)}
    _iso_locked_states = ("obsolete",)
    _iso_reopen_state = "evaluated"
    _iso_audited_fields = ("title", "activity", "impact", "impact_category", "condition", "lifecycle_stage",
                           "severity", "frequency", "stakeholder_concern", "obligation_ids", "controls",
                           "significant")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Aspect", required=True, tracking=True, help="e.g. VOC emissions from spray painting")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    activity = fields.Char(string="Activity, Product or Service", required=True)
    impact = fields.Text(string="Environmental Impact", help="The change to the environment the aspect causes.")
    impact_category = fields.Selection([
        ("air", "Air"),
        ("water", "Water"),
        ("soil", "Soil and land"),
        ("waste", "Waste"),
        ("resources", "Use of resources"),
        ("energy", "Energy"),
        ("climate", "Climate"),
        ("biodiversity", "Biodiversity"),
        ("noise", "Noise and vibration"),
        ("other", "Other"),
    ], string="Impact On", required=True, default="air", tracking=True)
    condition = fields.Selection([("normal", "Normal"), ("abnormal", "Abnormal"), ("emergency", "Emergency")],
                                 string="Condition", required=True, default="normal",
                                 help="Normal operation, abnormal (start-up, shutdown, maintenance) or emergency.")
    lifecycle_stage = fields.Selection([
        ("raw_materials", "Raw materials"),
        ("design", "Design"),
        ("production", "Production"),
        ("transport", "Transport and delivery"),
        ("use", "Use"),
        ("end_of_life", "End-of-life treatment"),
    ], string="Life Cycle Stage", required=True, default="production")
    influence = fields.Selection([("control", "We control it"), ("influence", "We can influence it")],
                                 string="Control", required=True, default="control",
                                 help="Under our control, or one we can only influence (suppliers, customers).")
    severity = fields.Selection(SCALE, string="Severity", tracking=True)
    frequency = fields.Selection(SCALE, string="Frequency", tracking=True,
                                 help="How often it occurs, or how likely it is for an abnormal or emergency case.")
    significance_score = fields.Integer(string="Score", compute="_compute_significance", store=True, aggregator="avg")
    stakeholder_concern = fields.Boolean(string="Interested Parties Concerned", tracking=True)
    obligation_ids = fields.Many2many("tk.iso.compliance.obligation", "tk_iso_env_aspect_obligation_rel",
                                      "aspect_id", "obligation_id", string="Compliance Obligations",
                                      check_company=True)
    significant = fields.Boolean(string="Significant", compute="_compute_significance", store=True, index=True)
    significance_reason = fields.Char(string="Why", compute="_compute_significance", store=True)
    controls = fields.Text(string="Operational Controls", help="How the aspect is controlled today (8.1).")
    document_ids = fields.Many2many("tk.iso.document", "tk_iso_env_aspect_document_rel", "aspect_id", "document_id",
                                    string="Control Documents", check_company=True)
    objective_ids = fields.Many2many("tk.iso.objective", "tk_iso_env_aspect_objective_rel", "aspect_id",
                                     "objective_id", string="Objectives", check_company=True,
                                     domain="[('kind', '=', 'environment')]")
    emergency_plan_id = fields.Many2one("tk.iso.emergency.plan", string="Emergency Plan", check_company=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    state = fields.Selection([("identified", "Identified"), ("evaluated", "Evaluated"), ("obsolete", "Obsolete")],
                             string="Status", required=True, readonly=True, copy=False, default="identified",
                             tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "/") == "/":
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.env.aspect") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for aspect in self:
            aspect.display_name = f"{aspect.name} {aspect.title}" if aspect.title else aspect.name

    @api.depends("severity", "frequency", "obligation_ids", "stakeholder_concern",
                 "company_id.tk_iso_env_significance_threshold")
    def _compute_significance(self):
        for aspect in self:
            score = int(aspect.severity or 0) * int(aspect.frequency or 0)
            threshold = aspect.company_id.tk_iso_env_significance_threshold or DEFAULT_THRESHOLD
            reasons = []
            if score and score >= threshold:
                reasons.append(_("score %(score)s of %(threshold)s", score=score, threshold=threshold))
            if aspect.obligation_ids:
                reasons.append(_("compliance obligation"))
            if aspect.stakeholder_concern:
                reasons.append(_("interested parties"))
            aspect.significance_score = score
            aspect.significant = bool(reasons)
            aspect.significance_reason = ", ".join(reasons)

    def _iso_guard_evaluated(self):
        if not (self.severity and self.frequency):
            raise ValidationError(_("Rate the severity and frequency first."))
        if not (self.impact or "").strip():
            raise ValidationError(_("Describe the environmental impact."))
        if self.significant and not ((self.controls or "").strip() or self.document_ids):
            raise ValidationError(_("A significant aspect needs its operational controls (a description or a "
                                    "control document)."))
        if self.condition == "emergency" and not self.emergency_plan_id:
            raise ValidationError(_("An aspect of an emergency needs its emergency plan."))

    def action_evaluate(self):
        return self._iso_action_move("evaluated")

    def action_obsolete(self):
        return self._iso_action_move("obsolete")

    def action_print_register(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_env_aspect_register").report_action(
            self.search([("company_id", "in", self.env.companies.ids), ("state", "=", "evaluated")]))


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_iso_env_significance_threshold = fields.Integer(
        string="Significance Threshold", default=DEFAULT_THRESHOLD,
        help="An environmental aspect whose severity × frequency (1–25) reaches this score is significant.")

    @api.constrains("tk_iso_env_significance_threshold")
    def _check_tk_iso_env_threshold(self):
        for company in self:
            if not 1 <= company.tk_iso_env_significance_threshold <= 25:
                raise ValidationError(_("The significance threshold is a score between 1 and 25."))

    @api.model
    def _tk_iso_ems_install(self):
        return self._tk_iso_extend_kpi_models(("tk.iso.env.aspect",))


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tk_iso_env_significance_threshold = fields.Integer(related="company_id.tk_iso_env_significance_threshold",
                                                       readonly=False)
