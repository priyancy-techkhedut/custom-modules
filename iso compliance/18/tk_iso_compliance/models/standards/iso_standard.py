# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

STANDARD_FAMILIES = [
    ("quality", "Quality"),
    ("environment", "Environment"),
    ("ohs", "Occupational health and safety"),
    ("infosec", "Information security"),
    ("food", "Food safety"),
    ("medical", "Medical devices"),
    ("automotive", "Automotive"),
    ("aerospace", "Aerospace"),
    ("other", "Other"),
]


from ..mixins.iso_sql import create_indexes


class TkIsoStandard(models.Model):
    """A standard such as ISO 9001. Shared by all companies; editions hold the clauses."""
    _name = "tk.iso.standard"
    _description = "ISO Standard"
    _order = "sequence, code"

    code = fields.Char(string="Code", required=True, help="Number of the standard, e.g. 9001")
    name = fields.Char(string="Title", required=True, translate=True)
    family = fields.Selection(STANDARD_FAMILIES, string="Family", required=True, default="quality")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    edition_ids = fields.One2many("tk.iso.standard.edition", "standard_id", string="Editions")
    current_edition_id = fields.Many2one("tk.iso.standard.edition", string="Current Edition",
                                         compute="_compute_current_edition_id")

    _sql_constraints = [
        ("code_uniq", "unique(code)", "Each standard exists once."),
    ]

    @api.depends("code", "name")
    def _compute_display_name(self):
        for standard in self:
            standard.display_name = f"ISO {standard.code} {standard.name}" if standard.name else f"ISO {standard.code}"

    @api.depends("edition_ids.status")
    def _compute_current_edition_id(self):
        for standard in self:
            standard.current_edition_id = standard.edition_ids.filtered(lambda e: e.status == "current")[:1]


class TkIsoStandardEdition(models.Model):
    """One edition of a standard (ISO 9001:2015, ISO 9001:2026). Clauses belong to an edition."""
    _name = "tk.iso.standard.edition"
    _description = "ISO Standard Edition"
    _order = "standard_id, year desc"

    standard_id = fields.Many2one("tk.iso.standard", string="Standard", required=True, ondelete="cascade",
                                  index=True)
    year = fields.Integer(string="Year", required=True)
    amendment_note = fields.Char(string="Amendments", help="e.g. incl. Amd 1:2024 (climate change)")
    status = fields.Selection([
        ("draft", "Draft (not yet published)"),
        ("current", "Current"),
        ("superseded", "Superseded"),
        ("withdrawn", "Withdrawn"),
    ], string="Status", required=True, default="current")
    published_on = fields.Date(string="Published On")
    transition_ends_on = fields.Date(string="Transition Ends On",
                                     help="Default end of the transition period for certificates to this edition.")
    supersedes_id = fields.Many2one("tk.iso.standard.edition", string="Supersedes", ondelete="set null")
    content_reviewed = fields.Boolean(
        string="Content Reviewed",
        help="Clause titles, guidance and crosswalk were checked by a lead auditor against the published text.")
    note = fields.Text(string="Notes")
    clause_ids = fields.One2many("tk.iso.clause", "edition_id", string="Clauses")
    clause_count = fields.Integer(string="Clause Count", compute="_compute_clause_count")

    _sql_constraints = [
        ("standard_year_uniq", "unique(standard_id, year)", "Each edition exists once per standard."),
    ]

    def init(self):
        super().init()
        create_indexes(self.env.cr, self._table, (("one_current", "(standard_id) WHERE status = 'current'", True),))

    @api.depends("standard_id.code", "year", "status")
    def _compute_display_name(self):
        for edition in self:
            label = f"ISO {edition.standard_id.code}:{edition.year}"
            edition.display_name = label + (_(" (draft)") if edition.status == "draft" else "")

    def _compute_clause_count(self):
        counts = dict(self.env["tk.iso.clause"]._read_group([("edition_id", "in", self.ids)], ["edition_id"],
                                                            ["__count"]))
        for edition in self:
            edition.clause_count = counts.get(edition, 0)

    @api.constrains("supersedes_id", "standard_id")
    def _check_supersedes(self):
        for edition in self:
            if edition.supersedes_id and edition.supersedes_id.standard_id != edition.standard_id:
                raise ValidationError(_("An edition can only supersede an edition of the same standard."))

    def action_open_clauses(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.display_name,
            "res_model": "tk.iso.clause",
            "view_mode": "list,form",
            "domain": [("edition_id", "=", self.id)],
            "context": {"default_edition_id": self.id},
        }
