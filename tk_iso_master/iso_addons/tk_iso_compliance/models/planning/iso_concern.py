# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import secrets
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ...tools.integrity import sha256_hex
from ...tools.permits import iso_actor

TRIAGE_SLA_HOURS = 48
PUBLIC_REPORTS_PER_HOUR = 30


class TkIsoConcern(models.Model):
    """Speak-up register (P0-6): quality, ethics, safety or environmental concerns, named or anonymous.

    The reporter's identity is a field only ISO administrators can read; the assigned investigator
    sees it through ``reporter_label``. Every report gets a follow-up code, shown once and stored
    only as a hash, so an anonymous reporter can read answers and reply without being identified.
    """
    _name = "tk.iso.concern"
    _description = "Concern"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_initial_state = "received"
    _iso_transitions = {
        "received": ("triage",),
        "triage": ("investigating", "closed"),
        "investigating": ("resolved",),
        "resolved": ("closed", "investigating"),
    }
    _iso_locked_states = ("closed",)
    _iso_reopen_state = "investigating"
    _iso_lock_writable_fields = ("reporter_feedback_on",)
    _iso_audited_fields = ("category", "triage_level", "assignee_id", "outcome", "process_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    category = fields.Selection([
        ("quality", "Quality"),
        ("ethics", "Ethics and integrity"),
        ("safety", "Health and safety"),
        ("environment", "Environment"),
        ("other", "Other"),
    ], string="Category", required=True, default="quality", tracking=True)
    channel = fields.Selection([("internal", "Internal form"), ("speak_up", "Speak-up page")], string="Channel",
                               required=True, default="internal", readonly=True)
    anonymous = fields.Boolean(string="Anonymous", readonly=True)
    reporter_user_id = fields.Many2one("res.users", string="Reporter", readonly=True, ondelete="set null",
                                       groups="tk_iso_compliance.group_iso_admin")
    reporter_label = fields.Char(string="Reported By", compute="_compute_reporter_label")
    description = fields.Text(string="What Happened", required=True)
    follow_up_hash = fields.Char(readonly=True, copy=False, groups="base.group_system")
    triage_level = fields.Selection([
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ], string="Severity", tracking=True)
    assignee_id = fields.Many2one("res.users", string="Investigator", domain="[('share', '=', False)]",
                                  tracking=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    outcome = fields.Text(string="Outcome")
    dialogue_ids = fields.One2many("tk.iso.concern.dialogue", "concern_id", string="Dialogue with Reporter")
    reporter_feedback_on = fields.Datetime(string="Feedback Given On", readonly=True)
    nc_ids = fields.One2many("tk.iso.nonconformity", "concern_id", string="Nonconformities")
    triage_escalated = fields.Boolean(readonly=True, copy=False)
    state = fields.Selection([
        ("received", "Received"),
        ("triage", "Triage"),
        ("investigating", "Investigating"),
        ("resolved", "Resolved"),
        ("closed", "Closed"),
    ], string="Status", required=True, readonly=True, copy=False, default="received", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.concern") or "/"
        return super().create(vals_list)

    @api.depends("anonymous", "assignee_id")
    @api.depends_context("uid")
    def _compute_reporter_label(self):
        is_admin = self.env.user.has_group("tk_iso_compliance.group_iso_admin")
        for concern in self:
            if concern.anonymous:
                concern.reporter_label = _("Anonymous")
            elif is_admin or concern.assignee_id == self.env.user:
                concern.reporter_label = concern.sudo().reporter_user_id.name or _("Unknown")
            else:
                concern.reporter_label = _("Hidden: only the investigator and ISO administrators see it")

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------
    @api.model
    def _tk_iso_report(self, company, category, description, reporter=None, channel="internal"):
        """Create a concern and return (concern, follow_up_code). The code is shown once and never stored.

        Anonymous reports are created as OdooBot: no user, IP, browser or email of the reporter is
        kept anywhere, including the trail and the record's create_uid.
        """
        description = (description or "").strip()
        if not description:
            raise ValidationError(_("Describe what happened."))
        code = secrets.token_urlsafe(32)
        author = self.env.ref("base.user_root")
        if channel == "speak_up":
            since = fields.Datetime.now() - timedelta(hours=1)
            if self.sudo().search_count([("channel", "=", "speak_up"), ("create_date", ">=", since)]) \
                    >= PUBLIC_REPORTS_PER_HOUR:
                raise ValidationError(_("Too many reports in the last hour. Please try again later."))
        Concern = self.with_user(author).sudo().with_company(company)
        with iso_actor("public" if channel == "speak_up" else "system", channel):
            concern = Concern.create({
                "company_id": company.id,
                "category": category if category in dict(self._fields["category"].selection) else "other",
                "channel": channel,
                "anonymous": not reporter,
                "reporter_user_id": reporter.id if reporter else False,
                "description": description,
                "follow_up_hash": sha256_hex(code),
            })
        concern.activity_schedule(
            "tk_iso_compliance.mail_activity_type_tk_iso_triage",
            summary=_("Triage concern %(name)s", name=concern.name),
            user_id=(company._tk_iso_concern_managers()[:1] or self.env.ref("base.user_admin")).id)
        return concern, code

    @api.model
    def _tk_iso_find_by_code(self, code):
        if not code or len(code) < 20:
            return self.browse()
        return self.sudo().search([("follow_up_hash", "=", sha256_hex(code.strip()))], limit=1)

    def _tk_iso_reporter_reply(self, body):
        """A reply from the reporter, through the follow-up page."""
        self.ensure_one()
        body = (body or "").strip()
        if body:
            self.env["tk.iso.concern.dialogue"].sudo().with_user(self.env.ref("base.user_root")).create(
                {"concern_id": self.id, "author": "reporter", "body": body})

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_guard_investigating(self):
        if not (self.triage_level and self.assignee_id):
            raise ValidationError(_("Set the severity and the investigator first."))

    def _iso_guard_resolved(self):
        if not (self.outcome or "").strip():
            raise ValidationError(_("Record the outcome of the investigation."))

    def _iso_guard_closed(self):
        if not self.reporter_feedback_on:
            raise ValidationError(_("Tell the reporter the outcome first (Reply to Reporter)."))

    def action_triage(self):
        return self._iso_action_move("triage")

    def action_investigate(self):
        return self._iso_action_move("investigating")

    def action_resolve(self):
        return self._iso_action_move("resolved")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_raise_ncr(self):
        """The concern revealed a nonconformity: record it as an NCR (the reporter is never copied to it)."""
        self.ensure_one()
        return self.env["tk.iso.nonconformity"]._tk_iso_raise("concern", self, {
            "title": _("From concern %(name)s", name=self.name), "description": self.description,
            "nc_type": "process" if self.category == "quality" else "system", "concern_id": self.id,
            "process_id": self.process_id.id, "owner_id": (self.assignee_id or self.env.user).id,
        })[1]

    def action_open_ncs(self):
        self.ensure_one()
        return self.env["tk.iso.nonconformity"]._tk_iso_action_for("concern_id", self)

    def action_reply(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Reply to Reporter"),
            "res_model": "tk.iso.concern.dialogue",
            "view_mode": "form",
            "target": "new",
            "context": {"default_concern_id": self.id, "default_author": "team"},
        }

    @api.model
    def _cron_triage_sla(self):
        """Hourly: escalate concerns not triaged within 48 hours to ISO managers, once."""
        limit = fields.Datetime.now() - timedelta(hours=TRIAGE_SLA_HOURS)
        late = self.sudo().search([("state", "=", "received"), ("create_date", "<=", limit),
                                   ("triage_escalated", "=", False)])
        for concern in late:
            for manager in concern.company_id._tk_iso_concern_managers():
                concern.activity_schedule(
                    "tk_iso_compliance.mail_activity_type_tk_iso_triage", user_id=manager.id,
                    summary=_("Concern %(name)s waits for triage for more than %(hours)s hours",
                              name=concern.name, hours=TRIAGE_SLA_HOURS))
        late.write({"triage_escalated": True})


class TkIsoConcernDialogue(models.Model):
    """A message between the investigators and the reporter, read on the follow-up page."""
    _name = "tk.iso.concern.dialogue"
    _description = "Concern Dialogue"
    _inherit = ["tk.iso.parent.access.mixin"]
    _order = "concern_id, id"
    _iso_parent_access = ("concern_id",)

    concern_id = fields.Many2one("tk.iso.concern", string="Concern", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="concern_id.company_id", store=True, index=True)
    author = fields.Selection([("reporter", "Reporter"), ("team", "Investigation team")], string="From",
                              required=True, default="team")
    body = fields.Text(string="Message", required=True)
    date = fields.Datetime(string="Date", default=fields.Datetime.now, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        messages = super().create(vals_list)
        for message in messages.filtered(lambda m: m.author == "team"):
            message.concern_id.sudo().reporter_feedback_on = message.date
        return messages
