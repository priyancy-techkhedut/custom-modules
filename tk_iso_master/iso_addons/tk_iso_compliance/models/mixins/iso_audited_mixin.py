# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from lxml.builder import E

from odoo import api, fields, models

from ...tools.integrity import trail_value

# never field history: status changes have their own "transition" events
UNAUDITED_FIELDS = frozenset({
    "id", "state", "state_date", "create_date", "create_uid", "write_date", "write_uid", "display_name",
})
# header buttons that change nothing on the record: shown to everyone who can open it
READ_ONLY_BUTTONS = ("action_print", "action_open", "action_download", "action_compare", "action_tk_iso_ai_")


def _or(condition, extra):
    return f"({condition}) or {extra}" if condition and condition not in ("0", "False", "false") else extra


class TkIsoAuditedMixin(models.AbstractModel):
    """Field-level history in the trail: create, change (old → new) and delete events."""
    _name = "tk.iso.audited.mixin"
    _description = "ISO Audited Fields"

    # fields recorded with the "standard" profile
    _iso_audited_fields = ()

    # whether the current user may change this record: their role and, for "own records" rights, the record itself
    iso_can_write = fields.Boolean(string="Can Be Changed", compute="_compute_iso_can_write")

    @api.depends_context("uid")
    def _compute_iso_can_write(self):
        access = self.env["ir.model.access"]
        for record in self:
            if isinstance(record.id, int):
                # a saved record: the right to change it, record rules included
                record.iso_can_write = record.has_access("write")
            else:
                # a new record: the model-level right to create; the record rules apply when it is saved
                record.iso_can_write = access.check(record._name, "create", False)

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """On a record the user may not change, the form shows no workflow buttons and only read-only fields, instead
        of buttons and fields that end in an access error. The arch is cached for every user: the user's rights come
        in through ``iso_can_write``, computed per record."""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == "form":
            for button in arch.xpath("//header/button[@type='object']"):
                if not button.get("name", "").startswith(READ_ONLY_BUTTONS):
                    button.set("invisible", _or(button.get("invisible"), "not iso_can_write"))
            for field in arch.xpath("//field[not(ancestor::field)]"):
                if field.get("readonly") not in ("1", "True", "true"):
                    field.set("readonly", _or(field.get("readonly"), "(id and not iso_can_write)"))
            (arch.find("sheet") if arch.find("sheet") is not None else arch).append(
                E.field(name="iso_can_write", invisible="1"))
        return arch, view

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
        record = self.sudo().with_context(bin_size=False)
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
