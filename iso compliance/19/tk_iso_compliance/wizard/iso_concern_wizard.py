# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models


class TkIsoConcernWizard(models.TransientModel):
    """Raise a named concern from the backend. Anonymous reports use the speak-up page instead,
    so that no user account is ever linked to them, even for an hour."""
    _name = "tk.iso.concern.wizard"
    _description = "Raise a Concern"

    category = fields.Selection([
        ("quality", "Quality"),
        ("ethics", "Ethics and integrity"),
        ("safety", "Health and safety"),
        ("environment", "Environment"),
        ("other", "Other"),
    ], string="Category", required=True, default="quality")
    description = fields.Text(string="What Happened", required=True)
    state = fields.Selection([("draft", "Draft"), ("done", "Done")], default="draft")
    concern_name = fields.Char(string="Reference", readonly=True)
    follow_up_code = fields.Char(string="Your Follow-up Code", readonly=True)
    follow_up_url = fields.Char(string="Follow-up Page", readonly=True)

    def action_submit(self):
        self.ensure_one()
        concern, code = self.env["tk.iso.concern"]._tk_iso_report(
            self.env.company, self.category, self.description, reporter=self.env.user)
        base_url = self.get_base_url()
        self.write({
            "state": "done",
            "concern_name": concern.name,
            "follow_up_code": code,
            "follow_up_url": f"{base_url}/iso/speak-up/follow-up",
            "description": _("(submitted)"),
        })
        return {
            "type": "ir.actions.act_window",
            "name": _("Concern Received"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }
