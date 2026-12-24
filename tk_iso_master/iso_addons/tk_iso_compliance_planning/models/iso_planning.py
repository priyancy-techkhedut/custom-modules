# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, time

import pytz

from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command


def _utc(day, at, tz_name):
    """A local time on a day, as the naive UTC datetime Odoo stores."""
    local = pytz.timezone(tz_name or "UTC").localize(datetime.combine(day, at))
    return local.astimezone(pytz.utc).replace(tzinfo=None)


def _employee(user, company):
    # read as sudo: only HR users may read employees, and auditors usually are not
    return user.sudo().employee_ids.filtered(lambda employee: employee.company_id == company)[:1]


def _resource_values(slot_model, employee):
    """The shift's resource: a shift has several resources (resource_ids) in newer Odoo versions, one (resource_id) in Odoo 18."""
    if "resource_ids" in slot_model._fields:
        return {"resource_ids": [Command.set(employee.resource_id.ids)]}
    return {"resource_id": employee.resource_id.id}


class TkIsoAudit(models.Model):
    _inherit = "tk.iso.audit"

    planning_slot_ids = fields.Many2many("planning.slot", "tk_iso_audit_planning_slot_rel", "audit_id", "slot_id",
                                         string="Shifts", readonly=True, copy=False)
    planning_slot_count = fields.Integer(string="Shift Count", compute="_compute_planning_slot_count")

    def _compute_planning_slot_count(self):
        for audit in self:
            audit.planning_slot_count = len(audit.sudo().planning_slot_ids)

    def action_tk_iso_plan_in_planning(self):
        """One shift per team member who is an employee, over the audit's days; planning again replaces them."""
        self.ensure_one()
        if not self.date_start:
            raise UserError(_("Set the audit's dates first."))
        if self.state not in ("draft", "planned"):
            raise UserError(_("Only an audit that has not started is planned."))
        Slot = self.env["planning.slot"].sudo()
        self.sudo().planning_slot_ids.unlink()
        role = self.env.ref("tk_iso_compliance_planning.planning_role_tk_iso_auditor")
        slots, missing = Slot, []
        for member in self.team_ids:
            employee = _employee(member.user_id, self.company_id)
            if not employee:
                missing.append(member.user_id.name)
                continue
            tz = employee.tz or self.company_id.partner_id.tz
            slots |= Slot.create({
                "name": _("Audit %(audit)s: %(title)s", audit=self.name, title=self.title or ""),
                **_resource_values(Slot, employee), "role_id": role.id,
                "start_datetime": _utc(self.date_start, time(8), tz),
                "end_datetime": _utc(self.date_end or self.date_start, time(17), tz),
                "company_id": self.company_id.id,
            })
        self.sudo().planning_slot_ids = slots
        body = _("Planned %(count)s draft shifts in Planning; a planning manager publishes them.", count=len(slots))
        if missing:
            body += " " + _("Not planned, no employee: %(names)s.", names=", ".join(missing))
        self.message_post(body=body, subtype_xmlid="mail.mt_note")
        return True

    def action_tk_iso_open_shifts(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Shifts: %(audit)s", audit=self.name),
                "res_model": "planning.slot", "view_mode": "list,form",
                "domain": [("id", "in", self.sudo().planning_slot_ids.ids)]}


class TkIsoEquipment(models.Model):
    _inherit = "tk.iso.equipment"

    planning_slot_id = fields.Many2one("planning.slot", string="Calibration Shift", readonly=True, copy=False)

    def action_tk_iso_plan_calibration(self):
        self.ensure_one()
        if not self.next_due_on:
            raise UserError(_("%(equipment)s has no calibration due date.", equipment=self.display_name))
        employee = _employee(self.owner_id, self.company_id)
        if not employee:
            raise UserError(_("%(user)s, responsible for %(equipment)s, is not an employee of %(company)s.",
                              user=self.owner_id.name, equipment=self.display_name, company=self.company_id.name))
        tz = employee.tz or self.company_id.partner_id.tz
        values = {
            "name": _("Calibrate %(equipment)s", equipment=self.display_name),
            **_resource_values(self.env["planning.slot"], employee),
            "role_id": self.env.ref("tk_iso_compliance_planning.planning_role_tk_iso_calibration").id,
            "start_datetime": _utc(self.next_due_on, time(8), tz), "end_datetime": _utc(self.next_due_on, time(12), tz),
            "company_id": self.company_id.id,
        }
        slot = self.sudo().planning_slot_id
        if slot.exists():
            slot.write(values)
        else:
            self.sudo().planning_slot_id = self.env["planning.slot"].sudo().create(values)
        return True
