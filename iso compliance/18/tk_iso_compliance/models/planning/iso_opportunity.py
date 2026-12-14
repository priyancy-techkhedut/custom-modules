# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

SCALE = [("1", "1 - Very low"), ("2", "2 - Low"), ("3", "3 - Medium"), ("4", "4 - High"), ("5", "5 - Very high")]


class TkIsoOpportunity(models.Model):
    """An opportunity, kept apart from risks so it gets its own decision and outcome (P0-5)."""
    _name = "tk.iso.opportunity"
    _description = "Opportunity"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.review.mixin",
    ]
    _order = "priority_score desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "identified"
    _iso_transitions = {
        "identified": ("evaluated", "rejected"),
        "evaluated": ("pursuing", "deferred", "rejected"),
        "deferred": ("evaluated", "rejected"),
        "pursuing": ("realised", "rejected"),
    }
    _iso_locked_states = ("realised", "rejected")
    _iso_reopen_state = "evaluated"
    _iso_audited_fields = ("title", "description", "benefit", "feasibility", "owner_id", "realised_outcome",
                           "process_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Opportunity", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    description = fields.Text(string="Description")
    context_issue_id = fields.Many2one("tk.iso.context.issue", string="Context Issue", check_company=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    benefit = fields.Selection(SCALE, string="Benefit", tracking=True)
    feasibility = fields.Selection(SCALE, string="Feasibility", tracking=True)
    priority_score = fields.Integer(string="Priority", compute="_compute_priority_score", store=True, aggregator="avg")
    decision_note = fields.Text(string="Decision Reason")
    task_ids = fields.Many2many("project.task", "tk_iso_opportunity_task_rel", "opportunity_id", "task_id",
                                string="Actions", check_company=True)
    iso_project_id = fields.Many2one(related="company_id.tk_iso_project_id")
    realised_outcome = fields.Text(string="Realised Outcome")
    state = fields.Selection([
        ("identified", "Identified"),
        ("evaluated", "Evaluated"),
        ("pursuing", "Pursuing"),
        ("deferred", "Deferred"),
        ("realised", "Realised"),
        ("rejected", "Rejected"),
    ], string="Status", required=True, readonly=True, copy=False, default="identified", tracking=True)
    capa_ids = fields.One2many("tk.iso.capa", "opportunity_id", string="Improvement Actions")
    capa_count = fields.Integer(compute="_compute_capa_count", string="Action Count")
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.opportunity") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for opportunity in self:
            opportunity.display_name = f"{opportunity.name} {opportunity.title}" if opportunity.title else opportunity.name

    @api.depends("benefit", "feasibility")
    def _compute_priority_score(self):
        for opportunity in self:
            opportunity.priority_score = int(opportunity.benefit or 0) * int(opportunity.feasibility or 0)

    def _iso_guard_evaluated(self):
        if not (self.benefit and self.feasibility):
            raise ValidationError(_("Rate the benefit and feasibility first."))

    def _iso_guard_deferred(self):
        if not (self.decision_note or "").strip():
            raise ValidationError(_("Say why the opportunity is deferred."))

    def _iso_guard_rejected(self):
        if not (self.decision_note or "").strip():
            raise ValidationError(_("Say why the opportunity is rejected."))

    def _iso_guard_realised(self):
        if not (self.realised_outcome or "").strip():
            raise ValidationError(_("Describe the outcome that was realised."))
        if self.task_ids.filtered(lambda task: not task.is_closed):
            raise ValidationError(_("Some actions are still open."))

    def action_evaluate(self):
        return self._iso_action_move("evaluated")

    def action_pursue(self):
        return self._iso_action_move("pursuing")

    def action_defer(self):
        return self._iso_action_move("deferred")

    def action_reject(self):
        return self._iso_action_move("rejected")

    def action_realised(self):
        return self._iso_action_move("realised")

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
            "domain": [("opportunity_id", "=", self.id)],
            "context": {"default_opportunity_id": self.id, "default_action_type": "improvement",
                        "default_title": self.title, "default_process_id": self.process_id.id,
                        "default_company_id": self.company_id.id},
        }
