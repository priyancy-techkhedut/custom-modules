# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from ..models.evaluation.iso_management_review import INPUTS
from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestManagementReview(IsoCommon):
    """A review chaired by top management, prepared from the test company's data."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.top = cls.iso_users["top_management"]
        cls.manager = cls.iso_users["manager"]
        cls.today = fields.Date.today()
        NC = cls.env["tk.iso.nonconformity"]
        for title in ("Weld crack", "Paint run", "Late delivery"):
            NC.create({"title": title, "company_id": cls.company.id})
        cls.env["tk.iso.concern"].create({"company_id": cls.company.id, "description": "Unsafe ladder"})
        kpi = cls.env["tk.iso.kpi"].search([("company_id", "=", cls.company.id), ("code", "=", "NCR_RAISED")])
        kpi.with_user(cls.manager).action_approve()

    def new_review(self, **vals):
        return self.env["tk.iso.management.review"].with_user(self.top).create({
            "title": "Management review", "company_id": self.company.id,
            "period_from": self.today.replace(month=1, day=1), "period_to": self.today, **vals})

    def schedule(self, review):
        review.write({"meeting_at": fields.Datetime.now(), "chair_id": self.top.id,
                      "attendee_ids": [Command.set((self.top | self.manager).ids)]})
        review.action_schedule()
        review.action_prepare_inputs()
        return review

    def closed_review(self, decision="Automate weld inspection"):
        review = self.schedule(self.new_review())
        review.input_ids.write({"discussion": "Discussed in the meeting."})
        review.action_held()
        review.write({"conclusion": "<p>Suitable, adequate and effective.</p>", "output_ids": [Command.create({
            "kind": "improvement", "decision": decision, "owner_id": self.manager.id,
            "due_date": self.today + timedelta(days=60)})]})
        self.sign(review.action_close(), self.top)
        return review

    def test_inputs_are_prepared_from_the_data(self):
        review = self.new_review()
        self.assertTrue(review.name.startswith("MR/"))
        with self.assertRaises(ValidationError):
            review.action_schedule()                              # no meeting date or chair
        with self.assertRaises(ValidationError):
            self.new_review(period_to=self.today.replace(month=1, day=1) - timedelta(days=1))
        review.write({"meeting_at": fields.Datetime.now(), "chair_id": self.top.id})
        review.action_schedule()
        self.assertEqual(review.state, "scheduled")
        self.assertFalse(review.input_ids, "Schedule leaves the inputs to Prepare Inputs")
        review.action_prepare_inputs()
        self.assertEqual(review.input_ids.mapped("code"), [code for code, _label in INPUTS])
        # the KPIs at the time of the review are frozen in a snapshot
        self.assertEqual(review.snapshot_id.kind, "on_demand")
        self.assertEqual(review.snapshot_id._tk_iso_values()["NCR_RAISED"]["value"], 3.0)
        summaries = {line.code: line.summary for line in review.input_ids}
        self.assertIn("First management review", summaries["previous_actions"])
        self.assertIn("3 nonconformities raised", summaries["nonconformities"])
        self.assertIn("1 of 1 KPIs on target", summaries["monitoring"])
        self.assertIn("1 concerns raised", summaries["culture"])
        # preparing again refreshes the summaries and keeps what was said
        review.input_ids[0].discussion = "All done."
        self.env["tk.iso.nonconformity"].create({"title": "Wrong label", "company_id": self.company.id})
        review.action_prepare_inputs()
        self.assertEqual(len(review.input_ids), len(INPUTS))
        self.assertEqual(review.input_ids[0].discussion, "All done.")
        self.assertIn("4 nonconformities raised", review.input_ids.filtered(
            lambda line: line.code == "nonconformities").summary)

    def test_held_closed_and_signed_by_the_chair(self):
        review = self.schedule(self.new_review())
        with self.assertRaises(ValidationError):
            review.action_held()                                  # nothing discussed yet
        review.input_ids.write({"discussion": "Discussed in the meeting."})
        review.action_held()
        with self.assertRaises(UserError):
            review.action_prepare_inputs()                        # the meeting took place
        output = self.env["tk.iso.mr.output"].with_user(self.top).create({
            "review_id": review.id, "decision": "Automate weld inspection"})
        with self.assertRaises(ValidationError):
            review.action_close()                                 # no conclusion
        review.conclusion = "<p>Suitable, adequate and effective.</p>"
        with self.assertRaises(ValidationError):
            review.action_close()                                 # the decision has no owner or due date
        output.write({"owner_id": self.manager.id, "due_date": self.today + timedelta(days=60)})
        with self.assertRaises(ValidationError):
            review.with_user(self.manager).action_close()         # the chair signs the minutes
        self.sign(review.action_close(), self.top)
        self.assertEqual((review.state, review.is_locked), ("closed", True))
        with self.assertRaises(UserError):
            review.input_ids[0].discussion = "Rewritten later"
        with self.assertRaises(UserError):
            output.decision = "Rewritten later"
        with self.assertRaises(UserError):
            self.env["tk.iso.mr.output"].with_user(self.top).create({"review_id": review.id, "decision": "Added later"})
        minutes, _format = self.env["ir.actions.report"]._render_qweb_pdf(
            "tk_iso_compliance.action_report_tk_iso_management_review", review.ids)
        self.assertIn(b"Automate weld inspection", minutes)

    def test_decisions_are_carried_out_and_followed_up(self):
        review = self.closed_review()
        output = review.output_ids
        # follow-up links are set after signing
        output.with_user(self.manager).action_create_capa()
        capa = output.capa_id
        self.assertEqual((capa.mr_id, capa.action_type, capa.owner_id, capa.due_date),
                         (review, "improvement", self.manager, output.due_date))
        self.assertEqual(review.capa_ids, capa)
        output.with_user(self.manager).action_create_capa()
        self.assertEqual(review.capa_ids, capa, "created once")
        self.assertFalse(output.done)
        output.with_user(self.manager).action_create_change()
        self.assertEqual(output.change_request_id.owner_id, self.manager)
        output.with_user(self.manager).action_create_task()
        task = output.task_id.with_user(self.manager)
        self.assertEqual((task.project_id, task.user_ids), (self.company.tk_iso_project_id, self.manager))
        task.state = "1_done"
        self.assertTrue(output.done)
        # the next review starts from the open decisions of this one
        later = self.new_review(period_from=self.today + timedelta(days=1), period_to=self.today + timedelta(days=90))
        summary = later._tk_iso_input_summaries()["previous_actions"]
        self.assertIn(f"1 of 1 decisions of {review.display_name}", summary)
