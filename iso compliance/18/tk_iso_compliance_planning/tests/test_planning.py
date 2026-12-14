# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.test_audits import AuditCommon


@tagged("post_install", "-at_install")
class TestPlanningBridge(AuditCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["hr.employee"].create({"name": "Lead Auditor", "user_id": cls.auditor.id, "company_id": cls.company.id,
                                       "tz": "Europe/Berlin"})
        cls.auditor_role = cls.env.ref("tk_iso_compliance_planning.planning_role_tk_iso_auditor")

    def test_audit_team_planned_as_shifts(self):
        day = fields.Date.today() + timedelta(days=7)
        audit = self.new_audit(date_start=day, date_end=day + timedelta(days=1), team_ids=[
            Command.create({"user_id": self.auditor.id, "role": "lead"}),
            Command.create({"user_id": self.owner.id, "role": "auditor"})])
        audit.with_user(self.auditor).action_tk_iso_plan_in_planning()
        slot = audit.sudo().planning_slot_ids          # draft shifts: Planning shows them to planners
        self.assertEqual((len(slot), slot.role_id, (slot.resource_ids if "resource_ids" in slot._fields else slot.resource_id), slot.company_id),
                         (1, self.auditor_role, self.auditor.employee_ids.resource_id, self.company))
        # 8:00 to 17:00 in Berlin, stored in UTC (summer or winter time)
        self.assertIn(slot.start_datetime, (datetime.combine(day, datetime.min.time()) + timedelta(hours=6),
                                            datetime.combine(day, datetime.min.time()) + timedelta(hours=7)))
        self.assertEqual(slot.end_datetime.date(), day + timedelta(days=1))
        self.assertIn("no employee", audit.message_ids[0].body, "the process owner is not an employee")
        # planning again replaces the shifts
        audit.with_user(self.auditor).action_tk_iso_plan_in_planning()
        self.assertFalse(slot.exists())
        self.assertEqual(len(audit.sudo().planning_slot_ids), 1)

    def test_only_audits_not_started(self):
        audit = self.start(self.new_audit())
        with self.assertRaises(UserError):
            audit.with_user(self.auditor).action_tk_iso_plan_in_planning()

    def test_calibration_planned(self):
        equipment = self.env["tk.iso.equipment"].create({
            "code": "CAL-01", "name": "Caliper 0-150 mm", "company_id": self.company.id, "tolerance": 0.02,
            "owner_id": self.auditor.id})
        calibration = self.env["tk.iso.calibration"].create({
            "equipment_id": equipment.id, "as_found_error": 0.01, "as_left_error": 0.01,
            "performed_on": fields.Date.today() - timedelta(days=360)})
        calibration.action_done()
        equipment.with_user(self.auditor).action_tk_iso_plan_calibration()
        slot = equipment.planning_slot_id
        self.assertEqual((slot.role_id.name, (slot.resource_ids if "resource_ids" in slot._fields else slot.resource_id), slot.start_datetime.date()),
                         ("Calibration", self.auditor.employee_ids.resource_id, equipment.next_due_on))
        equipment.owner_id = self.owner                              # not an employee
        with self.assertRaises(UserError):
            equipment.with_user(self.auditor).action_tk_iso_plan_calibration()
