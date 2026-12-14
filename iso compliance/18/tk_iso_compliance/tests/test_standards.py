# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

import psycopg2

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from ..tools.permits import iso_permit
from .common import IsoStandardsCommon


@tagged("post_install", "-at_install")
class TestStandardsEngine(IsoStandardsCommon):

    def test_clauses_sort_by_number_and_know_their_headings(self):
        clauses = self.env["tk.iso.clause"].create([
            {"edition_id": self.edition_new.id, "number": "10.1", "title": "Ten one"},
            {"edition_id": self.edition_new.id, "number": "9.3", "title": "Nine three"},
        ])
        ordered = self.edition_new.clause_ids.mapped("number")
        self.assertLess(ordered.index("9.3"), ordered.index("10.1"), "10.1 sorts after 9.3, not as text")
        self.assertTrue(self.new["6.1"].is_heading)
        self.assertFalse(self.new["6.1.1"].is_heading)
        self.assertEqual(clauses[0].display_name, "99001:2026 · 10.1 Ten one")

    def test_clause_tree_for_the_picker(self):
        standard = self.make_company_standard()
        standard.target_edition_id = self.edition_new
        reader = self.iso_users["reader"]
        tree = self.env["tk.iso.clause"].with_user(reader).tk_iso_clause_tree(self.company.id)
        self.assertEqual([(edition["year"], edition["running"]) for edition in tree], [(2015, True), (2026, False)])
        rows = {row["number"]: row for row in tree[1]["clauses"]}
        self.assertEqual(list(rows)[:4], ["4", "4.1", "4.2", "6"], "in number order")
        self.assertEqual((rows["6"]["heading"], rows["6.1.2"]["depth"]), (True, 2))
        self.assertEqual({number: row["change"] for number, row in rows.items() if row["change"]},
                         {"4.2": "changed", "6.1.2": "changed", "6.1.3": "changed", "6.3": "new"})
        self.assertFalse(any(row["change"] for row in tree[0]["clauses"]), "the crosswalk marks the new edition")
        # a clause still linked from an edition the company no longer runs stays visible
        standard.target_edition_id = False
        standard.edition_id = self.edition_new
        tree = self.env["tk.iso.clause"].with_user(reader).tk_iso_clause_tree(self.company.id, [self.old["4.1"].id])
        self.assertEqual([edition["year"] for edition in tree], [2015, 2026])
        # another company's editions stay hidden: the reader gets their own company's
        other = self.env["res.company"].create({"name": "Other Co"})
        self.assertEqual(self.env["tk.iso.clause"].with_user(reader).tk_iso_clause_tree(other.id),
                         self.env["tk.iso.clause"].with_user(reader).with_company(self.company).tk_iso_clause_tree())

    def test_one_current_edition_per_standard(self):
        with self.assertRaises(psycopg2.errors.UniqueViolation), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
            self.env["tk.iso.standard.edition"].create({"standard_id": self.standard.id, "year": 2030,
                                                         "status": "current"})
            self.env.flush_all()

    def test_crosswalk_rules(self):
        with self.assertRaises(ValidationError):
            self.env["tk.iso.clause.map"].create({"from_clause_id": self.old["4.1"].id,
                                                  "to_clause_id": self.new["4.1"].id, "relation": "new"})
        with self.assertRaises(ValidationError):
            self.env["tk.iso.clause.map"].create({"relation": "same"})

    def test_one_live_row_per_standard(self):
        # F8: both editions live on one row during a transition; a second row is refused
        standard = self.make_company_standard()
        with self.assertRaises(psycopg2.errors.UniqueViolation), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
            self.make_company_standard()
            self.env.flush_all()
        with self.assertRaises(ValidationError):
            standard.target_edition_id = standard.edition_id
        standard.active = False
        self.env.flush_all()
        self.assertTrue(self.make_company_standard(), "an archived row frees the standard")

    def test_load_clauses_creates_requirement_lines_only(self):
        standard = self.make_company_standard()
        self.assertEqual(sorted(standard.applicability_ids.mapped("clause_number")), ["4.1", "4.2", "6.1.1", "6.1.2", "8.3"])
        standard.action_load_clauses()
        self.assertEqual(len(standard.applicability_ids), 5, "loading twice adds nothing")

    def test_exclusion_needs_a_justification(self):
        line = self.make_company_standard().applicability_ids.filtered(lambda l: l.clause_number == "8.3")
        with self.assertRaises(ValidationError):
            line.applicable = False
        line.write({"applicable": False, "justification": "We do not design products."})
        self.assertEqual(line.readiness, "excluded")

    def test_readiness_needs_evidence_and_assessment(self):
        standard = self.make_company_standard()
        line = standard.applicability_ids.filtered(lambda l: l.clause_number == "4.1")
        self.assertEqual(line.readiness, "gap")
        process = self.env["tk.iso.process"].create({"name": "Sales", "company_id": self.company.id,
                                                     "clause_ids": [(4, self.old["4.1"].id)]})
        self.env.invalidate_all()
        self.assertEqual((line.readiness, line.evidence_count), ("partial", 1))
        line.assessment = "ready"
        self.env.invalidate_all()
        self.assertEqual(line.readiness, "ready")
        self.assertEqual((standard.ready_count, standard.gap_count), (1, 4))
        self.assertEqual(standard.readiness_percent, 20.0)
        evidence = self.env["tk.iso.clause.evidence"].search([("clause_id", "=", self.old["4.1"].id),
                                                              ("company_id", "=", self.company.id)])
        self.assertEqual((evidence.res_model, evidence.res_id, evidence.record_name),
                         ("tk.iso.process", process.id, "Sales"))

    def test_evidence_of_another_company_does_not_count(self):
        standard = self.make_company_standard()
        other = self.env["res.company"].create({"name": "Other Co"})
        self.env["tk.iso.process"].create({"name": "Elsewhere", "company_id": other.id,
                                           "clause_ids": [(4, self.old["4.1"].id)]})
        self.env.invalidate_all()
        self.assertEqual(standard.applicability_ids.filtered(lambda l: l.clause_number == "4.1").evidence_count, 0)

    def test_certified_needs_certificate_and_climate_decision(self):
        standard = self.make_company_standard(climate_determination=False)
        with self.assertRaises(ValidationError):
            standard._iso_move("certified")
        standard.climate_determination = "Not relevant: office-based services only."
        standard._iso_move("certified")
        self.assertEqual(standard.state, "certified")

    # ------------------------------------------------------------------
    # Transition
    # ------------------------------------------------------------------
    def start_transition(self, standard):
        action = self.env["tk.iso.transition.wizard"].create({
            "company_standard_id": standard.id, "target_edition_id": self.edition_new.id}).action_confirm()
        return self.env["tk.iso.transition.assessment"].browse(action["res_id"])

    def test_transition_from_start_to_end(self):
        standard = self.make_company_standard(certified=True)
        assessment = self.start_transition(standard)
        self.assertEqual((standard.state, standard.target_edition_id), ("transitioning", self.edition_new))
        self.assertEqual(standard.transition_ends_on, fields.Date.to_date("2029-09-16"))
        lines = {(line.to_clause_id.number, line.relation) for line in assessment.line_ids}
        self.assertEqual(lines, {("4.2", "strengthened"), ("6.1.2", "split"), ("6.1.3", "split"), ("6.3", "new")})
        self.assertEqual(len(standard.applicability_ids.filtered(lambda l: l.edition_id == self.edition_new)), 7)

        assessment._iso_move("in_progress")
        with self.assertRaises(ValidationError):
            assessment._iso_move("ready")                       # lines still open
        with self.assertRaises(ValidationError):
            assessment.line_ids[0].status = "done"              # a finding is required
        assessment.line_ids.write({"finding": "Covered by the new risk procedure.", "status": "done"})
        assessment._iso_move("ready")
        with self.assertRaises(UserError):
            assessment._iso_move("transitioned")                # needs the "approved" signature
        with iso_permit(("signed", "approved"), assessment):
            assessment._iso_move("transitioned")

        self.assertEqual((standard.edition_id, standard.target_edition_id, standard.state),
                         (self.edition_new, self.env["tk.iso.standard.edition"], "certified"))
        self.assertFalse(standard.applicability_ids.filtered(lambda l: l.edition_id == self.edition_old),
                         "the old edition's lines are archived")
        self.assertTrue(assessment.is_locked)
        with self.assertRaises(UserError):
            assessment.line_ids[0].finding = "changed afterwards"

    def test_transition_signed_in_the_wizard(self):
        standard = self.make_company_standard(certified=True)
        assessment = self.start_transition(standard)
        assessment._iso_move("in_progress")
        assessment.line_ids.write({"finding": "Done", "status": "done"})
        assessment._iso_move("ready")
        manager = self.iso_users["manager"]
        action = assessment.with_user(manager).action_transitioned()
        wizard = self.env["tk.iso.sign.wizard"].with_user(manager).with_context(action["context"]).create(
            {"reason": "Gap assessment complete"})
        wizard.with_context(login=manager.login, password=manager.login).action_sign()
        self.assertEqual(assessment.state, "transitioned")
        self.assertEqual(assessment.signature_status, "valid")

    def test_transition_tasks_go_to_the_iso_project(self):
        assessment = self.start_transition(self.make_company_standard(certified=True))
        line = assessment.line_ids.filtered(lambda l: l.to_clause_id.number == "6.3")
        line.write({"owner_id": self.iso_users["user"].id, "due_date": fields.Date.today()})
        line.action_create_task()
        self.assertEqual(line.task_id.project_id, self.company.tk_iso_project_id)
        self.assertEqual(line.task_id.user_ids, self.iso_users["user"])
        self.assertEqual(line.status, "in_progress")

    def test_only_one_open_transition_and_no_empty_edition(self):
        standard = self.make_company_standard()
        self.start_transition(standard)
        with self.assertRaises(UserError):
            self.start_transition(standard)
        empty = self.env["tk.iso.standard.edition"].create({"standard_id": self.standard.id, "year": 2032,
                                                             "status": "draft"})
        other = self.make_company_standard_for_new_company()
        with self.assertRaises(UserError):
            self.env["tk.iso.transition.wizard"].create({"company_standard_id": other.id,
                                                          "target_edition_id": empty.id}).action_confirm()

    def make_company_standard_for_new_company(self):
        company = self.env["res.company"].create({"name": "Second Co"})
        return self.env["tk.iso.company.standard"].create({
            "company_id": company.id, "standard_id": self.standard.id, "edition_id": self.edition_old.id})

    def test_deadline_reminder(self):
        standard = self.make_company_standard(certified=True,
                                              transition_ends_on=fields.Date.today() + timedelta(days=30))
        assessment = self.start_transition(standard)
        standard.transition_ends_on = fields.Date.today() + timedelta(days=30)
        Assessment = self.env["tk.iso.transition.assessment"]
        Assessment._cron_transition_deadlines()
        Assessment._cron_transition_deadlines()
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_transition")
        self.assertEqual(len(assessment.activity_ids.filtered(lambda a: a.activity_type_id == activity_type)), 1)

    def test_reports_render(self):
        standard = self.make_company_standard(certified=True)
        assessment = self.start_transition(standard)
        Report = self.env["ir.actions.report"]
        html, _type = Report._render_qweb_html("tk_iso_compliance.report_tk_iso_readiness", standard.ids)
        self.assertIn("Clause 4.1", html.decode())
        html, _type = Report._render_qweb_html("tk_iso_compliance.report_tk_iso_transition", assessment.ids)
        self.assertIn("Climate added", html.decode())
