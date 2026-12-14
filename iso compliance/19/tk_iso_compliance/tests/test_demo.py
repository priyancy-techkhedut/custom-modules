# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestDemo(TransactionCase):
    """The demo reached its statuses through the workflow (F2), and the standards demo started a transition."""

    def setUp(self):
        super().setUp()
        if not self.env.ref("tk_iso_compliance.demo_risk_supplier", raise_if_not_found=False):
            self.skipTest("Demo data not loaded")

    def test_core_demo(self):
        ref = self.env.ref
        self.assertEqual(ref("tk_iso_compliance.demo_risk_supplier").state, "treating")
        self.assertEqual(ref("tk_iso_compliance.demo_risk_heat").state, "monitoring")
        self.assertEqual(ref("tk_iso_compliance.demo_risk_heat").level, "low")
        self.assertEqual(ref("tk_iso_compliance.demo_objective_otd").state, "in_progress")
        self.assertEqual(ref("tk_iso_compliance.demo_change_inspection").state, "assessing")
        self.assertEqual(ref("tk_iso_compliance.demo_policy_quality").state, "draft")
        transitions = self.env["tk.iso.audit.log"].search([("event", "=", "transition"),
                                                          ("res_model", "=", "tk.iso.risk")])
        self.assertGreaterEqual(len(transitions), 5, "demo statuses came from _iso_move, with trail entries")
        concerns = self.env["tk.iso.concern"].search([])
        self.assertEqual(sorted(concerns.mapped("anonymous")), [False, True])

    def test_support_demo(self):
        ref = self.env.ref
        manual = ref("tk_iso_compliance.demo_document_manual")
        self.assertEqual((manual.state, manual.revision_label), ("effective", "Rev. 2"))
        self.assertEqual(manual.version_ids.sorted("revision").mapped("state"), ["superseded", "effective"])
        signatures = self.env["tk.iso.signature"].search([("res_model", "=", "tk.iso.document.version"),
                                                          ("res_id", "=", manual.effective_version_id.id)])
        self.assertEqual(sorted(signatures.meaning_id.mapped("code")), ["approved", "reviewed"])
        self.assertEqual(set(signatures.mapped("method")), {"demo"},
                         "demo signatures say that nobody's identity was checked")
        purchasing = ref("tk_iso_compliance.demo_document_purchasing")
        self.assertEqual(purchasing.current_version_id.state, "approval")
        self.assertEqual(ref("tk_iso_compliance.demo_document_inspection").current_version_id.change_request_id,
                         ref("tk_iso_compliance.demo_change_inspection"))
        welding = ref("tk_iso_compliance.demo_document_welding")
        self.assertEqual(welding.distribution_ids.filtered("outdated").mapped("copy_no"), [2])
        self.assertEqual(ref("tk_iso_compliance.demo_document_iso9001").state, "effective")
        self.env.flush_all()
        statuses = set(self.env["tk.iso.competence.matrix"].search([]).mapped("status"))
        self.assertLessEqual({"ok", "expiring", "below", "expired", "missing"}, statuses)
        self.assertEqual(ref("tk_iso_compliance.demo_training_visual").state, "held")
        self.assertEqual(ref("tk_iso_compliance.demo_equipment_pressure").state, "oot")
        self.assertEqual(ref("tk_iso_compliance.demo_equipment_micrometer").calibration_status, "due")
        weld_gauge = ref("tk_iso_compliance.demo_equipment_weld_gauge")
        self.assertEqual(weld_gauge.state, "in_service")
        self.assertEqual((weld_gauge.oot_ids.state, weld_gauge.oot_ids.signature_status), ("decided", "valid"))

    def test_operation_demo(self):
        ref = self.env.ref
        weld = ref("tk_iso_compliance.demo_nc_weld")
        self.assertEqual((weld.state, weld.rca_id.state, weld.rca_id.root_cause_category),
                         ("verifying", "concluded", "method"))
        self.assertEqual(sorted(weld.disposition_ids.mapped("state")), ["executed", "executed"])
        self.assertEqual(sorted(weld.capa_ids.mapped("state")), ["effective", "implemented"])
        self.assertEqual(weld.sudo().cost_total, 1760.0)
        repeat = ref("tk_iso_compliance.demo_nc_weld_repeat")
        self.assertEqual((repeat.recurrence_of_id, repeat.severity), (weld, "major"))
        self.assertTrue(ref("tk_iso_compliance.demo_scar_castings").overdue)
        paint = ref("tk_iso_compliance.demo_complaint_paint")
        self.assertEqual((paint.state, paint.deadline_missed, paint.nc_id.source), ("closed", False, "complaint"))
        self.assertTrue(self.env["tk.iso.complaint"].search([("deadline_missed", "=", True)]))
        castings = ref("tk_iso_compliance.demo_supplier_castings")
        self.assertEqual((castings.state, castings.certificate_ids.status, castings.last_grade),
                         ("approved", "expiring", "b"))
        states = set(self.env["tk.iso.supplier.approval"].search([]).mapped("state"))
        self.assertLessEqual({"evaluating", "approved", "conditional", "probation"}, states)
        self.assertTrue(self.env["tk.iso.nonconformity"].search([("source", "=", "calibration")]))

    def test_check_demo(self):
        ref = self.env.ref
        audit = ref("tk_iso_compliance.demo_audit_production")
        self.assertEqual((audit.state, audit.compliance_rate, audit.signature_status), ("closed", 50.0, "valid"))
        nc_finding = audit.finding_ids.filtered(lambda finding: finding.grade == "minor")
        self.assertEqual((nc_finding.nc_id.source, nc_finding.nc_id.process_id),
                         ("audit", ref("tk_iso_compliance.demo_process_production")))
        self.assertEqual(ref("tk_iso_compliance.demo_audit_sales").state, "planned")
        review = ref("tk_iso_compliance.demo_mr_h1")
        self.assertEqual((review.state, review.signature_status), ("closed", "valid"))
        self.assertTrue(review.snapshot_id.hash_ok)
        self.assertEqual(len(review.capa_ids), 1)
        self.assertIn("0 of 3 decisions", ref("tk_iso_compliance.demo_mr_h2").input_ids.filtered(
            lambda line: line.code == "previous_actions").summary)
        company = self.env.ref("base.main_company")
        kpis = self.env["tk.iso.kpi"].search([("company_id", "=", company.id)])
        self.assertTrue(kpis and all(kpis.mapped("approved_by_id")))
        self.assertTrue(self.env["tk.iso.kpi.snapshot"].search([("company_id", "=", company.id),
                                                                ("kind", "=", "scheduled")]))

    def test_standards_demo(self):
        standard = self.env["tk.iso.company.standard"].search(
            [("standard_id.code", "=", "9001"), ("company_id", "=", self.env.ref("base.main_company").id)])
        if not standard:
            self.skipTest("ISO 9001 demo not loaded")
        self.assertEqual(standard.state, "transitioning")
        self.assertEqual(standard.target_edition_id.year, 2026)
        assessment = standard.transition_ids
        self.assertEqual(assessment.state, "draft")
        self.assertIn("5.1.1", assessment.line_ids.to_clause_id.mapped("number"))
        self.assertGreater(standard.ready_count, 0)
        excluded = standard.applicability_ids.filtered(lambda line: not line.applicable)
        self.assertEqual(excluded.clause_id.mapped("number"), ["8.3.1"])
        programme = self.env.ref("tk_iso_compliance.demo_audit_programme")
        self.assertEqual((programme.state, programme.company_standard_ids), ("active", standard))
        self.assertTrue(programme.audit_ids.filtered("proposed"))
        share = self.env["tk.iso.evidence.share"].search([("company_standard_id", "=", standard.id)])
        self.assertEqual(share.status, "active")
        self.assertIn("9.2.2", self.env.ref("tk_iso_compliance.demo_audit_production").clause_ids.mapped("number"))
