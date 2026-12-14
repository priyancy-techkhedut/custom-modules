# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkIsoComplaint(models.Model):
    """A customer complaint: acknowledged within the deadline, investigated, answered, closed (signed).

    A late acknowledgment is never blocked, it is recorded: the trail gets one "deadline missed" event
    and the ISO managers an activity."""
    _name = "tk.iso.complaint"
    _description = "Customer Complaint"
    _inherit = ["mail.thread", "mail.activity.mixin", "portal.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.cost.mixin"]
    _order = "id desc"
    _check_company_auto = True
    _rec_names_search = ("name", "subject", "order_ref")

    _iso_initial_state = "new"
    _iso_transitions = {
        "new": ("acknowledged", "cancelled"),
        "acknowledged": ("investigating", "responded"),
        "investigating": ("responded",),
        "responded": ("closed", "investigating"),
    }
    _iso_sign_on = {"closed": "closed"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "investigating"
    _iso_lock_writable_fields = ("rating", "access_token")
    _iso_audited_fields = ("subject", "partner_id", "description", "severity", "justified", "owner_id", "response",
                           "customer_reaction", "nc_id", "cost_waived")
    _iso_signed_fields = ("name", "partner_id", "subject", "justified", "response", "customer_reaction", "nc_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    subject = fields.Char(string="Subject", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    partner_id = fields.Many2one("res.partner", string="Customer", required=True, tracking=True)
    channel = fields.Selection([
        ("email", "Email"),
        ("phone", "Phone"),
        ("visit", "Visit"),
        ("portal", "Portal"),
        ("other", "Other"),
    ], string="Received By", required=True, default="email")
    received_at = fields.Datetime(string="Received", required=True, default=fields.Datetime.now)
    description = fields.Text(string="Complaint", required=True)
    order_ref = fields.Char(string="Order Reference", help="The customer's order or our delivery reference.")
    item_ref = fields.Char(string="Item Reference")
    item_description = fields.Text(string="Item Description")
    severity = fields.Selection([("minor", "Minor"), ("major", "Major"), ("critical", "Critical")],
                                string="Severity", required=True, default="minor", tracking=True)
    owner_id = fields.Many2one("res.users", string="Handled By", domain="[('share', '=', False)]", tracking=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    ack_due_at = fields.Datetime(string="Acknowledge By", compute="_compute_ack_due", store=True, index=True)
    acknowledged_at = fields.Datetime(string="Acknowledged", readonly=True, copy=False)
    response_due_on = fields.Date(string="Answer By", compute="_compute_due", store=True, readonly=False)
    justified = fields.Boolean(string="Justified", tracking=True,
                               help="The complaint is founded: our product or service did not meet the requirement.")
    response = fields.Html(string="Answer to the Customer")
    responded_at = fields.Datetime(string="Answered", readonly=True, copy=False)
    customer_reaction = fields.Selection([
        ("accepted", "Accepted the answer"),
        ("not_accepted", "Did not accept the answer"),
        ("no_reply", "No reply"),
    ], string="Customer Reaction", tracking=True)
    rating = fields.Selection([("1", "Very unhappy"), ("2", "Unhappy"), ("3", "Neutral"), ("4", "Happy"),
                               ("5", "Very happy")], string="Satisfaction")
    deadline_missed = fields.Boolean(string="Acknowledged Late", readonly=True, copy=False)
    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", check_company=True,
                            index="btree_not_null")
    rca_id = fields.Many2one("tk.iso.rca", string="Root Cause Analysis", check_company=True, index="btree_not_null")
    capa_ids = fields.One2many("tk.iso.capa", "complaint_id", string="Actions")
    state = fields.Selection([
        ("new", "New"),
        ("acknowledged", "Acknowledged"),
        ("investigating", "Investigating"),
        ("responded", "Answered"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="new", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.complaint") or "/"
        return super().create(vals_list)

    def _compute_access_url(self):
        super()._compute_access_url()
        for complaint in self:
            complaint.access_url = f"/my/iso/complaints/{complaint.id}"

    @api.depends("name", "subject")
    def _compute_display_name(self):
        for complaint in self:
            complaint.display_name = f"{complaint.name} {complaint.subject}" if complaint.subject else complaint.name

    # two computes: the form sends the editable Answer By, and Odoo then skips every field of a shared compute
    @api.depends("received_at", "company_id.tk_iso_complaint_ack_hours")
    def _compute_ack_due(self):
        for complaint in self:
            received = complaint.received_at or fields.Datetime.now()
            complaint.ack_due_at = received + timedelta(hours=complaint.company_id.tk_iso_complaint_ack_hours or 24)

    @api.depends("received_at", "company_id.tk_iso_complaint_answer_days")
    def _compute_due(self):
        for complaint in self:
            received = complaint.received_at or fields.Datetime.now()
            company = complaint.company_id
            if not complaint.response_due_on:
                complaint.response_due_on = received.date() + timedelta(days=company.tk_iso_complaint_answer_days or 10)

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_on_enter_acknowledged(self):
        now = fields.Datetime.now()
        self.acknowledged_at = now
        if now > self.ack_due_at:
            self._tk_iso_deadline_missed()
        if self.partner_id.email:
            self.message_post_with_source("tk_iso_compliance.mail_template_tk_iso_complaint_ack",
                                          message_type="comment", subtype_xmlid="mail.mt_comment")

    def _iso_guard_investigating(self):
        if not self.owner_id:
            raise ValidationError(_("Choose who handles %(complaint)s.", complaint=self.display_name))

    def _iso_guard_responded(self):
        if not self.response or not self.response.striptags().strip():
            raise ValidationError(_("Write the answer to the customer."))

    def _iso_on_enter_responded(self):
        self.responded_at = fields.Datetime.now()
        if self.partner_id.email:
            self.message_post_with_source("tk_iso_compliance.mail_template_tk_iso_complaint_answer",
                                          message_type="comment", subtype_xmlid="mail.mt_comment")

    def _iso_guard_closed(self):
        if not self.customer_reaction:
            raise ValidationError(_("Record how the customer reacted to the answer."))
        if self.justified and not (self.nc_id or self.capa_ids):
            raise ValidationError(_("A justified complaint needs a nonconformity or an action."))
        if self.justified and not self._iso_costs_settled():
            raise ValidationError(_("Record the cost of this complaint, or tick \"No Costs to Record\"."))

    def _tk_iso_deadline_missed(self):
        """Record a late acknowledgment once: a trail event and an activity for the ISO managers."""
        for complaint in self.filtered(lambda complaint: not complaint.deadline_missed):
            complaint.sudo().deadline_missed = True
            self.env["tk.iso.audit.log"]._append(complaint, "deadline_missed", {
                "deadline": fields.Datetime.to_string(complaint.ack_due_at), "kind": "acknowledgment"})
            for manager in complaint.company_id._tk_iso_concern_managers()[:3]:
                complaint.activity_schedule(
                    "tk_iso_compliance.mail_activity_type_tk_iso_complaint", user_id=manager.id,
                    summary=_("Complaint %(name)s was not acknowledged in time", name=complaint.name))

    def action_acknowledge(self):
        return self._iso_action_move("acknowledged")

    def action_investigate(self):
        return self._iso_action_move("investigating")

    def action_respond(self):
        return self._iso_action_move("responded")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_raise_ncr(self):
        self.ensure_one()
        if self.nc_id:
            return {"type": "ir.actions.act_window", "res_model": self.nc_id._name, "res_id": self.nc_id.id,
                    "view_mode": "form"}
        nc, action = self.env["tk.iso.nonconformity"]._tk_iso_raise("complaint", self, {
            "title": self.subject, "description": self.description, "partner_id": self.partner_id.id,
            "item_ref": self.item_ref, "item_description": self.item_description, "complaint_id": self.id,
            "process_id": self.process_id.id, "owner_id": (self.owner_id or self.env.user).id,
            "severity": self.severity, "nc_type": "product",
        })
        self.write({"nc_id": nc.id, "justified": True})
        return action

    @api.model
    def _cron_deadlines(self):
        """Hourly: complaints still not acknowledged after the deadline are recorded as late, once."""
        late = self.sudo().search([("state", "=", "new"), ("ack_due_at", "<", fields.Datetime.now()),
                                   ("deadline_missed", "=", False)])
        late._tk_iso_deadline_missed()
        return late
