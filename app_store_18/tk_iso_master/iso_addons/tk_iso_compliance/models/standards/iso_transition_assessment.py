# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ...tools import notify
from ...tools.permits import has_permit
from .iso_clause import MAP_RELATIONS

LINE_STATUSES = [
    ("open", "Open"),
    ("in_progress", "In progress"),
    ("done", "Done"),
    ("not_needed", "Not needed"),
]
DEADLINE_NOTICE_DAYS = 90


class TkIsoTransitionAssessment(models.Model):
    """Gap assessment from one edition to the next: one line per new or changed clause."""
    _name = "tk.iso.transition.assessment"
    _description = "Transition Assessment"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin",
    ]
    _order = "id desc"
    _check_company_auto = True

    _iso_transitions = {
        "draft": ("in_progress",),
        "in_progress": ("ready",),
        "ready": ("in_progress", "transitioned"),
    }
    _iso_sign_on = {"transitioned": "approved"}
    _iso_locked_states = ("transitioned",)
    _iso_audited_fields = ("owner_id", "from_edition_id", "to_edition_id")
    _iso_signed_fields = ("company_standard_id", "from_edition_id", "to_edition_id", "name")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard We Run", required=True,
                                          ondelete="restrict", index=True)
    company_id = fields.Many2one(related="company_standard_id.company_id", store=True, index=True)
    from_edition_id = fields.Many2one("tk.iso.standard.edition", string="From Edition", required=True,
                                      ondelete="restrict")
    to_edition_id = fields.Many2one("tk.iso.standard.edition", string="To Edition", required=True,
                                    ondelete="restrict")
    deadline = fields.Date(related="company_standard_id.transition_ends_on", string="Deadline")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    line_ids = fields.One2many("tk.iso.transition.line", "assessment_id", string="Changed Clauses")
    line_count = fields.Integer(compute="_compute_progress", string="Lines")
    open_count = fields.Integer(compute="_compute_progress", string="Open")
    progress = fields.Float(compute="_compute_progress", string="Progress (%)")
    state = fields.Selection([
        ("draft", "Draft"),
        ("in_progress", "In Progress"),
        ("ready", "Ready"),
        ("transitioned", "Transitioned"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.transition.assessment") or "/"
        return super().create(vals_list)

    @api.depends("line_ids.status")
    def _compute_progress(self):
        for record in self:
            lines = record.line_ids
            finished = lines.filtered(lambda line: line.status in ("done", "not_needed"))
            record.line_count = len(lines)
            record.open_count = len(lines) - len(finished)
            record.progress = 100.0 * len(finished) / len(lines) if lines else 0.0

    @api.constrains("from_edition_id", "to_edition_id", "company_standard_id")
    def _check_editions(self):
        for record in self:
            standard = record.company_standard_id.standard_id
            if record.from_edition_id.standard_id != standard or record.to_edition_id.standard_id != standard \
                    or record.from_edition_id == record.to_edition_id:
                raise ValidationError(_("A transition goes between two editions of the standard it belongs to."))

    def _generate_lines(self):
        """One line per crosswalk row into the new edition that is not 'same', plus removed clauses."""
        Map = self.env["tk.iso.clause.map"]
        for record in self:
            rows = Map.search([
                "|",
                ("to_edition_id", "=", record.to_edition_id.id),
                "&", ("from_edition_id", "=", record.from_edition_id.id), ("relation", "=", "removed"),
            ])
            rows = rows.filtered(lambda row: row.relation != "same" and (
                not row.from_clause_id or row.from_clause_id.edition_id == record.from_edition_id))
            existing = {(line.from_clause_id.id, line.to_clause_id.id) for line in record.line_ids}
            record.line_ids = [fields.Command.create({
                "from_clause_id": row.from_clause_id.id,
                "to_clause_id": row.to_clause_id.id,
                "relation": row.relation,
                "map_note": row.note,
                "owner_id": record.owner_id.id,
            }) for row in rows if (row.from_clause_id.id, row.to_clause_id.id) not in existing]

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_guard_in_progress(self):
        if not self.line_ids:
            raise ValidationError(_("There are no changed clauses to assess. Check the crosswalk of %(edition)s.",
                                    edition=self.to_edition_id.display_name))

    def _iso_guard_ready(self):
        if self.open_count:
            raise ValidationError(_("%(count)s changed clauses are still open.", count=self.open_count))

    def _iso_guard_transitioned(self):
        if self.company_standard_id.edition_id != self.from_edition_id:
            raise ValidationError(_("%(standard)s no longer runs %(edition)s.",
                                    standard=self.company_standard_id.display_name,
                                    edition=self.from_edition_id.display_name))

    def _iso_on_enter_transitioned(self):
        """Switch the company standard to the new edition and retire the old edition's clause lines."""
        standard = self.company_standard_id.sudo()
        standard.write({"edition_id": self.to_edition_id.id, "target_edition_id": False})
        standard._load_clauses(self.to_edition_id)
        standard.applicability_ids.filtered(lambda line: line.edition_id == self.from_edition_id).write(
            {"active": False})
        if standard.state == "transitioning":
            standard._iso_move("certified", reason=_("Transition %(name)s completed", name=self.name))

    def action_start(self):
        return self._iso_action_move("in_progress")

    def action_ready(self):
        return self._iso_action_move("ready")

    def action_back_to_progress(self):
        return self._iso_action_move("in_progress")

    def action_transitioned(self):
        return self._iso_action_move("transitioned")

    def action_print_gap_report(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_transition").report_action(self)

    @api.model
    def _cron_transition_deadlines(self):
        """Weekly: a reminder on assessments with open lines when the deadline is near or past."""
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_transition")
        limit = fields.Date.today() + timedelta(days=DEADLINE_NOTICE_DAYS)
        assessments = self.sudo().search([("state", "in", ("draft", "in_progress")), ("deadline", "!=", False),
                                          ("deadline", "<=", limit)])
        for assessment in assessments:
            if not assessment.open_count or assessment.activity_ids.filtered(
                    lambda activity: activity.activity_type_id == activity_type):
                continue
            assessment.activity_schedule(
                activity_type_id=activity_type.id, date_deadline=fields.Date.today() + timedelta(days=7),
                summary=_("%(count)s changed clauses open, transition deadline %(deadline)s",
                          count=assessment.open_count, deadline=assessment.deadline),
                user_id=assessment.owner_id.id or assessment.create_uid.id)


class TkIsoTransitionLine(models.Model):
    """One new or changed clause to work through during a transition."""
    _name = "tk.iso.transition.line"
    _description = "Transition Line"
    _inherit = ["tk.iso.audited.mixin"]
    _order = "assessment_id, sort_key, id"

    _iso_audited_fields = ("finding", "owner_id", "due_date", "status", "task_id")

    assessment_id = fields.Many2one("tk.iso.transition.assessment", string="Assessment", required=True,
                                    ondelete="cascade", index=True)
    company_id = fields.Many2one(related="assessment_id.company_id", store=True, index=True)
    from_clause_id = fields.Many2one("tk.iso.clause", string="Old Clause", ondelete="restrict")
    to_clause_id = fields.Many2one("tk.iso.clause", string="New Clause", ondelete="restrict")
    sort_key = fields.Char(compute="_compute_sort_key", store=True)
    clause_label = fields.Char(string="Clause", compute="_compute_display_name")
    from_number = fields.Char(related="from_clause_id.number", string="Was")
    relation = fields.Selection(MAP_RELATIONS, string="Change", required=True)
    map_note = fields.Text(string="What Changed")
    finding = fields.Text(string="Our Finding", help="What we already do, what is missing, what we will change.")
    owner_id = fields.Many2one("res.users", string="Owner", domain="[('share', '=', False)]")
    due_date = fields.Date(string="Due")
    task_id = fields.Many2one("project.task", string="Task", ondelete="set null")
    status = fields.Selection(LINE_STATUSES, string="Status", required=True, default="open")

    @api.depends("to_clause_id.sort_key", "from_clause_id.sort_key")
    def _compute_sort_key(self):
        for line in self:
            line.sort_key = line.to_clause_id.sort_key or line.from_clause_id.sort_key

    @api.depends("to_clause_id", "from_clause_id")
    def _compute_display_name(self):
        for line in self:
            clause = line.to_clause_id or line.from_clause_id
            line.display_name = line.clause_label = f"{clause.number} {clause.title}" if clause else _("Line")

    @api.constrains("status", "finding")
    def _check_finding(self):
        for line in self:
            if line.status in ("done", "not_needed") and not (line.finding or "").strip():
                raise ValidationError(_("Record the finding before closing %(line)s.", line=line.display_name))

    def write(self, vals):
        locked = self.assessment_id.filtered("is_locked")
        if locked and not has_permit("reopen", locked):
            raise UserError(_("The transition is complete; its lines can no longer change."))
        return super().write(vals)

    def action_create_task(self):
        for line in self:
            if line.task_id:
                continue
            project = line.company_id._tk_iso_project()
            clause = line.to_clause_id or line.from_clause_id
            line.task_id = self.env["project.task"].create({
                "name": _("%(ref)s · %(clause)s %(title)s", ref=line.assessment_id.name, clause=clause.number,
                          title=clause.title),
                "project_id": project.id,
                "user_ids": [fields.Command.set(line.owner_id.ids)],
                "date_deadline": line.due_date,
                "description": line.finding or line.map_note,
                "company_id": line.company_id.id,
            })
            if line.status == "open":
                line.status = "in_progress"
        return notify(_("Task added to the ISO project."))
