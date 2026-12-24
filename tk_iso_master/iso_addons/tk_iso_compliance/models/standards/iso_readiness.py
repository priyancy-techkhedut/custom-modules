# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.tools import drop_view_if_exists

from ..mixins.iso_clause_mixin import rebuild_evidence_view
from .iso_company_standard import ASSESSMENTS, READINESS


class TkIsoClauseEvidence(models.Model):
    """Read-only view: every record linked to a clause (risks, processes, objectives...)."""
    _name = "tk.iso.clause.evidence"
    _description = "Clause Evidence"
    _auto = False
    _order = "res_model, res_id"

    clause_id = fields.Many2one("tk.iso.clause", string="Clause", readonly=True)
    res_model = fields.Char(string="Model", readonly=True)
    res_id = fields.Many2oneReference(string="Record ID", model_field="res_model", readonly=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True)
    model_name = fields.Char(string="Type", compute="_compute_record")
    record_name = fields.Char(string="Record", compute="_compute_record")

    def init(self):
        rebuild_evidence_view(self.env)

    def _compute_record(self):
        for evidence in self:
            Model = self.env[evidence.res_model] if evidence.res_model in self.env else None
            record = Model.browse(evidence.res_id).exists() if Model is not None else None
            evidence.model_name = Model._description if Model is not None else evidence.res_model
            evidence.record_name = record.display_name if record and record.has_access("read") else False

    def action_open_record(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self.res_model, "res_id": self.res_id,
                "view_mode": "form"}


class TkIsoReadiness(models.Model):
    """Readiness per applicable clause in one query: evidence count plus the owner's self-assessment.

    Gap: no evidence linked. Partial: evidence, but the owner has not assessed the clause as met.
    Ready: evidence and assessed as met. Not applicable: excluded with a justification.
    """
    _name = "tk.iso.readiness"
    _description = "Clause Readiness"
    _auto = False
    _order = "company_standard_id, sort_key"
    _rec_name = "clause_id"

    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard We Run", readonly=True)
    company_id = fields.Many2one("res.company", string="Company", readonly=True)
    clause_id = fields.Many2one("tk.iso.clause", string="Clause", readonly=True)
    edition_id = fields.Many2one("tk.iso.standard.edition", string="Edition", readonly=True)
    edition_id_is_current = fields.Boolean(string="Edition in Force", readonly=True)
    sort_key = fields.Char(readonly=True)
    owner_id = fields.Many2one("res.users", string="Owner", readonly=True)
    applicable = fields.Boolean(string="Applicable", readonly=True)
    assessment = fields.Selection(ASSESSMENTS, string="Self-Assessment", readonly=True)
    evidence_count = fields.Integer(string="Evidence", readonly=True, aggregator="sum")
    readiness = fields.Selection(READINESS, string="Readiness", readonly=True)
    clause_number = fields.Char(related="clause_id.number", string="Clause Number")
    clause_title = fields.Char(related="clause_id.title", string="Clause Title")

    @api.model
    def get_tk_iso_chapters(self, edition_ids):
        """The title of each top-level clause (chapter) of the editions: {edition id: {"4": "Context of the ..."}}."""
        chapters = {}
        for clause in self.env["tk.iso.clause"].search([("edition_id", "in", edition_ids), ("parent_id", "=", False)]):
            chapters.setdefault(clause.edition_id.id, {})[clause.number] = clause.title
        return chapters

    def init(self):
        rebuild_evidence_view(self.env)
        drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE VIEW tk_iso_readiness AS
            SELECT a.id, a.company_standard_id, cs.company_id, a.clause_id, c.edition_id,
                   (c.edition_id = cs.edition_id) AS edition_id_is_current,
                   c.sort_key, a.owner_id, a.applicable, a.assessment,
                   COALESCE(e.evidence_count, 0) AS evidence_count,
                   CASE WHEN NOT a.applicable THEN 'excluded'
                        WHEN COALESCE(e.evidence_count, 0) = 0 THEN 'gap'
                        WHEN a.assessment = 'ready' THEN 'ready'
                        ELSE 'partial' END AS readiness
              FROM tk_iso_clause_applicability a
              JOIN tk_iso_company_standard cs ON cs.id = a.company_standard_id
              JOIN tk_iso_clause c ON c.id = a.clause_id
              LEFT JOIN (SELECT clause_id, company_id, count(*) AS evidence_count
                           FROM tk_iso_clause_evidence GROUP BY clause_id, company_id) e
                     ON e.clause_id = a.clause_id AND e.company_id = cs.company_id
             WHERE a.active AND cs.active
        """)

    def action_open_line(self):
        self.ensure_one()
        # called from the Readiness view (orm.call), which gets no "views" filled in like a button does
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.clause.applicability", "res_id": self.id,
                "view_mode": "form", "views": [(False, "form")]}
