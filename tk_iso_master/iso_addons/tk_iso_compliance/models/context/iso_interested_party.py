# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

PARTY_CATEGORIES = [
    ("customer", "Customers"),
    ("supplier", "Suppliers and partners"),
    ("regulator", "Regulators and authorities"),
    ("employee", "Employees"),
    ("worker_rep", "Worker representatives"),
    ("owner", "Owners and shareholders"),
    ("community", "Neighbours and community"),
    ("insurer", "Insurers and banks"),
    ("certification_body", "Certification body"),
    ("other", "Other"),
]


class TkIsoInterestedParty(models.Model):
    """A relevant interested party and its needs and expectations (clause 4.2)."""
    _name = "tk.iso.interested.party"
    _description = "Interested Party"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.audited.mixin", "tk.iso.clause.mixin",
                "tk.iso.review.mixin"]
    _order = "category, name"
    _check_company_auto = True

    _iso_audited_fields = ("name", "partner_id", "category", "relevant", "influence", "owner_id")

    name = fields.Char(string="Interested Party", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    partner_id = fields.Many2one("res.partner", string="Contact", check_company=True,
                                 help="Optional: a specific customer, supplier or authority.")
    category = fields.Selection(PARTY_CATEGORIES, string="Category", required=True, default="customer",
                                tracking=True)
    relevant = fields.Boolean(string="Relevant", default=True, tracking=True,
                              help="Only relevant parties need their requirements addressed.")
    influence = fields.Selection([("low", "Low"), ("medium", "Medium"), ("high", "High")], string="Influence",
                                 default="medium")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    need_ids = fields.One2many("tk.iso.interested.party.need", "party_id", string="Needs and Expectations")
    obligation_count = fields.Integer(string="Obligations", compute="_compute_obligation_count")
    active = fields.Boolean(default=True)

    @api.depends("need_ids.becomes_obligation")
    def _compute_obligation_count(self):
        for party in self:
            party.obligation_count = len(party.need_ids.filtered("becomes_obligation"))

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        if self.partner_id and not self.name:
            self.name = self.partner_id.display_name


class TkIsoInterestedPartyNeed(models.Model):
    """One need or expectation; those you adopt become compliance obligations (EMS/OH&S add-ons use them)."""
    _name = "tk.iso.interested.party.need"
    _description = "Need or Expectation"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "party_id, sequence, id"
    _iso_parent_access = ("party_id",)

    _iso_audited_fields = ("name", "kind", "becomes_obligation", "source", "climate_related")

    party_id = fields.Many2one("tk.iso.interested.party", string="Interested Party", required=True,
                               ondelete="cascade", index=True)
    company_id = fields.Many2one(related="party_id.company_id", store=True, index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(string="Need or Expectation", required=True)
    kind = fields.Selection([("need", "Need"), ("expectation", "Expectation")], string="Kind", default="need",
                            required=True)
    source = fields.Selection([
        ("legal", "Law or regulation"),
        ("contract", "Contract"),
        ("voluntary", "Voluntary commitment"),
        ("other", "Other"),
    ], string="Source", default="contract")
    becomes_obligation = fields.Boolean(string="We Adopt It", help="Adopted needs become compliance obligations.")
    climate_related = fields.Boolean(string="Climate-Related")

    @api.constrains("becomes_obligation", "source")
    def _check_legal_needs(self):
        for need in self:
            if need.source == "legal" and not need.becomes_obligation:
                raise ValidationError(_("A legal requirement is always an obligation: tick \"We Adopt It\" for %(need)s.",
                                        need=need.name))
