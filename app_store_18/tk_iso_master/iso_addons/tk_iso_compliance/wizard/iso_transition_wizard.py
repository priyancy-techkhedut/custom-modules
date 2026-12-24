# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class TkIsoTransitionWizard(models.TransientModel):
    """Starts a transition: sets the target edition, loads its clauses and creates the gap assessment."""
    _name = "tk.iso.transition.wizard"
    _description = "Start Transition"

    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard We Run", required=True)
    standard_id = fields.Many2one(related="company_standard_id.standard_id")
    edition_id = fields.Many2one(related="company_standard_id.edition_id", string="Current Edition")
    target_edition_id = fields.Many2one(
        "tk.iso.standard.edition", string="New Edition", required=True,
        domain="[('standard_id', '=', standard_id), ('id', '!=', edition_id), ('status', 'in', ('current', 'draft'))]")
    transition_ends_on = fields.Date(string="Transition Deadline")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]")
    content_warning = fields.Boolean(compute="_compute_content_warning")

    @api.depends("target_edition_id")
    def _compute_content_warning(self):
        for wizard in self:
            wizard.content_warning = bool(wizard.target_edition_id) and not wizard.target_edition_id.content_reviewed

    @api.onchange("target_edition_id")
    def _onchange_target_edition_id(self):
        if self.target_edition_id.transition_ends_on:
            self.transition_ends_on = self.target_edition_id.transition_ends_on

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        standard = self.env["tk.iso.company.standard"].browse(values.get("company_standard_id"))
        if standard:
            target = standard.standard_id.current_edition_id
            if target and target != standard.edition_id:
                values.setdefault("target_edition_id", target.id)
                values.setdefault("transition_ends_on", target.transition_ends_on)
        return values

    def action_confirm(self):
        self.ensure_one()
        standard = self.company_standard_id
        if standard.state not in ("implementing", "certified"):
            raise UserError(_("A transition starts from an implementing or certified standard."))
        if standard.transition_ids.filtered(lambda assessment: assessment.state != "transitioned"):
            raise UserError(_("A transition is already in progress for %(name)s.", name=standard.display_name))
        if not self.target_edition_id.clause_ids:
            raise UserError(_("%(edition)s has no clauses yet: it is loaded when the standard is published.",
                              edition=self.target_edition_id.display_name))
        standard.write({"target_edition_id": self.target_edition_id.id,
                        "transition_ends_on": self.transition_ends_on or self.target_edition_id.transition_ends_on
                        or standard.transition_ends_on})
        standard._load_clauses(self.target_edition_id)
        if standard.state == "certified":
            standard._iso_move("transitioning", reason=_("Transition to %(edition)s",
                                                          edition=self.target_edition_id.display_name))
        assessment = self.env["tk.iso.transition.assessment"].create({
            "company_standard_id": standard.id,
            "from_edition_id": standard.edition_id.id,
            "to_edition_id": self.target_edition_id.id,
            "owner_id": self.owner_id.id,
        })
        assessment._generate_lines()
        return {
            "type": "ir.actions.act_window",
            "res_model": "tk.iso.transition.assessment",
            "res_id": assessment.id,
            "view_mode": "form",
        }
