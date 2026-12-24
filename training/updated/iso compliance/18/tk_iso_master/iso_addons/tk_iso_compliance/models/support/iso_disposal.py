# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ...tools.permits import iso_permit

INTEGRITY_MODELS = ("tk.iso.audit.log", "tk.iso.audit.seal", "tk.iso.anchor", "tk.iso.signature",
                    "tk.iso.signature.attempt", "tk.iso.kpi.snapshot", "tk.iso.settings.change")
APPROVALS_NEEDED = 2


class TkIsoDisposalRequest(models.Model):
    """Disposal of records past retention (D23): archived or deleted only after two ISO administrators other than
    the requester have signed. Deleting leaves a tombstone: the record's last values stay in the sealed trail."""
    _name = "tk.iso.disposal.request"
    _description = "Disposal Request"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {
        "draft": ("approval", "cancelled"),
        "approval": ("approved", "draft", "cancelled"),
        "approved": ("done", "cancelled"),
    }
    _iso_locked_states = ("approved", "done", "cancelled")
    _iso_audited_fields = ("rule_id", "action", "record_ids_json", "reason")
    _iso_signed_fields = ("rule_id", "action", "record_ids_json", "reason")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    rule_id = fields.Many2one("tk.iso.retention.rule", string="Retention Rule", required=True, check_company=True,
                              ondelete="restrict")
    res_model = fields.Char(related="rule_id.model_name", string="Model")
    model_id = fields.Many2one(related="rule_id.model_id", string="Kind of Record")
    action = fields.Selection([("archive", "Archive"), ("delete", "Delete (a tombstone stays in the trail)")],
                              string="Disposal", required=True, default="archive")
    record_ids_json = fields.Text(string="Records", required=True, default="[]", readonly=True)
    record_count = fields.Integer(string="Records Count", compute="_compute_record_count")
    reason = fields.Text(string="Reason", required=True)
    requested_by_id = fields.Many2one("res.users", string="Requested By", default=lambda self: self.env.user,
                                      readonly=True)
    approver_ids = fields.Many2many("res.users", "tk_iso_disposal_approver_rel", "request_id", "user_id",
                                    string="Approved By", readonly=True)
    executed_on = fields.Datetime(string="Carried Out", compute="_compute_executed_on", store=True)
    state = fields.Selection([
        ("draft", "Draft"),
        ("approval", "Waiting for Approvals"),
        ("approved", "Approved"),
        ("done", "Done"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.disposal.request") or "/"
        return super().create(vals_list)

    @api.depends("record_ids_json")
    def _compute_record_count(self):
        for request in self:
            request.record_count = len(json.loads(request.record_ids_json or "[]"))

    @api.depends("state", "state_date")
    def _compute_executed_on(self):
        for request in self:
            request.executed_on = request.state_date if request.state == "done" else False

    def write(self, vals):
        # every approver signs what was submitted: the request changes only back in draft
        if set(vals) & set(self._iso_signed_fields) and self.filtered(lambda request: request.state != "draft"):
            raise UserError(_("The request was submitted for approval: send it back to draft to change it."))
        return super().write(vals)

    def _records(self):
        self.ensure_one()
        return self.env[self.res_model].sudo().with_context(active_test=False).browse(
            json.loads(self.record_ids_json or "[]")).exists()

    def _iso_guard_approval(self):
        if self.rule_id.legal_hold:
            raise ValidationError(_("The retention rule is under legal hold: nothing may be disposed of."))
        if not self._records():
            raise ValidationError(_("No records to dispose of."))
        if self.action == "archive" and "active" not in self.env[self.res_model]._fields:
            raise ValidationError(_("%(model)s records cannot be archived: choose deletion.",
                                    model=self.model_id.sudo().name))

    def _iso_guard_approved(self):
        if len(self.approver_ids) < APPROVALS_NEEDED:
            raise ValidationError(_("%(needed)s administrators other than the requester must sign.",
                                    needed=APPROVALS_NEEDED))

    def _iso_on_enter_draft(self):
        self.sudo().approver_ids = [fields.Command.clear()]       # changed content needs new approvals

    def _iso_guard_done(self):
        if self.rule_id.legal_hold:
            raise ValidationError(_("The retention rule went under legal hold: nothing may be disposed of."))

    def _iso_after_sign(self, meaning_code, target_state, reason):
        """An "approved" signature on a request waiting for approvals is one approval."""
        if meaning_code != "approved" or target_state or self.state != "approval":
            return super()._iso_after_sign(meaning_code, target_state, reason)
        if self.env.user == self.requested_by_id:
            raise UserError(_("The requester cannot approve their own disposal request."))
        if self.env.user in self.approver_ids:
            raise UserError(_("You already approved this request."))
        if not self.env.user.has_group("tk_iso_compliance.group_iso_admin"):
            raise UserError(_("Only ISO administrators approve disposals."))
        self.sudo().approver_ids = [fields.Command.link(self.env.uid)]
        if len(self.approver_ids) >= APPROVALS_NEEDED:
            self._iso_move("approved", reason=reason)
        return True

    def _iso_on_enter_done(self):
        records = self._records()
        ids = records.ids
        with iso_permit("dispose", records):
            if self.action == "archive":
                records.write({"active": False})
            else:
                records.unlink()
        self.env["tk.iso.audit.log"]._append(self, "maintenance", {
            "disposal": self.action, "model": self.res_model, "ids": ids, "request": self.name,
            "approvers": self.approver_ids.ids,
        })

    def action_submit(self):
        return self._iso_action_move("approval")

    def action_approve(self):
        self.ensure_one()
        if self.state != "approval":
            raise UserError(_("The request is not waiting for approvals."))
        return self._iso_sign_wizard_action("approved")

    def action_execute(self):
        return self._iso_action_move("done")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_back_to_draft(self):
        return self._iso_action_move("draft")


class TkIsoRetentionRule(models.Model):
    _inherit = "tk.iso.retention.rule"

    disposal_ids = fields.One2many("tk.iso.disposal.request", "rule_id", string="Disposal Requests")

    @api.constrains("model_id")
    def _check_disposable_model(self):
        for rule in self:
            if rule.model_name in INTEGRITY_MODELS:
                raise ValidationError(_("Integrity records are kept for good: no retention rule may cover them."))

    def action_request_disposal(self):
        self.ensure_one()
        if self.legal_hold:
            raise UserError(_("The rule is under legal hold."))
        Model = self.env[self.model_name].sudo().with_context(active_test=False)
        domain = self._due_domain()
        if "active" in Model._fields:
            domain = domain + [("active", "=", True)]
        records = Model.search(domain)
        if not records:
            raise UserError(_("No records are past retention under this rule."))
        request = self.env["tk.iso.disposal.request"].create({
            "rule_id": self.id, "company_id": self.company_id.id, "record_ids_json": json.dumps(records.ids),
            "action": "archive" if "active" in Model._fields else "delete",
            "reason": _("%(count)s records past the retention period of %(rule)s.", count=len(records),
                        rule=self.name),
        })
        return {"type": "ir.actions.act_window", "res_model": request._name, "res_id": request.id, "view_mode": "form"}
