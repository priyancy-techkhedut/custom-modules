# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models
from odoo.exceptions import ValidationError


class TkIsoTestRecord(models.Model):
    """Dummy record using every mixin, so the mixins are tested before any business model exists."""
    _name = "tk.iso.test.record"
    _description = "ISO Test Record"
    _inherit = [
        "mail.thread",
        "tk.iso.workflow.mixin",
        "tk.iso.lock.mixin",
        "tk.iso.audited.mixin",
        "tk.iso.signable.mixin",
    ]

    _iso_transitions = {
        "draft": ("open", "cancelled"),
        "open": ("closed", "cancelled"),
    }
    _iso_sign_on = {"closed": "closed"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "open"
    _iso_lock_writable_fields = ("evidence_note",)
    _iso_audited_fields = ("name", "description", "amount", "partner_id", "tag_ids")
    _iso_signed_fields = ("name", "description", "amount")

    name = fields.Char(required=True)
    description = fields.Text()
    amount = fields.Float()
    evidence_note = fields.Text()
    partner_id = fields.Many2one("res.partner")
    tag_ids = fields.Many2many("res.partner.category")
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    state = fields.Selection([
        ("draft", "Draft"),
        ("open", "Open"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], default="draft", required=True, readonly=True, copy=False)

    def action_open(self):
        return self._iso_action_move("open")

    def action_close(self):
        return self._iso_action_move("closed")

    def _iso_guard_closed(self):
        if not self.description:
            raise ValidationError(_("Describe the record before closing it."))
