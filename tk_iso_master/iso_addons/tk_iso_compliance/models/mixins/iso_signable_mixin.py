# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from collections import defaultdict

from odoo import _, fields, models
from odoo.tools import format_date, format_datetime, html2plaintext

from ...tools.integrity import canonical_json, sha256_hex, signature_value


class TkIsoSignableMixin(models.AbstractModel):
    """Electronic signatures bound to the values they cover; status turns Broken if those values change."""
    _name = "tk.iso.signable.mixin"
    _description = "ISO Signable"

    # fields whose values a signature covers
    _iso_signed_fields = ()

    signature_count = fields.Integer(string="Signatures", compute="_compute_signature_status")
    signature_status = fields.Selection([
        ("none", "Not signed"),
        ("valid", "Signature valid"),
        ("broken", "Signature broken"),
    ], string="Signature", compute="_compute_signature_status")

    def _iso_plain_value(self, name):
        """A signed field's value in words for the Sign window: names, labels and text, never ids or markup."""
        self.ensure_one()
        field, value = self._fields[name], self[name]
        if field.type in ("one2many", "many2many"):
            names = value.mapped("display_name")
            return ", ".join(names[:5]) + (_(" and %s more", len(names) - 5) if len(names) > 5 else "") or "—"
        if field.type == "many2one":
            return value.display_name or "—"
        if field.type == "html":
            return html2plaintext(value or "").strip() or "—"
        if field.type == "selection":
            return dict(field._description_selection(self.env)).get(value) or "—"
        if field.type == "boolean":
            return _("Yes") if value else _("No")
        if field.type in ("binary", "image"):
            return _("Attached") if value else "—"
        if field.type == "date" and value:
            return format_date(self.env, value)
        if field.type == "datetime" and value:
            return format_datetime(self.env, value)
        # 0 is a value (a target of zero defects), so only an empty field shows as a dash
        return "—" if value is False or value is None or value == "" else str(value)

    def _compute_signature_status(self):
        signatures = self.env["tk.iso.signature"].sudo().search(
            [("res_model", "=", self._name), ("res_id", "in", self.ids)], order="signed_at desc, id desc")
        by_record = defaultdict(list)
        for signature in signatures:
            by_record[signature.res_id].append(signature)
        for record in self:
            record_signatures = by_record.get(record.id, [])
            record.signature_count = len(record_signatures)
            if not record_signatures:
                record.signature_status = "none"
            else:
                latest = record_signatures[0]
                current = record._iso_signature_payload_hash(latest._signed_field_names())
                record.signature_status = "valid" if current == latest.payload_hash else "broken"

    def _iso_signature_payload_hash(self, field_names):
        self.ensure_one()
        record = self.with_context(bin_size=False)
        values = {name: signature_value(self._fields[name], record[name]) for name in field_names if name in self._fields}
        return sha256_hex(canonical_json({"model": self._name, "id": self.id, "values": values}))

    def _iso_signature_company(self):
        self.ensure_one()
        return self.company_id if "company_id" in self._fields and self.company_id else self.env.company

    def _iso_signature_required(self, meaning_code):
        self.ensure_one()
        # a company setting, read for any user who acts on the record (they may not read the company itself)
        return meaning_code in self._iso_signature_company().sudo().tk_iso_signature_meaning_ids.mapped("code")

    def _iso_sign_wizard_action(self, meaning_code, target_state=False):
        self.ensure_one()
        # Create the wizard here so the form opens on a saved record. An unsaved wizard is created on the
        # first click, which discards the non-stored login/password the Sign button passes in its context.
        wizard = self.env["tk.iso.sign.wizard"].create({
            "res_model": self._name,
            "res_id": self.id,
            "meaning_code": meaning_code,
            "target_state": target_state or False,
        })
        return {
            "type": "ir.actions.act_window",
            "name": _("Sign") if self._iso_signature_required(meaning_code) else _("Confirm"),
            "res_model": "tk.iso.sign.wizard",
            "res_id": wizard.id,
            "view_mode": "form",
            "target": "new",
        }
    # def _iso_sign_wizard_action(self, meaning_code, target_state=False):
    #     self.ensure_one()
    #     return {
    #         "type": "ir.actions.act_window",
    #         "name": _("Sign") if self._iso_signature_required(meaning_code) else _("Confirm"),
    #         "res_model": "tk.iso.sign.wizard",
    #         "view_mode": "form",
    #         "target": "new",
    #         "context": {
    #             "default_res_model": self._name,
    #             "default_res_id": self.id,
    #             "default_meaning_code": meaning_code,
    #             "default_target_state": target_state or False,
    #         },
    #     }

    def _iso_after_sign(self, meaning_code, target_state, reason):
        """Called by the sign wizard inside the ("signed", meaning) permit."""
        if target_state:
            self._iso_move(target_state, reason=reason)

    def action_iso_open_signatures(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Signatures"),
            "res_model": "tk.iso.signature",
            "view_mode": "list,form",
            "domain": [("res_model", "=", self._name), ("res_id", "=", self.id)],
        }
