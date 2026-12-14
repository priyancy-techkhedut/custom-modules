# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from ..tools.permits import iso_permit
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestEquipment(IsoCommon):

    def setUp(self):
        super().setUp()
        self.today = fields.Date.today()
        self.user = self.iso_users["user"]
        self.caliper = self.env["tk.iso.equipment"].with_user(self.user).create({
            "code": "CAL-01", "name": "Digital caliper 0-150 mm", "unit": "mm", "tolerance": 0.02,
            "interval_days": 365})

    def calibrate(self, found, left=None, days_ago=0, **vals):
        calibration = self.env["tk.iso.calibration"].with_user(self.user).create({
            "equipment_id": self.caliper.id, "as_found_error": found,
            "as_left_error": found if left is None else left,
            "performed_on": self.today - timedelta(days=days_ago), **vals})
        calibration.action_done()
        return calibration

    def test_results_and_due_dates(self):
        self.assertEqual((self.caliper.state, self.caliper.calibration_status), ("in_service", "never"))
        self.assertEqual(self.calibrate(0.01, days_ago=400).result, "pass")
        self.assertEqual(self.caliper.calibration_status, "overdue")
        adjusted = self.calibrate(0.015, 0.005, days_ago=10)
        self.assertEqual((adjusted.result, adjusted.left_in_tolerance), ("adjusted", True))
        self.assertEqual(adjusted.name[:4], "CAL/")
        self.assertEqual(self.caliper.last_calibrated_on, self.today - timedelta(days=10))
        self.assertEqual(self.caliper.next_due_on, self.today + timedelta(days=355))
        self.assertEqual(self.caliper.calibration_status, "ok")
        self.assertIn(self.caliper, self.env["tk.iso.equipment"].search([("calibration_status", "=", "ok")]))
        # the tolerance at the time stays on the record; a done calibration is locked
        self.caliper.tolerance = 0.01
        self.assertEqual(adjusted.tolerance_used, 0.02)
        with self.assertRaises(UserError):
            adjusted.as_found_error = 0.5

    def test_external_calibration_needs_a_certificate(self):
        with self.assertRaises(ValidationError):
            self.calibrate(0.01, external=True)
        lab = self.env["res.partner"].create({"name": "Metrology Lab", "is_company": True})
        calibration = self.calibrate(0.01, external=True, lab_id=lab.id, certificate_no="DAkkS-123")
        self.assertEqual(calibration.state, "done")

    def test_out_of_tolerance_flow(self):
        good = self.calibrate(0.01, days_ago=200)
        oot = self.calibrate(0.05, 0.01)
        self.assertEqual((oot.result, oot.left_in_tolerance), ("oot", True))
        assessment = oot.oot_assessment_id
        self.assertEqual((assessment.window_from, assessment.window_to), (good.performed_on, oot.performed_on))
        self.assertTrue(assessment.name.startswith("OOT/"))
        self.assertEqual(self.caliper.state, "oot")
        with self.assertRaises(ValidationError):
            self.caliper.action_return_to_service()          # impact not decided yet
        with self.assertRaises(ValidationError):
            assessment._iso_move("decided")                   # nothing recorded
        assessment.with_user(self.user).write({
            "affected_note": "Final inspection of orders 4410-4432", "decision": "recheck",
            "decision_note": "Re-measure the frames still in stock; customers informed of the rest."})
        with self.assertRaises(UserError):
            assessment._iso_move("decided")                   # needs a "verified" signature
        self.sign(assessment.with_user(self.user).action_decide(), self.user, "Impact assessed")
        self.assertEqual((assessment.state, assessment.signature_status), ("decided", "valid"))
        self.caliper.with_user(self.user).action_return_to_service()
        self.assertEqual(self.caliper.state, "in_service")

    def test_left_out_of_tolerance_needs_a_new_calibration(self):
        oot = self.calibrate(0.05, days_ago=3)
        assessment = oot.oot_assessment_id
        assessment.write({"affected_note": "None since the last check", "decision": "no_impact",
                          "decision_note": "Only used on the training bench."})
        with iso_permit(("signed", "verified"), assessment):
            assessment._iso_move("decided")
        with self.assertRaises(ValidationError):
            self.caliper.action_return_to_service()          # still out of tolerance
        self.caliper.action_out_of_service()
        self.calibrate(0.04, 0.005)
        self.assertEqual(self.caliper.state, "out_of_service")
        self.assertEqual(len(self.caliper.oot_ids), 1, "not used since the first finding: nothing new to assess")
        self.caliper.action_return_to_service()
        self.assertEqual(self.caliper.state, "in_service")

    def test_found_out_of_tolerance_at_the_lab(self):
        """Taken out of service for its calibration: the period to assess ends when it left service."""
        good = self.calibrate(0.01, days_ago=300)
        self.caliper.action_out_of_service()
        self.assertEqual(self.caliper.left_service_on, self.company._tk_iso_today())
        oot = self.calibrate(0.06, 0.01)
        assessment = oot.oot_assessment_id
        self.assertEqual((assessment.window_from, assessment.window_to),
                         (good.performed_on, self.caliper.left_service_on))
        self.assertEqual(self.caliper.state, "out_of_service")
        with self.assertRaises(ValidationError):
            self.caliper.action_return_to_service()
        assessment.write({"affected_note": "Incoming inspection, lots 77-81", "decision": "no_impact",
                          "decision_note": "Errors well inside the drawing tolerances."})
        with iso_permit(("signed", "verified"), assessment):
            assessment._iso_move("decided")
        self.caliper.action_return_to_service()
        self.assertFalse(self.caliper.left_service_on)

    def test_calibration_due_reminder(self):
        self.calibrate(0.01, days_ago=360)
        self.assertEqual(self.caliper.calibration_status, "due")
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_calibrate")
        Equipment = self.env["tk.iso.equipment"]
        Equipment._cron_calibration_due()
        Equipment._cron_calibration_due()
        reminders = self.caliper.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type)
        self.assertEqual((len(reminders), reminders.user_id), (1, self.user))
        self.assertEqual(reminders.date_deadline, self.caliper.next_due_on)

    def test_codes_and_values(self):
        with self.assertRaises(ValidationError):
            self.caliper.tolerance = 0
        with self.assertRaises(ValidationError):
            self.caliper.interval_days = 0
