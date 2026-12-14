# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.models.evaluation.iso_kpi import period_bounds
from odoo.addons.tk_iso_compliance.tests.common import IsoCommon
from odoo.addons.tk_iso_compliance.tools.permits import iso_permit


@tagged("post_install", "-at_install")
class TestSurveyBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.survey = cls.env.ref("tk_iso_compliance_survey.survey_tk_iso_complaint")
        cls.customer = cls.env["res.partner"].create({"name": "Machine Builder AG", "is_company": True,
                                                      "email": "buyer@machines.example.com"})

    def closed_complaint(self):
        user = self.iso_users["user"]
        complaint = self.env["tk.iso.complaint"].with_user(user).create({
            "subject": "Scratched frames", "description": "6 of 20", "partner_id": self.customer.id,
            "company_id": self.company.id, "owner_id": user.id})
        complaint.action_acknowledge()
        complaint.response = "<p>Replacement frames sent.</p>"
        complaint.action_respond()
        complaint.customer_reaction = "accepted"
        with iso_permit(("signed", "closed"), complaint):
            complaint._iso_move("closed")
        return complaint

    def test_shipped_surveys_and_kpis(self):
        self.assertEqual(self.company.tk_iso_complaint_survey_id, self.survey)
        self.assertEqual((self.survey.scoring_type, len(self.survey.question_ids)), ("scoring_without_answers", 3))
        self.assertEqual(self.survey.question_ids[0].suggested_answer_ids.mapped("answer_score"), [0, 1, 2, 3, 4])
        codes = set(self.env["tk.iso.kpi"].search([("company_id", "=", self.company.id)]).mapped("code"))
        self.assertLessEqual({"CSAT_SURVEY", "CULTURE_SURVEY"}, codes)
        self.assertIn("survey.user_input", self.company.tk_iso_kpi_model_ids.mapped("model"))

    def test_survey_after_a_complaint(self):
        complaint = self.closed_complaint()
        answer = complaint.tk_iso_survey_input_id.sudo()      # the customer answers on the public page
        self.assertEqual((answer.survey_id, answer.partner_id, complaint.tk_iso_survey_state),
                         (self.survey, self.customer, "new"))
        self.assertTrue(self.env["mail.mail"].search([("recipient_ids", "in", self.customer.ids),
                                                      ("body_html", "ilike", answer.access_token)]))
        for question in self.survey.question_ids:
            happy = question.suggested_answer_ids.filtered(lambda suggestion: suggestion.answer_score == 3)
            answer._save_lines(question, happy.id)
        answer._mark_done()
        self.assertEqual((complaint.tk_iso_survey_state, complaint.tk_iso_survey_score), ("done", 75.0))
        complaint._tk_iso_send_survey()
        self.assertEqual(complaint.tk_iso_survey_input_id, answer, "invited once")
        # the score is a KPI, read by a manager who may read survey answers
        manager = new_test_user(self.env, login="iso_survey_manager",
                                groups="tk_iso_compliance.group_iso_manager,survey.group_survey_user",
                                company_id=self.company.id, company_ids=[fields.Command.set(self.company.ids)])
        kpi = self.env["tk.iso.kpi"].search([("company_id", "=", self.company.id), ("code", "=", "CSAT_SURVEY")])
        self.assertEqual(kpi.with_user(manager)._tk_iso_value(*period_bounds("quarter", fields.Date.today())), 75.0)

    def test_no_survey_without_an_email(self):
        self.customer.email = False
        self.assertFalse(self.closed_complaint().tk_iso_survey_input_id)
