# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


from ..mixins.iso_sql import create_indexes


class TkIsoObjective(models.Model):
    """A measurable objective with its plan (clause 6.2.2: what, resources, who, when, how evaluated)
    and its measurements. Phase 4 adds measurement from live Odoo data (KPI engine)."""
    _name = "tk.iso.objective"
    _description = "Objective"
    _inherit = [
        "mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
        "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin",
    ]
    _order = "date_end, id desc"
    _check_company_auto = True

    _iso_transitions = {
        "draft": ("in_progress", "cancelled"),
        "in_progress": ("achieved", "missed", "cancelled"),
    }
    _iso_locked_states = ("achieved", "missed", "cancelled")
    _iso_reopen_state = "in_progress"
    _iso_audited_fields = ("name", "kind", "target", "baseline", "unit", "direction", "date_start", "date_end",
                           "owner_id", "process_id", "policy_id")

    name = fields.Char(string="Objective", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("quality", "Quality"),
        ("environment", "Environmental"),
        ("ohs", "Occupational health and safety"),
    ], string="Kind", required=True, default="quality", tracking=True)
    policy_id = fields.Many2one("tk.iso.policy", string="Policy", check_company=True,
                                help="Objectives must be consistent with the policy.")
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    unit = fields.Char(string="Unit", help="e.g. %, days, complaints per 1,000 orders")
    direction = fields.Selection([
        ("increase", "Higher is better"),
        ("decrease", "Lower is better"),
    ], string="Direction", required=True, default="increase")
    baseline = fields.Float(string="Baseline")
    target = fields.Float(string="Target", tracking=True)
    kpi_id = fields.Many2one("tk.iso.kpi", string="Measured By KPI", check_company=True,
                             help="Approved KPIs measure the objective once per period, automatically.")
    date_start = fields.Date(string="From", default=fields.Date.context_today)
    date_end = fields.Date(string="To", tracking=True)
    plan_ids = fields.One2many("tk.iso.objective.plan", "objective_id", string="Plan")
    measurement_ids = fields.One2many("tk.iso.objective.measurement", "objective_id", string="Measurements")
    last_value = fields.Float(string="Last Value", compute="_compute_progress")
    last_measured_on = fields.Date(string="Last Measured", compute="_compute_progress")
    on_target = fields.Boolean(string="On Target", compute="_compute_progress")
    progress = fields.Float(string="Progress (%)", compute="_compute_progress")
    state = fields.Selection([
        ("draft", "Draft"),
        ("in_progress", "In Progress"),
        ("achieved", "Achieved"),
        ("missed", "Missed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.depends("measurement_ids.value", "measurement_ids.date", "target", "baseline", "direction")
    def _compute_progress(self):
        for objective in self:
            last = objective.measurement_ids.sorted(lambda m: (str(m.date or ""), m._origin.id or 0))[-1:]
            objective.last_value = last.value
            objective.last_measured_on = last.date
            if not last:
                objective.on_target = False
                objective.progress = 0.0
                continue
            if objective.direction == "increase":
                objective.on_target = last.value >= objective.target
            else:
                objective.on_target = last.value <= objective.target
            span = objective.target - objective.baseline
            done = last.value - objective.baseline
            objective.progress = max(0.0, min(100.0, 100.0 * done / span)) if span else (100.0 if objective.on_target else 0.0)

    def _iso_guard_in_progress(self):
        if not self.date_end:
            raise ValidationError(_("Set the date by which the objective is reached."))
        if not self.plan_ids:
            raise ValidationError(_("Plan how the objective is reached (clause 6.2.2) before starting."))

    def _iso_guard_achieved(self):
        if not self.on_target:
            raise ValidationError(_("The last measurement does not meet the target yet."))

    def _iso_guard_missed(self):
        if not self.measurement_ids:
            raise ValidationError(_("Record the final measurement first."))

    def action_start(self):
        return self._iso_action_move("in_progress")

    def action_achieved(self):
        return self._iso_action_move("achieved")

    def action_missed(self):
        return self._iso_action_move("missed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")


class TkIsoObjectivePlan(models.Model):
    """One action of the plan to reach an objective (clause 6.2.2)."""
    _name = "tk.iso.objective.plan"
    _description = "Objective Plan Line"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "objective_id, due_date, id"
    _iso_parent_access = ("objective_id",)

    _iso_audited_fields = ("name", "resources", "responsible_id", "due_date", "evaluation", "done")

    objective_id = fields.Many2one("tk.iso.objective", string="Objective", required=True, ondelete="cascade",
                                   index=True)
    company_id = fields.Many2one(related="objective_id.company_id", store=True, index=True)
    name = fields.Char(string="What Will Be Done", required=True)
    resources = fields.Char(string="Resources")
    responsible_id = fields.Many2one("res.users", string="Who", domain="[('share', '=', False)]")
    due_date = fields.Date(string="When")
    evaluation = fields.Char(string="How Results Are Evaluated")
    done = fields.Boolean(string="Done")


class TkIsoObjectiveMeasurement(models.Model):
    _name = "tk.iso.objective.measurement"
    _description = "Objective Measurement"
    _inherit = ["tk.iso.parent.access.mixin", "tk.iso.audited.mixin"]
    _order = "objective_id, date desc, id desc"
    _iso_parent_access = ("objective_id",)

    _iso_audited_fields = ("date", "value", "note")

    objective_id = fields.Many2one("tk.iso.objective", string="Objective", required=True, ondelete="cascade",
                                   index=True)
    company_id = fields.Many2one(related="objective_id.company_id", store=True, index=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    value = fields.Float(string="Value", required=True, aggregator="avg")
    note = fields.Char(string="Note")
    period = fields.Char(string="Period", readonly=True, help="Set for measurements taken by a KPI.")
    kpi_id = fields.Many2one("tk.iso.kpi", string="KPI", readonly=True, ondelete="set null")

    def init(self):
        super().init()
        create_indexes(self.env.cr, self._table, (("objective_period_uniq", "(objective_id, period) WHERE period IS NOT NULL", True),))
