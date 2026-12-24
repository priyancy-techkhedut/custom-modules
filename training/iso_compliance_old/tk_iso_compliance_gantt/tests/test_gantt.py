# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date, datetime

from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.test_audits import AuditCommon


@tagged("post_install", "-at_install")
class TestGanttBridge(AuditCommon):

    def test_audit_days_in_the_gantt(self):
        audit = self.new_audit(date_start=date(2026, 11, 2), date_end=False)
        self.assertEqual((audit.gantt_start, audit.gantt_stop),
                         (datetime(2026, 11, 2), datetime(2026, 11, 2, 23, 59, 59)), "one day when no end is set")
        # moving the pill moves the audit's days
        audit.with_user(self.auditor).write({"gantt_start": "2026-11-09 00:00:00", "gantt_stop": "2026-11-10 23:59:59"})
        self.assertEqual((audit.date_start, audit.date_end), (date(2026, 11, 9), date(2026, 11, 10)))
        # a copy for other days shows on its own days
        copy = audit.copy({"date_start": date(2026, 12, 7), "date_end": date(2026, 12, 8)})
        self.assertEqual((copy.gantt_start, copy.gantt_stop), (datetime(2026, 12, 7), datetime(2026, 12, 8, 23, 59, 59)))

    def test_audit_drawn_in_the_gantt(self):
        audit = self.new_audit(date_start=False, date_end=False, gantt_start="2026-11-16 00:00:00",
                               gantt_stop="2026-11-17 23:59:59")
        self.assertEqual((audit.date_start, audit.date_end), (date(2026, 11, 16), date(2026, 11, 17)))

    def test_views_load(self):
        for action in ("action_tk_iso_audit_schedule", "action_tk_iso_calibration_schedule"):
            action = self.env.ref(f"tk_iso_compliance_gantt.{action}")
            arch = self.env[action.res_model].get_view(action.view_id.id, "gantt")["arch"]
            self.assertIn("gantt_start", arch)
