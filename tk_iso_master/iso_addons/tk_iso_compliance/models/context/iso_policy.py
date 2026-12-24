# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models
from odoo.exceptions import ValidationError


class TkIsoPolicy(models.Model):
    """The quality, environmental, OH&S or integrated policy (clause 5.2): approved by a signature,
    then communicated. Phase 2 links it to its controlled document."""
    _name = "tk.iso.policy"
    _description = "Policy"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.review.mixin",
    ]
    _order = "kind, id desc"
    _check_company_auto = True

    _iso_transitions = {
        "draft": ("approved",),
        "approved": ("communicated", "superseded"),
        "communicated": ("superseded",),
    }
    _iso_sign_on = {"approved": "approved"}
    _iso_locked_states = ("approved", "communicated", "superseded")
    _iso_lock_writable_fields = ("communicated_on", "audience_note", "review_on", "document_id")
    _iso_audited_fields = ("name", "kind", "statement", "owner_id", "communicated_on", "audience_note")
    _iso_signed_fields = ("name", "kind", "statement")

    name = fields.Char(string="Policy", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("quality", "Quality"),
        ("environment", "Environmental"),
        ("ohs", "Occupational health and safety"),
        ("integrated", "Integrated"),
    ], string="Kind", required=True, default="quality", tracking=True)
    statement = fields.Html(string="Policy Statement", sanitize=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    communicated_on = fields.Date(string="Communicated On", tracking=True)
    audience_note = fields.Text(string="Communicated To",
                                help="Who received it and how: intranet, notice boards, supplier portal...")
    state = fields.Selection([
        ("draft", "Draft"),
        ("approved", "Approved"),
        ("communicated", "Communicated"),
        ("superseded", "Superseded"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    previous_id = fields.Many2one("tk.iso.policy", string="Previous Revision", readonly=True, copy=False,
                                  check_company=True)
    document_id = fields.Many2one("tk.iso.document", string="Controlled Document", check_company=True,
                                  help="The controlled document that publishes the policy.")
    active = fields.Boolean(default=True)

    def _iso_guard_approved(self):
        if not (self.statement and str(self.statement).strip()):
            raise ValidationError(_("Write the policy statement before approving it."))

    def _iso_guard_communicated(self):
        if not self.communicated_on or not (self.audience_note or "").strip():
            raise ValidationError(_("Record when and to whom the policy was communicated."))
        if self.document_id.state != "effective":
            raise ValidationError(_("Publish the policy as an effective controlled document first."))

    def _iso_on_enter_approved(self):
        """The approved revision replaces every earlier one of the same kind."""
        older = self.search([("company_id", "=", self.company_id.id), ("kind", "=", self.kind),
                             ("state", "in", ("approved", "communicated")), ("id", "!=", self.id)])
        older._iso_move("superseded", reason=_("Replaced by %(name)s", name=self.display_name))

    def action_new_revision(self):
        """Policies are never reopened: a change is a new draft revision."""
        self.ensure_one()
        revision = self.copy({"previous_id": self.id, "communicated_on": False, "audience_note": False})
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": revision.id, "view_mode": "form"}

    def action_approve(self):
        return self._iso_action_move("approved")

    def action_communicated(self):
        return self._iso_action_move("communicated")

    def action_supersede(self):
        return self._iso_action_move("superseded")
