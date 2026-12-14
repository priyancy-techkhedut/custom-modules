# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

MAP_RELATIONS = [
    ("same", "Same"),
    ("reworded", "Reworded"),
    ("strengthened", "Strengthened"),
    ("new", "New"),
    ("moved", "Moved"),
    ("split", "Split"),
    ("merged", "Merged"),
    ("removed", "Removed"),
]


def clause_sort_key(number):
    """'6.1.2' -> '006.001.002', so clauses sort by number, not as text (10 after 9)."""
    parts = []
    for part in (number or "").split("."):
        parts.append(part.zfill(3) if part.isdigit() else part)
    return ".".join(parts)


class TkIsoClause(models.Model):
    """A clause of one edition: number, short title and our own guidance (never the standard's text)."""
    _name = "tk.iso.clause"
    _description = "ISO Clause"
    _order = "edition_id, sort_key"
    _parent_store = True
    _rec_names_search = ("number", "title")

    edition_id = fields.Many2one("tk.iso.standard.edition", string="Edition", required=True, ondelete="cascade",
                                 index=True)
    standard_id = fields.Many2one(related="edition_id.standard_id", store=True, index=True)
    number = fields.Char(string="Clause", required=True)
    title = fields.Char(string="Title", required=True, translate=True)
    parent_id = fields.Many2one("tk.iso.clause", string="Parent Clause", ondelete="cascade", index=True)
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many("tk.iso.clause", "parent_id", string="Sub-clauses")
    is_heading = fields.Boolean(string="Heading", compute="_compute_is_heading", store=True,
                                help="Has sub-clauses; requirements sit on the sub-clauses.")
    hs_ref = fields.Char(string="Harmonized Structure",
                         help="Matching clause of the ISO Harmonized Structure, used to line up standards.")
    guidance = fields.Html(string="Guidance", translate=True, sanitize=True,
                           help="What an auditor looks for, in our own words.")
    licensed_text = fields.Html(string="Licensed Text",
                                help="Paste the requirement from your own purchased copy of the standard. "
                                     "Never shipped with the app.")
    documented_info = fields.Selection([
        ("none", "None required"),
        ("maintain", "Maintain (procedure, policy, plan)"),
        ("retain", "Retain (records, evidence)"),
    ], string="Documented Information", default="none", required=True)
    sort_key = fields.Char(compute="_compute_sort_key", store=True, index=True)
    sequence = fields.Integer(default=10)

    _sql_constraints = [
        ("edition_number_uniq", "unique(edition_id, number)", "Clause numbers are unique per edition."),
    ]

    @api.depends("number", "title", "edition_id.year", "standard_id.code")
    def _compute_display_name(self):
        for clause in self:
            clause.display_name = f"{clause.standard_id.code}:{clause.edition_id.year} · {clause.number} {clause.title}"

    @api.depends("child_ids")
    def _compute_is_heading(self):
        for clause in self:
            clause.is_heading = bool(clause.child_ids)

    @api.depends("number")
    def _compute_sort_key(self):
        for clause in self:
            clause.sort_key = clause_sort_key(clause.number)

    @api.constrains("parent_id", "edition_id")
    def _check_parent_edition(self):
        for clause in self:
            if clause.parent_id and clause.parent_id.edition_id != clause.edition_id:
                raise ValidationError(_("A clause and its parent must belong to the same edition."))

    @api.model
    def tk_iso_clause_tree(self, company_id=False, clause_ids=()):
        """The clause picker (ClauseTreeField): the clauses of the editions the company runs, and of the clauses
        already linked, in number order, with their depth and whether the crosswalk marks them new or changed.
        The picker opens on an edition the company runs ("running") rather than one it moves to."""
        # only a company the user works in: the editions another company runs are not theirs to see
        company = self.env["res.company"].browse(company_id) if company_id in self.env.user.company_ids.ids \
            else self.env.company
        standards = self.env["tk.iso.company.standard"].sudo().search([("company_id", "=", company.id)])
        editions = (standards.edition_id | standards.target_edition_id | self.browse(clause_ids).exists().edition_id)
        editions = self.env["tk.iso.standard.edition"].browse(editions.ids).sorted(
            lambda edition: (edition.standard_id.code, edition.year))
        clauses = self.search([("edition_id", "in", editions.ids)], order="sort_key, id")
        relations = {}
        for clause, relation in self.env["tk.iso.clause.map"]._read_group(
                [("to_clause_id", "in", clauses.ids), ("relation", "!=", "same")], ["to_clause_id", "relation"]):
            relations.setdefault(clause.id, set()).add(relation)
        tree = []
        for edition in editions:
            rows = [{
                "id": clause.id, "number": clause.number, "title": clause.title, "heading": clause.is_heading,
                "depth": clause.number.count("."),
                "change": ("new" if relations[clause.id] == {"new"} else "changed") if clause.id in relations else "",
            } for clause in clauses if clause.edition_id == edition]
            tree.append({"id": edition.id, "name": edition.display_name, "year": edition.year,
                         "running": edition in standards.edition_id, "clauses": rows})
        return tree


class TkIsoClauseMap(models.Model):
    """Crosswalk between two editions of a standard: how each clause changed."""
    _name = "tk.iso.clause.map"
    _description = "ISO Clause Crosswalk"
    _order = "to_sort_key, from_sort_key, id"

    from_clause_id = fields.Many2one("tk.iso.clause", string="From Clause", ondelete="cascade", index=True)
    to_clause_id = fields.Many2one("tk.iso.clause", string="To Clause", ondelete="cascade", index=True)
    from_edition_id = fields.Many2one(related="from_clause_id.edition_id", store=True, string="Old Edition")
    to_edition_id = fields.Many2one(related="to_clause_id.edition_id", store=True, string="New Edition")
    from_sort_key = fields.Char(related="from_clause_id.sort_key", store=True, string="Old Sort Key")
    to_sort_key = fields.Char(related="to_clause_id.sort_key", store=True, string="New Sort Key")
    relation = fields.Selection(MAP_RELATIONS, string="Change", required=True, default="same")
    note = fields.Text(string="What Changed", translate=True)

    @api.constrains("from_clause_id", "to_clause_id", "relation")
    def _check_ends(self):
        for row in self:
            if not row.from_clause_id and not row.to_clause_id:
                raise ValidationError(_("A crosswalk row needs a clause on at least one side."))
            if row.relation == "new" and row.from_clause_id:
                raise ValidationError(_("A new clause has no clause in the older edition."))
            if row.relation == "removed" and row.to_clause_id:
                raise ValidationError(_("A removed clause has no clause in the newer edition."))
            if row.from_clause_id and row.to_clause_id and \
                    row.from_clause_id.standard_id != row.to_clause_id.standard_id:
                raise ValidationError(_("A crosswalk row links editions of the same standard."))
