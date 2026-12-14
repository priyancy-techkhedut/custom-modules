# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.fields import Command
from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestUi(HttpCase):

    def test_phase0_screens(self):
        self.start_tour("/odoo", "tk_iso_phase0_tour", login="admin")
        self.env.invalidate_all()
        self.assertTrue(self.env.company.tk_iso_verify_ok, "the tour's Verify Now passed")

    def test_sign_in_the_browser(self):
        admin = self.env.ref("base.user_admin")
        record = self.env["tk.iso.test.record"].with_user(admin).create(
            {"name": "Browser", "description": "Signed in a real browser"})
        record._iso_move("open")
        action = self.env.ref("test_tk_iso_compliance.action_tk_iso_test_record")
        self.start_tour(f"/odoo/action-{action.id}/{record.id}", "tk_iso_sign_tour", login="admin")
        self.env.invalidate_all()
        self.assertEqual(record.state, "closed")
        signature = self.env["tk.iso.signature"].search([("res_model", "=", record._name), ("res_id", "=", record.id)])
        self.assertEqual((signature.reason, signature.user_id), ("Checked in the browser", admin))

    def test_phase1_screens(self):
        self.start_tour("/odoo", "tk_iso_phase1_tour", login="admin")
        self.assertTrue(self.env["tk.iso.process"].search([("name", "=", "Final inspection")]))

    def test_phase5_risk_matrix_and_clause_tree(self):
        company = self.env.company
        edition = self.env["tk.iso.standard.edition"].search([("standard_id.code", "=", "9001"),
                                                              ("status", "=", "current")])
        if not self.env["tk.iso.company.standard"].search([("company_id", "=", company.id),
                                                           ("standard_id", "=", edition.standard_id.id)]):
            self.env["tk.iso.company.standard"].create({"company_id": company.id, "standard_id": edition.standard_id.id,
                                                        "edition_id": edition.id})
        matrix = self.env["tk.iso.risk.matrix"].search([("company_id", "=", company.id)])
        risk = self.env["tk.iso.risk"].create({"title": "Tour risk", "company_id": company.id, "matrix_id": matrix.id})
        self.start_tour(f"/odoo/action-tk_iso_compliance.action_tk_iso_risk/{risk.id}", "tk_iso_phase5_widgets_tour",
                        login="admin")
        self.env.invalidate_all()
        self.assertEqual((risk.likelihood, risk.impact, risk.residual_likelihood, risk.residual_impact),
                         (4, 3, 2, 2))
        self.assertEqual(risk.clause_ids.mapped("number"), ["6.1.2"])
        self.assertIn(risk.clause_ids.edition_id, risk.iso_edition_ids)

    def test_redesign_screens(self):
        company = self.env.company
        edition = self.env["tk.iso.standard.edition"].search([("standard_id.code", "=", "9001"),
                                                              ("status", "=", "current")])
        standard = self.env["tk.iso.company.standard"].search([("company_id", "=", company.id),
                                                               ("standard_id", "=", edition.standard_id.id)])
        if not standard:
            standard = self.env["tk.iso.company.standard"].create({
                "company_id": company.id, "standard_id": edition.standard_id.id, "edition_id": edition.id})
        standard.action_load_clauses()  # readiness lines for the clause screen
        self.env["tk.iso.nonconformity"].create({"title": "Tour board weld", "severity": "major"})
        # the register only shows the tour risk, so the dot clicked is its dot
        self.env["tk.iso.risk"].search([("company_id", "=", company.id)]).action_archive()
        matrix = self.env["tk.iso.risk.matrix"].search([("company_id", "=", company.id)], limit=1)
        self.env["tk.iso.risk"].create({"title": "Tour register risk", "company_id": company.id,
                                        "matrix_id": matrix.id, "likelihood": 4, "impact": 4})
        self.start_tour("/odoo", "tk_iso_redesign_tour", login="admin")

    def test_phase3_root_cause_widgets(self):
        process = self.env["tk.iso.process"].create({"code": "TWL", "name": "Tour welding"})
        nc = self.env["tk.iso.nonconformity"].create({"title": "Tour weld cracks", "severity": "major",
                                                      "process_id": process.id, "containment": "On hold"})
        nc.action_open_rca()
        rca = nc.rca_id
        rca.problem = "Tour weld cracks on thick plates"
        self.start_tour("/odoo", "tk_iso_phase3_tour", login="admin")
        self.env.invalidate_all()
        whys = rca.why_ids.sorted("sequence")
        self.assertEqual(whys.mapped("name"), ["The plate was cold", "No preheat step"])
        self.assertEqual((whys[1].category, whys[1].verified, whys[1].root_cause), ("method", True, True))
        self.assertEqual({cause.category: cause.name for cause in rca.cause_ids},
                         {"machine": "Worn feeder rolls", "method": "No preheat step"})
        method = rca.cause_ids.filtered(lambda cause: cause.category == "method")
        self.assertTrue(method.verified and method.root_cause)
        self.assertEqual(rca.root_cause_category, "method")
        rca.action_conclude()
        self.assertEqual(rca.state, "concluded")

    def test_phase2_screens(self):
        admin = self.env.ref("base.user_admin")
        author = new_test_user(self.env, login="tour_author",
                               groups="base.group_user,tk_iso_compliance.group_iso_doc_controller")
        procedure = self.env["tk.iso.document.type"].search([("company_id", "=", self.env.company.id),
                                                             ("prefix", "=", "QP")])
        document = self.env["tk.iso.document"].create({"title": "Tour procedure", "type_id": procedure.id})
        version = self.env["tk.iso.document.version"].with_user(author).create(
            {"document_id": document.id, "body": "<p>Written for the tour.</p>", "reviewer_id": admin.id})
        version.with_user(author).action_submit_review()
        self.start_tour("/odoo", "tk_iso_phase2_tour", login="admin")
        self.env.invalidate_all()
        self.assertEqual((version.state, document.state), ("effective", "effective"))
        signatures = self.env["tk.iso.signature"].search([("res_model", "=", version._name), ("res_id", "=", version.id)])
        self.assertEqual(sorted(signatures.mapped("reason")), ["Approved for use", "Content checked"])
        self.assertEqual(set(signatures.mapped("method")), {"password"})
        self.assertTrue(self.env["tk.iso.equipment"].search([("code", "=", "TOUR-01")]))

    def test_phase4_audit_runner(self):
        admin = self.env.ref("base.user_admin")
        process = self.env["tk.iso.process"].create({"code": "TAU", "name": "Tour audited process"})
        self.env["tk.iso.auditor.qualification"].create({"user_id": admin.id, "lead": True})
        audit = self.env["tk.iso.audit"].create({
            "title": "Tour audit", "process_ids": [Command.set(process.ids)], "scope": "Tour scope",
            "date_start": fields.Date.today(), "team_ids": [Command.create({"user_id": admin.id, "role": "lead"})]})
        audit.action_plan()
        self.env["tk.iso.audit.line"].create([
            {"audit_id": audit.id, "sequence": 1, "question": "Are the welders qualified for the joints they weld?"},
            {"audit_id": audit.id, "sequence": 2, "question": "Is preheat recorded for plates over 25 mm?"}])
        audit.opening_at = fields.Datetime.now()
        audit.action_start()
        self.start_tour("/odoo", "tk_iso_phase4_audit_tour", login="admin")
        self.env.invalidate_all()
        self.assertEqual(audit.state, "reporting")
        self.assertEqual(audit.line_ids.mapped("score"), ["compliant", "nc"])
        self.assertEqual((audit.finding_ids.grade, audit.finding_ids.nc_id.source), ("minor", "audit"))

    def test_phase4_dashboard_and_review(self):
        admin = self.env.ref("base.user_admin")
        self.env["tk.iso.nonconformity"].create({"title": "Tour dashboard weld", "severity": "major"})
        review = self.env["tk.iso.management.review"].create({
            "title": "Tour review", "period_from": fields.Date.today() - timedelta(days=90),
            "period_to": fields.Date.today(), "meeting_at": fields.Datetime.now(), "chair_id": admin.id})
        review.action_schedule()
        review.action_prepare_inputs()
        review.input_ids.filtered(lambda line: line.code != "culture").write({"discussion": "Discussed."})
        self.start_tour("/odoo", "tk_iso_phase4_review_tour", login="admin")
        self.env.invalidate_all()
        self.assertEqual(review.state, "held")
        culture = review.input_ids.filtered(lambda line: line.code == "culture")
        self.assertEqual(culture.discussion, "Two speak-up reports, both answered within a week.")

    def test_phase4_portal(self):
        partner = self.env["res.partner"].create({"name": "Tour Customer and Supplier", "is_company": True,
                                                  "email": "quality@tour-partner.example.com"})
        user = new_test_user(self.env, login="tour_portal", groups="base.group_portal")
        user.partner_id.parent_id = partner
        nc = self.env["tk.iso.nonconformity"].create({"title": "Tour porous castings", "source": "supplier",
                                                      "partner_id": partner.id})
        scar = self.env["tk.iso.scar"].browse(nc.action_new_scar()["res_id"])
        scar.action_send()
        self.start_tour("/my", "tk_iso_phase4_portal_tour", login="tour_portal")
        self.env.invalidate_all()
        complaint = self.env["tk.iso.complaint"].search([("subject", "=", "Wrong colour on the frames")])
        self.assertEqual((complaint.partner_id, complaint.channel, complaint.state), (partner, "portal", "new"))
        self.assertEqual((scar.state, scar.supplier_root_cause),
                         ("responded", "Mould temperature drifted on the night shift."))
