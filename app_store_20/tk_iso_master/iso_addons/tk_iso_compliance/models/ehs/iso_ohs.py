# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..planning.iso_risk_matrix import RISK_LEVELS

# the hierarchy of controls (ISO 45001 8.1.2), most effective first
CONTROL_LEVELS = [
    ("elimination", "1. Elimination"),
    ("substitution", "2. Substitution"),
    ("engineering", "3. Engineering control"),
    ("administrative", "4. Administrative control"),
    ("ppe", "5. Personal protective equipment"),
]
HIGHER_CONTROLS = ("elimination", "substitution", "engineering")
SERIOUS_INCIDENTS = ("medical", "lost_time", "illness", "dangerous_occurrence", "fatality")


class TkIsoOhsHazard(models.Model):
    """A hazard to the health and safety of workers and others (ISO 45001 6.1.2): who is exposed, the risk on
    the company's risk matrix before and after controls, and the controls along the hierarchy. A high or critical
    risk controlled only by procedures or protective equipment needs a written reason why nothing higher works."""
    _name = "tk.iso.ohs.hazard"
    _description = "OH&S Hazard"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin", "tk.iso.review.mixin"]
    _order = "current_score desc, id desc"
    _check_company_auto = True
    _rec_names_search = ("name", "title", "activity")

    _iso_initial_state = "identified"
    _iso_transitions = {"identified": ("assessed", "obsolete"), "assessed": ("obsolete",)}
    _iso_locked_states = ("obsolete",)
    _iso_reopen_state = "assessed"
    _iso_audited_fields = ("title", "activity", "hazard_type", "exposed_group", "likelihood", "severity",
                           "residual_likelihood", "residual_severity", "control_justification", "obligation_ids")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Hazard", required=True, tracking=True, help="e.g. Crushing at the press brake")
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True, tracking=True)
    activity = fields.Char(string="Activity or Task", required=True)
    location = fields.Char(string="Location")
    hazard_type = fields.Selection([
        ("mechanical", "Mechanical"),
        ("physical", "Physical (noise, heat, vibration, radiation)"),
        ("chemical", "Chemical"),
        ("biological", "Biological"),
        ("ergonomic", "Ergonomic"),
        ("psychosocial", "Psychosocial (workload, harassment, stress)"),
        ("electrical", "Electrical"),
        ("fire", "Fire and explosion"),
        ("other", "Other"),
    ], string="Type", required=True, default="mechanical", tracking=True)
    routine = fields.Selection([("routine", "Routine"), ("non_routine", "Non-routine")], string="Task",
                               required=True, default="routine")
    exposed_group = fields.Char(string="Who Is Exposed", help="Operators, maintenance, contractors, visitors...")
    harm = fields.Text(string="Possible Harm")
    matrix_id = fields.Many2one("tk.iso.risk.matrix", string="Matrix", required=True, check_company=True,
                                default=lambda self: self.env["tk.iso.risk.matrix"].search(
                                    [("company_id", "=", self.env.company.id)], limit=1))
    matrix_size = fields.Integer(related="matrix_id.size")
    likelihood = fields.Integer(string="Likelihood", tracking=True, aggregator="avg")
    severity = fields.Integer(string="Severity", tracking=True, aggregator="avg")
    inherent_score = fields.Integer(string="Risk Before Controls", compute="_compute_scores", store=True,
                                    aggregator="avg")
    inherent_level = fields.Selection(RISK_LEVELS, string="Level Before Controls", compute="_compute_scores",
                                      store=True)
    residual_likelihood = fields.Integer(string="Residual Likelihood", tracking=True, aggregator="avg")
    residual_severity = fields.Integer(string="Residual Severity", tracking=True, aggregator="avg")
    residual_score = fields.Integer(string="Residual Risk", compute="_compute_scores", store=True, aggregator="avg")
    current_score = fields.Integer(string="Score", compute="_compute_scores", store=True, aggregator="avg")
    level = fields.Selection(RISK_LEVELS, string="Level", compute="_compute_scores", store=True, index=True)
    control_ids = fields.One2many("tk.iso.ohs.control", "hazard_id", string="Controls", copy=True)
    best_control = fields.Selection(CONTROL_LEVELS, string="Best Control", compute="_compute_best_control",
                                    store=True)
    control_justification = fields.Text(
        string="Why Nothing Higher",
        help="For a high or critical risk controlled only by procedures or PPE: why elimination, substitution "
             "and engineering controls are not feasible.")
    obligation_ids = fields.Many2many("tk.iso.compliance.obligation", "tk_iso_ohs_hazard_obligation_rel",
                                      "hazard_id", "obligation_id", string="Compliance Obligations",
                                      check_company=True)
    emergency_plan_id = fields.Many2one("tk.iso.emergency.plan", string="Emergency Plan", check_company=True)
    owner_id = fields.Many2one("res.users", string="Owner", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    incident_ids = fields.One2many("tk.iso.ohs.incident", "hazard_id", string="Incidents")
    incident_count = fields.Integer(compute="_compute_incident_count", string="Incident Count")
    state = fields.Selection([("identified", "Identified"), ("assessed", "Assessed"), ("obsolete", "Obsolete")],
                             string="Status", required=True, readonly=True, copy=False, default="identified",
                             tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.ohs.hazard") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for hazard in self:
            hazard.display_name = f"{hazard.name} {hazard.title}" if hazard.title else hazard.name

    @api.constrains("likelihood", "severity", "residual_likelihood", "residual_severity", "matrix_id")
    def _check_scale(self):
        for hazard in self:
            for value in (hazard.likelihood, hazard.severity, hazard.residual_likelihood, hazard.residual_severity):
                if value and not 1 <= value <= hazard.matrix_id.size:
                    raise ValidationError(_("Scores go from 1 to %(size)s on this matrix.", size=hazard.matrix_id.size))

    @api.depends("likelihood", "severity", "residual_likelihood", "residual_severity", "matrix_id.band_ids.min_score",
                 "matrix_id.band_ids.max_score", "matrix_id.band_ids.level")
    def _compute_scores(self):
        for hazard in self:
            hazard.inherent_score = (hazard.likelihood or 0) * (hazard.severity or 0)
            hazard.residual_score = (hazard.residual_likelihood or 0) * (hazard.residual_severity or 0)
            hazard.current_score = hazard.residual_score or hazard.inherent_score
            matrix = hazard.matrix_id
            hazard.inherent_level = matrix.level_for(hazard.inherent_score) if matrix and hazard.inherent_score else False
            hazard.level = matrix.level_for(hazard.current_score) if matrix and hazard.current_score else False

    @api.depends("control_ids.level")
    def _compute_best_control(self):
        order = [code for code, _label in CONTROL_LEVELS]
        for hazard in self:
            levels = [control.level for control in hazard.control_ids]
            hazard.best_control = min(levels, key=order.index) if levels else False

    @api.depends("incident_ids")
    def _compute_incident_count(self):
        for hazard in self:
            hazard.incident_count = len(hazard.incident_ids)

    def _iso_guard_assessed(self):
        if not (self.likelihood and self.severity):
            raise ValidationError(_("Rate the likelihood and severity of the risk before controls."))
        if not self.control_ids:
            raise ValidationError(_("Record the controls along the hierarchy (8.1.2)."))
        if (self.inherent_level in ("high", "critical") and self.best_control not in HIGHER_CONTROLS
                and not (self.control_justification or "").strip()):
            raise ValidationError(_("This risk is controlled only by procedures or PPE: say why elimination, "
                                    "substitution and engineering controls are not feasible."))

    def action_assess(self):
        return self._iso_action_move("assessed")

    def action_obsolete(self):
        return self._iso_action_move("obsolete")

    def action_open_incidents(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Incidents: %(hazard)s", hazard=self.name),
                "res_model": "tk.iso.ohs.incident", "view_mode": "list,form", "domain": [("hazard_id", "=", self.id)],
                "context": {"default_hazard_id": self.id}}


class TkIsoOhsControl(models.Model):
    """One control of a hazard, at its level of the hierarchy, planned or in place."""
    _name = "tk.iso.ohs.control"
    _description = "OH&S Control"
    _inherit = ["tk.iso.audited.mixin"]
    _order = "hazard_id, level, id"

    _iso_audited_fields = ("level", "description", "status", "owner_id", "due_date")

    hazard_id = fields.Many2one("tk.iso.ohs.hazard", string="Hazard", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="hazard_id.company_id", store=True, index=True)
    level = fields.Selection(CONTROL_LEVELS, string="Level", required=True, default="engineering")
    description = fields.Char(string="Control", required=True)
    status = fields.Selection([("in_place", "In place"), ("planned", "Planned")], string="Status", required=True,
                              default="in_place")
    owner_id = fields.Many2one("res.users", string="Owner", domain="[('share', '=', False)]")
    due_date = fields.Date(string="Due")

    def _check_hazard_open(self):
        if self.hazard_id.filtered("is_locked"):
            raise UserError(_("The hazard is obsolete: its controls cannot change."))

    @api.model_create_multi
    def create(self, vals_list):
        controls = super().create(vals_list)
        controls._check_hazard_open()
        return controls

    def write(self, vals):
        self._check_hazard_open()
        return super().write(vals)

    def unlink(self):
        self._check_hazard_open()
        return super().unlink()


class TkIsoOhsIncident(models.Model):
    """An incident (ISO 45001 10.2): near miss, injury, ill health or dangerous occurrence. Reported → investigating
    (immediate actions taken) → actions → closed (signed). Serious incidents need a concluded root cause analysis;
    an incident reportable to the authority needs the date and reference of the report."""
    _name = "tk.iso.ohs.incident"
    _description = "OH&S Incident"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin", "tk.iso.clause.mixin"]
    _order = "occurred_at desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "reported"
    _iso_transitions = {
        "reported": ("investigating", "cancelled"),
        "investigating": ("actions",),
        "actions": ("closed", "investigating"),
    }
    _iso_sign_on = {"closed": "closed"}
    _iso_locked_states = ("closed", "cancelled")
    _iso_reopen_state = "actions"
    _iso_audited_fields = ("title", "kind", "occurred_at", "location", "person_ids", "lost_days", "reportable",
                           "reported_on", "authority_ref", "description", "immediate_actions", "hazard_id", "rca_id",
                           "nc_id")
    _iso_signed_fields = ("name", "title", "kind", "occurred_at", "lost_days", "reportable", "rca_id", "nc_id")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    title = fields.Char(string="Incident", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("near_miss", "Near miss"),
        ("first_aid", "First aid"),
        ("medical", "Medical treatment"),
        ("lost_time", "Lost-time injury"),
        ("illness", "Work-related ill health"),
        ("dangerous_occurrence", "Dangerous occurrence"),
        ("fatality", "Fatality"),
    ], string="Kind", required=True, default="near_miss", tracking=True)
    serious = fields.Boolean(string="Serious", compute="_compute_serious", store=True)
    occurred_at = fields.Datetime(string="Occurred At", required=True, default=fields.Datetime.now)
    location = fields.Char(string="Location")
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    hazard_id = fields.Many2one("tk.iso.ohs.hazard", string="Hazard", check_company=True, index="btree_not_null")
    # people as resources, like the core's competence records: every employee has one (F9: no hr in here)
    person_ids = fields.Many2many("resource.resource", "tk_iso_ohs_incident_resource_rel", "incident_id",
                                  "resource_id", string="People Involved", domain="[('resource_type', '=', 'user')]")
    lost_days = fields.Integer(string="Days Lost")
    description = fields.Text(string="What Happened", required=True)
    immediate_actions = fields.Text(string="Immediate Actions", help="First aid, area made safe, machine stopped...")
    reportable = fields.Boolean(string="Reportable to the Authority", tracking=True)
    reported_on = fields.Date(string="Reported On")
    authority_ref = fields.Char(string="Authority Reference")
    rca_id = fields.Many2one("tk.iso.rca", string="Root Cause Analysis", check_company=True)
    nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", check_company=True)
    owner_id = fields.Many2one("res.users", string="Investigator", domain="[('share', '=', False)]", tracking=True)
    state = fields.Selection([
        ("reported", "Reported"),
        ("investigating", "Investigating"),
        ("actions", "Actions"),
        ("closed", "Closed"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="reported", tracking=True)
    active = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.ohs.incident") or "/"
        return super().create(vals_list)

    @api.depends("name", "title")
    def _compute_display_name(self):
        for incident in self:
            incident.display_name = f"{incident.name} {incident.title}" if incident.title else incident.name

    @api.depends("kind")
    def _compute_serious(self):
        for incident in self:
            incident.serious = incident.kind in SERIOUS_INCIDENTS

    @api.constrains("occurred_at")
    def _check_occurred_at(self):
        for incident in self:
            if incident.occurred_at > fields.Datetime.now():
                raise ValidationError(_("An incident cannot be reported before it happened."))

    def _iso_guard_investigating(self):
        if not (self.immediate_actions or "").strip():
            raise ValidationError(_("Record the immediate actions taken."))
        if not self.owner_id:
            raise ValidationError(_("Choose who investigates."))

    def _iso_guard_closed(self):
        if self.serious and self.rca_id.state != "concluded":
            raise ValidationError(_("A serious incident needs a concluded root cause analysis."))
        if self.reportable and not (self.reported_on and (self.authority_ref or "").strip()):
            raise ValidationError(_("Record when the incident was reported to the authority, and its reference."))
        if self.nc_id and self.nc_id.state not in ("closed", "cancelled"):
            raise ValidationError(_("Close the nonconformity %(nc)s first.", nc=self.nc_id.name))

    def action_investigate(self):
        return self._iso_action_move("investigating")

    def action_actions(self):
        return self._iso_action_move("actions")

    def action_close(self):
        return self._iso_action_move("closed")

    def action_cancel(self):
        return self._iso_action_move("cancelled")

    def action_open_rca(self):
        self.ensure_one()
        if not self.rca_id:
            self.rca_id = self.env["tk.iso.rca"].create({
                "company_id": self.company_id.id, "owner_id": (self.owner_id or self.env.user).id,
                "problem": "\n".join(part for part in (self.title, self.description) if part),
                "method": "fishbone" if self.serious else "five_whys",
            })
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.rca", "res_id": self.rca_id.id,
                "view_mode": "form"}

    def action_raise_ncr(self):
        self.ensure_one()
        if not self.nc_id:
            nc, _action = self.env["tk.iso.nonconformity"]._tk_iso_raise("incident", self, {
                "title": _("Incident %(incident)s: %(title)s", incident=self.name, title=self.title),
                "severity": "major" if self.serious else "minor", "nc_type": "process",
                "description": self.description, "process_id": self.process_id.id,
                "owner_id": (self.owner_id or self.env.user).id,
                "reference": f"{self._name},{self.id}", "rca_id": self.rca_id.id,
            })
            self.nc_id = nc
        return {"type": "ir.actions.act_window", "res_model": self.nc_id._name, "res_id": self.nc_id.id,
                "view_mode": "form"}


class TkIsoOhsConsultation(models.Model):
    """Consultation and participation of workers (ISO 45001 5.4): what was discussed with workers and their
    representatives, non-managerial workers included, and what came of it."""
    _name = "tk.iso.ohs.consultation"
    _description = "Worker Consultation"
    _inherit = ["mail.thread", "tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin",
                "tk.iso.clause.mixin"]
    _order = "held_on desc, id desc"
    _check_company_auto = True

    _iso_initial_state = "planned"
    _iso_transitions = {"planned": ("held", "cancelled")}
    _iso_locked_states = ("held", "cancelled")
    _iso_audited_fields = ("topic", "kind", "held_on", "worker_ids", "non_managerial", "outcome")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    topic = fields.Char(string="Topic", required=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("committee", "Health and safety committee"),
        ("consultation", "Consultation"),
        ("participation", "Participation"),
    ], string="Kind", required=True, default="committee",
        help="Consultation: workers' views are sought before a decision. Participation: workers take part in it.")
    subject = fields.Selection([
        ("hazards", "Hazards and risks"),
        ("controls", "Controls and their changes"),
        ("incidents", "Incidents and their investigation"),
        ("objectives", "Objectives and plans"),
        ("legal", "Legal and other requirements"),
        ("training", "Training and competence"),
        ("contractors", "Contractors and procurement"),
        ("policy", "Policy"),
        ("other", "Other"),
    ], string="Subject", required=True, default="hazards")
    held_on = fields.Date(string="Held On")
    worker_ids = fields.Many2many("resource.resource", "tk_iso_ohs_consultation_resource_rel", "consultation_id",
                                  "resource_id", string="Workers and Representatives",
                                  domain="[('resource_type', '=', 'user')]")
    non_managerial = fields.Boolean(string="Non-Managerial Workers Took Part",
                                    help="5.4: non-managerial workers are consulted and take part.")
    outcome = fields.Text(string="Outcome", help="Views given, decisions taken, actions agreed.")
    state = fields.Selection([("planned", "Planned"), ("held", "Held"), ("cancelled", "Cancelled")],
                             string="Status", required=True, readonly=True, copy=False, default="planned",
                             tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.ohs.consultation") or "/"
        return super().create(vals_list)

    def _iso_guard_held(self):
        if not (self.held_on and (self.outcome or "").strip()):
            raise ValidationError(_("Record when it was held and its outcome."))
        if not self.worker_ids:
            raise ValidationError(_("Record the workers or representatives who took part."))
        if not self.non_managerial:
            raise ValidationError(_("Consultation and participation include non-managerial workers (5.4)."))

    def action_held(self):
        return self._iso_action_move("held")

    def action_cancel(self):
        return self._iso_action_move("cancelled")


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    @api.model
    def _tk_iso_reference_models(self):
        return super()._tk_iso_reference_models() + [("tk.iso.ohs.incident", _("Incident"))]


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _tk_iso_ohs_install(self):
        return self._tk_iso_extend_kpi_models(("tk.iso.ohs.hazard", "tk.iso.ohs.incident", "tk.iso.ohs.consultation"))
