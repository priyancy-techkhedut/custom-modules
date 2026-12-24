# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessDenied, UserError
from odoo.http import request

from ..tools.permits import iso_permit
from ..tools.integrity import trail_value

REOPEN = "reopened"


class TkIsoSignWizard(models.TransientModel):
    """Signs a record (21 CFR 11.200: login and password every time, design fix F7).

    The login, password and code are never stored: the Sign button passes them in its context,
    as Odoo's own identity check does. A failed attempt is recorded and the wizard shown again,
    so the attempt is committed and counts towards the lockout.
    """
    _name = "tk.iso.sign.wizard"
    _description = "Sign Record"

    res_model = fields.Char(string="Model", required=True, readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", required=True, readonly=True)
    meaning_code = fields.Char(string="Meaning Code", required=True, readonly=True)
    target_state = fields.Char(string="Moves To", readonly=True)
    reason = fields.Text(string="Reason")
    error_message = fields.Char(string="Error", readonly=True)
    meaning_id = fields.Many2one("tk.iso.signature.meaning", string="Meaning", compute="_compute_display_values")
    record_name = fields.Char(string="Record", compute="_compute_display_values")
    target_state_label = fields.Char(string="New Status", compute="_compute_display_values")
    signed_values = fields.Text(string="You Sign These Values", compute="_compute_display_values")
    totp_required = fields.Boolean(compute="_compute_display_values")
    # Settings > Signature Required For: a step whose meaning is not ticked is confirmed with a reason only
    signature_needed = fields.Boolean(compute="_compute_display_values")
    login = fields.Char(string="Login", store=False)
    password = fields.Char(string="Password",   store=False)
    totp_code = fields.Char(string="Authenticator Code", store=False)

    @api.depends("res_model", "res_id", "meaning_code", "target_state")
    def _compute_display_values(self):
        for wizard in self:
            record = wizard._record(check=False)
            wizard.meaning_id = self.env["tk.iso.signature.meaning"].search(
                [("code", "=", wizard.meaning_code)], limit=1)
            wizard.record_name = record.display_name if record else False
            wizard.target_state_label = record._iso_state_label(wizard.target_state) \
                if record and wizard.target_state and hasattr(record, "_iso_state_label") else False
            wizard.signed_values = "\n".join(
                f"{record._fields[name].string}: {record._iso_plain_value(name)}"
                for name in (record._iso_signed_fields if record else ()))
            wizard.signature_needed = bool(record) and record._iso_signature_required(wizard.meaning_code)
            wizard.totp_required = wizard.signature_needed and wizard._totp_required(record)

    def _record(self, check=True):
        self.ensure_one()
        if not self.res_model or self.res_model not in self.env:
            if check:
                raise UserError(_("The record to sign no longer exists."))
            return None
        record = self.env[self.res_model].browse(self.res_id).exists()
        if check:
            if not record:
                raise UserError(_("The record to sign no longer exists."))
            record.check_access("read")
        return record

    def _totp_required(self, record):
        company = record._iso_signature_company()
        return (bool(getattr(self.env.user, "totp_enabled", False)) or company.tk_iso_signer_totp
                or company.tk_iso_audit_profile == "regulated")       # Q6: regulated always asks for a code

    def _check_request(self, record):
        """The meaning must be the one the step requires; nothing here trusts the context."""
        if self.meaning_code == REOPEN:
            if not self.target_state or self.target_state != record._iso_reopen_state or not record.is_locked:
                raise UserError(_("This record cannot be reopened."))
            group = record._iso_signature_company().tk_iso_reopen_group_id
            if not group or group not in self.env.user.all_group_ids:
                raise UserError(_("You are not allowed to reopen records."))
        elif self.target_state:
            if record._iso_sign_meaning(self.target_state) != self.meaning_code:
                raise UserError(_("This signature does not match the requested step."))
        if not self.meaning_id:
            raise UserError(_("Unknown signature meaning."))
        if not (self.reason or "").strip():
            raise UserError(_("Give the reason for your signature."))
        if record._iso_signature_required(self.meaning_code) and self._totp_required(record) \
                and not getattr(self.env.user, "totp_enabled", False):
            raise UserError(_("Set up two-factor authentication on your account before signing."))

    def _check_identity(self, record):
        """Returns the signature method, or False when the login, password or code is wrong."""
        user = self.env.user
        login = (self.env.context.get("login") or "").strip()
        password = self.env.context.get("password") or ""
        if not login or login != user.login or not password:
            return False
        try:
            user._check_credentials({"login": login, "password": password, "type": "password"}, {"interactive": True})
        except AccessDenied:
            return False
        if not self._totp_required(record):
            return "password"
        try:
            user._check_credentials({"type": "totp", "token": self.env.context.get("totp_code") or ""},
                                    {"interactive": True})
        except AccessDenied:
            return False
        return "password_totp"

    def _is_locked_out(self, company):
        Attempt = self.env["tk.iso.signature.attempt"].sudo()
        user = self.env.user
        domain = [("user_id", "=", user.id), ("success", "=", False),
                  ("at", ">=", fields.Datetime.now() - timedelta(minutes=company.tk_iso_lockout_minutes or 15))]
        last_success = Attempt.search([("user_id", "=", user.id), ("success", "=", True)],
                                      order="id desc", limit=1)
        if last_success:
            domain.append(("id", ">", last_success.id))
        return Attempt.search_count(domain) >= (company.tk_iso_lockout_attempts or 3)

    def _record_attempt(self, record, success):
        Attempt = self.env["tk.iso.signature.attempt"]
        with iso_permit("sign", Attempt.browse()):
            Attempt.sudo().create({
                "user_id": self.env.user.id,
                "at": fields.Datetime.now(),
                "success": success,
                "ip": request.httprequest.remote_addr if request else False,
                "res_model": record._name,
                "res_id": record.id,
            })

    def _notify_lockout(self, record, company):
        partner = self.env.user.partner_id.sudo()
        for admin in company._tk_iso_admins():
            partner.activity_schedule(
                "mail.mail_activity_data_todo", user_id=admin.id,
                summary=_("Signing locked for %(user)s", user=self.env.user.name),
                note=_("Too many failed signatures in a row, last on %(record)s.", record=record.display_name))

    def _create_signature(self, record, method):
        Signature = self.env["tk.iso.signature"]
        names = list(record._iso_signed_fields)
        payload_hash = record._iso_signature_payload_hash(names)
        with iso_permit("sign", Signature.browse()):
            signature = Signature.sudo().create({
                "company_id": record._iso_signature_company().id,
                "res_model": record._name,
                "res_id": record.id,
                "res_name": record.display_name,
                "user_id": self.env.user.id,
                "meaning_id": self.meaning_id.id,
                "reason": self.reason.strip(),
                "method": method,
                "signed_at": fields.Datetime.now(),
                "signed_fields": ",".join(names),
                "payload_hash": payload_hash,
            })
        self.env["tk.iso.audit.log"]._append(record, "signature", {
            "signature_id": signature.id, "meaning": self.meaning_code, "reason": signature.reason,
            "method": method, "payload_hash": payload_hash,
        })
        return signature

    def _show_again(self):
        return {
            "type": "ir.actions.act_window",
            "name": _("Sign"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    def action_sign(self):
        self.ensure_one()
        record = self._record()
        self._check_request(record)
        if not record._iso_signature_required(self.meaning_code):
            # not ticked in Settings: the step happens with its reason in the trail, without login or signature
            return self._run_step(record)
        company = record._iso_signature_company()
        if self._is_locked_out(company):
            raise UserError(_("Signing is blocked after too many failed attempts. Try again later or ask an administrator."))
        method = self._check_identity(record)
        if not method:
            self._record_attempt(record, success=False)
            self.env["tk.iso.audit.log"]._append(record, "signature_failed", {"meaning": self.meaning_code})
            if self._is_locked_out(company):
                self._notify_lockout(record, company)
            self.error_message = _("Wrong login, password or code. Nothing was signed.")
            return self._show_again()
        self._record_attempt(record, success=True)
        self._create_signature(record, method)
        return self._run_step(record)

    def _run_step(self, record):
        with iso_permit(("signed", self.meaning_code), record):
            if self.meaning_code == REOPEN:
                with iso_permit("reopen", record):
                    record._iso_after_sign(self.meaning_code, self.target_state, self.reason)
            else:
                record._iso_after_sign(self.meaning_code, self.target_state, self.reason)
        return {"type": "ir.actions.act_window_close"}
