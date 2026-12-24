# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models

PESTLE = [
    ("political", "Political"),
    ("economic", "Economic"),
    ("social", "Social"),
    ("technological", "Technological"),
    ("legal", "Legal"),
    ("environmental", "Environmental"),
]
SWOT = [
    ("strength", "Strength"),
    ("weakness", "Weakness"),
    ("opportunity", "Opportunity"),
    ("threat", "Threat"),
]


class TkIsoContextIssue(models.Model):
    """An internal or external issue that affects what the management system can achieve (clause 4.1)."""
    _name = "tk.iso.context.issue"
    _description = "Context Issue"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin", "tk.iso.clause.mixin",
                "tk.iso.review.mixin"]
    _order = "kind, name"
    _check_company_auto = True

    _iso_audited_fields = ("name", "kind", "pestle", "swot", "description", "effect", "climate_relevant", "owner_id")

    name = fields.Char(string="Issue", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([("internal", "Internal"), ("external", "External")], string="Internal / External",
                            required=True, default="external", tracking=True)
    pestle = fields.Selection(PESTLE, string="PESTLE", tracking=True)
    swot = fields.Selection(SWOT, string="SWOT", tracking=True)
    description = fields.Text(string="Description")
    effect = fields.Text(string="Effect on Intended Results",
                         help="How this issue helps or hinders what the management system should achieve.")
    climate_relevant = fields.Boolean(string="Climate-Related", tracking=True,
                                      help="Part of your determination whether climate change is a relevant issue.")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    risk_ids = fields.One2many("tk.iso.risk", "context_issue_id", string="Risks")
    opportunity_ids = fields.One2many("tk.iso.opportunity", "context_issue_id", string="Opportunities")
    active = fields.Boolean(default=True)
