# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError
from odoo.osv import expression

EXPIRY_NOTICES = (60, 30, 7)
RE_EVALUATION_NOTICE_DAYS = 30
GRADES = [("a", "A"), ("b", "B"), ("c", "C"), ("d", "D")]


from ..mixins.iso_sql import create_indexes


class TkIsoSupplierApproval(models.Model):
    """Approved supplier list (8.4): one approval per supplier and company, with scope and re-evaluation date.

    Approving, also with conditions, is a signed decision. Probation and disqualification need a reason."""
    _name = "tk.iso.supplier.approval"
    _description = "Supplier Approval"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.audited.mixin",
                "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "partner_id"
    _check_company_auto = True
    _rec_names_search = ("partner_id.name",)

    _iso_initial_state = "evaluating"
    _iso_transitions = {
        "evaluating": ("approved", "conditional", "disqualified"),
        "approved": ("probation", "disqualified", "evaluating"),
        "conditional": ("approved", "probation", "disqualified"),
        "probation": ("approved", "disqualified"),
        "disqualified": ("evaluating",),
    }
    _iso_sign_on = {"approved": "approved", "conditional": "approved"}
    _iso_audited_fields = ("partner_id", "scope_note", "conditions", "valid_until", "reason", "critical", "owner_id")
    _iso_signed_fields = ("partner_id", "scope_note", "conditions", "valid_until")

    partner_id = fields.Many2one("res.partner", string="Supplier", required=True, index=True, tracking=True,
                                 domain="[('is_company', '=', True)]")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    scope_note = fields.Text(string="Approved For", help="What we may buy from this supplier.")
    conditions = fields.Text(string="Conditions", help="For a conditional approval: what the supplier must do or "
                                                       "what we check on every delivery.")
    critical = fields.Boolean(string="Critical Supplier", help="Its failure would directly affect product conformity.")
    owner_id = fields.Many2one("res.users", string="Responsible", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    valid_until = fields.Date(string="Re-evaluate By", tracking=True, index=True)
    reason = fields.Text(string="Reason", help="Why the supplier is on probation or disqualified.")
    certificate_ids = fields.One2many("tk.iso.supplier.certificate", "approval_id", string="Certificates")
    evaluation_ids = fields.One2many("tk.iso.supplier.evaluation", "approval_id", string="Evaluations")
    last_score = fields.Float(string="Last Score", compute="_compute_scores", digits=(5, 1))
    last_grade = fields.Selection(GRADES, string="Last Grade", compute="_compute_scores")
    nc_count = fields.Integer(string="Nonconformities", compute="_compute_counts")
    scar_count = fields.Integer(string="SCARs", compute="_compute_counts")
    re_evaluation_notified = fields.Boolean(readonly=True, copy=False)
    state = fields.Selection([
        ("evaluating", "Being Evaluated"),
        ("approved", "Approved"),
        ("conditional", "Approved with Conditions"),
        ("probation", "On Probation"),
        ("disqualified", "Disqualified"),
    ], string="Status", required=True, readonly=True, copy=False, default="evaluating", tracking=True)
    active = fields.Boolean(default=True)

    def init(self):
        super().init()
        create_indexes(self.env.cr, self._table, (("company_partner_uniq", "(company_id, partner_id) WHERE active", True),))

    @api.depends("partner_id")
    def _compute_display_name(self):
        for approval in self:
            approval.display_name = approval.partner_id.display_name

    @api.depends("evaluation_ids.state", "evaluation_ids.total_score", "evaluation_ids.period_to")
    def _compute_scores(self):
        for approval in self:
            last = approval.evaluation_ids.filtered(lambda evaluation: evaluation.state == "done").sorted(
                lambda evaluation: (evaluation.period_to, evaluation.id))[-1:]
            approval.last_score = last.total_score
            approval.last_grade = last.grade

    @api.depends("partner_id")
    def _compute_counts(self):
        for approval in self:
            domain = [("partner_id", "child_of", approval.partner_id.id), ("company_id", "=", approval.company_id.id)]
            approval.nc_count = self.env["tk.iso.nonconformity"].search_count(domain) if approval.partner_id else 0
            approval.scar_count = self.env["tk.iso.scar"].search_count(domain) if approval.partner_id else 0

    def _iso_check_approval(self):
        if not (self.scope_note or "").strip():
            raise ValidationError(_("Say what the supplier is approved for."))
        if not self.valid_until or self.valid_until <= fields.Date.context_today(self):
            raise ValidationError(_("Set the date by which the supplier is evaluated again."))

    def _iso_guard_approved(self):
        self._iso_check_approval()

    def _iso_guard_conditional(self):
        self._iso_check_approval()
        if not (self.conditions or "").strip():
            raise ValidationError(_("List the conditions of the approval."))

    def _iso_check_reason(self):
        if not (self.reason or "").strip():
            raise ValidationError(_("Give the reason."))

    _iso_guard_probation = _iso_check_reason
    _iso_guard_disqualified = _iso_check_reason

    def _iso_on_enter_approved(self):
        self.re_evaluation_notified = False

    _iso_on_enter_conditional = _iso_on_enter_approved

    def action_approve(self):
        return self._iso_action_move("approved")

    def action_approve_conditional(self):
        return self._iso_action_move("conditional")

    def action_probation(self):
        return self._iso_action_move("probation")

    def action_disqualify(self):
        return self._iso_action_move("disqualified")

    def action_re_evaluate(self):
        return self._iso_action_move("evaluating")

    def action_open_ncs(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Nonconformities: %(supplier)s", supplier=self.display_name),
                "res_model": "tk.iso.nonconformity", "view_mode": "list,form",
                "domain": [("partner_id", "child_of", self.partner_id.id), ("company_id", "=", self.company_id.id)],
                "context": {"default_partner_id": self.partner_id.id, "default_source": "supplier"}}

    def action_open_scars(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("SCARs: %(supplier)s", supplier=self.display_name),
                "res_model": "tk.iso.scar", "view_mode": "list,form",
                "domain": [("partner_id", "child_of", self.partner_id.id), ("company_id", "=", self.company_id.id)],
                "context": {"default_partner_id": self.partner_id.id}}

    def action_new_evaluation(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Evaluation"), "res_model": "tk.iso.supplier.evaluation",
                "view_mode": "form", "context": {"default_approval_id": self.id}}

    def action_print_scorecard(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_supplier_scorecard").report_action(self)

    @api.model
    def _cron_re_evaluation(self):
        """Daily: an activity a month before an approval must be renewed, once per approval period."""
        limit = fields.Date.today() + timedelta(days=RE_EVALUATION_NOTICE_DAYS)
        due = self.sudo().search([("state", "in", ("approved", "conditional", "probation")),
                                  ("valid_until", "<=", limit), ("re_evaluation_notified", "=", False)])
        for approval in due:
            approval.activity_schedule("tk_iso_compliance.mail_activity_type_tk_iso_supplier",
                                       date_deadline=approval.valid_until,
                                       user_id=(approval.owner_id or approval.create_uid).id,
                                       summary=_("Evaluate %(supplier)s again", supplier=approval.display_name))
        due.write({"re_evaluation_notified": True})
        return due


class TkIsoSupplierCertificate(models.Model):
    """A supplier's certificate (ISO 9001, IATF, material approval...), with expiry reminders."""
    _name = "tk.iso.supplier.certificate"
    _description = "Supplier Certificate"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin"]
    _order = "expires_on, id"
    _check_company_auto = True

    _iso_audited_fields = ("name", "number", "issuer", "issued_on", "expires_on", "file")

    approval_id = fields.Many2one("tk.iso.supplier.approval", string="Supplier Approval", required=True,
                                  ondelete="cascade", index=True)
    partner_id = fields.Many2one(related="approval_id.partner_id", store=True, index=True)
    company_id = fields.Many2one(related="approval_id.company_id", store=True, index=True)
    name = fields.Char(string="Certificate", required=True, help="e.g. ISO 9001:2015, IATF 16949, EN 1090")
    standard_id = fields.Many2one("tk.iso.standard", string="Standard")
    number = fields.Char(string="Number")
    issuer = fields.Char(string="Issued By")
    issued_on = fields.Date(string="Issued On")
    expires_on = fields.Date(string="Expires On", required=True, index=True, tracking=True)
    file = fields.Binary(string="Copy", attachment=True)
    file_name = fields.Char(string="File Name")
    status = fields.Selection([("valid", "Valid"), ("expiring", "Expiring"), ("expired", "Expired")],
                              string="Status", compute="_compute_status", search="_search_status")
    notified_days = fields.Integer(readonly=True, copy=False)
    verified = fields.Boolean(string="Verified", default=True, tracking=True,
                              help="Uploaded by the supplier on the portal: checked by the quality team before it counts.")
    submitted_on_portal = fields.Boolean(string="Uploaded by the Supplier", readonly=True)
    active = fields.Boolean(default=True)

    @api.depends("expires_on")
    def _compute_status(self):
        today = fields.Date.context_today(self)
        for certificate in self:
            if not certificate.expires_on:              # a new line in the form, not saved yet
                certificate.status = False
            elif certificate.expires_on < today:
                certificate.status = "expired"
            elif certificate.expires_on <= today + timedelta(days=EXPIRY_NOTICES[0]):
                certificate.status = "expiring"
            else:
                certificate.status = "valid"

    def _search_status(self, operator, value):
        if operator not in ("=", "in"):
            raise UserError(_("Unsupported search on certificate status."))
        today = fields.Date.context_today(self)
        notice = today + timedelta(days=EXPIRY_NOTICES[0])
        ranges = {
            "expired": [("expires_on", "<", today)],
            "expiring": [("expires_on", ">=", today), ("expires_on", "<=", notice)],
            "valid": [("expires_on", ">", notice)],
        }
        values = [value] if operator == "=" else list(value or [])
        domains = [ranges.get(item, [("id", "=", 0)]) for item in values]
        return expression.OR(domains) if domains else [("id", "=", 0)]

    # def _search_status(self, operator, value):
    #     if operator != "=":
    #         return NotImplemented
    #     today = fields.Date.context_today(self)
    #     notice = today + timedelta(days=EXPIRY_NOTICES[0])
    #     return {
    #         "expired": [("expires_on", "<", today)],
    #         "expiring": [("expires_on", ">=", today), ("expires_on", "<=", notice)],
    #         "valid": [("expires_on", ">", notice)],
    #     }.get(value, [])

    @api.constrains("issued_on", "expires_on")
    def _check_dates(self):
        for certificate in self:
            if certificate.issued_on and certificate.expires_on < certificate.issued_on:
                raise ValidationError(_("A certificate cannot expire before it was issued."))

    def write(self, vals):
        if "expires_on" in vals:
            vals["notified_days"] = 0          # a renewed certificate gets its notices again
        return super().write(vals)

    def action_verify(self):
        """The quality team checked a certificate the supplier uploaded."""
        self.write({"verified": True})
        self.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_supplier"])
        return True

    @api.model
    def _cron_expiry_notices(self):
        """Daily: 60, 30 and 7 days before expiry, an activity for the responsible person and an email to the
        supplier, each notice once."""
        today = fields.Date.today()
        expiring = self.sudo().search([("expires_on", ">=", today), ("verified", "=", True),
                                       ("expires_on", "<=", today + timedelta(days=EXPIRY_NOTICES[0])),
                                       ("approval_id.state", "!=", "disqualified")])
        for certificate in expiring:
            days_left = (certificate.expires_on - today).days
            notice = min(days for days in EXPIRY_NOTICES if days_left <= days)
            if certificate.notified_days and certificate.notified_days <= notice:
                continue
            approval = certificate.approval_id
            certificate.activity_schedule(
                "tk_iso_compliance.mail_activity_type_tk_iso_supplier", date_deadline=certificate.expires_on,
                user_id=(approval.owner_id or approval.create_uid).id,
                summary=_("%(certificate)s of %(supplier)s expires in %(days)s days", certificate=certificate.name,
                          supplier=certificate.partner_id.name, days=days_left))
            if certificate.partner_id.email:
                certificate.message_post_with_source(
                    "tk_iso_compliance.mail_template_tk_iso_supplier_certificate", message_type="comment",
                    subtype_xmlid="mail.mt_comment")
            certificate.notified_days = notice


class TkIsoSupplierEvaluation(models.Model):
    """A periodic supplier evaluation: weighted quality, delivery and responsiveness scores (0–100)."""
    _name = "tk.iso.supplier.evaluation"
    _description = "Supplier Evaluation"
    _inherit = ["mail.thread", "tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin",
                "tk.iso.signable.mixin"]
    _order = "period_to desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {"draft": ("done",)}
    _iso_locked_states = ("done",)
    _iso_reopen_state = "draft"
    _iso_audited_fields = ("period_from", "period_to", "quality_score", "delivery_score", "responsiveness_score",
                           "quality_weight", "delivery_weight", "responsiveness_weight", "note")

    approval_id = fields.Many2one("tk.iso.supplier.approval", string="Supplier Approval", required=True,
                                  ondelete="cascade", index=True)
    partner_id = fields.Many2one(related="approval_id.partner_id", store=True, index=True)
    company_id = fields.Many2one(related="approval_id.company_id", store=True, index=True)
    period_from = fields.Date(string="From", required=True)
    period_to = fields.Date(string="To", required=True, default=fields.Date.context_today)
    evaluator_id = fields.Many2one("res.users", string="Evaluated By", default=lambda self: self.env.user,
                                   domain="[('share', '=', False)]")
    quality_score = fields.Float(string="Quality", digits=(5, 1), aggregator="avg",
                                 help="0–100, e.g. share of lots accepted.")
    delivery_score = fields.Float(string="Delivery", digits=(5, 1), aggregator="avg",
                                  help="0–100, e.g. share of deliveries on time.")
    responsiveness_score = fields.Float(string="Responsiveness", digits=(5, 1),
                                        help="0–100: answers to questions, SCARs and changes.", aggregator="avg")
    quality_weight = fields.Integer(string="Quality Weight (%)",
                                    default=lambda self: self.env.company.tk_iso_supplier_weight_quality)
    delivery_weight = fields.Integer(string="Delivery Weight (%)",
                                     default=lambda self: self.env.company.tk_iso_supplier_weight_delivery)
    responsiveness_weight = fields.Integer(string="Responsiveness Weight (%)",
                                           default=lambda self: self.env.company.tk_iso_supplier_weight_responsiveness)
    total_score = fields.Float(string="Score", compute="_compute_total", store=True, digits=(5, 1), aggregator="avg")
    grade = fields.Selection(GRADES, string="Grade", compute="_compute_total", store=True)
    note = fields.Text(string="Comments")
    state = fields.Selection([("draft", "Draft"), ("done", "Done")], string="Status", required=True, readonly=True,
                             copy=False, default="draft", tracking=True)

    @api.depends("partner_id", "period_to")
    def _compute_display_name(self):
        for evaluation in self:
            evaluation.display_name = f"{evaluation.partner_id.name or ''} · {evaluation.period_to or ''}"

    @api.depends("quality_score", "delivery_score", "responsiveness_score", "quality_weight", "delivery_weight",
                 "responsiveness_weight")
    def _compute_total(self):
        for evaluation in self:
            weights = evaluation.quality_weight + evaluation.delivery_weight + evaluation.responsiveness_weight
            total = (evaluation.quality_score * evaluation.quality_weight
                     + evaluation.delivery_score * evaluation.delivery_weight
                     + evaluation.responsiveness_score * evaluation.responsiveness_weight) / weights if weights else 0.0
            evaluation.total_score = total
            evaluation.grade = "a" if total >= 85 else "b" if total >= 70 else "c" if total >= 50 else "d"

    @api.constrains("period_from", "period_to")
    def _check_period(self):
        for evaluation in self:
            if evaluation.period_to < evaluation.period_from:
                raise ValidationError(_("The evaluation period ends before it starts."))

    def _iso_guard_done(self):
        scores = (self.quality_score, self.delivery_score, self.responsiveness_score)
        if any(not 0 <= score <= 100 for score in scores):
            raise ValidationError(_("Scores go from 0 to 100."))
        if self.quality_weight + self.delivery_weight + self.responsiveness_weight != 100:
            raise ValidationError(_("The weights must add up to 100 %."))

    def _iso_on_enter_done(self):
        approval = self.approval_id
        if self.total_score < self.company_id.tk_iso_supplier_min_score and approval.state in ("approved",
                                                                                              "conditional"):
            approval.activity_schedule(
                "tk_iso_compliance.mail_activity_type_tk_iso_supplier",
                user_id=(approval.owner_id or approval.create_uid).id,
                summary=_("Score %(score).1f is below %(minimum)s: consider probation for %(supplier)s",
                          score=self.total_score, minimum=self.company_id.tk_iso_supplier_min_score,
                          supplier=approval.display_name))

    def action_done(self):
        return self._iso_action_move("done")
