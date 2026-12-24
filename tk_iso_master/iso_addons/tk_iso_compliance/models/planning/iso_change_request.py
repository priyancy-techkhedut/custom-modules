# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

IMPACT_AREAS = [
    ("risks", "Risks and opportunities"),
    ("documents", "Documents"),
    ("training", "Competence and training"),
    ("customers", "Customers"),
    ("suppliers", "Suppliers"),
    ("legal", "Legal and other requirements"),
    ("resources", "Resources and infrastructure"),
    ("environment", "Environment"),
    ("ohs", "Health and safety"),
    ("other", "Other"),
]
DEFAULT_AREAS = ("risks", "documents", "training", "customers", "suppliers", "legal")


class TkIsoChangeRequest(models.Model):
    """A planned change (clause 6.3): impact assessed, approved by signature, implemented, verified."""
    _name = "tk.iso.change.request"
    _description = "Change Request"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin",
    ]
    _order = "id desc"
    _check_company_auto = True

    _iso_transitions = {
        "draft": ("assessing", "rejected"),
        "assessing": ("approval", "rejected"),
        "approval": ("implementing", "assessing", "rejected"),
        "implementing": ("verifying",),
        "verifying": ("closed", "implementing"),
    }
    _iso_sign_on = {"implementing": "approved", "closed": "closed"}
    _iso_locked_states = ("closed", "rejected")
    _iso_reopen_state = "verifying"
    _iso_lock_writable_fields = ("verification_result",)
    _iso_audited_fields = (
        "title", "change_type", "reason", "description", "planned_on", "implemented_on", "owner_id",
        "verification_result", "affected_process_ids",
    )
    _iso_signed_fields = ("title", "change_type", "reason", "description", "planned_on")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Change", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    change_type = fields.Selection([
        ("process", "Process"),
        ("product", "Product or service"),
        ("organisation", "Organisation or people"),
        ("infrastructure", "Infrastructure or equipment"),
        ("supplier", "Supplier"),
        ("legal", "Legal or customer requirement"),
        ("system", "Management system"),
        ("other", "Other"),
    ], string="Type", required=True, default="process", tracking=True)
    reason = fields.Text(string="Why")
    description = fields.Text(string="What Changes")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    affected_process_ids = fields.Many2many("tk.iso.process", string="Affected Processes", check_company=True)
    impact_ids = fields.One2many("tk.iso.change.impact", "change_request_id", string="Impact Assessment")
    risk_ids = fields.One2many("tk.iso.risk", "change_request_id", string="Risks")
    document_ids = fields.Many2many("tk.iso.document", "tk_iso_change_document_rel", "change_id", "document_id",
                                    string="Documents Affected", check_company=True)
    version_ids = fields.One2many("tk.iso.document.version", "change_request_id", string="Document Versions")
    task_ids = fields.Many2many("project.task", "tk_iso_change_task_rel", "change_id", "task_id",
                                string="Implementation Tasks", check_company=True)
    iso_project_id = fields.Many2one(related="company_id.tk_iso_project_id")
    planned_on = fields.Date(string="Planned For", tracking=True)
    implemented_on = fields.Date(string="Implemented On", tracking=True)
    verification_result = fields.Text(string="Verification Result",
                                      help="Did the change achieve its purpose without unintended effects?")
    state = fields.Selection([
        ("draft", "Draft"),
        ("assessing", "Assessing Impact"),
        ("approval", "Waiting Approval"),
        ("implementing", "Implementing"),
        ("verifying", "Verifying"),
        ("closed", "Closed"),
        ("rejected", "Rejected"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.change.request") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for change in self:
            change.display_name = f"{change.name} {change.title}" if change.title else change.name

    def _iso_guard_assessing(self):
        if not (self.description or "").strip() or not (self.reason or "").strip():
            raise ValidationError(_("Describe what changes and why before assessing the impact."))

    def _iso_on_enter_assessing(self):
        if not self.impact_ids:
            self.impact_ids = [fields.Command.create({"area": area}) for area in DEFAULT_AREAS]

    def _iso_guard_approval(self):
        unassessed = self.impact_ids.filtered(lambda impact: not impact.assessed)
        if not self.impact_ids or unassessed:
            raise ValidationError(_("Assess every impact area first: %(areas)s.",
                                    areas=", ".join(unassessed.mapped("area_label")) or _("none listed")))

    def _iso_guard_verifying(self):
        if self.task_ids.filtered(lambda task: not task.is_closed):
            raise ValidationError(_("Some implementation tasks are still open."))
        if not self.implemented_on:
            raise ValidationError(_("Record when the change was implemented."))

    def _iso_guard_closed(self):
        if not (self.verification_result or "").strip():
            raise ValidationError(_("Record the verification result before closing."))

    def action_assess(self):
        return self._iso_action_move("assessing")

    def action_submit(self):
        return self._iso_action_move("approval")

    def action_approve(self):
        return self._iso_action_move("implementing")

    def action_verify(self):
        return self._iso_action_move("verifying")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_reject(self):
        return self._iso_action_move("rejected")


class TkIsoChangeImpact(models.Model):
    """The impact of a change on one area and the action it requires."""
    _name = "tk.iso.change.impact"
    _description = "Change Impact"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "change_request_id, id"
    _iso_parent_access = ("change_request_id",)

    _iso_audited_fields = ("area", "assessment", "required_action", "assessed")

    change_request_id = fields.Many2one("tk.iso.change.request", string="Change Request", required=True,
                                        ondelete="cascade", index=True)
    company_id = fields.Many2one(related="change_request_id.company_id", store=True, index=True)
    area = fields.Selection(IMPACT_AREAS, string="Area", required=True)
    area_label = fields.Char(compute="_compute_area_label")
    assessment = fields.Text(string="Impact")
    required_action = fields.Text(string="Required Action")
    assessed = fields.Boolean(string="Assessed")

    @api.depends("area")
    def _compute_area_label(self):
        labels = dict(IMPACT_AREAS)
        for impact in self:
            impact.area_label = labels.get(impact.area, "")

    @api.constrains("assessed", "assessment")
    def _check_assessment(self):
        for impact in self:
            if impact.assessed and not (impact.assessment or "").strip():
                raise ValidationError(_("Describe the impact on %(area)s (\"none\" is an answer).", area=impact.area_label))

    def write(self, vals):
        locked = self.change_request_id.filtered(lambda change: change.state not in ("draft", "assessing", "approval"))
        if locked:
            raise ValidationError(_("The impact assessment is fixed once the change is approved."))
        return super().write(vals)
