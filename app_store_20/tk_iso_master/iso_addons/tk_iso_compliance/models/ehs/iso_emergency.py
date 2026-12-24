# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .iso_obligation import AREAS


class TkIsoEmergencyPlan(models.Model):
    """How the organisation prepares for and responds to an emergency (ISO 14001 / 45001 8.2): the scenario, its
    consequences, the response and the resources. The plan is approved (signed) and tested by drills on a cycle;
    a revision goes through the same approval."""
    _name = "tk.iso.emergency.plan"
    _description = "Emergency Plan"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "next_drill_on, id"
    _check_company_auto = True

    _iso_initial_state = "draft"
    _iso_transitions = {"draft": ("active", "retired"), "revision": ("active", "retired"), "active": ("retired",)}
    _iso_sign_on = {"active": "approved"}
    _iso_locked_states = ("active", "retired")
    _iso_reopen_state = "revision"
    _iso_audited_fields = ("title", "area", "scenario", "consequences", "response", "resources", "location",
                           "responsible_id", "drill_months")
    _iso_signed_fields = ("title", "scenario", "consequences", "response", "resources", "responsible_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Emergency", required=True, tracking=True, help="e.g. Fire in the paint store")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    area = fields.Selection(AREAS, string="Area", required=True, default="integrated")
    location = fields.Char(string="Site or Area")
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    scenario = fields.Text(string="Scenario", required=True)
    consequences = fields.Text(string="Possible Consequences",
                               help="To people, the environment and the site, if nothing is done.")
    response = fields.Html(string="Response", help="Step by step: alarm, evacuation, containment, who calls whom.")
    resources = fields.Text(string="Resources", help="Equipment, spill kits, extinguishers, contacts, assembly point.")
    responsible_id = fields.Many2one("res.users", string="Responsible", domain="[('share', '=', False)]",
                                     tracking=True)
    drill_months = fields.Integer(string="Drill Every (Months)", default=12, required=True)
    drill_ids = fields.One2many("tk.iso.emergency.drill", "plan_id", string="Drills and Real Events")
    drill_count = fields.Integer(compute="_compute_drill_count", string="Drill Count")
    last_drill_on = fields.Date(string="Last Drill", compute="_compute_last_drill", store=True)
    next_drill_on = fields.Date(string="Next Drill", compute="_compute_last_drill", store=True, index=True)
    state = fields.Selection([("draft", "Draft"), ("revision", "Under Revision"), ("active", "Approved"),
                              ("retired", "Retired")], string="Status", required=True, readonly=True, copy=False,
                             default="draft", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.emergency.plan") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for plan in self:
            plan.display_name = f"{plan.name} {plan.title}" if plan.title else plan.name

    @api.constrains("drill_months")
    def _check_drill_months(self):
        for plan in self:
            if not 1 <= plan.drill_months <= 36:
                raise ValidationError(_("Test the plan at least every 36 months."))

    @api.depends("drill_ids")
    def _compute_drill_count(self):
        for plan in self:
            plan.drill_count = len(plan.drill_ids)

    @api.depends("drill_ids.state", "drill_ids.date", "drill_months", "state", "state_date")
    def _compute_last_drill(self):
        for plan in self:
            done = plan.drill_ids.filtered(lambda drill: drill.state == "done")
            plan.last_drill_on = max(done.mapped("date")) if done else False
            if plan.state not in ("active", "revision"):
                plan.next_drill_on = False
            elif plan.last_drill_on:
                plan.next_drill_on = plan.last_drill_on + relativedelta(months=plan.drill_months)
            else:   # a new plan is tested within its first cycle
                start = plan.state_date.date() if plan.state_date else fields.Date.context_today(plan)
                plan.next_drill_on = start + relativedelta(months=plan.drill_months)

    def _iso_guard_active(self):
        if not (self.response and self.response.striptags().strip()):
            raise ValidationError(_("Describe the response before the plan is approved."))
        if not self.responsible_id:
            raise ValidationError(_("Name who is responsible for the plan."))

    def action_approve(self):
        return self._iso_action_move("active")

    def action_retire(self):
        return self._iso_action_move("retired")

    def action_plan_drill(self):
        self.ensure_one()
        if self.state not in ("active", "revision"):
            raise UserError(_("Drills test an approved plan."))
        drill = self.env["tk.iso.emergency.drill"].create({"plan_id": self.id,
                                                           "date": self.next_drill_on or fields.Date.context_today(self)})
        return {"type": "ir.actions.act_window", "res_model": drill._name, "res_id": drill.id, "view_mode": "form",
                "views": [(False, "form")]}

    def action_open_drills(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Drills: %(plan)s", plan=self.name),
                "res_model": "tk.iso.emergency.drill", "view_mode": "list,form",
                "domain": [("plan_id", "=", self.id)], "context": {"default_plan_id": self.id}}

    @api.model
    def _cron_drill_reminders(self):
        """Daily: an activity for the responsible person a month before a drill falls due."""
        today = fields.Date.context_today(self)
        todo = self.env.ref("mail.mail_activity_data_todo")
        plans = self.sudo().search([("state", "in", ("active", "revision")),
                                    ("next_drill_on", "<=", today + relativedelta(months=1))])
        for plan in plans.filtered(lambda record: record.responsible_id and not record.activity_ids.filtered(
                lambda activity: activity.activity_type_id == todo)):
            plan.activity_schedule("mail.mail_activity_data_todo", user_id=plan.responsible_id.id,
                                   date_deadline=max(plan.next_drill_on, today),
                                   summary=_("Run a drill of %(plan)s", plan=plan.title))
        return plans


class TkIsoEmergencyDrill(models.Model):
    """A drill of an emergency plan, or a real emergency: how the response worked and what was learned. A response
    that did not work needs its lessons and an action before the drill is closed."""
    _name = "tk.iso.emergency.drill"
    _description = "Emergency Drill"
    _inherit = ["mail.thread", "tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "planned"
    _iso_transitions = {"planned": ("done", "cancelled")}
    _iso_locked_states = ("done", "cancelled")
    _iso_lock_writable_fields = ("attachment_ids",)
    _iso_audited_fields = ("plan_id", "date", "kind", "participants", "duration_minutes", "result", "observations",
                           "lessons")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    plan_id = fields.Many2one("tk.iso.emergency.plan", string="Emergency Plan", required=True, ondelete="restrict",
                              index=True)
    company_id = fields.Many2one(related="plan_id.company_id", store=True, index=True)
    date = fields.Date(string="Date", required=True, default=fields.Date.context_today)
    kind = fields.Selection([
        ("tabletop", "Tabletop exercise"),
        ("partial", "Partial drill"),
        ("full", "Full drill"),
        ("real", "Real emergency"),
    ], string="Kind", required=True, default="full")
    participants = fields.Integer(string="Participants")
    duration_minutes = fields.Integer(string="Duration (Minutes)", help="e.g. time to evacuate or to contain.")
    result = fields.Selection([("effective", "The response worked"), ("partly", "Partly worked"),
                               ("not_effective", "Did not work")], string="Result")
    observations = fields.Text(string="What Happened")
    lessons = fields.Text(string="Lessons Learned")
    capa_ids = fields.One2many("tk.iso.capa", "drill_id", string="Actions")
    attachment_ids = fields.Many2many("ir.attachment", "tk_iso_emergency_drill_attachment_rel", "drill_id",
                                      "attachment_id", string="Photos and Reports")
    state = fields.Selection([("planned", "Planned"), ("done", "Done"), ("cancelled", "Cancelled")],
                             string="Status", required=True, readonly=True, copy=False, default="planned",
                             tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.emergency.drill") or "/"
        return super().create(vals_list)

    @api.depends("name", "plan_id")
    def _compute_display_name(self):
        for drill in self:
            drill.display_name = f"{drill.name} {drill.plan_id.title or ''}".strip()

    def _iso_guard_done(self):
        if not (self.result and (self.observations or "").strip()):
            raise ValidationError(_("Record what happened and whether the response worked."))
        if self.date > fields.Date.context_today(self):
            raise ValidationError(_("A drill cannot be recorded before it took place."))
        if self.result != "effective":
            if not (self.lessons or "").strip():
                raise ValidationError(_("Record the lessons learned."))
            if not self.capa_ids:
                raise ValidationError(_("A response that did not work needs an action to improve the plan."))

    def action_done(self):
        return self._iso_action_move("done")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_create_capa(self):
        self.ensure_one()
        capa = self.env["tk.iso.capa"].create({
            "title": _("Improve the response: %(plan)s", plan=self.plan_id.title)[:120],
            "company_id": self.company_id.id, "drill_id": self.id, "action_type": "corrective",
            "owner_id": (self.plan_id.responsible_id or self.env.user).id,
            "description": self.lessons or self.observations or self.plan_id.scenario,
            "process_id": self.plan_id.process_id.id,
        })
        return {"type": "ir.actions.act_window", "res_model": capa._name, "res_id": capa.id, "view_mode": "form"}

