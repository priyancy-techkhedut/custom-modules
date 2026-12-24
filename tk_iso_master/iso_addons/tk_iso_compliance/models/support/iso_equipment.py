# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

DUE_NOTICE_DAYS = 14


class TkIsoEquipment(models.Model):
    """Monitoring and measuring equipment (clause 7.1.5): tolerance, calibration interval and status.

    An out-of-tolerance calibration takes it out of use (status "Out of Tolerance") until the impact
    on earlier measurements is assessed and decided (P0-9)."""
    _name = "tk.iso.equipment"
    _description = "Measuring Equipment"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.audited.mixin",
                "tk.iso.clause.mixin"]
    _order = "code"
    _check_company_auto = True
    _rec_names_search = ("code", "name", "serial_no")

    _iso_initial_state = "in_service"
    _iso_transitions = {
        "in_service": ("oot", "out_of_service"),
        "oot": ("in_service", "out_of_service"),
        "out_of_service": ("in_service",),
    }
    _iso_audited_fields = ("code", "name", "serial_no", "location", "tolerance", "uncertainty", "interval_days",
                           "owner_id", "process_id")

    code = fields.Char(string="Equipment ID", required=True, tracking=True)
    name = fields.Char(string="Description", required=True, tracking=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    kind = fields.Selection([
        ("gauge", "Gauge"),
        ("instrument", "Measuring instrument"),
        ("test", "Test equipment"),
        ("software", "Measuring software"),
        ("other", "Other"),
    ], string="Kind", required=True, default="instrument")
    serial_no = fields.Char(string="Serial No.")
    location = fields.Char(string="Location")
    process_id = fields.Many2one("tk.iso.process", string="Process", check_company=True)
    owner_id = fields.Many2one("res.users", string="Responsible", default=lambda self: self.env.user,
                               domain="[('share', '=', False)]", tracking=True)
    range_text = fields.Char(string="Range", help="e.g. 0-150 mm")
    unit = fields.Char(string="Unit", help="e.g. mm, bar, °C")
    tolerance = fields.Float(string="Tolerance (±)", digits=(16, 4), required=True, tracking=True,
                             help="Largest acceptable error, in the unit above.")
    uncertainty = fields.Float(string="Uncertainty (±)", digits=(16, 4))
    interval_days = fields.Integer(string="Calibrate Every (Days)", required=True, default=365, tracking=True)
    calibration_ids = fields.One2many("tk.iso.calibration", "equipment_id", string="Calibrations")
    oot_ids = fields.One2many("tk.iso.oot.assessment", "equipment_id", string="Out-of-Tolerance Assessments")
    last_calibrated_on = fields.Date(string="Last Calibrated", compute="_compute_calibration_dates", store=True)
    next_due_on = fields.Date(string="Next Due", compute="_compute_calibration_dates", store=True, index=True)
    calibration_status = fields.Selection([
        ("ok", "Calibrated"),
        ("due", "Due soon"),
        ("overdue", "Overdue"),
        ("never", "Never calibrated"),
    ], string="Calibration", compute="_compute_calibration_status", search="_search_calibration_status")
    state = fields.Selection([
        ("in_service", "In Service"),
        ("oot", "Out of Tolerance"),
        ("out_of_service", "Out of Service"),
    ], string="Status", required=True, readonly=True, copy=False, default="in_service", tracking=True)
    left_service_on = fields.Date(string="Out of Use Since", readonly=True, copy=False,
                                  help="Last day it could be used for measurements before it left service.")
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("company_code_uniq", "unique(company_id, code)", "Equipment IDs are unique per company."),
    ]

    @api.depends("code", "name")
    def _compute_display_name(self):
        for equipment in self:
            equipment.display_name = f"[{equipment.code}] {equipment.name}"

    @api.depends("calibration_ids.state", "calibration_ids.performed_on", "interval_days")
    def _compute_calibration_dates(self):
        for equipment in self:
            done = equipment.calibration_ids.filtered(lambda calibration: calibration.state == "done")
            last = max(done.mapped("performed_on"), default=False)
            equipment.last_calibrated_on = last
            equipment.next_due_on = last + timedelta(days=equipment.interval_days) if last else False

    @api.depends("next_due_on")
    def _compute_calibration_status(self):
        today = fields.Date.context_today(self)
        for equipment in self:
            if not equipment.next_due_on:
                equipment.calibration_status = "never"
            elif equipment.next_due_on < today:
                equipment.calibration_status = "overdue"
            elif equipment.next_due_on <= today + timedelta(days=DUE_NOTICE_DAYS):
                equipment.calibration_status = "due"
            else:
                equipment.calibration_status = "ok"

    def _search_calibration_status(self, operator, value):
        if operator != "=":
            return NotImplemented
        today = fields.Date.context_today(self)
        notice = today + timedelta(days=DUE_NOTICE_DAYS)
        return {
            "never": [("next_due_on", "=", False)],
            "overdue": [("next_due_on", "<", today)],
            "due": [("next_due_on", ">=", today), ("next_due_on", "<=", notice)],
            "ok": [("next_due_on", ">", notice)],
        }.get(value, [])

    @api.constrains("tolerance", "interval_days")
    def _check_values(self):
        for equipment in self:
            if equipment.tolerance <= 0 or equipment.interval_days <= 0:
                raise ValidationError(_("Tolerance and calibration interval must be greater than zero."))

    def _iso_last_calibration(self):
        self.ensure_one()
        return self.calibration_ids.filtered(lambda calibration: calibration.state == "done").sorted(
            lambda calibration: (calibration.performed_on, calibration.id))[-1:]

    def _iso_guard_in_service(self):
        open_assessments = self.oot_ids.filtered(lambda assessment: assessment.state != "decided")
        if open_assessments:
            raise ValidationError(_("Decide the out-of-tolerance assessment %(name)s first.",
                                    name=", ".join(open_assessments.mapped("name"))))
        last = self._iso_last_calibration()
        if not last or not last.left_in_tolerance:
            raise ValidationError(_("The last calibration must leave %(equipment)s within tolerance.",
                                    equipment=self.display_name))
        if self.state == "out_of_service" and last.performed_on < (self.state_date.date() if self.state_date else last.performed_on):
            raise ValidationError(_("Calibrate %(equipment)s again before returning it to service.",
                                    equipment=self.display_name))

    def _iso_on_enter_in_service(self):
        self.left_service_on = False

    def _iso_on_enter_oot(self):
        if not self.left_service_on:
            self.left_service_on = self.company_id._tk_iso_today()

    _iso_on_enter_out_of_service = _iso_on_enter_oot

    def action_return_to_service(self):
        return self._iso_action_move("in_service")

    def action_out_of_service(self):
        return self._iso_action_move("out_of_service")

    def action_new_calibration(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Calibration"),
            "res_model": "tk.iso.calibration",
            "view_mode": "form",
            "context": {"default_equipment_id": self.id},
        }

    def action_print_log(self):
        return self.env.ref("tk_iso_compliance.action_report_tk_iso_calibration_log").report_action(self)

    @api.model
    def _cron_calibration_due(self):
        """Daily: an activity to the responsible person when calibration is due within two weeks or overdue."""
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_calibrate")
        limit = fields.Date.today() + timedelta(days=DUE_NOTICE_DAYS)
        for equipment in self.sudo().search([("state", "=", "in_service"), ("next_due_on", "<=", limit)]):
            if equipment.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type):
                continue
            equipment.activity_schedule(activity_type_id=activity_type.id, date_deadline=equipment.next_due_on,
                                        user_id=equipment.owner_id.id or equipment.create_uid.id,
                                        summary=_("Calibrate %(equipment)s", equipment=equipment.display_name))


class TkIsoCalibration(models.Model):
    """One calibration: the error found before any adjustment (as found) and after it (as left)."""
    _name = "tk.iso.calibration"
    _description = "Calibration"
    _inherit = ["mail.thread", "tk.iso.workflow.mixin", "tk.iso.lock.mixin", "tk.iso.audited.mixin"]
    _order = "performed_on desc, id desc"
    _check_company_auto = True

    _iso_transitions = {"draft": ("done", "cancelled")}
    _iso_locked_states = ("done", "cancelled")
    _iso_audited_fields = ("performed_on", "performed_by_id", "lab_id", "certificate_no", "certificate_file",
                           "as_found_error", "as_left_error", "tolerance_used", "traceability")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    equipment_id = fields.Many2one("tk.iso.equipment", string="Equipment", required=True, ondelete="restrict",
                                   index=True)
    company_id = fields.Many2one(related="equipment_id.company_id", store=True, index=True)
    unit = fields.Char(related="equipment_id.unit")
    performed_on = fields.Date(string="Calibrated On", required=True, default=fields.Date.context_today)
    performed_by_id = fields.Many2one("res.users", string="Calibrated By", default=lambda self: self.env.user,
                                      domain="[('share', '=', False)]")
    external = fields.Boolean(string="External Laboratory")
    lab_id = fields.Many2one("res.partner", string="Laboratory")
    certificate_no = fields.Char(string="Certificate No.")
    certificate_file = fields.Binary(string="Certificate", attachment=True)
    certificate_file_name = fields.Char(string="Certificate File Name")
    traceability = fields.Char(string="Traceable To", help="Reference standard or national standard used.")
    as_found_error = fields.Float(string="Error As Found", digits=(16, 4),
                                  help="Largest error measured before any adjustment.")
    as_left_error = fields.Float(string="Error As Left", digits=(16, 4),
                                 help="Largest error after adjustment (equal to as found when nothing was adjusted).")
    tolerance_used = fields.Float(string="Tolerance (±)", digits=(16, 4), compute="_compute_tolerance_used",
                                  store=True, readonly=False, help="The equipment's tolerance at the time.")
    result = fields.Selection([
        ("pass", "Within tolerance"),
        ("adjusted", "Within tolerance, adjusted"),
        ("oot", "Out of tolerance as found"),
    ], string="Result", compute="_compute_result", store=True)
    left_in_tolerance = fields.Boolean(string="Left Within Tolerance", compute="_compute_result", store=True)
    oot_assessment_ids = fields.One2many("tk.iso.oot.assessment", "calibration_id")
    oot_assessment_id = fields.Many2one("tk.iso.oot.assessment", string="Out-of-Tolerance Assessment",
                                        compute="_compute_oot_assessment_id")
    state = fields.Selection([
        ("draft", "Draft"),
        ("done", "Done"),
        ("cancelled", "Cancelled"),
    ], string="Status", required=True, readonly=True, copy=False, default="draft", tracking=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.calibration") or "/"
        return super().create(vals_list)

    @api.depends("equipment_id.tolerance")
    def _compute_tolerance_used(self):
        for calibration in self:
            if calibration.state == "draft" or not calibration.tolerance_used:
                calibration.tolerance_used = calibration.equipment_id.tolerance

    @api.depends("as_found_error", "as_left_error", "tolerance_used")
    def _compute_result(self):
        for calibration in self:
            tolerance = calibration.tolerance_used
            found, left = abs(calibration.as_found_error), abs(calibration.as_left_error)
            calibration.left_in_tolerance = left <= tolerance
            if found > tolerance:
                calibration.result = "oot"
            elif calibration.as_left_error != calibration.as_found_error:
                calibration.result = "adjusted"
            else:
                calibration.result = "pass"

    @api.depends("oot_assessment_ids")
    def _compute_oot_assessment_id(self):
        for calibration in self:
            calibration.oot_assessment_id = calibration.oot_assessment_ids[:1]

    def _iso_guard_done(self):
        if self.external and not (self.lab_id and self.certificate_no):
            raise ValidationError(_("Record the laboratory and its certificate number."))
        if not self.tolerance_used:
            raise ValidationError(_("The equipment has no tolerance."))

    def _iso_on_enter_done(self):
        """Found out of tolerance: assess what was measured with it since the previous calibration.

        The period ends when it left service. Not used since the previous calibration (it was already out of
        tolerance, or out of service): that calibration's own result covers the period, so nothing to assess."""
        if self.result != "oot":
            return
        equipment = self.equipment_id
        previous = equipment.calibration_ids.filtered(
            lambda calibration: calibration.state == "done" and calibration != self
            and calibration.performed_on <= self.performed_on).sorted(
            lambda calibration: (calibration.performed_on, calibration.id))[-1:]
        in_use_until = self.performed_on if equipment.state == "in_service" else equipment.left_service_on
        if previous and in_use_until and in_use_until <= previous.performed_on:
            return
       
        self.env["tk.iso.oot.assessment"].create({
            "calibration_id": self.id,
            "equipment_id": equipment.id,
            "window_from": previous.performed_on,
            "window_to": in_use_until or self.performed_on,
            "owner_id": equipment.owner_id.id,
        })
        if equipment.state == "in_service":
            equipment.left_service_on = self.performed_on
            equipment._iso_move("oot", reason=_("Out of tolerance as found in %(calibration)s", calibration=self.name))

    def action_done(self):
        return self._iso_action_move("done")

    def action_cancel(self):
        return self._iso_action_move("cancelled")


class TkIsoOotAssessment(models.Model):
    """What was measured with equipment found out of tolerance, since its last good calibration, and what follows."""
    _name = "tk.iso.oot.assessment"
    _description = "Out-of-Tolerance Assessment"
    _inherit = ["mail.thread", "mail.activity.mixin", "tk.iso.workflow.mixin", "tk.iso.lock.mixin",
                "tk.iso.audited.mixin", "tk.iso.signable.mixin"]
    _order = "id desc"
    _check_company_auto = True

    _iso_initial_state = "open"
    _iso_transitions = {"open": ("decided",)}
    _iso_sign_on = {"decided": "verified"}
    _iso_locked_states = ("decided",)
    _iso_audited_fields = ("affected_note", "decision", "decision_note", "owner_id")
    _iso_signed_fields = ("calibration_id", "window_from", "window_to", "affected_note", "decision", "decision_note")

    name = fields.Char(string="Reference", required=True, readonly=True, copy=False, default="/")
    calibration_id = fields.Many2one("tk.iso.calibration", string="Calibration", required=True, ondelete="restrict",
                                     readonly=True)
    equipment_id = fields.Many2one("tk.iso.equipment", string="Equipment", required=True, ondelete="restrict",
                                   index=True, readonly=True)
    company_id = fields.Many2one(related="equipment_id.company_id", store=True, index=True)
    as_found_error = fields.Float(related="calibration_id.as_found_error", string="Error As Found")
    tolerance_used = fields.Float(related="calibration_id.tolerance_used", string="Tolerance (±)")
    window_from = fields.Date(string="Used Since", help="The previous calibration; empty when there was none.")
    window_to = fields.Date(string="Used Until", help="This calibration, or the day it left service.")
    owner_id = fields.Many2one("res.users", string="Responsible", domain="[('share', '=', False)]")
    affected_note = fields.Text(string="Measurements Affected",
                                help="Inspections, lots, orders and test results measured with it in the window.")
    decision = fields.Selection([
        ("no_impact", "No impact: results remain valid"),
        ("recheck", "Re-check affected results"),
        ("recall", "Recall or hold affected products"),
        ("concession", "Accept with the customer's concession"),
    ], string="Decision", tracking=True)
    decision_note = fields.Text(string="Reasoning")
    state = fields.Selection([("open", "Open"), ("decided", "Decided")], string="Status", required=True,
                             readonly=True, copy=False, default="open", tracking=True)
    nc_ids = fields.One2many("tk.iso.nonconformity", "oot_assessment_id", string="Nonconformities")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name") in (None, False, "", "/"):
                vals["name"] = self.env["ir.sequence"].next_by_code("tk.iso.oot.assessment") or "/"
        return super().create(vals_list)

    def _iso_guard_decided(self):
        if not self.decision or not (self.decision_note or "").strip() or not (self.affected_note or "").strip():
            raise ValidationError(_("List the affected measurements, then record the decision and its reasoning."))

    def action_decide(self):
        return self._iso_action_move("decided")

    def action_open_ncs(self):
        self.ensure_one()
        return self.env["tk.iso.nonconformity"]._tk_iso_action_for("oot_assessment_id", self)

    def action_raise_ncr(self):
        """Products measured with the faulty instrument may be nonconforming: record it as an NCR."""
        self.ensure_one()
        return self.env["tk.iso.nonconformity"]._tk_iso_raise("calibration", self, {
            "title": _("Measured with %(equipment)s out of tolerance", equipment=self.equipment_id.display_name),
            "description": self.affected_note, "nc_type": "product", "oot_assessment_id": self.id,
            "process_id": self.equipment_id.process_id.id, "owner_id": (self.owner_id or self.env.user).id,
            "reference": f"tk.iso.equipment,{self.equipment_id.id}",
        })[1]
