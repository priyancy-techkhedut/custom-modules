# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


@tagged("post_install", "-at_install")
class TestMaintenanceBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))
        cls.team = cls.env["maintenance.team"].create({"name": "Metrology", "company_id": cls.company.id})
        cls.machine = cls.env["maintenance.equipment"].create({"name": "Caliper CAL-01", "company_id": cls.company.id,
                                                              "maintenance_team_id": cls.team.id})
        cls.gauge = cls.env["tk.iso.equipment"].create({
            "code": "CAL-01", "name": "Digital caliper 0-150 mm", "company_id": cls.company.id, "tolerance": 0.02,
            "unit": "mm", "interval_days": 365})

    def test_request_on_demand(self):
        with self.assertRaises(UserError):
            self.gauge.action_request_calibration()                  # not linked to maintenance equipment
        self.gauge.maintenance_equipment_id = self.machine
        action = self.gauge.action_request_calibration()
        request = self.env["maintenance.request"].browse(action["res_id"])
        self.assertEqual((request.maintenance_type, request.tk_iso_equipment_id, request.equipment_id,
                          request.maintenance_team_id), ("preventive", self.gauge, self.machine, self.team))
        self.assertEqual(self.gauge.action_request_calibration()["res_id"], request.id, "one open request")
        self.assertEqual(self.gauge.maintenance_request_count, 1)
        calibration_action = request.action_tk_iso_record_calibration()
        self.assertEqual((calibration_action["context"]["default_equipment_id"],
                          calibration_action["context"]["default_maintenance_request_id"]), (self.gauge.id, request.id))
        # the request shows the instrument's earlier calibrations
        self.assertEqual(request.tk_iso_calibration_count, len(self.gauge.calibration_ids))
        self.assertEqual(request.action_tk_iso_open_calibrations()["domain"], [("equipment_id", "=", self.gauge.id)])

    def test_daily_job(self):
        self.gauge.maintenance_equipment_id = self.machine
        Equipment = self.env["tk.iso.equipment"]
        created = Equipment._cron_calibration_requests().filtered(lambda request: request.company_id == self.company)
        self.assertEqual(created.tk_iso_equipment_id, self.gauge, "never calibrated: due now")
        self.assertFalse(Equipment._cron_calibration_requests().filtered(
            lambda request: request.company_id == self.company), "not twice")
        calibration = self.env["tk.iso.calibration"].create({
            "equipment_id": self.gauge.id, "performed_on": fields.Date.today(), "as_found_error": 0.01,
            "as_left_error": 0.01, "maintenance_request_id": created.id})
        calibration.action_done()
        created.stage_id = self.env["maintenance.stage"].search([("done", "=", True)], limit=1)
        self.assertEqual(created.tk_iso_calibration_ids, calibration)
        self.assertEqual(self.gauge.next_due_on, fields.Date.today() + timedelta(days=365))
        self.assertFalse(Equipment._cron_calibration_requests().filtered(
            lambda request: request.company_id == self.company), "next due in a year")
        self.company.tk_iso_calibration_lead_days = 400
        created = Equipment._cron_calibration_requests().filtered(lambda request: request.company_id == self.company)
        self.assertEqual(created.tk_iso_equipment_id, self.gauge, "due within the longer lead time")
        self.assertEqual(created.schedule_date.date(), self.gauge.next_due_on)
