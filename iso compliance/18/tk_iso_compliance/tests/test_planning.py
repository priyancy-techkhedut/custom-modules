# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged

from ..models.planning import iso_concern
from ..tools.integrity import sha256_hex
from ..tools.permits import iso_permit
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestRisks(IsoCommon):

    def setUp(self):
        super().setUp()
        self.Risk = self.env["tk.iso.risk"].with_company(self.company)
        self.matrix = self.env["tk.iso.risk.matrix"].search([("company_id", "=", self.company.id)])

    def new_risk(self, **vals):
        return self.Risk.create({"title": "Supplier fails", "company_id": self.company.id,
                                 "matrix_id": self.matrix.id, **vals})

    def test_every_company_gets_a_matrix_and_a_project(self):
        self.assertEqual(len(self.matrix), 1)
        self.assertEqual(self.matrix.size, 5)
        self.assertEqual(len(self.matrix.band_ids), 4)
        self.assertEqual(self.company.tk_iso_project_id.company_id, self.company)

    def test_scores_and_levels(self):
        risk = self.new_risk(likelihood=4, impact=4)
        self.assertTrue(risk.name.startswith("RSK/"))
        self.assertEqual((risk.inherent_score, risk.inherent_level, risk.level), (16, "high", "high"))
        risk.write({"residual_likelihood": 2, "residual_impact": 2})
        self.assertEqual((risk.residual_score, risk.current_score, risk.level), (4, 4, "low"))
        # changing the bands updates the stored levels
        self.matrix.band_ids.filtered(lambda band: band.level == "low").max_score = 3
        self.matrix.band_ids.filtered(lambda band: band.level == "medium").min_score = 4
        self.assertEqual(risk.level, "medium")
        with self.assertRaises(ValidationError):
            risk.likelihood = 6

    def test_heatmap_counts_open_risks(self):
        self.new_risk(likelihood=4, impact=4)
        self.new_risk(likelihood=4, impact=4)
        self.matrix.invalidate_recordset(["heatmap_html"])
        html = str(self.matrix.heatmap_html)
        self.assertIn("o_tk_iso_heat_high", html)
        self.assertIn("<div class='fw-bold'>2</div>", html)

    def test_grid_for_the_risk_form(self):
        grid = self.matrix.with_user(self.iso_users["reader"]).tk_iso_grid()
        self.assertEqual((grid["size"], grid["likelihood"][0], grid["impact"][-1]), (5, "Rare", "Severe"))
        self.assertEqual((grid["levels"][4]["level"], grid["levels"][16]["level"], grid["levels"][25]["label"]),
                         ("low", "high", "Critical"))

    def test_workflow_guards(self):
        risk = self.new_risk()
        with self.assertRaises(ValidationError):
            risk._iso_move("assessed")
        risk.write({"likelihood": 3, "impact": 4})
        risk._iso_move("assessed")
        with self.assertRaises(ValidationError):
            risk._iso_move("treating")                   # no treatment yet
        task = self.env["project.task"].create({"name": "Second supplier", "project_id": self.company.tk_iso_project_id.id,
                                                "company_id": self.company.id})
        risk.write({"treatment": "reduce", "task_ids": [(4, task.id)]})
        risk._iso_move("treating")
        risk.write({"residual_likelihood": 1, "residual_impact": 4})
        with self.assertRaises(ValidationError):
            risk._iso_move("monitoring")                 # the action is still open
        task.state = "1_done"
        risk._iso_move("monitoring")
        risk._iso_move("closed")
        self.assertTrue(risk.is_locked)
        with self.assertRaises(UserError):
            risk.title = "changed"

    def test_accepting_a_risk_is_signed(self):
        risk = self.new_risk(likelihood=2, impact=2)
        risk._iso_move("assessed")
        risk.treatment = "accept"
        self.assertEqual(risk._iso_sign_meaning("monitoring"), "accepted")
        with self.assertRaises(UserError):
            risk._iso_move("monitoring")
        with iso_permit(("signed", "accepted"), risk):
            risk._iso_move("monitoring")
        self.assertEqual(risk.state, "monitoring")

    def test_users_edit_their_own_risks_only(self):
        user = self.iso_users["user"]
        own = self.env["tk.iso.risk"].with_user(user).create({"title": "Mine", "company_id": self.company.id})
        own.with_user(user).description = "ok"
        other = self.new_risk(owner_id=self.iso_users["manager"].id)
        with self.assertRaises(AccessError):
            other.with_user(user).description = "not mine"


@tagged("post_install", "-at_install")
class TestOpportunitiesObjectivesChanges(IsoCommon):

    def test_opportunity(self):
        opportunity = self.env["tk.iso.opportunity"].create({"title": "Repair services", "company_id": self.company.id})
        with self.assertRaises(ValidationError):
            opportunity._iso_move("evaluated")
        opportunity.write({"benefit": "4", "feasibility": "3"})
        self.assertEqual(opportunity.priority_score, 12)
        opportunity._iso_move("evaluated")
        with self.assertRaises(ValidationError):
            opportunity._iso_move("rejected")           # a reason is required
        opportunity._iso_move("pursuing")
        with self.assertRaises(ValidationError):
            opportunity._iso_move("realised")
        opportunity.realised_outcome = "Three repair contracts signed."
        opportunity._iso_move("realised")
        self.assertTrue(opportunity.is_locked)

    def test_objective(self):
        objective = self.env["tk.iso.objective"].create({
            "name": "On-time delivery", "company_id": self.company.id, "baseline": 80, "target": 90,
            "measurement_ids": [(0, 0, {"date": fields.Date.today() - timedelta(days=1), "value": 85})],
        })
        self.assertEqual((objective.last_value, objective.progress, objective.on_target), (85.0, 50.0, False))
        with self.assertRaises(ValidationError):
            objective._iso_move("in_progress")          # no end date and no plan
        objective.write({"date_end": fields.Date.today() + timedelta(days=90),
                         "plan_ids": [(0, 0, {"name": "Weekly capacity check"})]})
        objective._iso_move("in_progress")
        with self.assertRaises(ValidationError):
            objective._iso_move("achieved")
        objective.measurement_ids = [(0, 0, {"date": fields.Date.today(), "value": 92})]
        objective._iso_move("achieved")
        lower = self.env["tk.iso.objective"].create({
            "name": "Complaints", "company_id": self.company.id, "direction": "decrease", "baseline": 10, "target": 5,
            "measurement_ids": [(0, 0, {"value": 6})]})
        self.assertEqual((lower.progress, lower.on_target), (80.0, False))

    def test_change_request(self):
        change = self.env["tk.iso.change.request"].create({"title": "New line", "company_id": self.company.id})
        with self.assertRaises(ValidationError):
            change._iso_move("assessing")
        change.write({"reason": "Faster", "description": "Inspection moves to hall B"})
        change._iso_move("assessing")
        self.assertEqual(len(change.impact_ids), 6, "default impact areas")
        with self.assertRaises(ValidationError):
            change._iso_move("approval")
        change.impact_ids.write({"assessment": "None", "assessed": True})
        change._iso_move("approval")
        with self.assertRaises(UserError):
            change._iso_move("implementing")            # approval is signed
        with iso_permit(("signed", "approved"), change):
            change._iso_move("implementing")
        with self.assertRaises(ValidationError):
            change.impact_ids[0].assessment = "changed after approval"
        with self.assertRaises(ValidationError):
            change._iso_move("verifying")
        change.implemented_on = fields.Date.today()
        change._iso_move("verifying")
        with self.assertRaises(ValidationError), iso_permit(("signed", "closed"), change):
            change._iso_move("closed")                  # verification result missing
        change.verification_result = "Works, no side effects"
        with iso_permit(("signed", "closed"), change):
            change._iso_move("closed")
        self.assertTrue(change.is_locked)

    def test_policy_revisions(self):
        Policy = self.env["tk.iso.policy"]
        first = Policy.create({"name": "Quality Policy", "company_id": self.company.id, "statement": "<p>We deliver.</p>"})
        with self.assertRaises(UserError):
            first._iso_move("approved")
        with iso_permit(("signed", "approved"), first):
            first._iso_move("approved")
        with self.assertRaises(UserError):
            first.statement = "<p>Changed</p>"
        revision = Policy.browse(first.action_new_revision()["res_id"])
        self.assertEqual((revision.state, revision.previous_id), ("draft", first))
        revision.statement = "<p>We deliver and improve.</p>"
        with iso_permit(("signed", "approved"), revision):
            revision._iso_move("approved")
        self.assertEqual(first.state, "superseded")

    def test_legal_needs_are_obligations(self):
        party = self.env["tk.iso.interested.party"].create({"name": "Authority", "company_id": self.company.id,
                                                            "category": "regulator"})
        with self.assertRaises(ValidationError):
            party.need_ids = [(0, 0, {"name": "Permit", "source": "legal"})]
        party.need_ids = [(0, 0, {"name": "Permit", "source": "legal", "becomes_obligation": True})]
        self.assertEqual(party.obligation_count, 1)

    def test_process_cannot_be_its_own_parent(self):
        parent = self.env["tk.iso.process"].create({"name": "Parent", "company_id": self.company.id})
        child = self.env["tk.iso.process"].create({"name": "Child", "company_id": self.company.id, "parent_id": parent.id})
        with self.assertRaises((UserError, ValidationError)):        # Odoo's own loop check may fire first
            parent.parent_id = child

    def test_review_reminder(self):
        issue = self.env["tk.iso.context.issue"].create({
            "name": "Energy prices", "company_id": self.company.id, "owner_id": self.iso_users["manager"].id,
            "review_on": fields.Date.today() + timedelta(days=3)})
        Review = self.env["tk.iso.review.mixin"]
        Review._cron_review_reminders()
        Review._cron_review_reminders()
        activities = issue.activity_ids
        self.assertEqual(len(activities), 1)
        self.assertEqual(activities.user_id, self.iso_users["manager"])


@tagged("post_install", "-at_install")
class TestConcerns(IsoCommon):

    def setUp(self):
        super().setUp()
        self.Concern = self.env["tk.iso.concern"]

    def test_named_report_hides_the_reporter(self):
        reporter = self.iso_users["reader"]
        concern, code = self.Concern._tk_iso_report(self.company, "ethics", "Gift from a supplier", reporter=reporter)
        self.assertEqual(concern.create_uid, self.env.ref("base.user_root"), "the record does not point to the reporter")
        self.assertEqual(concern.sudo().reporter_user_id, reporter)
        investigator = self.iso_users["user"]
        concern.sudo().assignee_id = investigator
        self.assertIn("Hidden", concern.with_user(self.iso_users["manager"]).reporter_label)
        self.assertEqual(concern.with_user(investigator).reporter_label, reporter.name)
        self.assertEqual(concern.with_user(self.iso_users["admin"]).reporter_label, reporter.name)
        with self.assertRaises(AccessError):
            concern.with_user(self.iso_users["manager"]).read(["reporter_user_id"])
        self.assertEqual(concern.sudo().follow_up_hash, sha256_hex(code), "only the hash of the code is stored")
        self.assertEqual(self.Concern._tk_iso_find_by_code(code), concern)

    def test_anonymous_report_leaves_no_trace_of_the_reporter(self):
        concern, _code = self.Concern.with_user(self.iso_users["reader"])._tk_iso_report(
            self.company, "quality", "Stamps applied too early", channel="speak_up")
        concern = concern.sudo()
        self.assertTrue(concern.anonymous)
        self.assertFalse(concern.reporter_user_id)
        root = self.env.ref("base.user_root")
        self.assertEqual((concern.create_uid, concern.write_uid), (root, root))
        entries = self.trail(concern)
        self.assertEqual(set(entries.mapped("user_id")), {root})
        self.assertEqual(set(entries.mapped("actor_kind")), {"public"})

    def test_speak_up_rate_limit(self):
        recent = self.Concern.search_count([("channel", "=", "speak_up"),
                                            ("create_date", ">=", fields.Datetime.now() - timedelta(hours=1))])
        with patch.object(iso_concern, "PUBLIC_REPORTS_PER_HOUR", recent + 2):
            self.Concern._tk_iso_report(self.company, "other", "one", channel="speak_up")
            self.Concern._tk_iso_report(self.company, "other", "two", channel="speak_up")
            with self.assertRaises(ValidationError):
                self.Concern._tk_iso_report(self.company, "other", "three", channel="speak_up")

    def test_workflow_and_feedback(self):
        concern, code = self.Concern._tk_iso_report(self.company, "safety", "Weak fume extraction",
                                                    reporter=self.iso_users["reader"])
        concern._iso_move("triage")
        with self.assertRaises(ValidationError):
            concern._iso_move("investigating")
        concern.write({"triage_level": "high", "assignee_id": self.iso_users["user"].id})
        concern._iso_move("investigating")
        concern.outcome = "Filter replaced, monthly check added."
        concern._iso_move("resolved")
        with self.assertRaises(ValidationError):
            concern._iso_move("closed")                 # the reporter was not told
        self.env["tk.iso.concern.dialogue"].with_user(self.iso_users["user"]).create(
            {"concern_id": concern.id, "author": "team", "body": "Thank you, fixed."})
        self.assertTrue(concern.reporter_feedback_on)
        concern._iso_move("closed")
        concern._tk_iso_reporter_reply("Thanks!")
        self.assertEqual(concern.dialogue_ids.mapped("author"), ["team", "reporter"])

    def test_triage_escalation(self):
        concern, _code = self.Concern._tk_iso_report(self.company, "quality", "Late triage")
        self.env.cr.execute("UPDATE tk_iso_concern SET create_date = %s WHERE id = %s",
                            [fields.Datetime.now() - timedelta(hours=60), concern.id])
        concern.invalidate_recordset()
        before = len(concern.activity_ids)
        self.Concern._cron_triage_sla()
        self.Concern._cron_triage_sla()
        managers = self.company._tk_iso_concern_managers()
        self.assertEqual(len(concern.activity_ids), before + len(managers))
        self.assertTrue(concern.triage_escalated)

    def test_raise_wizard(self):
        wizard = self.env["tk.iso.concern.wizard"].with_user(self.iso_users["reader"]).with_company(self.company).create(
            {"category": "quality", "description": "Calibration stickers missing"})
        wizard.action_submit()
        self.assertEqual(wizard.state, "done")
        concern = self.Concern._tk_iso_find_by_code(wizard.follow_up_code)
        self.assertEqual(concern.name, wizard.concern_name)
        self.assertEqual(concern.sudo().reporter_user_id, self.iso_users["reader"])
        self.assertNotIn("Calibration", wizard.description, "the text is not kept on the wizard")
