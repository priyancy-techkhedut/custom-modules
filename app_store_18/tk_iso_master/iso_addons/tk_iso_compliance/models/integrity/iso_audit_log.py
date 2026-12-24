# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from ...tools.integrity import canonical_json, install_append_only_guard, sha256_hex
from ...tools.permits import ACTOR_KINDS, current_actor, has_permit, iso_permit

ENTRY_KEYS = ("company_id", "at", "user_id", "actor_kind", "actor_ref", "res_model", "res_id", "event", "payload")

TRAIL_EVENTS = [
    ("create", "Created"),
    ("write", "Changed"),
    ("unlink", "Deleted"),
    ("transition", "Status change"),
    ("signature", "Signed"),
    ("signature_failed", "Failed signature"),
    ("settings", "Settings changed"),
    ("anchor", "Anchor exported"),
    ("verify", "Integrity verified"),
    ("maintenance", "Maintenance"),
    ("export", "Exported"),
    ("share_view", "Evidence share viewed"),
    ("group_change", "Group change"),
    ("deadline_missed", "Deadline missed"),
    ("recurrence", "Repeat detected"),
]


from ..mixins.iso_sql import create_indexes


class TkIsoAuditLog(models.Model):
    """One trail entry. Written by ``_append`` only, never changed, sealed later (F3, F4)."""
    _name = "tk.iso.audit.log"
    _description = "ISO Audit Trail Entry"
    _order = "id desc"
    _log_access = False

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="restrict")
    at = fields.Datetime(string="When", required=True, readonly=True, index=True)
    user_id = fields.Many2one("res.users", string="User", required=True, readonly=True, ondelete="restrict")
    actor_kind = fields.Selection(ACTOR_KINDS, string="Done By", required=True, readonly=True)
    actor_ref = fields.Char(string="Actor Reference", readonly=True)
    res_model = fields.Char(string="Model", required=True, readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", required=True, readonly=True)
    event = fields.Selection(TRAIL_EVENTS, string="Event", required=True, readonly=True, index=True)
    payload = fields.Text(string="Details", required=True, readonly=True)
    entry_hash = fields.Char(string="Entry Hash", required=True, readonly=True)
    seal_id = fields.Many2one("tk.iso.audit.seal", string="Seal", readonly=True, ondelete="restrict")
    kind_name = fields.Char(string="Kind of Record", compute="_compute_plain")
    details = fields.Text(string="What Happened", compute="_compute_plain")

    def init(self):
        create_indexes(self.env.cr, self._table, (("res_idx", "(res_model, res_id)", False), ("unsealed_idx", "(company_id, id) WHERE seal_id IS NULL", False),))
        install_append_only_guard(self.env.cr, self._table)

    @api.depends("res_model", "res_id", "event")
    def _compute_display_name(self):
        events = dict(self._fields["event"]._description_selection(self.env))
        for entry in self:
            record = self.env[entry.res_model].sudo().browse(entry.res_id).exists() \
                if entry.res_model in self.env else None
            name = record.display_name if record else f"{entry.kind_name} #{entry.res_id}"
            entry.display_name = f"{name} · {events.get(entry.event, entry.event)}"

    @api.depends("res_model", "payload")
    def _compute_plain(self):
        for entry in self:
            entry.kind_name = self.env["ir.model"]._get(entry.res_model).name or entry.res_model
            entry.details = "\n".join(entry._report_details(limit=50))

    def _report_details(self, limit=6):
        """The entry's details as plain lines for printing: field labels and values, never the stored keys."""
        self.ensure_one()
        try:
            body = json.loads(self.payload or "{}")
        except ValueError:
            return [self.payload]
        if not isinstance(body, dict):
            return [str(body)]
        fields_ = self.env[self.res_model]._fields if self.res_model in self.env else {}

        def label(key):
            field = fields_.get(key)
            return field._description_string(self.env) if field else key.replace("_", " ").capitalize()

        def show(key, value):
            field = fields_.get(key)
            if value is None or value is False or value == "" or value == []:
                return "—"
            if value is True:
                return _("Yes")
            if isinstance(value, list):
                if len(value) == 2 and isinstance(value[0], int) and isinstance(value[1], str):
                    return value[1]  # [id, name] of a linked record
                return _("1 item") if len(value) == 1 else _("%s items", len(value))
            if field and field.type == "selection":
                return dict(field._description_selection(self.env)).get(value, value)
            return str(value)

        hidden = lambda key: key in ("domain", "signature_id") or key.endswith("_hash")  # code, not words
        lines = []
        if "from" in body and "to" in body:
            state = next((name for name in ("state", "status", "stage") if name in fields_), "status")
            lines.append(f"{label(state)}: {show(state, body['from'])} → {show(state, body['to'])}")
            if body.get("reason"):
                lines.append(_("Reason: %s", body["reason"]))
        elif isinstance(body.get("values"), dict):
            lines = [f"{label(k)}: {show(k, v)}" for k, v in body["values"].items()
                     if not hidden(k) and v not in (False, None, "", [])]
        elif isinstance(body.get("changes"), dict):
            lines = [f"{label(k)}: {show(k, v[0])} → {show(k, v[-1])}" if isinstance(v, list) and len(v) == 2
                     else f"{label(k)}: {show(k, v)}" for k, v in body["changes"].items() if not hidden(k)]
        else:
            lines = [f"{label(k)}: {show(k, v)}" for k, v in body.items() if not hidden(k)]
        if len(lines) > limit:
            lines = lines[:limit] + [_("and %s more", len(lines) - limit)]
        return lines

    @api.model_create_multi
    def create(self, vals_list):
        if not has_permit("trail", self):
            raise AccessError(_("Audit trail entries are written by the system only."))
        return super().create(vals_list)

    def write(self, vals):
        # the sealer's single update; the DB trigger enforces the same rule
        if set(vals) == {"seal_id"} and has_permit("seal", self) and not self.filtered("seal_id"):
            return super().write(vals)
        raise UserError(_("Audit trail entries cannot be changed."))

    def unlink(self):
        raise UserError(_("Audit trail entries cannot be deleted."))

    @api.model
    def _entry_hash(self, entry):
        values = {key: entry[key] for key in ENTRY_KEYS}
        values["actor_ref"] = values["actor_ref"] or ""
        return sha256_hex(canonical_json(values))

    @api.model
    def _append(self, records, event, payload=None, payloads=None):
        """Insert one hashed entry per record. No lock and no shared row: writers never wait (F4).

        payloads: {record id: dict} for per-record details, else ``payload`` for all records.
        """
        if not records:
            return self.browse()
        actor_kind, actor_ref = current_actor(self.env)
        at = fields.Datetime.to_string(fields.Datetime.now())
        vals_list = []
        for record in records:
            if record._name == "res.company":
                company = record
            elif "company_id" in record._fields and record.company_id:
                company = record.company_id
            else:
                company = self.env.company
            body = payloads.get(record.id, {}) if payloads is not None else (payload or {})
            entry = {
                "company_id": company.id,
                "at": at,
                "user_id": self.env.uid,
                "actor_kind": actor_kind,
                "actor_ref": actor_ref,
                "res_model": record._name,
                "res_id": record.id,
                "event": event,
                "payload": canonical_json(body),
            }
            entry["entry_hash"] = self._entry_hash(entry)
            vals_list.append(entry)
        with iso_permit("trail", self.browse()):
            return self.sudo().create(vals_list)
