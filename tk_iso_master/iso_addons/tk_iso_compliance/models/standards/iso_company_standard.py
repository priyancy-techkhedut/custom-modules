# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

ASSESSMENTS = [
    ("not_assessed", "Not assessed"),
    ("gap", "Gap"),
    ("partial", "Partly met"),
    ("ready", "Met"),
]
READINESS = [
    ("ready", "Ready"),
    ("partial", "Partial"),
    ("gap", "Gap"),
    ("excluded", "Not applicable"),
]


class TkIsoCompanyStandard(models.Model):
    """A standard this company runs: the edition in force, the certificate, and the transition target (F8)."""
    _name = "tk.iso.company.standard"
    _description = "Standard We Run"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.audited.mixin"]
    _order = "company_id, standard_id"
    _check_company_auto = True

    _iso_initial_state = "implementing"
    _iso_transitions = {
        "implementing": ("certified", "withdrawn"),
        "certified": ("transitioning", "suspended", "withdrawn"),
        "transitioning": ("certified", "suspended", "withdrawn"),
        "suspended": ("certified", "withdrawn"),
    }
    _iso_audited_fields = (
        "edition_id", "target_edition_id", "transition_ends_on", "scope_statement", "certification_body_id",
        "certificate_no", "certificate_expiry", "next_surveillance_on", "climate_relevant", "climate_determination",
    )

    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    standard_id = fields.Many2one("tk.iso.standard", string="Standard", required=True, ondelete="restrict")
    edition_id = fields.Many2one("tk.iso.standard.edition", string="Edition in Force", required=True,
                                 ondelete="restrict", domain="[('standard_id', '=', standard_id)]", tracking=True)
    target_edition_id = fields.Many2one("tk.iso.standard.edition", string="Transitioning To", ondelete="restrict",
                                        domain="[('standard_id', '=', standard_id), ('id', '!=', edition_id)]",
                                        tracking=True)
    transition_ends_on = fields.Date(string="Transition Deadline", tracking=True,
                                     help="From the certification body's letter; defaults from the edition.")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]")
    scope_statement = fields.Text(string="Scope Statement")
    certification_body_id = fields.Many2one("res.partner", string="Certification Body")
    certificate_no = fields.Char(string="Certificate No.")
    certificate_expiry = fields.Date(string="Certificate Expiry")
    next_surveillance_on = fields.Date(string="Next Surveillance Audit")
    climate_relevant = fields.Selection([
        ("yes", "Yes, climate change is a relevant issue"),
        ("no", "No, climate change is not a relevant issue"),
    ], string="Climate Change Relevant", tracking=True,
        help="Clauses 4.1 and 4.2 (since the 2024 amendments) ask you to determine this and keep the reasoning.")
    climate_determination = fields.Text(string="Climate Determination")
    state = fields.Selection([
        ("implementing", "Implementing"),
        ("certified", "Certified"),
        ("transitioning", "Transitioning"),
        ("suspended", "Suspended"),
        ("withdrawn", "Withdrawn"),
    ], string="Status", required=True, readonly=True, copy=False, default="implementing", tracking=True)
    active = fields.Boolean(default=True)
    applicability_ids = fields.One2many("tk.iso.clause.applicability", "company_standard_id", string="Clauses")
    transition_ids = fields.One2many("tk.iso.transition.assessment", "company_standard_id", string="Transitions")
    ready_count = fields.Integer(string="Ready", compute="_compute_readiness_counts")
    partial_count = fields.Integer(string="Partial", compute="_compute_readiness_counts")
    gap_count = fields.Integer(string="Gaps", compute="_compute_readiness_counts")
    excluded_count = fields.Integer(string="Not Applicable", compute="_compute_readiness_counts")
    readiness_percent = fields.Float(string="Readiness (%)", compute="_compute_readiness_counts")

    _live_uniq = models.UniqueIndex("(company_id, standard_id) WHERE active",
                                    "A company runs each standard once; use the transition for a new edition.")

    @api.depends("standard_id", "edition_id", "company_id")
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"{record.edition_id.display_name or record.standard_id.display_name} · {record.company_id.name}"

    @api.depends("applicability_ids")
    def _compute_readiness_counts(self):
        self.env.flush_all()            # the readiness view reads other models' tables
        rows = self.env["tk.iso.readiness"]._read_group(
            [("company_standard_id", "in", self.ids), ("edition_id_is_current", "=", True)],
            ["company_standard_id", "readiness"], ["__count"])
        counts = {(standard.id, readiness): count for standard, readiness, count in rows}
        for record in self:
            values = {key: counts.get((record.id, key), 0) for key, _label in READINESS}
            record.ready_count = values["ready"]
            record.partial_count = values["partial"]
            record.gap_count = values["gap"]
            record.excluded_count = values["excluded"]
            applicable = values["ready"] + values["partial"] + values["gap"]
            record.readiness_percent = 100.0 * values["ready"] / applicable if applicable else 0.0

    @api.constrains("standard_id", "edition_id", "target_edition_id")
    def _check_editions(self):
        for record in self:
            if record.edition_id.standard_id != record.standard_id:
                raise ValidationError(_("The edition must belong to %(standard)s.", standard=record.standard_id.display_name))
            if record.target_edition_id and (record.target_edition_id.standard_id != record.standard_id
                                             or record.target_edition_id == record.edition_id):
                raise ValidationError(_("The transition target must be another edition of the same standard."))

    @api.onchange("standard_id")
    def _onchange_standard_id(self):
        if self.standard_id and self.edition_id.standard_id != self.standard_id:
            self.edition_id = self.standard_id.current_edition_id

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_guard_certified(self):
        missing = []
        if not self.certification_body_id:
            missing.append(self._fields["certification_body_id"].string)
        if not self.certificate_no:
            missing.append(self._fields["certificate_no"].string)
        if not self.climate_relevant or not (self.climate_determination or "").strip():
            missing.append(_("climate change determination (clauses 4.1 and 4.2)"))
        if missing:
            raise ValidationError(_("Before marking %(name)s certified, record: %(missing)s.",
                                    name=self.display_name, missing=", ".join(missing)))

    def _iso_guard_transitioning(self):
        if not self.target_edition_id:
            raise ValidationError(_("Start the transition from the button so a target edition is set."))

    def action_certified(self):
        return self._iso_action_move("certified")

    def action_suspend(self):
        return self._iso_action_move("suspended")

    def action_withdraw(self):
        return self._iso_action_move("withdrawn")

    # ------------------------------------------------------------------
    # Clauses
    # ------------------------------------------------------------------
    def _load_clauses(self, editions):
        """Create the missing applicability lines for the requirement clauses of ``editions``."""
        Applicability = self.env["tk.iso.clause.applicability"].with_context(active_test=False)
        for record in self:
            existing = Applicability.search([("company_standard_id", "=", record.id)]).clause_id
            clauses = self.env["tk.iso.clause"].search(
                [("edition_id", "in", editions.ids), ("is_heading", "=", False), ("id", "not in", existing.ids)])
            Applicability.create([{"company_standard_id": record.id, "clause_id": clause.id} for clause in clauses])

    def action_load_clauses(self):
        for record in self:
            record._load_clauses(record.edition_id | record.target_edition_id)
        return True

    def action_start_transition(self):
        self.ensure_one()
        if self.state not in ("implementing", "certified"):
            raise UserError(_("A transition starts from an implementing or certified standard."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Start Transition"),
            "res_model": "tk.iso.transition.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_company_standard_id": self.id},
        }

    def action_open_readiness(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Readiness: %(name)s", name=self.display_name),
            "res_model": "tk.iso.readiness",
            "view_mode": "list,pivot,graph",
            "domain": [("company_standard_id", "=", self.id), ("edition_id_is_current", "=", True)],
            "context": {"search_default_group_readiness": 1},
        }

    def action_open_transitions(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Transitions"),
            "res_model": "tk.iso.transition.assessment",
            "view_mode": "list,form",
            "domain": [("company_standard_id", "=", self.id)],
        }


class TkIsoClauseApplicability(models.Model):
    """One requirement clause for one company standard: applicable or justified exclusion, owner, self-assessment."""
    _name = "tk.iso.clause.applicability"
    _description = "Clause Applicability"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "company_standard_id, sort_key"
    _rec_name = "clause_id"

    _iso_audited_fields = ("applicable", "justification", "owner_id", "assessment")

    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard We Run", required=True,
                                          ondelete="cascade", index=True)
    company_id = fields.Many2one(related="company_standard_id.company_id", store=True, index=True)
    clause_id = fields.Many2one("tk.iso.clause", string="Clause", required=True, ondelete="restrict", index=True)
    edition_id = fields.Many2one(related="clause_id.edition_id", store=True)
    sort_key = fields.Char(related="clause_id.sort_key", store=True)
    clause_number = fields.Char(related="clause_id.number", string="No.")
    clause_title = fields.Char(related="clause_id.title", string="Title")
    clause_guidance = fields.Html(related="clause_id.guidance", string="Guidance")
    documented_info = fields.Selection(related="clause_id.documented_info")
    applicable = fields.Boolean(string="Applicable", default=True, tracking=True)
    justification = fields.Text(string="Justification", tracking=True,
                                help="Why the clause does not apply (required when not applicable).")
    owner_id = fields.Many2one("res.users", string="Owner", domain="[('share', '=', False)]", tracking=True)
    assessment = fields.Selection(ASSESSMENTS, string="Self-Assessment", default="not_assessed", required=True,
                                  tracking=True)
    note = fields.Text(string="Notes")
    readiness = fields.Selection(READINESS, string="Readiness", compute="_compute_readiness")
    evidence_count = fields.Integer(string="Evidence", compute="_compute_readiness")
    active = fields.Boolean(default=True)

    _standard_clause_uniq = models.Constraint("unique(company_standard_id, clause_id)",
                                              "Each clause appears once per standard we run.")

    @api.constrains("applicable", "justification")
    def _check_justification(self):
        for line in self:
            if not line.applicable and not (line.justification or "").strip():
                raise ValidationError(_("Explain why clause %(clause)s does not apply.", clause=line.clause_number))

    def _compute_readiness(self):
        self.env.flush_all()            # the readiness view reads other models' tables
        rows = self.env["tk.iso.readiness"].search_read([("id", "in", self.ids)], ["readiness", "evidence_count"])
        by_id = {row["id"]: row for row in rows}
        for line in self:
            row = by_id.get(line.id, {})
            line.readiness = row.get("readiness") or ("excluded" if not line.applicable else "gap")
            line.evidence_count = row.get("evidence_count", 0)

    def action_open_evidence(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Evidence for %(clause)s", clause=self.clause_id.display_name),
            "res_model": "tk.iso.clause.evidence",
            "view_mode": "list",
            "domain": [("clause_id", "=", self.clause_id.id), ("company_id", "=", self.company_id.id)],
        }
