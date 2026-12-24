# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkIsoScar(models.Model):
    """Supplier corrective action request: we ask, the supplier answers with containment, root cause and actions,
    we accept the answer (signed) or send it back, and close once the actions proved effective (signed).

    In Phase 3 the quality team records the answer it receives; the supplier portal (Phase 4) lets the
    supplier answer directly."""
    _name = "tk.iso.scar"
    _description = "Supplier Corrective Action Request"
    _inherit = ["mail.thread", "mail.activity.mixin", "portal.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.cost.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {
        "draft": ("sent", "cancelled"),
        "sent": ("responded", "cancelled"),
        "responded": ("accepted", "sent"),
        "accepted": ("closed",),
    }
    _iso_sign_on = {"accepted": "approved", "closed": "verified"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "accepted"
    _iso_audited_fields = ("partner_id", "problem", "requested_response_by", "supplier_containment",
                           "supplier_root_cause", "supplier_actions", "review_note", "verification_note",
                           "cost_waived")
    _iso_signed_fields = ("name", "partner_id", "problem", "supplier_containment", "supplier_root_cause",
                          "supplier_actions", "verification_note")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    partner_id = fields.Many2one("res.partner", string="Supplier", required=True, index=True, tracking=True)
    contact_id = fields.Many2one("res.partner", string="Contact", domain="[('parent_id', '=', partner_id)]",
                                 help="Who receives the request; the supplier itself when empty.")
    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", check_company=True,
                            index="btree_not_null")
    owner_id = fields.Many2one("res.users", string="Responsible", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    problem = fields.Text(string="Problem", required=True)
    requested_response_by = fields.Date(
        string="Answer Requested By", tracking=True,
        default=lambda self: fields.Date.context_today(self) + timedelta(
            days=self.env.company.tk_iso_scar_response_days or 14))
    sent_on = fields.Date(string="Sent On", readonly=True, copy=False)
    supplier_containment = fields.Text(string="Supplier Containment")
    supplier_root_cause = fields.Text(string="Supplier Root Cause")
    supplier_actions = fields.Text(string="Supplier Corrective Actions")
    rca_id = fields.Many2one("tk.iso.rca", string="Root Cause Analysis", check_company=True, index="btree_not_null")
    responded_on = fields.Date(string="Answered On", readonly=True, copy=False)
    review_note = fields.Text(string="Our Review", help="Why the answer is accepted, or what is missing.")
    verification_note = fields.Text(string="Effectiveness Verified",
                                    help="How we checked that the supplier's actions worked, e.g. the next 10 lots.")
    capa_ids = fields.One2many("tk.iso.capa", "scar_id", string="Our Actions")
    overdue = fields.Boolean(string="Overdue", compute="_compute_overdue", search="_search_overdue")
    chased = fields.Boolean(readonly=True, copy=False)
    state = fields.Selection([
        ("draft", "Draft"),
        ("sent", "Sent"),
        ("responded", "Answered"),
        ("accepted", "Accepted"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.scar") or "/"
        return super().create(vals_list)

    _iso_lock_writable_fields = ("access_token",)

    def _compute_access_url(self):
        super()._compute_access_url()
        for scar in self:
            scar.access_url = f"/my/iso/scars/{scar.id}"

    @api.depends("name", "partner_id")
    def _compute_display_name(self):
        for scar in self:
            scar.display_name = f"{scar.name} {scar.partner_id.name}" if scar.partner_id else scar.name

    @api.depends("state", "requested_response_by")
    def _compute_overdue(self):
        today = fields.Date.context_today(self)
        for scar in self:
            scar.overdue = scar.state == "sent" and bool(scar.requested_response_by) \
                and scar.requested_response_by < today

    def _search_overdue(self, operator, value):
        if operator != "=":
            return NotImplemented
        domain = [("state", "=", "sent"), ("requested_response_by", "<", fields.Date.context_today(self))]
        return domain if value else ["!", *domain]

    def _recipient(self):
        return self.contact_id or self.partner_id

    def _iso_guard_sent(self):
        if not self._recipient().email:
            raise ValidationError(_("%(partner)s has no email address.", partner=self._recipient().display_name))
        if not self.requested_response_by or self.requested_response_by < fields.Date.context_today(self):
            raise ValidationError(_("Set the date by which the supplier must answer."))

    def _iso_on_enter_sent(self):
        self.write({"sent_on": fields.Date.context_today(self), "chased": False})
        self.message_post_with_source("tk_iso_compliance.mail_template_tk_iso_scar_request", message_type="comment",
                                      subtype_xmlid="mail.mt_comment")

    def _iso_guard_responded(self):
        if not ((self.supplier_root_cause or "").strip() and (self.supplier_actions or "").strip()):
            raise ValidationError(_("Record the supplier's root cause and corrective actions."))

    def _iso_on_enter_responded(self):
        self.responded_on = fields.Date.context_today(self)
        self.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_scar"])

    def _iso_guard_closed(self):
        if not (self.verification_note or "").strip():
            raise ValidationError(_("Record how the effectiveness of the supplier's actions was verified."))

    def action_send(self):
        if self.state == "responded":
            # sending an answer back needs the reason the supplier will read
            if not (self.review_note or "").strip():
                raise ValidationError(_("Say what is missing in the answer before sending it back."))
        return self._iso_action_move("sent")

    def action_responded(self):
        return self._iso_action_move("responded")

    def action_accept(self):
        return self._iso_action_move("accepted")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    @api.model
    def _cron_overdue(self):
        """Daily: the responsible person gets an activity to chase a supplier whose answer is late, once."""
        late = self.sudo().search([("overdue", "=", True), ("chased", "=", False)])
        for scar in late:
            scar.activity_schedule("tk_iso_compliance.mail_activity_type_tk_iso_scar",
                                   user_id=(scar.owner_id or scar.create_uid).id,
                                   summary=_("%(supplier)s has not answered %(scar)s", supplier=scar.partner_id.name,
                                             scar=scar.name))
        late.write({"chased": True})
        return late
