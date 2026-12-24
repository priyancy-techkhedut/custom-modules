# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.tools import SQL
from odoo.tools.sql import table_exists


def rebuild_evidence_view(env):
    """(Re)create ``tk_iso_clause_evidence``: one row per (clause, record) link of every model using the mixin.

    Called from ``init()`` of the mixin's models and of the readiness views, so a module that adds a
    model with clause links (a later phase, a bridge) extends the view when it installs or upgrades.
    """
    selects = []
    for model_name in sorted(env["tk.iso.clause.mixin"]._inherit_children):
        Model = env[model_name]
        field = Model._fields.get("clause_ids")
        if Model._abstract or not Model._auto or not field or not field.store \
                or not table_exists(env.cr, field.relation) or not table_exists(env.cr, Model._table):
            continue
        company = SQL("t.company_id") if "company_id" in Model._fields else SQL("NULL::integer")
        active = SQL("t.active") if "active" in Model._fields else SQL("TRUE")
        selects.append(SQL(
            "SELECT rel.%s AS clause_id, %s::varchar AS res_model, rel.%s AS res_id, %s AS company_id"
            " FROM %s rel JOIN %s t ON t.id = rel.%s WHERE %s",
            SQL.identifier(field.column2), model_name, SQL.identifier(field.column1), company,
            SQL.identifier(field.relation), SQL.identifier(Model._table), SQL.identifier(field.column1), active,
        ))
    body = SQL(" UNION ALL ").join(selects) if selects else SQL(
        "SELECT NULL::integer AS clause_id, NULL::varchar AS res_model, NULL::integer AS res_id,"
        " NULL::integer AS company_id WHERE FALSE")
    env.cr.execute(SQL(
        "CREATE OR REPLACE VIEW tk_iso_clause_evidence AS"
        " SELECT (row_number() OVER (ORDER BY ev.res_model, ev.res_id, ev.clause_id))::integer AS id, ev.*"
        " FROM (%s) ev", body))


class TkIsoClauseMixin(models.AbstractModel):
    """Links a record to the clauses it serves as evidence for. Feeds the readiness matrix."""
    _name = "tk.iso.clause.mixin"
    _description = "ISO Clause Links"

    clause_ids = fields.Many2many(
        "tk.iso.clause", string="Clauses", domain="[('edition_id', 'in', iso_edition_ids), ('is_heading', '=', False)]",
        help="Clauses this record is evidence for.")
    iso_edition_ids = fields.Many2many("tk.iso.standard.edition", compute="_compute_iso_edition_ids",
                                       string="Editions in Use")

    def init(self):
        super().init()
        if not self._abstract:
            rebuild_evidence_view(self.env)

    @api.depends_context("company")
    def _compute_iso_edition_ids(self):
        CompanyStandard = self.env["tk.iso.company.standard"].sudo()
        cache = {}
        for record in self:
            company = record.company_id if "company_id" in record._fields and record.company_id else self.env.company
            if company.id not in cache:
                standards = CompanyStandard.search([("company_id", "=", company.id)])
                cache[company.id] = standards.edition_id | standards.target_edition_id
            record.iso_edition_ids = cache[company.id]
