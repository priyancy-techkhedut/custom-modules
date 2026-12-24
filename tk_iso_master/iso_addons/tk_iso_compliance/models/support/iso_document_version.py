# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ...tools.integrity import sha256_hex
import base64
import hashlib

APPROVED_CHANGE_STATES = ("implementing", "verifying", "closed")


class TkIsoDocumentVersion(models.Model):
    """One revision of a controlled document.

    draft → review (signed "reviewed" by the reviewer) → approval (every route step signs "approved")
    → approved → effective on its effective date → superseded by the next one, or obsolete (signed).
    External documents go from draft straight to effective. Locked from "approved" on.
    """
    _name = "tk.iso.document.version"
    _description = "Document Version"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin",
    ]
    _order = "document_id, revision desc"
    _check_company_auto = True

    _iso_transitions = {
        "draft": ("review", "effective"),
        "review": ("approval", "draft"),
        "approval": ("approved", "draft"),
        "approved": ("effective",),
        "effective": ("superseded", "obsolete"),
    }
    _iso_sign_on = {"approval": "reviewed", "obsolete": "approved"}
    _iso_locked_states = ("approved", "effective", "superseded", "obsolete")
    _iso_audited_fields = ("body", "file", "file_name", "change_summary", "reviewer_id", "effective_on",
                           "change_request_id")
    _iso_signed_fields = ("document_id", "revision", "checksum", "change_summary", "effective_on")

    document_id = fields.Many2one("tk.iso.document", string="Document", required=True, ondelete="cascade",
                                  index=True)
    company_id = fields.Many2one(related="document_id.company_id", store=True, index=True)
    type_id = fields.Many2one(related="document_id.type_id", store=True)
    external = fields.Boolean(related="document_id.external")
    revision = fields.Integer(string="Revision", required=True, default=1)
    body = fields.Html(string="Content", sanitize=True)
    file = fields.Binary(string="File", attachment=True)
    file_name = fields.Char(string="File Name")
    checksum = fields.Char(string="Content Checksum", compute="_compute_checksum", store=True,
                           help="SHA-256 of the content; part of what approvers sign.")
    change_summary = fields.Text(string="What Changed")
    change_request_id = fields.Many2one("tk.iso.change.request", string="Change Request", check_company=True,
                                        index="btree_not_null")
    author_id = fields.Many2one("res.users", string="Author", required=True, default=lambda self: self.env.user,
                                domain="[('share', '=', False)]")
    reviewer_id = fields.Many2one("res.users", string="Reviewer", domain="[('share', '=', False)]", tracking=True)
    effective_on = fields.Date(string="Effective From", tracking=True, default=fields.Date.context_today,
                               help="Approved versions become effective at the start of this day, company time, "
                                    "or as soon as they are approved when the day has passed.")
    approval_ids = fields.One2many("tk.iso.document.approval", "version_id", string="Approvals")
    ack_ids = fields.One2many("tk.iso.document.ack", "version_id", string="Read Confirmations")
    ack_done_count = fields.Integer(compute="_compute_ack_counts", string="Read")
    ack_count = fields.Integer(compute="_compute_ack_counts", string="Readers")
    can_approve = fields.Boolean(compute="_compute_can_approve")
    my_ack_pending = fields.Boolean(compute="_compute_my_ack_pending")
    state = fields.Selection([
        ("draft", "Draft"),
        ("review", "In Review"),
        ("approval", "In Approval"),
        ("approved", "Approved"),
        ("effective", "Effective"),
        ("superseded", "Superseded"),
        ("obsolete", "Obsolete"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)

    _document_revision_uniq = models.Constraint("unique(document_id, revision)",
                                                "Each revision exists once per document.")

    @api.depends("document_id.code", "document_id.title", "revision")
    def _compute_display_name(self):
        for version in self:
            version.display_name = _("%(code)s %(title)s, Rev. %(revision)s", code=version.document_id.code or "",
                                     title=version.document_id.title, revision=version.revision)
    @api.depends("body", "file")
    def _compute_checksum(self):
        for version in self.with_context(bin_size=False):
            if version.file:
                version.checksum = sha256_hex(base64.b64decode(version.file))
            elif version.body:
                version.checksum = sha256_hex(str(version.body))
            else:
                version.checksum = False

    @api.depends("ack_ids.state")
    def _compute_ack_counts(self):
        for version in self:
            version.ack_count = len(version.ack_ids)
            version.ack_done_count = len(version.ack_ids.filtered(lambda ack: ack.state == "done"))

    @api.depends("state", "approval_ids.state", "approval_ids.approved_by_ids")
    @api.depends_context("uid")
    def _compute_can_approve(self):
        for version in self:
            version.can_approve = version.state == "approval" and bool(version._iso_approvable_lines(self.env.user))

    @api.depends("ack_ids.state", "ack_ids.user_id")
    @api.depends_context("uid")
    def _compute_my_ack_pending(self):
        for version in self:
            version.my_ack_pending = bool(version.ack_ids.filtered(
                lambda ack: ack.user_id == self.env.user and ack.state == "pending"))

    # ------------------------------------------------------------------
    # Workflow guards and hooks
    # ------------------------------------------------------------------
    def _iso_check_content(self):
        if not self.checksum:
            raise ValidationError(_("Write the content or attach the file first."))

    def _iso_guard_review(self):
        self._iso_check_content()
        if not self.reviewer_id:
            raise ValidationError(_("Choose a reviewer."))
        if self.reviewer_id == self.author_id:
            raise ValidationError(_("The author cannot review their own version."))
        if self.revision > 1 and not (self.change_summary or "").strip():
            raise ValidationError(_("Say what changed in this revision."))
        if not self.effective_on:
            raise ValidationError(_("Set the date from which the version will be effective."))

    def _iso_guard_approval(self):
        if not self.env.su and self.env.user != self.reviewer_id:
            raise ValidationError(_("Only the reviewer %(reviewer)s can pass the review.", reviewer=self.reviewer_id.name))
        route = self.type_id.approval_route_id
        if not route.step_ids:
            raise ValidationError(_("Give document type %(type)s an approval route.", type=self.type_id.name))
        if self.type_id.requires_change_request and self.change_request_id.state not in APPROVED_CHANGE_STATES:
            raise ValidationError(_("%(type)s documents change only through an approved change request.",
                                    type=self.type_id.name))

    def _iso_on_enter_approval(self):
        """One approval line per route step; earlier lines of a sent-back version are kept, cancelled."""
        self.approval_ids.filtered(lambda line: line.state == "pending").sudo().write({"state": "cancelled"})
        route = self.type_id.approval_route_id
        self.env["tk.iso.document.approval"].sudo().create([{
            "version_id": self.id,
            "sequence": step.sequence,
            "name": step.name,
            "user_id": step.user_id.id,
            "group_id": step.group_id.id,
            "quorum": step.quorum,
            "sequential": route.mode == "sequential",
        } for step in route.step_ids])
        self._iso_notify_approvers()

    def _iso_guard_approved(self):
        pending = self.approval_ids.filtered(lambda line: line.state == "pending")
        if pending or not self.approval_ids.filtered(lambda line: line.state == "approved"):
            raise ValidationError(_("Waiting for: %(steps)s.", steps=", ".join(pending.mapped("name"))))

    def _iso_on_enter_approved(self):
        """Approved on or after its effective date: in force at once; otherwise the hourly cron does it."""
        if self.effective_on <= self.document_id.company_id._tk_iso_today():
            self._iso_move("effective", reason=_("Approved, effective date reached"))

    def _iso_guard_effective(self):
        if self.state == "draft":
            if not self.external:
                raise ValidationError(_("Internal documents become effective only after approval."))
            self._iso_check_content()
            return
        if self.effective_on and self.effective_on > self.document_id.company_id._tk_iso_today():
            raise ValidationError(_("%(version)s becomes effective on %(day)s.", version=self.display_name,
                                    day=self.effective_on))

    def _iso_on_enter_effective(self):
        older = self.document_id.version_ids.filtered(lambda version: version.state == "effective" and version != self)
        older._iso_move("superseded", reason=_("Replaced by revision %(revision)s", revision=self.revision))
        document = self.document_id.sudo()
        months = self.type_id.review_months
        start = max(self.effective_on or self.document_id.company_id._tk_iso_today(),
                    self.document_id.company_id._tk_iso_today())
        document.review_on = start + relativedelta(months=months) if months else False
        if self.type_id.training_required:
            self._iso_create_acks()
        outdated = document.distribution_ids.filtered("outdated")
        if outdated:
            document.activity_schedule(
                "tk_iso_compliance.mail_activity_type_tk_iso_retrieve_copies", user_id=document.owner_id.id,
                summary=_("Retrieve %(count)s controlled copies of earlier revisions", count=len(outdated)))

    def _iso_on_enter_superseded(self):
        """Nobody needs to read a version that is no longer in force."""
        self.activity_unlink(["tk_iso_compliance.mail_activity_type_tk_iso_acknowledge"])
        self.ack_ids.filtered(lambda ack: ack.state == "pending").sudo().unlink()

    _iso_on_enter_obsolete = _iso_on_enter_superseded

    def _iso_create_acks(self):
        # who already has one, read from the database: the cached ack list can be out of date here
        done = self.env["tk.iso.document.ack"].sudo().search([("version_id", "=", self.id)]).user_id
        users = self.document_id._audience_users() - done
        acks = self.env["tk.iso.document.ack"].sudo().create([
            {"version_id": self.id, "user_id": user.id} for user in users])
        for ack in acks:
            self.activity_schedule("tk_iso_compliance.mail_activity_type_tk_iso_acknowledge", user_id=ack.user_id.id,
                                   summary=_("Read %(document)s", document=self.display_name))
        return acks

    # ------------------------------------------------------------------
    # Approval steps
    # ------------------------------------------------------------------
    def _iso_approvable_lines(self, user):
        """Lines ``user`` may approve now: as the approver, a member of the group, or a delegate. Never the author."""
        self.ensure_one()
        if self.state != "approval" or user == self.author_id:
            return self.env["tk.iso.document.approval"]
        delegators = self.env["tk.iso.delegation"]._delegators_of(user)
        return self.approval_ids.filtered(lambda line: line.state == "pending" and line.is_active
                                          and user not in line.approved_by_ids and (
            line.user_id == user or line.user_id in delegators
            or (line.group_id and user in line.group_id.sudo().all_user_ids)))

    def _iso_notify_approvers(self):
        for line in self.approval_ids.filtered("is_active"):
            users = line.user_id or line.group_id.sudo().all_user_ids.filtered(lambda u: not u.share)[:20]
            for user in users - self.author_id:
                if not self.activity_ids.filtered(lambda activity: activity.user_id == user and activity.activity_type_id
                                                  == self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_approve")):
                    self.activity_schedule("tk_iso_compliance.mail_activity_type_tk_iso_approve", user_id=user.id,
                                           summary=_("Approve %(version)s: %(step)s", version=self.display_name,
                                                     step=line.name))

    def _iso_after_sign(self, meaning_code, target_state, reason):
        """An "approved" signature without a target status is one approval step."""
        if meaning_code != "approved" or target_state or self.state != "approval":
            return super()._iso_after_sign(meaning_code, target_state, reason)
        line = self._iso_approvable_lines(self.env.user)[:1]
        if not line:
            raise UserError(_("You have no approval step to sign on %(version)s.", version=self.display_name))
        # the signature just made in the Sign window; none when Settings does not ask for one
        signature = self.env["tk.iso.signature"].sudo().search(
            [("res_model", "=", self._name), ("res_id", "=", self.id), ("user_id", "=", self.env.uid)],
            order="id desc", limit=1) if self._iso_signature_required("approved") else self.env["tk.iso.signature"]
        values = {"approved_by_ids": [fields.Command.link(self.env.uid)]}
        if signature:
            values["signature_ids"] = [fields.Command.link(signature.id)]
        line.sudo().write(values)
       
        # the approver's right is the step checked above, not write access to versions: an approver may be a reader
        # (top management approving the quality manual); the trail still names them, sudo keeps the user
        version = self.sudo()
        version.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_approve"], user_id=self.env.uid,
                                  feedback=_("Approved: %(reason)s", reason=reason))
        if not version.approval_ids.filtered(lambda approval: approval.state == "pending"):
            version._iso_move("approved", reason=reason)
            for activity in version.activity_ids.filtered(lambda activity: activity.activity_type_id == self.env.ref(
                    "tk_iso_compliance.mail_activity_type_tk_iso_approve")):
                activity.unlink()
        else:
            version._iso_notify_approvers()
        return True

    # ------------------------------------------------------------------
    # Buttons
    # ------------------------------------------------------------------
    def action_submit_review(self):
        return self._iso_action_move("review")

    def action_review_ok(self):
        return self._iso_action_move("approval")

    def action_back_to_draft(self):
        return self._iso_action_move("draft")

    def action_approve(self):
        self.ensure_one()
        if not self._iso_approvable_lines(self.env.user):
            raise UserError(_("You have no approval step to sign on %(version)s.", version=self.display_name))
        return self._iso_sign_wizard_action("approved")

    def action_make_effective(self):
        return self._iso_action_move("effective")

    def action_obsolete(self):
        return self._iso_action_move("obsolete")

    def action_acknowledge(self):
        """The current user confirms they read this version."""
        self.ensure_one()
        acks = self.ack_ids.filtered(lambda ack: ack.user_id == self.env.user and ack.state == "pending")
        if not acks:
            raise UserError(_("You have nothing to confirm on %(version)s.", version=self.display_name))
        acks.sudo().write({"state": "done", "acked_on": fields.Datetime.now()})
        self.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_acknowledge"], user_id=self.env.uid)
        return True

    def action_compare(self):
        self.ensure_one()
        previous = self.document_id.version_ids.filtered(lambda version: version.revision < self.revision)[:1]
        return {
            "type": "ir.actions.act_window",
            "name": _("Compare Versions"),
            "res_model": "tk.iso.document.compare.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_new_version_id": self.id, "default_old_version_id": previous.id},
        }

    def action_print(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_document_print").report_action(self)

    @api.model
    def _cron_effective_versions(self):
        """Hourly: approved versions whose effective date has come in their company's time zone (F10)."""
        candidates = self.sudo().search([("state", "=", "approved")])
        due = candidates.filtered(lambda version: version.effective_on <= version.document_id.company_id._tk_iso_today())
        for version in due:
            version._iso_move("effective", reason=_("Effective date reached"))
        return due


class TkIsoDocumentApproval(models.Model):
    """One approval step of one version: who may approve, who did (with their signatures)."""
    _name = "tk.iso.document.approval"
    _description = "Document Approval Step"
    _order = "version_id, sequence, id"

    version_id = fields.Many2one("tk.iso.document.version", string="Version", required=True, ondelete="cascade",
                                 index=True)
    company_id = fields.Many2one(related="version_id.company_id", store=True, index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Step", required=True)
    user_id = fields.Many2one("res.users", string="Approver")
    group_id = fields.Many2one("res.groups", string="Any Member Of")
    quorum = fields.Integer(string="Approvals Needed", default=1)
    sequential = fields.Boolean(string="Sequential")
    approved_by_ids = fields.Many2many("res.users", "tk_iso_document_approval_user_rel", "approval_id", "user_id",
                                       string="Approved By")
    signature_ids = fields.Many2many("tk.iso.signature", "tk_iso_document_approval_signature_rel", "approval_id",
                                     "signature_id", string="Signatures")
    state = fields.Selection([
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("cancelled", "Cancelled"),
    ], string="Status", compute="_compute_state", store=True, readonly=False, default="pending")
    is_active = fields.Boolean(string="Open Now", compute="_compute_is_active")

    @api.depends("approved_by_ids", "quorum")
    def _compute_state(self):
        for line in self:
            if line.state == "cancelled":
                continue
            line.state = "approved" if len(line.approved_by_ids) >= line.quorum else "pending"

    @api.depends("state", "sequence", "sequential", "version_id.approval_ids.state")
    def _compute_is_active(self):
        for line in self:
            earlier = line.version_id.approval_ids.filtered(
                lambda other: other.state == "pending" and other.sequence < line.sequence)
            line.is_active = line.state == "pending" and (not line.sequential or not earlier)


class TkIsoDocumentAck(models.Model):
    """A reader's confirmation that they read an effective version."""
    _name = "tk.iso.document.ack"
    _description = "Read Confirmation"
    _order = "state desc, id desc"

    version_id = fields.Many2one("tk.iso.document.version", string="Version", required=True, ondelete="cascade",
                                 index=True)
    document_id = fields.Many2one(related="version_id.document_id", store=True, index=True)
    company_id = fields.Many2one(related="version_id.company_id", store=True, index=True)
    user_id = fields.Many2one("res.users", string="Reader", required=True, index=True)
    state = fields.Selection([("pending", "To read"), ("done", "Read")], string="Status", default="pending",
                             required=True)
    acked_on = fields.Datetime(string="Confirmed On", readonly=True)

    _version_user_uniq = models.Constraint("unique(version_id, user_id)", "One confirmation per reader and version.")

    def action_open_version(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.document.version", "res_id": self.version_id.id,
                "view_mode": "form"}
