# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

AREAS = [
    ("environment", "Environment"),
    ("health_safety", "Health and safety"),
    ("quality", "Quality"),
    ("integrated", "Several areas"),
]
RESULTS = [("compliant", "Compliant"), ("partial", "Partly compliant"), ("non_compliant", "Not compliant")]
PERMIT_NOTICE_DAYS = 60


class TkIsoComplianceObligation(models.Model):
    """A legal requirement or another requirement the organisation chose to meet (ISO 14001 / 45001 6.1.3,
    ISO 9001 8.2.2): a law, a permit, a customer or industry requirement. Compliance is evaluated on a cycle
    (9.1.2); a permit that expires is chased before it does."""
    _name = "tk.iso.compliance.obligation"
    _description = "Compliance Obligation"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "next_evaluation_on, id"
    _check_company_auto = True
    _rec_names_search = ("name", "title", "reference")

    _iso_initial_state = "draft"
    _iso_transitions = {"draft": ("active", "retired"), "active": ("retired",)}
    _iso_locked_states = ("retired",)
    _iso_reopen_state = "active"
    _iso_audited_fields = ("title", "source", "area", "authority", "reference", "requirement", "applies_to",
                           "owner_id", "valid_until", "evaluation_months")

    name = fields.Char(string="Reference No.", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Obligation", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    source = fields.Selection([
        ("law", "Law or regulation"),
        ("permit", "Permit or licence"),
        ("customer", "Customer requirement"),
        ("industry", "Industry code or standard"),
        ("voluntary", "Voluntary commitment"),
        ("other", "Other"),
    ], string="Source", required=True, default="law", tracking=True)
    area = fields.Selection(AREAS, string="Area", required=True, default="environment", tracking=True)
    authority = fields.Char(string="Issued By", help="Authority, regulator, customer or body that sets it.")
    reference = fields.Char(string="Legal Reference", help="Act and article, permit number, contract clause...")
    requirement = fields.Text(string="What Is Required", required=True)
    applies_to = fields.Text(string="Applies To", help="Activities, sites, products or people concerned.")
    process_ids = fields.Many2many("tk.iso.process", string="Processes", check_company=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    valid_from = fields.Date(string="Valid From")
    valid_until = fields.Date(string="Valid Until", tracking=True, help="Expiry of a permit or licence.")
    evaluation_months = fields.Integer(string="Evaluate Every (Months)", default=12, required=True)
    evaluation_ids = fields.One2many("tk.iso.compliance.evaluation", "obligation_id", string="Evaluations")
    evaluation_count = fields.Integer(compute="_compute_evaluation_count", string="Evaluation Count")
    last_evaluation_id = fields.Many2one("tk.iso.compliance.evaluation", string="Last Evaluation",
                                         compute="_compute_last_evaluation", store=True)
    last_evaluated_on = fields.Date(related="last_evaluation_id.date", string="Last Evaluated", store=True)
    compliance_status = fields.Selection(RESULTS + [("not_evaluated", "Not evaluated yet")],
                                         string="Compliance", compute="_compute_last_evaluation", store=True)
    next_evaluation_on = fields.Date(string="Next Evaluation", compute="_compute_next_evaluation", store=True,
                                     index=True)
    evaluation_due = fields.Boolean(string="Evaluation Due", compute="_compute_due",
                                    search="_search_evaluation_due")
    permit_expiring = fields.Boolean(string="Expiring", compute="_compute_due")
    state = fields.Selection([("draft", "Draft"), ("active", "In Force"), ("retired", "Retired")],
                             string="Status", required=True, readonly=True, copy=False, default="draft",
                             tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.compliance.obligation") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for obligation in self:
            obligation.display_name = f"{obligation.name} {obligation.title}" if obligation.title else obligation.name

    @api.constrains("evaluation_months")
    def _check_evaluation_months(self):
        for obligation in self:
            if not 1 <= obligation.evaluation_months <= 60:
                raise ValidationError(_("Evaluate compliance at least every 60 months."))

    @api.depends("evaluation_ids")
    def _compute_evaluation_count(self):
        for obligation in self:
            obligation.evaluation_count = len(obligation.evaluation_ids)

    @api.depends("evaluation_ids.state", "evaluation_ids.date", "evaluation_ids.result")
    def _compute_last_evaluation(self):
        for obligation in self:
            done = obligation.evaluation_ids.filtered(lambda evaluation: evaluation.state == "done")
            last = done.sorted(lambda evaluation: (str(evaluation.date or ""), evaluation._origin.id or 0))[-1:]
            obligation.last_evaluation_id = last
            obligation.compliance_status = last.result or "not_evaluated"

    @api.depends("last_evaluated_on", "evaluation_months", "valid_from", "state", "state_date")
    def _compute_next_evaluation(self):
        for obligation in self:
            if obligation.state != "active":
                obligation.next_evaluation_on = False
            elif obligation.last_evaluated_on:
                obligation.next_evaluation_on = obligation.last_evaluated_on + relativedelta(
                    months=obligation.evaluation_months)
            else:   # never evaluated: due from the day it came into force
                dates = [day for day in (obligation.valid_from,
                                         obligation.state_date and obligation.state_date.date()) if day]
                obligation.next_evaluation_on = max(dates) if dates else fields.Date.context_today(obligation)

    @api.depends("next_evaluation_on", "valid_until")
    def _compute_due(self):
        today = fields.Date.context_today(self)
        for obligation in self:
            obligation.evaluation_due = bool(obligation.next_evaluation_on and obligation.next_evaluation_on <= today)
            obligation.permit_expiring = bool(obligation.valid_until
                                              and obligation.valid_until <= today + timedelta(days=PERMIT_NOTICE_DAYS))

    def _search_evaluation_due(self, operator, value):
        due = [("next_evaluation_on", "<=", fields.Date.context_today(self))]
        if (operator == "=") == bool(value):
            return due
        return ["|", ("next_evaluation_on", "=", False), ("next_evaluation_on", ">", fields.Date.context_today(self))]

    def _iso_guard_active(self):
        if not (self.requirement or "").strip():
            raise ValidationError(_("Say what the obligation requires."))
        if not self.owner_id:
            raise ValidationError(_("Give the obligation an owner who evaluates compliance."))

    def _iso_guard_retired(self):
        if self.evaluation_ids.filtered(lambda evaluation: evaluation.state == "draft"):
            raise ValidationError(_("Finish or delete the open evaluation first."))

    def action_activate(self):
        return self._iso_action_move("active")

    def action_retire(self):
        return self._iso_action_move("retired")

    def action_evaluate(self):
        """A new compliance evaluation of this obligation, opened in a form."""
        self.ensure_one()
        if self.state != "active":
            raise UserError(_("Only obligations in force are evaluated."))
        evaluation = self.env["tk.iso.compliance.evaluation"].create({"obligation_id": self.id})
        return {"type": "ir.actions.act_window", "res_model": evaluation._name, "res_id": evaluation.id,
                "view_mode": "form", "views": [(False, "form")]}

    def action_open_evaluations(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Evaluations: %(obligation)s", obligation=self.name),
                "res_model": "tk.iso.compliance.evaluation", "view_mode": "list,form",
                "domain": [("obligation_id", "=", self.id)], "context": {"default_obligation_id": self.id}}

    @api.model
    def _cron_reminders(self):
        """Daily: an activity for the owner when an evaluation falls due, or a permit expires within 60 days."""
        today = fields.Date.context_today(self)
        todo = self.env.ref("mail.mail_activity_data_todo")
        obligations = self.sudo().search([("state", "=", "active"), "|",
                                          ("next_evaluation_on", "<=", today + timedelta(days=14)),
                                          ("valid_until", "<=", today + timedelta(days=PERMIT_NOTICE_DAYS))])
        for obligation in obligations.filtered(lambda record: record.owner_id
                                               and not record.activity_ids.filtered(
                                                   lambda activity: activity.activity_type_id == todo)):
            if obligation.next_evaluation_on and obligation.next_evaluation_on <= today + timedelta(days=14):
                summary = _("Evaluate compliance with %(obligation)s by %(date)s", obligation=obligation.title,
                            date=obligation.next_evaluation_on)
                deadline = obligation.next_evaluation_on
            else:
                summary = _("%(obligation)s expires on %(date)s: renew it", obligation=obligation.title,
                            date=obligation.valid_until)
                deadline = obligation.valid_until
            obligation.activity_schedule("mail.mail_activity_data_todo", user_id=obligation.owner_id.id,
                                         date_deadline=max(deadline, today), summary=summary)
        return obligations


class TkIsoComplianceEvaluation(models.Model):
    """One evaluation of compliance (9.1.2): the result, the evidence seen and, when it is not compliant, the
    nonconformity that deals with it. Signed "verified" when done, then locked."""
    _name = "tk.iso.compliance.evaluation"
    _description = "Compliance Evaluation"
    _inherit = ["mail.thread", "tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin",
                "tk.iso.signable.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {"draft": ("done", "cancelled")}
    _iso_sign_on = {"done": "verified"}
    _iso_locked_states = ("done", "cancelled")
    _iso_lock_writable_fields = ("attachment_ids",)
    _iso_audited_fields = ("obligation_id", "date", "evaluator_id", "result", "evidence", "nc_id")
    _iso_signed_fields = ("obligation_id", "date", "result", "evidence", "nc_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    obligation_id = fields.Many2one("tk.iso.compliance.obligation", string="Obligation", required=True,
                                    ondelete="restrict", index=True)
    company_id = fields.Many2one(related="obligation_id.company_id", store=True, index=True)
    date = fields.Date(string="Evaluated On", required=True, default=fields.Date.context_today)
    evaluator_id = fields.Many2one("res.users", string="Evaluated By", default=lambda self: self.env.user,
                                   domain="[('share', '=', False)]")
    result = fields.Selection(RESULTS, string="Result")
    evidence = fields.Text(string="Evidence Seen",
                           help="Measurements, records, inspections or reports that show the result.")
    attachment_ids = fields.Many2many("ir.attachment", "tk_iso_compliance_evaluation_attachment_rel",
                                      "evaluation_id", "attachment_id", string="Evidence Files")
    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", check_company=True)
    state = fields.Selection([("draft", "Draft"), ("done", "Done"), ("cancelled", "Cancelled")], string="Status",
                             required=True, readonly=True, copy=False, default="draft", tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.compliance.evaluation") or "/"
        evaluations = super().create(vals_list)
        if evaluations.obligation_id.filtered(lambda obligation: obligation.state != "active"):
            raise UserError(_("Only obligations in force are evaluated."))
        return evaluations

    @api.depends("name", "obligation_id")
    def _compute_display_name(self):
        for evaluation in self:
            evaluation.display_name = f"{evaluation.name} {evaluation.obligation_id.title or ''}".strip()

    def _iso_guard_done(self):
        if not self.result:
            raise ValidationError(_("Record the result of the evaluation."))
        if not (self.evidence or "").strip():
            raise ValidationError(_("Record the evidence the result is based on."))
        if self.date > fields.Date.context_today(self):
            raise ValidationError(_("An evaluation cannot be dated in the future."))
        if self.result != "compliant" and not self.nc_id:
            raise ValidationError(_("Raise a nonconformity for what is not compliant first."))

    def action_done(self):
        return self._iso_action_move("done")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_raise_ncr(self):
        self.ensure_one()
        if self.nc_id:
            return {"type": "ir.actions.act_window", "res_model": self.nc_id._name, "res_id": self.nc_id.id,
                    "view_mode": "form"}
        obligation = self.obligation_id
        severity = "major" if obligation.source in ("law", "permit") else "minor"
        nc, action = self.env["tk.iso.nonconformity"]._tk_iso_raise("compliance", obligation, {
            "title": _("Not compliant: %(obligation)s", obligation=obligation.title),
            "severity": severity, "nc_type": "system",
            "description": "\n".join(part for part in (obligation.requirement, self.evidence) if part),
            "owner_id": obligation.owner_id.id or self.env.uid,
            "process_id": obligation.process_ids[:1].id,
            "clause_ids": [fields.Command.set(obligation.clause_ids.ids)],
            "reference": f"{obligation._name},{obligation.id}",
        })
        self.nc_id = nc
        return action
