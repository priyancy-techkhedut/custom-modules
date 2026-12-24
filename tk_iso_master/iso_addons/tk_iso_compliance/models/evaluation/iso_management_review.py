# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ...tools import notify

# 9.3.2 inputs (9001:2015 and 2026), plus the quality culture evidence asked for by 9001:2026 (P0-6)
INPUTS = [
    ("previous_actions", "Status of actions from previous management reviews"),
    ("context", "Changes in external and internal issues, including climate change"),
    ("satisfaction", "Customer satisfaction and feedback from relevant interested parties"),
    ("objectives", "Extent to which quality objectives have been met"),
    ("process_performance", "Process performance and conformity of products and services"),
    ("nonconformities", "Nonconformities and corrective actions"),
    ("monitoring", "Monitoring and measurement results"),
    ("audits", "Audit results"),
    ("suppliers", "Performance of external providers"),
    ("resources", "Adequacy of resources"),
    ("risks", "Effectiveness of actions taken to address risks and opportunities"),
    ("improvement", "Opportunities for improvement"),
    ("culture", "Quality culture and ethical behaviour: concerns raised and acted on"),
]
OUTPUT_KINDS = [
    ("improvement", "Opportunity for improvement"),
    ("system_change", "Change to the management system"),
    ("resources", "Resource need"),
]


class TkIsoManagementReview(models.Model):
    """Management review (9.3): inputs prepared from the system's own data, discussed in the meeting,
    decisions recorded as outputs with owners, minutes signed by the chair.

    draft → scheduled (chair, attendees, date; inputs prepared, KPI snapshot taken) → held (every input
    discussed) → closed (conclusion written, outputs owned, minutes signed by the chair)."""
    _name = "tk.iso.management.review"
    _description = "Management Review"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "meeting_at desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {
        "draft": ("scheduled", "cancelled"),
        "scheduled": ("held", "draft", "cancelled"),
        "held": ("closed", "scheduled"),
    }
    _iso_sign_on = {"closed": "approved"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "held"
    _iso_audited_fields = ("title", "period_from", "period_to", "meeting_at", "chair_id", "attendee_ids",
                           "conclusion", "snapshot_id")
    _iso_signed_fields = ("name", "period_from", "period_to", "conclusion", "input_ids", "output_ids", "snapshot_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Review", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    company_standard_ids = fields.Many2many("tk.iso.company.standard", string="Standards", check_company=True)
    period_from = fields.Date(string="Period From", required=True)
    period_to = fields.Date(string="Period To", required=True)
    meeting_at = fields.Datetime(string="Meeting", tracking=True)
    chair_id = fields.Many2one("res.users", string="Chair", domain="[('share', '=', False)]", tracking=True,
                               help="Top management: signs the minutes.")
    attendee_ids = fields.Many2many("res.users", "tk_iso_mr_attendee_rel", "review_id", "user_id",
                                    string="Attendees", domain="[('share', '=', False)]")
    input_ids = fields.One2many("tk.iso.mr.input", "review_id", string="Inputs")
    output_ids = fields.One2many("tk.iso.mr.output", "review_id", string="Decisions")
    snapshot_id = fields.Many2one("tk.iso.kpi.snapshot", string="KPI Snapshot", readonly=True)
    snapshot_html = fields.Html(related="snapshot_id.values_html", string="KPIs at the Review")
    conclusion = fields.Html(string="Conclusion",
                             help="Is the system suitable, adequate, effective and aligned with the strategic direction?")
    capa_ids = fields.One2many("tk.iso.capa", "mr_id", string="Actions")
    state = fields.Selection([
        ("draft", "Draft"),
        ("scheduled", "Scheduled"),
        ("held", "Held"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.management.review") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for review in self:
            review.display_name = f"{review.name} {review.title}" if review.title else review.name

    @api.constrains("period_from", "period_to")
    def _check_period(self):
        for review in self:
            if review.period_to < review.period_from:
                raise ValidationError(_("The review period ends before it starts."))

    # ------------------------------------------------------------------
    # Inputs prepared from the system's records
    # ------------------------------------------------------------------
    def _tk_iso_input_summaries(self):
        """{input code: summary text} for the review period. Counts use sudo: the review sees the whole system."""
        self.ensure_one()
        env, company = self.env, self.company_id
        start, end = self.period_from, self.period_to
        in_period = [("company_id", "=", company.id)]

        def count(model, domain):
            return env[model].sudo().search_count(in_period + domain)

        previous = self.search([("company_id", "=", company.id), ("state", "=", "closed"), ("id", "!=", self.id),
                                ("period_to", "<", start)], order="period_to desc", limit=1)
        open_outputs = previous.output_ids.filtered(lambda output: not output.done)
        complaints = env["tk.iso.complaint"].sudo().search(in_period + [("received_at", ">=", start),
                                                                        ("received_at", "<=", end)])
        ratings = [int(rating) for rating in complaints.mapped("rating") if rating]
        objectives = env["tk.iso.objective"].sudo().search(in_period + [("state", "in", ("in_progress", "achieved",
                                                                                         "missed"))])
        ncs = env["tk.iso.nonconformity"].sudo().search(in_period + [("detected_on", ">=", start),
                                                                     ("detected_on", "<=", end)])
        by_process = {}
        for nc in ncs:
            by_process[nc.process_id.display_name or _("no process")] = by_process.get(
                nc.process_id.display_name or _("no process"), 0) + 1
        audits = env["tk.iso.audit"].sudo().search(in_period + [("state", "=", "closed"), ("date_start", ">=", start),
                                                                ("date_start", "<=", end)])
        findings = audits.finding_ids
        evaluations = env["tk.iso.supplier.evaluation"].sudo().search(in_period + [("state", "=", "done"),
                                                                                   ("period_to", ">=", start),
                                                                                   ("period_to", "<=", end)])
        gaps = env["tk.iso.competence.matrix"].sudo().search_count(
            in_period + [("status", "in", ("missing", "expired", "below"))])
        overdue_calibrations = count("tk.iso.equipment", [("calibration_status", "=", "overdue")])
        risks = env["tk.iso.risk"].sudo().search(in_period + [("state", "!=", "closed")])
        concerns = env["tk.iso.concern"].sudo().search(in_period + [("create_date", ">=", start),
                                                                    ("create_date", "<=", fields.Datetime.to_datetime(end).replace(hour=23, minute=59))])
        snapshot = self.snapshot_id._tk_iso_values() if self.snapshot_id else {}
        return {
            "previous_actions": _("%(done)s of %(total)s decisions of %(review)s are done; open: %(open)s.",
                                  done=len(previous.output_ids) - len(open_outputs), total=len(previous.output_ids),
                                  review=previous.display_name, open=", ".join(open_outputs.mapped("decision")) or "-")
            if previous else _("First management review: no earlier decisions."),
            "context": _("%(changed)s context issues changed in the period, %(climate)s of them climate-related.",
                         changed=count("tk.iso.context.issue", [("write_date", ">=", start)]),
                         climate=count("tk.iso.context.issue", [("write_date", ">=", start),
                                                                ("climate_relevant", "=", True)])),
            "satisfaction": _("%(count)s complaints (%(justified)s justified, %(late)s acknowledged late); "
                              "average satisfaction %(rating)s of 5.",
                              count=len(complaints), justified=len(complaints.filtered("justified")),
                              late=len(complaints.filtered("deadline_missed")),
                              rating=round(sum(ratings) / len(ratings), 1) if ratings else "-"),
            "objectives": _("%(on)s of %(total)s objectives on target.",
                            on=len(objectives.filtered("on_target")), total=len(objectives)),
            "process_performance": _("Nonconformities by process: %(lines)s.",
                                     lines=", ".join(f"{name} {number}" for name, number in sorted(by_process.items()))
                                     or "-"),
            "nonconformities": _("%(raised)s nonconformities raised (%(repeat)s repeats), %(closed)s closed; "
                                 "%(effective)s actions verified effective, %(failed)s checks failed.",
                                 raised=len(ncs), repeat=len(ncs.filtered("recurrence_of_id")),
                                 closed=len(ncs.filtered(lambda nc: nc.state == "closed")),
                                 effective=count("tk.iso.capa", [("state", "=", "effective"),
                                                                 ("write_date", ">=", start)]),
                                 failed=env["tk.iso.capa.iteration"].sudo().search_count(
                                     [("company_id", "=", company.id), ("checked_on", ">=", start),
                                      ("checked_on", "<=", end)])),
            "monitoring": _("KPI snapshot %(period)s: %(on)s of %(total)s KPIs on target.",
                            period=self.snapshot_id.period or "-",
                            on=len([item for item in snapshot.values() if item.get("on_target")]),
                            total=len(snapshot)) if snapshot else _("No KPI snapshot."),
            "audits": _("%(audits)s audits closed; findings: %(major)s major, %(minor)s minor, %(obs)s observations, "
                        "%(ofi)s opportunities.", audits=len(audits),
                        major=len(findings.filtered(lambda finding: finding.grade == "major")),
                        minor=len(findings.filtered(lambda finding: finding.grade == "minor")),
                        obs=len(findings.filtered(lambda finding: finding.grade == "observation")),
                        ofi=len(findings.filtered(lambda finding: finding.grade == "ofi"))),
            "suppliers": _("%(count)s supplier evaluations, average score %(score)s; %(scars)s corrective action "
                           "requests.", count=len(evaluations),
                           score=round(sum(evaluations.mapped("total_score")) / len(evaluations), 1)
                           if evaluations else "-",
                           scars=count("tk.iso.scar", [("create_date", ">=", start)])),
            "resources": _("%(gaps)s competence gaps in the matrix; %(overdue)s instruments overdue for calibration.",
                           gaps=gaps, overdue=overdue_calibrations),
            "risks": _("%(open)s open risks (%(high)s high or critical); %(actions)s risk actions verified effective.",
                       open=len(risks), high=len(risks.filtered(lambda risk: risk.level in ("high", "critical"))),
                       actions=count("tk.iso.capa", [("action_type", "=", "risk_action"), ("state", "=", "effective")])),
            "improvement": _("%(open)s opportunities being evaluated or pursued.",
                             open=count("tk.iso.opportunity", [("state", "in", ("evaluated", "pursuing"))])),
            "culture": _("%(count)s concerns raised (%(anonymous)s anonymous), %(closed)s closed with feedback.",
                         count=len(concerns), anonymous=len(concerns.filtered("anonymous")),
                         closed=len(concerns.filtered(lambda concern: concern.state == "closed"))),
        }

    def action_prepare_inputs(self):
        """(Re)write the prepared summaries; discussion notes stay as they are."""
        for review in self:
            if review.state not in ("draft", "scheduled"):
                raise UserError(_("Inputs are prepared before the meeting."))
            summaries = review._tk_iso_input_summaries()
            existing = {line.code: line for line in review.input_ids}
            for sequence, (code, _label) in enumerate(INPUTS, 1):
                if code in existing:
                    existing[code].summary = summaries.get(code)
                else:
                    self.env["tk.iso.mr.input"].create({"review_id": review.id, "code": code, "sequence": sequence,
                                                        "summary": summaries.get(code)})
        return True

    def _iso_guard_scheduled(self):
        if not (self.meeting_at and self.chair_id):
            raise ValidationError(_("Set the meeting date and the chair."))

    def _iso_on_enter_scheduled(self):
        # the inputs are prepared with Prepare Inputs, when the chair chooses (often just before the meeting)
        if not self.snapshot_id:
            self.snapshot_id = self.env["tk.iso.kpi.snapshot"]._tk_iso_take(self.company_id, "on_demand")

    def _iso_guard_held(self):
        missing = self.input_ids.filtered(lambda line: line.mandatory and not (line.discussion or "").strip())
        if missing or not self.input_ids:
            raise ValidationError(_("Record the discussion of every input: %(inputs)s.",
                                    inputs=", ".join(missing.mapped("name")) or _("prepare the inputs")))

    def _iso_guard_closed(self):
        if not self.env.su and self.env.user != self.chair_id:
            raise ValidationError(_("The chair %(chair)s signs the minutes.", chair=self.chair_id.name))
        if not self.conclusion or not self.conclusion.striptags().strip():
            raise ValidationError(_("Write the conclusion on suitability, adequacy, effectiveness and alignment."))
        unowned = self.output_ids.filtered(lambda output: not (output.owner_id and output.due_date))
        if unowned:
            raise ValidationError(_("Give every decision an owner and a due date."))

    def action_schedule(self):
        return self._iso_action_move("scheduled")

    def action_held(self):
        return self._iso_action_move("held")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_print(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_management_review").report_action(self)


class TkIsoMrInput(models.Model):
    """One 9.3.2 input: a summary prepared from the data and what was said about it in the meeting."""
    _name = "tk.iso.mr.input"
    _description = "Management Review Input"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "review_id, sequence, id"
    _iso_parent_access = ("review_id",)

    _iso_audited_fields = ("summary", "discussion")

    review_id = fields.Many2one("tk.iso.management.review", string="Review", required=True, ondelete="cascade",
                                index=True)
    company_id = fields.Many2one(related="review_id.company_id", store=True, index=True)
    sequence = fields.Integer(default=10)
    code = fields.Selection(INPUTS, string="Input", required=True)
    name = fields.Char(string="Topic", compute="_compute_name")
    mandatory = fields.Boolean(default=True)
    summary = fields.Text(string="From the System")
    discussion = fields.Text(string="Discussion")

    _sql_constraints = [
        ("review_code_uniq", "unique(review_id, code)", "Each input appears once per review."),
    ]

    @api.depends("code")
    def _compute_name(self):
        labels = dict(self._fields["code"]._description_selection(self.env))
        for line in self:
            line.name = labels.get(line.code, "")

    def _check_review_open(self):
        if self.review_id.filtered("is_locked"):
            raise UserError(_("The minutes are signed: the inputs cannot change."))

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._check_review_open()
        return lines

    def write(self, vals):
        self._check_review_open()
        return super().write(vals)

    def unlink(self):
        self._check_review_open()
        return super().unlink()


class TkIsoMrOutput(models.Model):
    """A 9.3.3 decision with its owner, due date and the action, change or task that carries it out."""
    _name = "tk.iso.mr.output"
    _description = "Management Review Decision"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "review_id, sequence, id"
    _iso_parent_access = ("review_id",)

    _iso_audited_fields = ("kind", "decision", "owner_id", "due_date", "capa_id", "change_request_id", "task_id")

    review_id = fields.Many2one("tk.iso.management.review", string="Review", required=True, ondelete="cascade",
                                index=True)
    company_id = fields.Many2one(related="review_id.company_id", store=True, index=True)
    sequence = fields.Integer(default=10)
    kind = fields.Selection(OUTPUT_KINDS, string="Kind", required=True, default="improvement")
    decision = fields.Text(string="Decision", required=True)
    owner_id = fields.Many2one("res.users", string="Owner", domain="[('share', '=', False)]")
    due_date = fields.Date(string="Due")
    capa_id = fields.Many2one("tk.iso.capa", string="Action", ondelete="set null")
    change_request_id = fields.Many2one("tk.iso.change.request", string="Change Request", ondelete="set null")
    task_id = fields.Many2one("project.task", string="Task", ondelete="set null")
    done = fields.Boolean(string="Done", compute="_compute_done")

    @api.depends("capa_id.state", "change_request_id.state", "task_id.is_closed")
    def _compute_done(self):
        for output in self:
            output.done = (output.capa_id.state == "effective" or output.change_request_id.state == "closed"
                           or bool(output.task_id and output.task_id.is_closed))

    def _check_review_open(self):
        # the follow-up links may be set after signing; the decisions themselves may not change
        if self.review_id.filtered("is_locked"):
            raise UserError(_("The minutes are signed: the decisions cannot change."))

    @api.model_create_multi
    def create(self, vals_list):
        outputs = super().create(vals_list)
        outputs._check_review_open()
        return outputs

    def write(self, vals):
        if set(vals) - {"capa_id", "change_request_id", "task_id"}:
            self._check_review_open()
        return super().write(vals)

    def unlink(self):
        self._check_review_open()
        return super().unlink()

    def action_create_capa(self):
        for output in self.filtered(lambda output: not output.capa_id):
            review = output.review_id
            output.capa_id = self.env["tk.iso.capa"].create({
                "title": output.decision[:120], "company_id": review.company_id.id, "mr_id": review.id,
                "action_type": "improvement", "owner_id": (output.owner_id or self.env.user).id,
                "due_date": output.due_date, "description": output.decision,
            })
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.capa", "res_id": self[:1].capa_id.id,
                "view_mode": "form"} if len(self) == 1 else True

    def action_create_change(self):
        for output in self.filtered(lambda output: not output.change_request_id):
            output.change_request_id = self.env["tk.iso.change.request"].create({
                "title": output.decision[:120], "company_id": output.review_id.company_id.id,
                "owner_id": (output.owner_id or self.env.user).id, "description": output.decision,
                "reason": _("Decision of management review %(review)s", review=output.review_id.name),
            })
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.change.request",
                "res_id": self[:1].change_request_id.id, "view_mode": "form"} if len(self) == 1 else True

    def action_create_task(self):
        for output in self.filtered(lambda output: not output.task_id):
            company = output.review_id.company_id
            output.task_id = self.env["project.task"].create({
                "name": output.decision[:120], "project_id": company._tk_iso_project().id,
                "user_ids": [fields.Command.set(output.owner_id.ids)], "date_deadline": output.due_date,
                "company_id": company.id, "description": output.decision,
            })
        return notify(_("Task added to the ISO project."))
