# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, models

from ...tools.integrity import trail_value

# never field history: status changes have their own "transition" events
UNAUDITED_FIELDS = frozenset({
    "id", "state", "state_date", "create_date", "create_uid", "write_date", "write_uid", "display_name",
})


class TkIsoAuditedMixin(models.AbstractModel):
    """Field-level history in the trail: create, change (old → new) and delete events."""
    _name = "tk.iso.audited.mixin"
    _description = "ISO Audited Fields"

    # fields recorded with the "standard" profile
    _iso_audited_fields = ()

    def _iso_audited_field_names(self):
        profile = self.env.company.tk_iso_audit_profile or "standard"
        if profile == "minimal":
            names = []
        elif profile == "regulated":
            names = [name for name, field in self._fields.items()
                     if field.store and field.type != "one2many"
                     and not name.startswith(("message_", "activity_", "website_message"))]
        else:
            names = list(self._iso_audited_fields)
        return [name for name in names if name not in UNAUDITED_FIELDS]

    def _iso_trail_values(self, names):
        """The trail records every audited value, also those the acting user may not read (cost, reporter)."""
        self.ensure_one()
        record = self.sudo()
        return {name: trail_value(self._fields[name], record[name]) for name in names}

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        names = records._iso_audited_field_names()
        records.env["tk.iso.audit.log"]._append(
            records, "create", payloads={record.id: {"values": record._iso_trail_values(names)} for record in records})
        return records

    def write(self, vals):
        names = [name for name in self._iso_audited_field_names() if name in vals]
        if not names:
            return super().write(vals)
        before = {record.id: record._iso_trail_values(names) for record in self}
        result = super().write(vals)
        payloads = {}
        for record in self:
            after = record._iso_trail_values(names)
            changes = {name: [before[record.id][name], after[name]]
                       for name in names if before[record.id][name] != after[name]}
            if changes:
                payloads[record.id] = {"changes": changes}
        if payloads:
            self.env["tk.iso.audit.log"]._append(self.browse(list(payloads)), "write", payloads=payloads)
        return result

    def unlink(self):
        names = self._iso_audited_field_names()
        self.env["tk.iso.audit.log"]._append(self, "unlink", payloads={
            record.id: {"name": record.display_name, "values": record._iso_trail_values(names)} for record in self
        })
        return super().unlink()
