# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ...tools import notify

DIRECTIONS = [
    ("none", "Judged, not measured"),
    ("at_most", "Measured value at most the target"),
    ("at_least", "Measured value at least the target"),
]


class TkIsoCapa(models.Model):
    """A correction, corrective action, improvement or action on a risk, with a measurable effectiveness check.

    draft → planned → in progress → implemented → checking → effective (signed "verified").
    Not effective goes back to planning as the next iteration: the result of each check is kept."""
    _name = "tk.iso.capa"
    _description = "Corrective Action"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.cost.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {
        "draft": ("planned", "cancelled"),
        "planned": ("in_progress", "cancelled"),
        "in_progress": ("implemented",),
        "implemented": ("checking",),
        "checking": ("effective", "not_effective"),
        "not_effective": ("planned", "cancelled"),
    }
    _iso_sign_on = {"effective": "verified"}
    _iso_locked_states = ("effective", "cancelled")
    _iso_reopen_state = "checking"
    _iso_audited_fields = (
        "title", "action_type", "description", "owner_id", "due_date", "implemented_on", "effectiveness_criterion",
        "effectiveness_check_on", "effectiveness_direction", "effectiveness_target", "effectiveness_value",
        "effectiveness_result",
    )
    _iso_signed_fields = ("name", "title", "action_type", "iteration", "effectiveness_criterion",
                          "effectiveness_direction", "effectiveness_target", "effectiveness_value",
                          "effectiveness_result")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Action", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    action_type = fields.Selection([
        ("correction", "Correction"),
        ("corrective", "Corrective action"),
        ("improvement", "Improvement"),
        ("risk_action", "Risk action"),
    ], string="Type", required=True, default="corrective", tracking=True,
        help="Correction fixes the nonconformity; a corrective action removes its cause; "
             "a risk action (formerly \"preventive\") addresses a risk before it happens.")
    description = fields.Text(string="What Will Be Done")
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", check_company=True, index="btree_not_null",
                            ondelete="restrict")
    complaint_id = fields.Many2one("tk.iso.complaint", string="Complaint", check_company=True,
                                   index="btree_not_null")
    scar_id = fields.Many2one("tk.iso.scar", string="Supplier Corrective Action", check_company=True,
                              index="btree_not_null")
    risk_id = fields.Many2one("tk.iso.risk", string="Risk", check_company=True, index="btree_not_null")
    opportunity_id = fields.Many2one("tk.iso.opportunity", string="Opportunity", check_company=True,
                                     index="btree_not_null")
    mr_id = fields.Many2one("tk.iso.management.review", string="Management Review", check_company=True,
                            index="btree_not_null")
    effectiveness_kpi_id = fields.Many2one("tk.iso.kpi", string="Measured By KPI", check_company=True,
                                           help="Measure Now fills the measured value from this KPI, from the "
                                                "implementation date to today.")
    task_ids = fields.Many2many("project.task", "tk_iso_capa_task_rel", "capa_id", "task_id", string="Tasks",
                                check_company=True)
    iso_project_id = fields.Many2one(related="company_id.tk_iso_project_id")
    open_task_count = fields.Integer(compute="_compute_open_task_count", string="Open Tasks")
    due_date = fields.Date(string="Due Date", tracking=True)
    implemented_on = fields.Date(string="Implemented On", readonly=True, copy=False)
    needs_check = fields.Boolean(compute="_compute_needs_check")
    effectiveness_criterion = fields.Text(string="Effective When",
                                          help="What will show that the action worked, e.g. \"no weld cracks in the "
                                               "next 500 frames\".")
    effectiveness_check_on = fields.Date(string="Check On", tracking=True, index=True)
    effectiveness_direction = fields.Selection(DIRECTIONS, string="Measure", required=True, default="none")
    effectiveness_target = fields.Float(string="Target")
    effectiveness_unit = fields.Char(string="Unit", help="e.g. defects, %, days")
    effectiveness_value = fields.Float(string="Measured", copy=False, aggregator="avg")
    effectiveness_result = fields.Text(string="Result of the Check", copy=False)
    target_met = fields.Boolean(string="Target Met", compute="_compute_target_met")
    iteration = fields.Integer(string="Iteration", default=1, readonly=True, copy=False)
    iteration_ids = fields.One2many("tk.iso.capa.iteration", "capa_id", string="Earlier Checks")
    state = fields.Selection([
        ("draft", "Draft"),
        ("planned", "Planned"),
        ("in_progress", "In Progress"),
        ("implemented", "Implemented"),
        ("checking", "Checking"),
        ("effective", "Effective"),
        ("not_effective", "Not Effective"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.capa") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for capa in self:
            capa.display_name = f"{capa.name} {capa.title}" if capa.title else capa.name

    @api.depends("task_ids.is_closed")
    def _compute_open_task_count(self):
        for capa in self:
            capa.open_task_count = len(capa.task_ids.filtered(lambda task: not task.is_closed))

    @api.depends("action_type")
    def _compute_needs_check(self):
        for capa in self:
            capa.needs_check = capa.action_type != "correction"

    @api.depends("effectiveness_direction", "effectiveness_target", "effectiveness_value", "effectiveness_result")
    def _compute_target_met(self):
        for capa in self:
            direction = capa.effectiveness_direction
            if direction == "at_most":
                capa.target_met = capa.effectiveness_value <= capa.effectiveness_target
            elif direction == "at_least":
                capa.target_met = capa.effectiveness_value >= capa.effectiveness_target
            else:
                capa.target_met = bool((capa.effectiveness_result or "").strip())

    # ------------------------------------------------------------------
    # Workflow
    # ------------------------------------------------------------------
    def _iso_guard_planned(self):
        if not (self.owner_id and self.due_date and (self.description or "").strip()):
            raise ValidationError(_("Give the action an owner, a due date and say what will be done."))
        if self.needs_check:
            if not ((self.effectiveness_criterion or "").strip() and self.effectiveness_check_on):
                raise ValidationError(_("Say how and when its effectiveness will be checked."))
            if self.effectiveness_check_on < self.due_date:
                raise ValidationError(_("Check the effectiveness after the action is due, not before."))
        if self.state == "not_effective":
            last = self.iteration_ids.sorted("iteration")[-1:]
            if last and self.effectiveness_check_on and self.effectiveness_check_on <= last.checked_on:
                raise ValidationError(_("Set a new check date for the next iteration."))

    def _iso_on_enter_planned(self):
        if len(self.iteration_ids) >= self.iteration:
            # back from "not effective": the next iteration starts from a clean result
            self.write({"iteration": self.iteration + 1, "implemented_on": False, "effectiveness_value": 0.0,
                        "effectiveness_result": False})

    def _iso_guard_implemented(self):
        if self.open_task_count:
            raise ValidationError(_("%(count)s tasks of this action are still open.", count=self.open_task_count))

    def _iso_on_enter_implemented(self):
        self.implemented_on = self.company_id._tk_iso_today()

    def _iso_guard_checking(self):
        if self.needs_check and self.effectiveness_check_on > self.company_id._tk_iso_today():
            raise ValidationError(_("The effectiveness check is planned for %(day)s.", day=self.effectiveness_check_on))

    def _iso_check_result(self):
        if not (self.effectiveness_result or "").strip():
            raise ValidationError(_("Record the result of the effectiveness check."))

    def _iso_guard_effective(self):
        self._iso_check_result()
        if self.effectiveness_direction != "none" and not self.target_met:
            raise ValidationError(_("The measured value misses the target: the action is not effective."))

    def _iso_guard_not_effective(self):
        self._iso_check_result()

    def _iso_on_enter_effective(self):
        self.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_capa_check"])

    def _iso_on_enter_not_effective(self):
        self.env["tk.iso.capa.iteration"].sudo().create({
            "capa_id": self.id,
            "iteration": self.iteration,
            "criterion": self.effectiveness_criterion,
            "direction": self.effectiveness_direction,
            "target": self.effectiveness_target,
            "value": self.effectiveness_value,
            "result": self.effectiveness_result,
            "checked_on": self.company_id._tk_iso_today(),
            "checked_by_id": self.env.uid,
        })
        self.activity_feedback(["tk_iso_compliance.mail_activity_type_tk_iso_capa_check"])
        self.activity_schedule("tk_iso_compliance.mail_activity_type_tk_iso_capa_check",
                               user_id=(self.owner_id or self.env.user).id,
                               summary=_("Not effective: plan iteration %(next)s of %(capa)s",
                                         next=self.iteration + 1, capa=self.name))

    def action_plan(self):
        return self._iso_action_move("planned")

    def action_start(self):
        return self._iso_action_move("in_progress")

    def action_implemented(self):
        return self._iso_action_move("implemented")

    def action_check(self):
        return self._iso_action_move("checking")

    def action_effective(self):
        return self._iso_action_move("effective")

    def action_not_effective(self):
        return self._iso_action_move("not_effective")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_measure_kpi(self):
        """The KPI over the period since the action was implemented, as the current user."""
        for capa in self:
            if not capa.effectiveness_kpi_id:
                raise UserError(_("Choose the KPI that measures this action."))
            start = capa.implemented_on or capa.due_date or fields.Date.context_today(capa)
            value = capa.effectiveness_kpi_id._tk_iso_value(start, fields.Date.context_today(capa))
            if value is None:
                raise UserError(_("You may not read the records this KPI counts."))
            capa.effectiveness_value = value
        return True

    def action_add_task(self):
        """A task in the company's ISO project, assigned to the action's owner."""
        for capa in self:
            if capa.is_locked:
                raise UserError(_("%(capa)s is locked.", capa=capa.display_name))
            capa.task_ids = [fields.Command.link(self.env["project.task"].create({
                "name": capa.display_name,
                "project_id": capa.company_id._tk_iso_project().id,
                "user_ids": [fields.Command.set(capa.owner_id.ids)],
                "date_deadline": capa.due_date,
                "description": capa.description,
                "company_id": capa.company_id.id,
            }).id)]
        return notify(_("Task added to the ISO project."))

    def action_print(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_capa").report_action(self)

    @api.model
    def _cron_effectiveness_due(self):
        """Daily: the owner gets an activity when an implemented action reaches its check date (company day)."""
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_capa_check")
        for capa in self.sudo().search([("state", "=", "implemented")]):
            if capa.needs_check and capa.effectiveness_check_on > capa.company_id._tk_iso_today():
                continue
            if capa.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type):
                continue
            capa.activity_schedule(activity_type_id=activity_type.id, date_deadline=capa.effectiveness_check_on,
                                   user_id=(capa.owner_id or capa.create_uid).id,
                                   summary=_("Check whether %(capa)s worked", capa=capa.display_name))


class TkIsoCapaIteration(models.Model):
    """The result of an effectiveness check that failed: kept when the action is planned again."""
    _name = "tk.iso.capa.iteration"
    _description = "Corrective Action Iteration"
    _order = "capa_id, iteration"

    capa_id = fields.Many2one("tk.iso.capa", string="Action", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="capa_id.company_id", store=True, index=True)
    iteration = fields.Integer(string="Iteration", required=True, readonly=True)
    criterion = fields.Text(string="Effective When", readonly=True)
    direction = fields.Selection(DIRECTIONS, string="Measure", readonly=True)
    target = fields.Float(string="Target", readonly=True)
    value = fields.Float(string="Measured", readonly=True, aggregator="avg")
    result = fields.Text(string="Result", readonly=True)
    checked_on = fields.Date(string="Checked On", readonly=True)
    checked_by_id = fields.Many2one("res.users", string="Checked By", readonly=True)

    _sql_constraints = [
        ("capa_iteration_uniq", "unique(capa_id, iteration)", "One record per iteration."),
    ]
