# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ...tools.permits import has_permit


class TkIsoLockMixin(models.AbstractModel):
    """Records in ``_iso_locked_states`` refuse edits and deletion; only a signed reopen lifts the lock."""
    _name = "tk.iso.lock.mixin"
    _description = "ISO Record Lock"

    _iso_locked_states = ()
    # the status a reopen moves to; never the first status
    _iso_reopen_state = None
    # fields that stay writable on a locked record (for example evidence attachments)
    _iso_lock_writable_fields = ()

    is_locked = fields.Boolean(string="Locked", compute="_compute_is_locked")

    # the concrete model owns ``state``; the mixin cannot name it statically
    @api.depends(lambda self: ["state"] if "state" in self._fields else [])
    def _compute_is_locked(self):
        for record in self:
            record.is_locked = record.state in record._iso_locked_states

    def _iso_lock_field_writable(self, field_name):
        # linking a record to the clauses it evidences does not change the record (audit preparation)
        return (field_name.startswith(("message_", "activity_", "website_message"))
                or field_name == "clause_ids"
                or field_name in self._iso_lock_writable_fields)

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """Forms show a locked record read-only, instead of refusing the edit only when it is saved."""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type != "form":
            return arch, view
        for node in arch.iter("field"):
            name = node.get("name")
            field = self._fields.get(name)
            if (not field or self._iso_lock_field_writable(name) or name in ("state", "is_locked")
                    or any(parent.tag == "field" for parent in node.iterancestors())):
                continue            # a sub-view follows its x2many field, which is made read-only itself
            readonly = node.get("readonly")
            if readonly in ("1", "True") or (readonly is None and field.readonly):
                continue
            node.set("readonly", f"({readonly}) or is_locked" if readonly not in (None, "0", "False") else "is_locked")
        return arch, view

    def write(self, vals):
        locked = self.filtered("is_locked")
        if locked and not has_permit("reopen", locked):
            allowed = {"state", "state_date"} if has_permit("transition", locked) else set()
            if has_permit("dispose", locked):
                allowed.add("active")          # archiving past retention (two signed approvals)
            blocked = sorted(name for name in vals if name not in allowed and not self._iso_lock_field_writable(name))
            if blocked:
                raise UserError(_("%(record)s is locked. Reopen it to change: %(fields)s",
                                  record=locked[0].display_name,
                                  fields=", ".join(self._fields[name].string for name in blocked)))
        return super().write(vals)

    def unlink(self):
        if self.filtered("is_locked") and not has_permit("dispose", self):
            raise UserError(_("Locked records cannot be deleted."))
        return super().unlink()

    def action_iso_reopen(self):
        self.ensure_one()
        if not self.is_locked or not self._iso_reopen_state:
            raise UserError(_("Only locked records can be reopened."))
        return self._iso_sign_wizard_action("reopened", self._iso_reopen_state)
