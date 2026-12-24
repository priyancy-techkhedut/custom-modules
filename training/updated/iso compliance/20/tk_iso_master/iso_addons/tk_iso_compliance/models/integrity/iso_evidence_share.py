# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import secrets
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ...tools.integrity import sha256_hex
from ...tools.permits import iso_actor


class TkIsoEvidenceShare(models.Model):
    """Read-only access for an external auditor: one standard's evidence over a period, through a secret link,
    until it expires or is revoked. The token is shown once and stored only as a hash; every view is logged in
    the trail with the visitor's IP address."""
    _name = "tk.iso.evidence.share"
    _description = "Evidence Share"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_audited_fields = ("company_standard_id", "date_from", "date_to", "partner_id", "email", "expires_at",
                           "active")

    name = fields.Char(string="Shared With", required=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard", required=True,
                                          check_company=True)
    date_from = fields.Date(string="From", required=True)
    date_to = fields.Date(string="To", required=True)
    partner_id = fields.Many2one("res.partner", string="Certification Body or Auditor")
    email = fields.Char(string="Email")
    expires_at = fields.Datetime(string="Expires", required=True,
                                 default=lambda self: fields.Datetime.now() + timedelta(days=14))
    token_hash = fields.Char(readonly=True, copy=False, groups="base.group_system")
    job_id = fields.Many2one("tk.iso.job", string="Evidence Pack", readonly=True)
    view_count = fields.Integer(string="Views", readonly=True)
    last_view_at = fields.Datetime(string="Last Viewed", readonly=True)
    status = fields.Selection([("active", "Active"), ("expired", "Expired"), ("revoked", "Revoked")],
                              string="Status", compute="_compute_status")
    active = fields.Boolean(default=True)

    @api.depends("active", "expires_at")
    def _compute_status(self):
        now = fields.Datetime.now()
        for share in self:
            share.status = "revoked" if not share.active else "expired" if share.expires_at < now else "active"

    def _tk_iso_issue_token(self):
        """A new secret link (any earlier link of this share stops working). Returned once, never stored."""
        self.ensure_one()
        token = secrets.token_urlsafe(32)
        self.sudo().token_hash = sha256_hex(token)
        return token

    def _tk_iso_url(self, token):
        return f"{self.get_base_url()}/iso/evidence/{token}"

    @api.model
    def _tk_iso_find(self, token):
        """The active, unexpired share for ``token``, or an empty recordset."""
        if not token or len(token) < 20:
            return self.browse()
        share = self.sudo().search([("token_hash", "=", sha256_hex(token))], limit=1)
        if not share or share.status != "active":
            return self.browse()
        return share

    def _tk_iso_log_view(self, what, ip=None):
        """Every view of shared evidence is an entry in the trail."""
        self.ensure_one()
        share = self.sudo()
        share.write({"view_count": share.view_count + 1, "last_view_at": fields.Datetime.now()})
        with iso_actor("share", str(share.id)):
            self.env["tk.iso.audit.log"].sudo()._append(share, "share_view", {"what": what, "ip": ip or ""})

    def _tk_iso_scope(self):
        self.ensure_one()
        return self.company_standard_id.sudo()._tk_iso_evidence_scope(self.date_from, self.date_to)

    def _tk_iso_in_scope(self, model, record_id):
        return any(record._name == model and record.id == record_id
                   for _clause, records in self._tk_iso_scope() for record in records)

    def action_revoke(self):
        self.write({"active": False})
        return True


class TkIsoEvidenceShareWizard(models.TransientModel):
    """Share evidence with an external auditor: creates the share, emails the link and shows it once."""
    _name = "tk.iso.evidence.share.wizard"
    _description = "Share Evidence"

    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard", required=True)
    date_from = fields.Date(string="From", required=True,
                            default=lambda self: fields.Date.context_today(self).replace(month=1, day=1))
    date_to = fields.Date(string="To", required=True, default=fields.Date.context_today)
    partner_id = fields.Many2one("res.partner", string="Certification Body or Auditor")
    email = fields.Char(string="Send the Link To")
    days = fields.Integer(string="Valid For (Days)", default=14)
    with_pack = fields.Boolean(string="Include an Evidence Pack", default=True)
    url = fields.Char(string="Link", readonly=True)
    share_id = fields.Many2one("tk.iso.evidence.share", readonly=True)

    @api.onchange("partner_id")
    def _onchange_partner(self):
        if self.partner_id.email:
            self.email = self.partner_id.email

    def action_share(self):
        self.ensure_one()
        if self.days < 1 or self.days > 90:
            raise UserError(_("A share is valid for 1 to 90 days."))
        share = self.env["tk.iso.evidence.share"].create({
            "name": self.partner_id.display_name or self.email or _("External auditor"),
            "company_id": self.company_standard_id.company_id.id, "company_standard_id": self.company_standard_id.id,
            "date_from": self.date_from, "date_to": self.date_to, "partner_id": self.partner_id.id,
            "email": self.email, "expires_at": fields.Datetime.now() + timedelta(days=self.days),
        })
        if self.with_pack:
            wizard = self.env["tk.iso.evidence.pack.wizard"].create({
                "company_standard_id": self.company_standard_id.id, "date_from": self.date_from,
                "date_to": self.date_to})
            share.job_id = self.env["tk.iso.job"].browse(wizard.action_generate()["res_id"])
        token = share._tk_iso_issue_token()
        url = share._tk_iso_url(token)
        if self.email:
            self.env["mail.mail"].sudo().create({
                "subject": _("Evidence for %(standard)s from %(company)s", standard=self.company_standard_id.display_name,
                             company=share.company_id.name),
                "email_to": self.email,
                "email_from": share.company_id.email_formatted or self.env.user.email_formatted,
                "body_html": _("<p>You can read the evidence for %(standard)s, %(start)s to %(end)s, until %(expiry)s:"
                               "</p><p><a href=\"%(url)s\">%(url)s</a></p><p>Every view is recorded.</p>",
                               standard=self.company_standard_id.display_name, start=self.date_from, end=self.date_to,
                               expiry=share.expires_at, url=url),
            })
        share.message_post(body=_("Link sent to %(to)s, valid until %(expiry)s.", to=self.email or _("nobody"),
                                  expiry=share.expires_at))
        self.write({"url": url, "share_id": share.id})
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id, "view_mode": "form",
                "target": "new", "name": _("Evidence Shared")}
