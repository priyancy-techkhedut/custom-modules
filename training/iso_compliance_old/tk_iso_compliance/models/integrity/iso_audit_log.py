# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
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


class TkIsoAuditLog(models.Model):
    """One trail entry. Written by ``_append`` only, never changed, sealed later (F3, F4)."""
    _name = "tk.iso.audit.log"
    _description = "ISO Audit Trail Entry"
    _order = "id desc"
    _log_access = False

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="restrict")
    at = fields.Datetime(string="When (UTC)", required=True, readonly=True, index=True)
    user_id = fields.Many2one("res.users", string="User", required=True, readonly=True, ondelete="restrict")
    actor_kind = fields.Selection(ACTOR_KINDS, string="Done By", required=True, readonly=True)
    actor_ref = fields.Char(string="Actor Reference", readonly=True)
    res_model = fields.Char(string="Model", required=True, readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", required=True, readonly=True)
    event = fields.Selection(TRAIL_EVENTS, string="Event", required=True, readonly=True, index=True)
    payload = fields.Text(string="Details", required=True, readonly=True)
    entry_hash = fields.Char(string="Entry Hash", required=True, readonly=True)
    seal_id = fields.Many2one("tk.iso.audit.seal", string="Seal", readonly=True, ondelete="restrict")

    _res_idx = models.Index("(res_model, res_id)")
    _unsealed_idx = models.Index("(company_id, id) WHERE seal_id IS NULL")

    def init(self):
        install_append_only_guard(self.env.cr, self._table)

    @api.depends("res_model", "res_id", "event")
    def _compute_display_name(self):
        events = dict(self._fields["event"]._description_selection(self.env))
        for entry in self:
            entry.display_name = f"{entry.res_model},{entry.res_id} · {events.get(entry.event, entry.event)}"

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
