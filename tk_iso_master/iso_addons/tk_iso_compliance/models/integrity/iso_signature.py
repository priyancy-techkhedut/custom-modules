# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from ...tools.integrity import install_append_only_guard
from ...tools.permits import has_permit


from ..mixins.iso_sql import create_indexes


class TkIsoSignatureMeaning(models.Model):
    _name = "tk.iso.signature.meaning"
    _description = "Signature Meaning"
    _order = "sequence, id"

    name = fields.Char(string="Meaning", required=True, translate=True)
    code = fields.Char(string="Code", required=True)
    sequence = fields.Integer(string="Sequence", default=10)

    _sql_constraints = [
        ("code_uniq", "unique(code)", "Each meaning code exists once."),
    ]


class TkIsoSignature(models.Model):
    """An electronic signature: who, when (UTC), what it means, why, and the hash of what was signed."""
    _name = "tk.iso.signature"
    _description = "Electronic Signature"
    _order = "signed_at desc, id desc"
    _log_access = False

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="restrict")
    res_model = fields.Char(string="Model", required=True, readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", required=True, readonly=True)
    res_name = fields.Char(string="Record", readonly=True)
    user_id = fields.Many2one("res.users", string="Signed By", required=True, readonly=True, ondelete="restrict")
    meaning_id = fields.Many2one("tk.iso.signature.meaning", string="Meaning", required=True, readonly=True,
                                 ondelete="restrict")
    reason = fields.Text(string="Reason", required=True, readonly=True)
    method = fields.Selection([
        ("password", "Login and password"),
        ("password_totp", "Login, password and authenticator code"),
        ("sign_qes", "Qualified electronic signature"),
        ("odoo_sign", "Odoo Sign"),                      # used by the Sign add-on; kept here: signatures stay
        ("demo", "Demo data (no identity check)"),
    ], string="Method", required=True, readonly=True)
    signed_at = fields.Datetime(string="Signed At", required=True, readonly=True)
    signed_fields = fields.Char(string="Signed Fields", readonly=True)
    signed_fields_text = fields.Char(string="What Was Signed", compute="_compute_signed_fields_text")
    payload_hash = fields.Char(string="Content Hash", required=True, readonly=True)
    is_valid = fields.Boolean(string="Still Valid", compute="_compute_is_valid",
                              help="False when the signed values changed after signing.")

    def init(self):
        create_indexes(self.env.cr, self._table, (("res_idx", "(res_model, res_id)", False),))
        install_append_only_guard(self.env.cr, self._table)

    @api.depends("res_name", "meaning_id", "user_id")
    def _compute_display_name(self):
        for signature in self:
            signature.display_name = f"{signature.res_name} · {signature.meaning_id.name} · {signature.user_id.name}"

    def _compute_is_valid(self):
        for signature in self:
            record = self.env[signature.res_model].sudo().browse(signature.res_id).exists() \
                if signature.res_model in self.env else None
            signature.is_valid = bool(record) and (
                record._iso_signature_payload_hash(signature._signed_field_names()) == signature.payload_hash)

    def _compute_signed_fields_text(self):
        for signature in self:
            model = self.env[signature.res_model] if signature.res_model in self.env else None
            signature.signed_fields_text = ", ".join(
                model._fields[name]._description_string(self.env) if model is not None and name in model._fields
                else name for name in signature._signed_field_names())

    def _signed_field_names(self):
        self.ensure_one()
        return [name for name in (self.signed_fields or "").split(",") if name]

    @api.model_create_multi
    def create(self, vals_list):
        if not has_permit("sign", self):
            raise AccessError(_("Signatures are created by the signature wizard only."))
        return super().create(vals_list)

    def write(self, vals):
        raise UserError(_("Signatures cannot be changed."))

    def unlink(self):
        raise UserError(_("Signatures cannot be deleted."))


class TkIsoSignatureAttempt(models.Model):
    """Every signing attempt, kept for the lockout rule and for review."""
    _name = "tk.iso.signature.attempt"
    _description = "Signature Attempt"
    _order = "at desc, id desc"
    _log_access = False

    user_id = fields.Many2one("res.users", string="User", required=True, readonly=True, index=True,
                              ondelete="restrict")
    at = fields.Datetime(string="When", required=True, readonly=True)
    success = fields.Boolean(string="Succeeded", readonly=True)
    ip = fields.Char(string="IP Address", readonly=True)
    res_model = fields.Char(string="Model", readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        if not has_permit("sign", self):
            raise AccessError(_("Signature attempts are recorded by the signature wizard only."))
        return super().create(vals_list)

    def write(self, vals):
        raise UserError(_("Signature attempts cannot be changed."))

    def unlink(self):
        raise UserError(_("Signature attempts cannot be deleted."))
