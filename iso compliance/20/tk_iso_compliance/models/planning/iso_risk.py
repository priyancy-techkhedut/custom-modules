# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from .iso_risk_matrix import LEVEL_COLORS, RISK_LEVELS

RISK_SOURCES = [
    ("context", "Context issue"),
    ("party", "Interested party"),
    ("process", "Process"),
    ("change", "Planned change"),
    ("hazard", "Hazard"),
    ("aspect", "Environmental aspect"),
    ("other", "Other"),
]


class TkIsoRisk(models.Model):
    """A risk to the management system, scored before (inherent) and after (residual) its controls."""
    _name = "tk.iso.risk"
    _description = "Risk"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.review.mixin",
    ]
    _order = "current_score desc, id desc"
    _check_company_auto = True

    _iso_transitions = {
        "identified": ("assessed", "closed"),
        "assessed": ("treating", "monitoring", "closed"),
        "treating": ("monitoring", "assessed"),
        "monitoring": ("assessed", "closed"),
    }
    _iso_initial_state = "identified"
    _iso_locked_states = ("closed",)
    _iso_reopen_state = "assessed"
    _iso_audited_fields = (
        "name", "description", "source", "owner_id", "likelihood", "impact", "existing_controls",
        "residual_likelihood", "residual_impact", "treatment", "treatment_plan", "process_id",
    )
    _iso_signed_fields = ("name", "likelihood", "impact", "residual_likelihood", "residual_impact", "treatment")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Risk", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    description = fields.Text(string="Description", help="Cause, event and consequence.")
    source = fields.Selection(RISK_SOURCES, string="Source", required=True, default="process", tracking=True)
    context_issue_id = fields.Many2one("tk.iso.context.issue", string="Context Issue", check_company=True)
    interested_party_id = fields.Many2one("tk.iso.interested.party", string="Interested Party", check_company=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    change_request_id = fields.Many2one("tk.iso.change.request", string="Change Request", check_company=True,
                                        index="btree_not_null")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    matrix_id = fields.Many2one("tk.iso.risk.matrix", string="Matrix", required=True, check_company=True,
                                default=lambda self: self.env["tk.iso.risk.matrix"].search(
                                    [("company_id", "=", self.env.company.id)], limit=1))
    matrix_size = fields.Integer(related="matrix_id.size")
    likelihood = fields.Integer(string="Likelihood", tracking=True, aggregator="avg")
    impact = fields.Integer(string="Impact", tracking=True, aggregator="avg")
    inherent_score = fields.Integer(string="Inherent Score", compute="_compute_scores", store=True, aggregator="avg")
    inherent_level = fields.Selection(RISK_LEVELS, string="Inherent Level", compute="_compute_scores", store=True)
    existing_controls = fields.Text(string="Controls in Place")
    residual_likelihood = fields.Integer(string="Residual Likelihood", tracking=True, aggregator="avg")
    residual_impact = fields.Integer(string="Residual Impact", tracking=True, aggregator="avg")
    residual_score = fields.Integer(string="Residual Score", compute="_compute_scores", store=True, aggregator="avg")
    current_likelihood = fields.Integer(compute="_compute_scores", store=True, aggregator="avg")
    current_impact = fields.Integer(compute="_compute_scores", store=True, aggregator="avg")
    current_score = fields.Integer(string="Score", compute="_compute_scores", store=True, aggregator="avg")
    level = fields.Selection(RISK_LEVELS, string="Level", compute="_compute_scores", store=True, index=True)
    level_color = fields.Integer(compute="_compute_level_color")
    treatment = fields.Selection([
        ("avoid", "Avoid"),
        ("reduce", "Reduce"),
        ("transfer", "Transfer or share"),
        ("accept", "Accept"),
    ], string="Treatment", tracking=True)
    treatment_plan = fields.Text(string="Treatment Plan")
    task_ids = fields.Many2many("project.task", "tk_iso_risk_task_rel", "risk_id", "task_id",
                                string="Treatment Actions", check_company=True)
    iso_project_id = fields.Many2one(related="company_id.tk_iso_project_id")
    open_task_count = fields.Integer(compute="_compute_open_task_count", string="Open Actions")
    state = fields.Selection([
        ("identified", "Identified"),
        ("assessed", "Assessed"),
        ("treating", "Treating"),
        ("monitoring", "Monitoring"),
        ("closed", "Closed"),
    ], string="Status", required=True, readonly=True, copy=False, default="identified", tracking=True)
    capa_ids = fields.One2many("tk.iso.capa", "risk_id", string="Actions")
    capa_count = fields.Integer(compute="_compute_capa_count", string="Action Count")
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.risk") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for risk in self:
            risk.display_name = f"{risk.name} {risk.title}" if risk.title else risk.name

    @api.depends("likelihood", "impact", "residual_likelihood", "residual_impact",
                 "matrix_id.band_ids.min_score", "matrix_id.band_ids.max_score", "matrix_id.band_ids.level")
    def _compute_scores(self):
        for risk in self:
            risk.inherent_score = (risk.likelihood or 0) * (risk.impact or 0)
            risk.residual_score = (risk.residual_likelihood or 0) * (risk.residual_impact or 0)
            has_residual = bool(risk.residual_likelihood and risk.residual_impact)
            risk.current_likelihood = risk.residual_likelihood if has_residual else risk.likelihood
            risk.current_impact = risk.residual_impact if has_residual else risk.impact
            risk.current_score = risk.residual_score if has_residual else risk.inherent_score
            matrix = risk.matrix_id
            risk.inherent_level = matrix.level_for(risk.inherent_score) if matrix and risk.inherent_score else False
            risk.level = matrix.level_for(risk.current_score) if matrix and risk.current_score else False

    @api.depends("level")
    def _compute_level_color(self):
        for risk in self:
            risk.level_color = LEVEL_COLORS.get(risk.level, 0)

    @api.depends("task_ids.is_closed")
    def _compute_open_task_count(self):
        for risk in self:
            risk.open_task_count = len(risk.task_ids.filtered(lambda task: not task.is_closed))

    @api.constrains("likelihood", "impact", "residual_likelihood", "residual_impact", "matrix_id")
    def _check_scale(self):
        for risk in self:
            size = risk.matrix_id.size or 5
            for name in ("likelihood", "impact", "residual_likelihood", "residual_impact"):
                value = risk[name]
                if value and not 1 <= value <= size:
                    raise ValidationError(_("%(field)s goes from 1 to %(size)s.", field=risk._fields[name].string,
                                            size=size))

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_sign_meaning(self, to_state):
        # accepting a risk instead of treating it is a decision someone signs for
        if to_state == "monitoring" and self.treatment == "accept":
            return "accepted"
        return super()._iso_sign_meaning(to_state)

    def _iso_guard_assessed(self):
        if not (self.likelihood and self.impact):
            raise ValidationError(_("Score the likelihood and impact before assessing %(risk)s.", risk=self.display_name))

    def _iso_guard_treating(self):
        if not self.treatment or self.treatment == "accept":
            raise ValidationError(_("Choose how the risk is treated; an accepted risk goes straight to monitoring."))
        if not self.task_ids and not (self.treatment_plan or "").strip():
            raise ValidationError(_("Describe the treatment plan or add treatment actions."))

    def _iso_guard_monitoring(self):
        if not self.treatment:
            raise ValidationError(_("Choose a treatment before monitoring the risk."))
        if self.open_task_count:
            raise ValidationError(_("%(count)s treatment actions are still open.", count=self.open_task_count))
        if self.treatment != "accept" and not (self.residual_likelihood and self.residual_impact):
            raise ValidationError(_("Score the residual risk after treatment."))

    def action_assess(self):
        return self._iso_action_move("assessed")

    def action_treat(self):
        return self._iso_action_move("treating")

    def action_monitor(self):
        return self._iso_action_move("monitoring")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_reassess(self):
        return self._iso_action_move("assessed")

    @api.depends("capa_ids")
    def _compute_capa_count(self):
        for record in self:
            record.capa_count = len(record.capa_ids)

    def action_open_capas(self):
        """Actions on this record that need an effectiveness check (6.1.2 b)."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Actions: %(name)s", name=self.display_name),
            "res_model": "tk.iso.capa",
            "view_mode": "list,form",
            "domain": [("risk_id", "=", self.id)],
            "context": {"default_risk_id": self.id, "default_action_type": "risk_action",
                        "default_title": self.title, "default_process_id": self.process_id.id,
                        "default_company_id": self.company_id.id},
        }
