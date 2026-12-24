# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json

from odoo import _, fields, models
from odoo.exceptions import UserError

from ...tools.permits import iso_permit


class TkIsoSettingsChange(models.Model):
    """A change that weakens an integrity control (a signature no longer required, a lower field history, a wider
    KPI allowlist...). It waits here until an ISO administrator signs it; only then is it applied to the company."""
    _name = "tk.iso.settings.change"
    _description = "Signed Settings Change"
    _inherit = ["tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin", "tk.iso.signable.mixin"]
    _order = "id desc"

    _iso_initial_state = "pending"
    _iso_transitions = {"pending": ("applied", "cancelled")}
    _iso_sign_on = {"applied": "approved"}
    _iso_locked_states = ("applied", "cancelled")
    _iso_audited_fields = ("values_json", "description")
    _iso_signed_fields = ("company_id", "values_json")

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="cascade")
    description = fields.Text(string="Controls Weakened", required=True, readonly=True)
    values_json = fields.Text(string="Changed Settings", required=True, readonly=True)
    values_text = fields.Text(string="New Settings", compute="_compute_values_text")
    requested_by_id = fields.Many2one("res.users", string="Requested By", readonly=True,
                                      default=lambda self: self.env.user)
    state = fields.Selection([("pending", "Waiting for Signature"), ("applied", "Applied"),
                              ("cancelled", "Cancelled")], string="Status", required=True, readonly=True,
                             copy=False, default="pending")

    def _compute_values_text(self):
        for change in self:
            change.values_text = change._iso_plain_value("values_json")

    def _iso_plain_value(self, name):
        if name != "values_json":
            return super()._iso_plain_value(name)
        Company = self.env["res.company"]
        lines = []
        for key, value in json.loads(self.values_json or "{}").items():
            field = Company._fields.get(key)
            if field is None:
                continue
            if field.type == "selection":
                value = dict(field._description_selection(self.env)).get(value, value)
            elif field.type == "boolean":
                value = _("Yes") if value else _("No")
            elif field.type == "many2many":   # stored as [Command.set(ids)]
                value = ", ".join(self.env[field.comodel_name].browse(value[0][2]).exists().mapped("display_name"))
            elif field.type == "many2one":
                value = self.env[field.comodel_name].browse(value).exists().display_name
            lines.append(f"{field._description_string(self.env)}: {value if value not in (False, None, '') else '—'}")
        return "; ".join(lines) or "—"

    def _compute_display_name(self):
        for change in self:
            change.display_name = _("Settings change %(id)s", id=change.id)

    def _iso_guard_applied(self):
        if not self.env.su and not self.env.user.has_group("tk_iso_compliance.group_iso_admin"):
            raise UserError(_("Only ISO administrators sign changes to the integrity settings."))

    def _iso_on_enter_applied(self):
        with iso_permit("settings", self.company_id):
            self.company_id.sudo().write(json.loads(self.values_json))

    def action_apply(self):
        return self._iso_action_move("applied")

    def action_cancel(self):
        return self._iso_action_move("cancelled")
