# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, time, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

OPEN_REQUEST = [("stage_id.done", "=", False), ("archive", "=", False)]


class TkIsoEquipment(models.Model):
    _inherit = "tk.iso.equipment"

    maintenance_equipment_id = fields.Many2one("maintenance.equipment", string="Maintenance Equipment",
                                               check_company=True)
    maintenance_team_id = fields.Many2one("maintenance.team", string="Calibration Team", check_company=True,
                                          help="Calibration requests go to this team (by default the equipment's).")
    maintenance_request_ids = fields.One2many("maintenance.request", "tk_iso_equipment_id",
                                              string="Calibration Requests")
    maintenance_request_count = fields.Integer(compute="_compute_maintenance_request_count",
                                               string="Calibration Request Count")

    @api.depends("maintenance_request_ids")
    def _compute_maintenance_request_count(self):
        for equipment in self:
            equipment.maintenance_request_count = len(equipment.maintenance_request_ids)

    def _tk_iso_request_values(self):
        self.ensure_one()
        team = self.maintenance_team_id or self.maintenance_equipment_id.maintenance_team_id
        values = {
            "name": _("Calibration: %(code)s %(name)s", code=self.code, name=self.name),
            "maintenance_type": "preventive", "tk_iso_equipment_id": self.id, "company_id": self.company_id.id,
            "equipment_id": self.maintenance_equipment_id.id,
            "schedule_date": datetime.combine(self.next_due_on or fields.Date.context_today(self), time(8)),
            "description": _("<p>Calibrate %(code)s (tolerance ±%(tolerance)s %(unit)s) and record the result as a "
                             "calibration in ISO Compliance.</p>", code=self.code, tolerance=self.tolerance,
                             unit=self.unit or ""),
        }
        if team:
            values["maintenance_team_id"] = team.id
        return values

    def action_request_calibration(self):
        """A preventive maintenance request for the next calibration, unless one is already open."""
        self.ensure_one()
        if not self.maintenance_equipment_id:
            raise UserError(_("Link %(code)s to its maintenance equipment first.", code=self.code))
        request = self.maintenance_request_ids.filtered_domain(OPEN_REQUEST)[:1]
        if not request:
            request = self.env["maintenance.request"].create(self._tk_iso_request_values())
        return {"type": "ir.actions.act_window", "res_model": "maintenance.request", "res_id": request.id,
                "view_mode": "form", "views": [(False, "form")]}

    def action_open_maintenance_requests(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Calibration Requests: %(code)s", code=self.code),
                "res_model": "maintenance.request", "view_mode": "list,kanban,form",
                "domain": [("tk_iso_equipment_id", "=", self.id)], "context": {"default_tk_iso_equipment_id": self.id}}

    @api.model
    def _cron_calibration_requests(self):
        """Daily: a request for every linked instrument in service whose calibration falls due within the lead
        time, or that was never calibrated."""
        Request = self.env["maintenance.request"].sudo()
        created = Request.browse()
        for company in self.env["res.company"].sudo().search([]):
            limit = company._tk_iso_today() + timedelta(days=company.tk_iso_calibration_lead_days)
            for equipment in self.sudo().search([("company_id", "=", company.id), ("state", "=", "in_service"),
                                                 ("maintenance_equipment_id", "!=", False), "|",
                                                 ("next_due_on", "=", False), ("next_due_on", "<=", limit)]):
                if not equipment.maintenance_request_ids.filtered_domain(OPEN_REQUEST):
                    created |= Request.create(equipment._tk_iso_request_values())
        return created


class TkIsoCalibration(models.Model):
    _inherit = "tk.iso.calibration"

    maintenance_request_id = fields.Many2one("maintenance.request", string="Maintenance Request", readonly=True,
                                             index="btree_not_null")


class MaintenanceRequest(models.Model):
    _inherit = "maintenance.request"

    tk_iso_equipment_id = fields.Many2one("tk.iso.equipment", string="Measuring Equipment", index="btree_not_null",
                                          check_company=True)
    tk_iso_calibration_ids = fields.One2many("tk.iso.calibration", "maintenance_request_id", string="Calibrations")
    tk_iso_calibration_count = fields.Integer(string="Instrument Calibrations", compute="_compute_tk_iso_calibration_count",
                                              groups="tk_iso_compliance.group_iso_reader")

    @api.depends("tk_iso_equipment_id")
    def _compute_tk_iso_calibration_count(self):
        for request in self:
            request.tk_iso_calibration_count = len(request.tk_iso_equipment_id.calibration_ids)

    def action_tk_iso_open_calibrations(self):
        """Every calibration of the instrument, earlier ones included."""
        self.ensure_one()
        domain = [("equipment_id", "=", self.tk_iso_equipment_id.id)]   # outside the dict: Odoo's extractor took it for text
        return {"type": "ir.actions.act_window", "name": _("Calibrations"), "res_model": "tk.iso.calibration",
                "view_mode": "list,form", "domain": domain,
                "context": {"default_equipment_id": self.tk_iso_equipment_id.id}}

    def action_tk_iso_record_calibration(self):
        """The calibration form for the instrument, linked to this request."""
        self.ensure_one()
        if not self.tk_iso_equipment_id:
            raise UserError(_("This request is not for a measuring instrument."))
        return {"type": "ir.actions.act_window", "res_model": "tk.iso.calibration", "view_mode": "form",
                "views": [(False, "form")],
                "context": {"default_equipment_id": self.tk_iso_equipment_id.id,
                            "default_maintenance_request_id": self.id,
                            "default_performed_by_id": (self.user_id[:1] or self.env.user).id}}


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_iso_calibration_lead_days = fields.Integer(string="Calibration Requests Ahead (Days)", default=14,
                                                  help="A maintenance request is created this many days before a "
                                                       "calibration falls due.")


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    tk_iso_calibration_lead_days = fields.Integer(related="company_id.tk_iso_calibration_lead_days", readonly=False)
