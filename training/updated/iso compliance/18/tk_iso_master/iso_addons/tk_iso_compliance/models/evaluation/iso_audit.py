# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

SCORES = [
    ("not_scored", "Not scored"),
    ("compliant", "Compliant"),
    ("nc", "Nonconformity"),
    ("observation", "Observation"),
    ("na", "Not applicable"),
]
GRADES = [
    ("major", "Major nonconformity"),
    ("minor", "Minor nonconformity"),
    ("observation", "Observation"),
    ("ofi", "Opportunity for improvement"),
    ("positive", "Positive finding"),
]
NC_GRADES = ("major", "minor")
# risk-based audit frequency (months) by the highest open risk level of a process
FREQUENCY_BY_LEVEL = {"critical": 6, "high": 6, "medium": 12, "low": 24, False: 12}


class TkIsoAuditChecklist(models.Model):
    """A reusable audit checklist: one question per clause, in our own words. Shipped per edition by the
    standards add-ons (shared, no company); companies copy and adapt them."""
    _name = "tk.iso.audit.checklist"
    _description = "Audit Checklist"
    _order = "edition_id, name"

    name = fields.Char(string="Checklist", required=True, translate=True)
    edition_id = fields.Many2one("tk.iso.standard.edition", string="Edition", index=True)
    company_id = fields.Many2one("res.company", string="Company", index=True,
                                 help="Empty for the checklists shipped with the standards.")
    question_ids = fields.One2many("tk.iso.audit.checklist.question", "checklist_id", string="Questions", copy=True)
    question_count = fields.Integer(compute="_compute_question_count", string="Questions Count")
    active = fields.Boolean(default=True)

    @api.depends("question_ids")
    def _compute_question_count(self):
        for checklist in self:
            checklist.question_count = len(checklist.question_ids)

    def copy_data(self, default=None):
        vals_list = super().copy_data(default)
        for checklist, vals in zip(self, vals_list):
            vals.setdefault("name", _("%(name)s (copy)", name=checklist.name))
            vals.setdefault("company_id", self.env.company.id)
        return vals_list


class TkIsoAuditChecklistQuestion(models.Model):
    _name = "tk.iso.audit.checklist.question"
    _description = "Audit Checklist Question"
    _inherit = ["tk.iso.parent.access.mixin"]
    _order = "checklist_id, sequence, id"
    _iso_parent_access = ("checklist_id",)

    checklist_id = fields.Many2one("tk.iso.audit.checklist", string="Checklist", required=True, ondelete="cascade",
                                   index=True)
    sequence = fields.Integer(default=10)
    clause_id = fields.Many2one("tk.iso.clause", string="Clause", ondelete="set null")
    question = fields.Text(string="What to Look For", required=True, translate=True)


class TkIsoAuditProgramme(models.Model):
    """The audit programme of a year (9.2.2): which audits, how often, on what basis. Risk-based programmes
    propose audits from each process's highest open risk and its recent nonconformities."""
    _name = "tk.iso.audit.programme"
    _description = "Audit Programme"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.audited.mixin",
                "tk.iso.clause.mixin"]
    _order = "year desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {"draft": ("active",), "active": ("closed", "draft"), "closed": ("active",)}
    _iso_audited_fields = ("name", "year", "frequency_basis", "company_standard_ids", "owner_id", "objectives")

    name = fields.Char(string="Programme", required=True, tracking=True)
    year = fields.Integer(string="Year", required=True, default=lambda self: fields.Date.context_today(self).year)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    owner_id = fields.Many2one("res.users", string="Programme Manager", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    company_standard_ids = fields.Many2many("tk.iso.company.standard", string="Standards", check_company=True)
    frequency_basis = fields.Selection([
        ("fixed", "Fixed: every process once a year"),
        ("risk_based", "Risk-based: by risk level and recent nonconformities"),
    ], string="Frequency", required=True, default="risk_based")
    objectives = fields.Text(string="Programme Objectives")
    audit_ids = fields.One2many("tk.iso.audit", "programme_id", string="Audits")
    audit_count = fields.Integer(compute="_compute_audit_count", string="Audit Count")
    state = fields.Selection([("draft", "Draft"), ("active", "Active"), ("closed", "Closed")], string="Status",
                             required=True, readonly=True, copy=False, default="draft", tracking=True)

    @api.depends("audit_ids")
    def _compute_audit_count(self):
        for programme in self:
            programme.audit_count = len(programme.audit_ids)

    def _iso_guard_active(self):
        if not self.company_standard_ids:
            raise ValidationError(_("Choose the standards the programme covers."))

    def _tk_iso_process_frequency(self, process):
        """Months between audits of ``process``: by its highest open risk, halved after repeated NCRs."""
        if self.frequency_basis == "fixed":
            return 12
        risks = self.env["tk.iso.risk"].sudo().search([("process_id", "=", process.id), ("state", "!=", "closed")])
        levels = [level for level in ("critical", "high", "medium", "low") if level in risks.mapped("level")]
        months = FREQUENCY_BY_LEVEL[levels[0] if levels else False]
        since = fields.Date.context_today(self) - relativedelta(months=12)
        ncs = self.env["tk.iso.nonconformity"].sudo().search_count([("process_id", "=", process.id),
                                                                    ("detected_on", ">=", since)])
        return max(3, months // 2) if ncs >= 3 else months

    def _tk_iso_last_audit_date(self, process):
        last = self.env["tk.iso.audit"].sudo().search([
            ("company_id", "=", self.company_id.id), ("process_ids", "in", process.ids),
            ("state", "in", ("in_progress", "reporting", "closed")),
        ], order="date_start desc", limit=1)
        return last.date_start

    def action_propose(self):
        """Draft audits for the processes due in the programme year that have none planned yet."""
        Audit = self.env["tk.iso.audit"]
        proposed = Audit.browse()
        for programme in self:
            year_end = fields.Date.to_date(f"{programme.year}-12-31")
            processes = self.env["tk.iso.process"].search([("company_id", "=", programme.company_id.id)])
            for process in processes:
                if Audit.search_count([("company_id", "=", programme.company_id.id), ("process_ids", "in", process.ids),
                                       ("state", "in", ("draft", "planned"))]):
                    continue
                months = programme._tk_iso_process_frequency(process)
                last = programme._tk_iso_last_audit_date(process)
                due = (last + relativedelta(months=months)) if last else fields.Date.context_today(programme)
                if due > year_end:
                    continue
                proposed |= Audit.create({
                    "title": _("Process audit: %(process)s", process=process.display_name),
                    "company_id": programme.company_id.id, "programme_id": programme.id, "audit_type": "process",
                    "process_ids": [fields.Command.set(process.ids)], "proposed": True,
                    "company_standard_id": programme.company_standard_ids[:1].id,
                    "date_start": max(due, fields.Date.context_today(programme)),
                    "scope": _("Process %(process)s, every %(months)s months (risk-based).",
                               process=process.display_name, months=months),
                })
        return proposed

    @api.model
    def _cron_propose(self):
        """Monthly: risk-based programmes propose the audits that fall due."""
        return self.sudo().search([("state", "=", "active"), ("frequency_basis", "=", "risk_based")]).action_propose()

    def action_activate(self):
        return self._iso_action_move("active")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_open_audits(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": self.name, "res_model": "tk.iso.audit",
                "view_mode": "list,kanban,form", "domain": [("programme_id", "=", self.id)],
                "context": {"default_programme_id": self.id, "default_company_id": self.company_id.id}}


class TkIsoAudit(models.Model):
    """An internal (first-party), supplier (second-party) or certification (third-party) audit.

    draft → planned (team with a qualified, independent lead) → in progress (opening meeting held,
    checklist loaded) → reporting (every line scored) → closed (each nonconformity has its NCR; the lead
    auditor signs the report). Closed audits stay open for evidence and NCR links."""
    _name = "tk.iso.audit"
    _description = "Audit"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "date_start desc, id desc"
    _check_company_auto = True
    _rec_names_search = ("name", "title")

    _iso_initial_state = "draft"
    _iso_transitions = {
        "draft": ("planned", "cancelled"),
        "planned": ("in_progress", "draft", "cancelled"),
        "in_progress": ("reporting",),
        "reporting": ("closed", "in_progress"),
    }
    _iso_sign_on = {"closed": "approved"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "reporting"
    _iso_lock_writable_fields = ("attachment_ids",)
    _iso_audited_fields = ("title", "party", "audit_type", "scope", "process_ids", "company_standard_id",
                           "date_start", "date_end", "opening_at", "closing_at", "summary", "partner_id")
    _iso_signed_fields = ("name", "title", "scope", "summary", "compliance_rate", "finding_ids")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Audit", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    programme_id = fields.Many2one("tk.iso.audit.programme", string="Programme", check_company=True, index=True)
    party = fields.Selection([
        ("first", "Internal (first party)"),
        ("second", "Supplier (second party)"),
        ("third", "Certification (third party)"),
    ], string="Party", required=True, default="first")
    audit_type = fields.Selection([
        ("system", "System"),
        ("process", "Process"),
        ("product", "Product"),
        ("supplier", "Supplier"),
        ("transition", "Transition"),
    ], string="Type", required=True, default="process")
    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard", check_company=True)
    edition_id = fields.Many2one(related="company_standard_id.edition_id", string="Edition")
    partner_id = fields.Many2one("res.partner", string="Supplier or Certification Body")
    process_ids = fields.Many2many("tk.iso.process", string="Processes", check_company=True)
    scope = fields.Text(string="Scope")
    criteria_clause_ids = fields.Many2many("tk.iso.clause", "tk_iso_audit_criteria_rel", "audit_id", "clause_id",
                                           string="Criteria Clauses")
    checklist_id = fields.Many2one("tk.iso.audit.checklist", string="Checklist",
                                   domain="[('edition_id', '=', edition_id)]")
    team_ids = fields.One2many("tk.iso.audit.team", "audit_id", string="Audit Team")
    lead_auditor_id = fields.Many2one("res.users", string="Lead Auditor", compute="_compute_lead", store=True)
    date_start = fields.Date(string="From", tracking=True)
    date_end = fields.Date(string="To")
    plan_html = fields.Html(string="Audit Plan", help="Timetable: opening meeting, processes and auditees, closing.")
    opening_at = fields.Datetime(string="Opening Meeting")
    closing_at = fields.Datetime(string="Closing Meeting")
    line_ids = fields.One2many("tk.iso.audit.line", "audit_id", string="Checklist Lines")
    finding_ids = fields.One2many("tk.iso.audit.finding", "audit_id", string="Findings")
    attachment_ids = fields.Many2many("ir.attachment", "tk_iso_audit_attachment_rel", "audit_id", "attachment_id",
                                      string="Evidence")
    scored_count = fields.Integer(compute="_compute_counts", string="Scored")
    line_count = fields.Integer(compute="_compute_counts", string="Lines")
    compliance_rate = fields.Float(string="Compliance (%)", compute="_compute_compliance_rate", store=True,
                                   digits=(5, 1), aggregator="avg")
    nc_count = fields.Integer(compute="_compute_findings", string="Nonconformities")
    finding_count = fields.Integer(compute="_compute_findings", string="Finding Count")
    summary = fields.Html(string="Conclusion",
                          help="Overall conclusion on conformity and effectiveness of the audited scope.")
    proposed = fields.Boolean(string="Proposed by the Programme", readonly=True)
    state = fields.Selection([
        ("draft", "Draft"),
        ("planned", "Planned"),
        ("in_progress", "In Progress"),
        ("reporting", "Reporting"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.audit") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for audit in self:
            audit.display_name = f"{audit.name} {audit.title}" if audit.title else audit.name

    @api.depends("team_ids.role", "team_ids.user_id")
    def _compute_lead(self):
        for audit in self:
            audit.lead_auditor_id = audit.team_ids.filtered(lambda member: member.role == "lead")[:1].user_id

    @api.depends("line_ids.score")
    def _compute_counts(self):
        for audit in self:
            audit.line_count = len(audit.line_ids)
            audit.scored_count = len(audit.line_ids.filtered(lambda line: line.score != "not_scored"))

    @api.depends("line_ids.score")
    def _compute_compliance_rate(self):
        for audit in self:
            scored = audit.line_ids.filtered(lambda line: line.score not in ("not_scored", "na"))
            compliant = scored.filtered(lambda line: line.score == "compliant")
            audit.compliance_rate = 100.0 * len(compliant) / len(scored) if scored else 0.0

    @api.depends("finding_ids.grade")
    def _compute_findings(self):
        for audit in self:
            audit.finding_count = len(audit.finding_ids)
            audit.nc_count = len(audit.finding_ids.filtered(lambda finding: finding.grade in NC_GRADES))

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_guard_planned(self):
        if not ((self.scope or "").strip() and self.date_start):
            raise ValidationError(_("Give the audit a scope and a start date."))
        if not self.lead_auditor_id:
            raise ValidationError(_("The audit team needs a lead auditor."))
        not_independent = self.team_ids.filtered(lambda member: not member.independence_ok)
        if not_independent:
            raise ValidationError(_("These team members own an audited process and cannot audit it: %(users)s.",
                                    users=", ".join(not_independent.user_id.mapped("name"))))
        if self.party == "first":
            unqualified = self.team_ids.filtered(lambda member: member.role in ("lead", "auditor")
                                                 and not member.qualified)
            if unqualified:
                raise ValidationError(_("No valid auditor qualification for %(users)s (Competence › Auditor "
                                        "Qualifications).", users=", ".join(unqualified.user_id.mapped("name"))))

    def _iso_guard_in_progress(self):
        if not self.opening_at:
            raise ValidationError(_("Record when the opening meeting took place."))
        if not self.line_ids:
            raise ValidationError(_("Load the checklist or add the questions first."))

    def _iso_guard_reporting(self):
        open_lines = self.line_ids.filtered(lambda line: line.score == "not_scored")
        if open_lines:
            raise ValidationError(_("%(count)s checklist lines are not scored yet.", count=len(open_lines)))

    def _iso_guard_closed(self):
        if not self.env.su and self.env.user != self.lead_auditor_id:
            raise ValidationError(_("Only the lead auditor %(lead)s signs the audit report.",
                                    lead=self.lead_auditor_id.name))
        missing = self.finding_ids.filtered(lambda finding: finding.grade in NC_GRADES and not finding.nc_id)
        if missing:
            raise ValidationError(_("Raise a nonconformity for each nonconformity finding: %(findings)s.",
                                    findings=", ".join(missing.mapped("name"))))
        if not self.summary or not self.summary.striptags().strip():
            raise ValidationError(_("Write the audit conclusion."))
        if not self.closing_at:
            raise ValidationError(_("Record when the closing meeting took place."))

    def action_plan(self):
        return self._iso_action_move("planned")

    def action_start(self):
        return self._iso_action_move("in_progress")

    def action_report(self):
        return self._iso_action_move("reporting")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_back_to_draft(self):
        return self._iso_action_move("draft")

    def action_load_checklist(self):
        """One line per checklist question (limited to the criteria clauses when there are any) and per criteria
        clause without a question."""
        for audit in self:
            if audit.state not in ("draft", "planned"):
                raise UserError(_("Load the checklist before the audit starts."))
            existing = set(audit.line_ids.mapped("clause_id").ids)
            criteria = audit.criteria_clause_ids
            questions = audit.checklist_id.question_ids
            if criteria:
                questions = questions.filtered(lambda question: question.clause_id in criteria)
            # an audit of one process files every line (and so every finding) under it
            process = audit.process_ids.id if len(audit.process_ids) == 1 else False
            vals_list = [{"audit_id": audit.id, "sequence": question.sequence, "clause_id": question.clause_id.id,
                          "question": question.question, "process_id": process} for question in questions
                         if question.clause_id.id not in existing]
            covered = existing | set(questions.mapped("clause_id").ids)
            for clause in criteria.filtered(lambda clause: clause.id not in covered).sorted("sort_key"):
                vals_list.append({"audit_id": audit.id, "clause_id": clause.id, "sequence": 1000,
                                  "question": clause.guidance and clause.guidance.striptags() or clause.title,
                                  "process_id": process})
            self.env["tk.iso.audit.line"].create(vals_list)
        return True

    def action_run(self):
        """The audit runner: checklist lines as large touch cards, scored with one tap."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Run %(audit)s", audit=self.name),
            "res_model": "tk.iso.audit.line",
            "view_mode": "kanban,list,form",
            "views": [(self.env.ref("tk_iso_compliance.tk_iso_audit_line_view_kanban_runner").id, "kanban"),
                      (False, "list"), (False, "form")],
            "domain": [("audit_id", "=", self.id)],
            "context": {"default_audit_id": self.id, "search_default_filter_open": 1},
        }

    def action_open_findings(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Findings: %(audit)s", audit=self.name),
                "res_model": "tk.iso.audit.finding", "view_mode": "list,form", "domain": [("audit_id", "=", self.id)],
                "context": {"default_audit_id": self.id}}

    def action_print_plan(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_audit_plan").report_action(self)

    def action_print_report(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_audit_report").report_action(self)


class TkIsoAuditTeam(models.Model):
    """A member of the audit team. Independence: an auditor never audits a process they own (ISO 19011)."""
    _name = "tk.iso.audit.team"
    _description = "Audit Team Member"
    _inherit = ["tk.iso.parent.access.mixin"]
    _order = "audit_id, role, id"
    _iso_parent_access = ("audit_id",)

    audit_id = fields.Many2one("tk.iso.audit", string="Audit", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="audit_id.company_id", store=True, index=True)
    user_id = fields.Many2one("res.users", string="Member", required=True, domain="[('share', '=', False)]")
    role = fields.Selection([
        ("lead", "Lead auditor"),
        ("auditor", "Auditor"),
        ("observer", "Observer"),
        ("expert", "Technical expert"),
    ], string="Role", required=True, default="auditor")
    independence_ok = fields.Boolean(string="Independent", compute="_compute_checks")
    qualified = fields.Boolean(string="Qualified", compute="_compute_checks")

    _sql_constraints = [
        ("audit_user_uniq", "unique(audit_id, user_id)", "A person is once in the audit team."),
    ]

    @api.depends("user_id", "role", "audit_id.process_ids.owner_id", "audit_id.company_standard_id",
                 "audit_id.date_start")
    def _compute_checks(self):
        Qualification = self.env["tk.iso.auditor.qualification"].sudo()
        for member in self:
            audit = member.audit_id
            member.independence_ok = member.role in ("observer", "expert") \
                or member.user_id not in audit.process_ids.owner_id
            day = audit.date_start or fields.Date.context_today(member)
            domain = [("user_id", "=", member.user_id.id), ("company_id", "=", audit.company_id.id),
                      "|", ("valid_until", "=", False), ("valid_until", ">=", day)]
            standard = audit.company_standard_id.standard_id
            if standard:
                domain += ["|", ("standard_ids", "=", False), ("standard_ids", "in", standard.ids)]
            if member.role == "lead":
                domain.append(("lead", "=", True))
            member.qualified = bool(member.user_id) and bool(Qualification.search_count(domain, limit=1))

    def _check_audit_open(self):
        if self.audit_id.filtered(lambda audit: audit.state not in ("draft", "planned")):
            raise UserError(_("The audit team is fixed once the audit has started."))

    @api.model_create_multi
    def create(self, vals_list):
        members = super().create(vals_list)
        members._check_audit_open()
        return members

    def write(self, vals):
        self._check_audit_open()
        return super().write(vals)

    def unlink(self):
        self._check_audit_open()
        return super().unlink()


class TkIsoAuditLine(models.Model):
    """One checklist question, scored with evidence. Scoring a nonconformity or an observation opens a finding."""
    _name = "tk.iso.audit.line"
    _description = "Audit Checklist Line"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "audit_id, sequence, id"
    _iso_parent_access = ("audit_id",)

    _iso_audited_fields = ("score", "evidence_note", "auditee_id")

    audit_id = fields.Many2one("tk.iso.audit", string="Audit", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="audit_id.company_id", store=True, index=True)
    audit_state = fields.Selection(related="audit_id.state", string="Audit Status")
    sequence = fields.Integer(default=10)
    clause_id = fields.Many2one("tk.iso.clause", string="Clause")
    clause_number = fields.Char(related="clause_id.number", string="Clause No.")
    question = fields.Text(string="What to Look For", required=True)
    process_id = fields.Many2one("tk.iso.process", string="Process")
    auditee_id = fields.Many2one("res.users", string="Auditee", domain="[('share', '=', False)]")
    score = fields.Selection(SCORES, string="Score", required=True, default="not_scored", index=True)
    evidence_note = fields.Text(string="Evidence Seen")
    attachment_ids = fields.Many2many("ir.attachment", "tk_iso_audit_line_attachment_rel", "line_id", "attachment_id",
                                      string="Photos and Files")
    finding_ids = fields.One2many("tk.iso.audit.finding", "line_id", string="Findings")

    @api.depends("clause_id.number", "question")
    def _compute_display_name(self):
        """The breadcrumb of the runner's card form: "4.1 · Internal and external issues…"."""
        for line in self:
            question = " ".join((line.question or "").split())
            if len(question) > 60:
                question = question[:60].rsplit(" ", 1)[0] + "…"
            line.display_name = " · ".join(filter(None, [line.clause_id.number, question]))

    def _check_scorable(self):
        for line in self:
            if line.audit_id.state != "in_progress":
                raise UserError(_("Score the checklist while the audit is in progress."))

    def _check_audit_open(self):
        if self.audit_id.filtered("is_locked"):
            raise UserError(_("The audit is closed: its checklist cannot change."))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_audit_open()
        return lines

    def write(self, vals):
        self._check_audit_open()
        if {"score", "question", "clause_id"} & set(vals):
            self._check_scorable()
        result = super().write(vals)
        if vals.get("score") in ("nc", "observation"):
            # also when the score is set on the form or replayed after working offline (D86), not only by a button
            self._tk_iso_open_findings(vals["score"])
        return result

    def unlink(self):
        self._check_audit_open()
        return super().unlink()

    def _tk_iso_open_findings(self, score):
        for line in self.filtered(lambda line: not line.finding_ids):
            self.env["tk.iso.audit.finding"].create({
                "audit_id": line.audit_id.id, "line_id": line.id, "clause_id": line.clause_id.id,
                "process_id": line.process_id.id, "grade": "minor" if score == "nc" else "observation",
                "statement": line.question, "evidence": line.evidence_note,
            })

    def _set_score(self, score):
        self._check_scorable()
        self.write({"score": score})
        return True

    @api.model
    def get_tk_iso_runner(self, audit_id):
        """What the runner shows beside the cards: scored / total, counts per score, and each clause's progress."""
        lines = self.search([("audit_id", "=", audit_id)])
        scores = dict(self._fields["score"]._description_selection(self.env))
        clauses = {}
        for line in lines:
            key = line.clause_id.id or 0
            entry = clauses.setdefault(key, {"id": key, "number": line.clause_id.number or "",
                                             "sort": line.clause_id.sort_key or "",
                                             "title": line.clause_id.title or _("Other questions"),
                                             "total": 0, "scored": 0})
            entry["total"] += 1
            entry["scored"] += line.score != "not_scored"
        return {
            "total": len(lines), "scored": len(lines.filtered(lambda line: line.score != "not_scored")),
            "counts": [{"key": key, "label": label, "count": len(lines.filtered(lambda line: line.score == key))}
                       for key, label in scores.items() if key != "not_scored"],
            "clauses": sorted(clauses.values(), key=lambda entry: (entry["id"] == 0, entry["sort"])),
        }

    def action_open_evidence(self):
        """From a runner card: this question's evidence note and photos, in a dialog (a phone opens its camera)."""
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id, "view_mode": "form",
                "views": [(False, "form")], "target": "new", "name": _("Evidence")}

    def action_compliant(self):
        return self._set_score("compliant")

    def action_nc(self):
        return self._set_score("nc")

    def action_observation(self):
        return self._set_score("observation")

    def action_na(self):
        return self._set_score("na")


class TkIsoAuditFinding(models.Model):
    """A finding: nonconformities (major, minor) need an NCR before the audit closes."""
    _name = "tk.iso.audit.finding"
    _description = "Audit Finding"
    _inherit = ["mail.thread", "tk.iso.audited.mixin"]
    _order = "audit_id, id"
    _check_company_auto = True

    _iso_audited_fields = ("grade", "clause_id", "process_id", "statement", "evidence", "nc_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    audit_id = fields.Many2one("tk.iso.audit", string="Audit", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="audit_id.company_id", store=True, index=True)
    line_id = fields.Many2one("tk.iso.audit.line", string="Checklist Line", ondelete="set null")
    grade = fields.Selection(GRADES, string="Grade", required=True, default="minor", tracking=True)
    clause_id = fields.Many2one("tk.iso.clause", string="Clause")
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    statement = fields.Text(string="Finding", required=True, help="The requirement and what was not met.")
    evidence = fields.Text(string="Objective Evidence")
    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", check_company=True,
                            index="btree_not_null")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.audit.finding") or "/"
        findings = super().create(vals_list)
        findings._check_audit_open()
        return findings

    def write(self, vals):
        # once the audit is closed only the link to its NCR may still be set
        if set(vals) - {"nc_id"} - {name for name in vals if name.startswith("message_")}:
            self._check_audit_open()
        return super().write(vals)

    def unlink(self):
        self._check_audit_open()
        return super().unlink()

    def _check_audit_open(self):
        if self.audit_id.filtered("is_locked"):
            raise UserError(_("The audit is closed: its findings cannot change."))

    def action_raise_ncr(self):
        """The nonconformity, with the finding's evidence, in the nonconformity register."""
        for finding in self:
            if finding.nc_id:
                continue
            if finding.grade not in NC_GRADES:
                raise UserError(_("Only nonconformity findings become nonconformities."))
            audit = finding.audit_id
            finding.nc_id = self.env["tk.iso.nonconformity"].create({
                "title": _("Audit %(audit)s: %(finding)s", audit=audit.name, finding=finding.name),
                "company_id": audit.company_id.id, "source": "audit", "nc_type": "system",
                "severity": finding.grade, "process_id": finding.process_id.id,
                "description": "\n".join(part for part in (finding.statement, finding.evidence) if part),
                "owner_id": (finding.process_id.owner_id or audit.lead_auditor_id or self.env.user).id,
                "reference": f"{audit._name},{audit.id}",
                "clause_ids": [fields.Command.set(finding.clause_id.ids)],
            })
        if len(self) == 1:
            return {"type": "ir.actions.act_window", "res_model": "tk.iso.nonconformity", "res_id": self.nc_id.id,
                    "view_mode": "form"}
        return True
