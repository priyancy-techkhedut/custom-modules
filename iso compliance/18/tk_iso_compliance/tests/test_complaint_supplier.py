# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from ..tools.permits import iso_permit
from .test_nonconformity import OperationCommon


@tagged("post_install", "-at_install")
class TestComplaint(OperationCommon):

    def new_complaint(self, **vals):
        return self.env["tk.iso.complaint"].with_user(self.user).create({
            "subject": "Paint damage on frames", "partner_id": self.customer.id, "company_id": self.company.id,
            "description": "6 of 20 frames scratched on delivery", "owner_id": self.user.id, **vals})

    def test_deadlines_from_settings(self):
        received = fields.Datetime.now()
        complaint = self.new_complaint(received_at=received)
        self.assertTrue(complaint.name.startswith("CMP/"))
        self.assertEqual(complaint.ack_due_at, received + timedelta(hours=24))
        self.assertEqual(complaint.response_due_on, received.date() + timedelta(days=10))
        # the form sends the editable Answer By: Acknowledge By must still be computed, or Acknowledge fails
        typed = self.new_complaint(received_at=received, response_due_on=received.date() + timedelta(days=3))
        self.assertEqual(typed.ack_due_at, received + timedelta(hours=24))
        typed.action_acknowledge()

    def test_late_acknowledgment_is_recorded_once(self):
        complaint = self.new_complaint(received_at=fields.Datetime.now() - timedelta(hours=30))
        Complaint = self.env["tk.iso.complaint"]
        self.assertIn(complaint, Complaint._cron_deadlines())
        self.assertFalse(Complaint._cron_deadlines(), "recorded once")
        self.assertTrue(complaint.deadline_missed)
        self.assertEqual(len(self.trail(complaint, "deadline_missed")), 1)
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_complaint")
        self.assertIn(self.manager, complaint.activity_ids.filtered(
            lambda activity: activity.activity_type_id == activity_type).user_id)
        complaint.action_acknowledge()                          # late, but never blocked
        self.assertEqual(len(self.trail(complaint, "deadline_missed")), 1)

    def test_acknowledging_late_without_the_cron(self):
        complaint = self.new_complaint(received_at=fields.Datetime.now() - timedelta(hours=30))
        complaint.action_acknowledge()
        self.assertTrue(complaint.deadline_missed)
        on_time = self.new_complaint()
        on_time.action_acknowledge()
        self.assertFalse(on_time.deadline_missed)

    def test_customer_gets_the_acknowledgment_and_the_answer(self):
        complaint = self.new_complaint()
        complaint.action_acknowledge()
        acknowledgment = complaint.message_ids.filtered(lambda message: complaint.name in (message.subject or ""))
        self.assertEqual(len(acknowledgment), 1)
        self.assertIn(self.customer, acknowledgment.partner_ids)
        complaint.owner_id = self.user
        complaint.action_investigate()
        with self.assertRaises(ValidationError):
            complaint.action_respond()                          # no answer written
        complaint.response = "<p>We changed the packaging and send 6 new frames.</p>"
        complaint.action_respond()
        self.assertTrue(complaint.responded_at)
        answers = complaint.message_ids.filtered(lambda message: "Our answer" in (message.subject or ""))
        self.assertIn("changed the packaging", str(answers.body))

    def test_justified_complaint_needs_a_nonconformity_to_close(self):
        complaint = self.new_complaint(item_ref="FR-B12")
        complaint.action_acknowledge()
        complaint.response = "<p>Replaced.</p>"
        complaint.action_respond()
        complaint.write({"justified": True, "customer_reaction": "accepted"})
        with iso_permit(("signed", "closed"), complaint), self.assertRaises(ValidationError):
            complaint._iso_move("closed")
        action = complaint.action_investigate()                 # back to investigating
        self.assertTrue(action)
        action = complaint.action_raise_ncr()
        nc = self.env["tk.iso.nonconformity"].browse(action["res_id"])
        self.assertEqual((nc.source, nc.complaint_id, nc.partner_id, nc.item_ref, complaint.nc_id),
                         ("complaint", complaint, self.customer, "FR-B12", nc))
        complaint.action_respond()
        with iso_permit(("signed", "closed"), complaint), self.assertRaises(ValidationError):
            complaint._iso_move("closed")                       # justified: costs entered or waived
        self.env["tk.iso.cost.entry"].create({"res_model": complaint._name, "res_id": complaint.id,
                                              "company_id": self.company.id, "category": "external_failure",
                                              "description": "6 replacement frames", "amount": 1800})
        self.sign(complaint.with_user(self.manager).action_close(), self.manager, "Customer satisfied")
        self.assertEqual(complaint.state, "closed")
        complaint.with_user(self.user).rating = "4"             # satisfaction may come after closing


@tagged("post_install", "-at_install")
class TestSuppliers(OperationCommon):

    def setUp(self):
        super().setUp()
        self.auditor = self.iso_users["auditor"]
        self.approval = self.env["tk.iso.supplier.approval"].with_user(self.auditor).create({
            "partner_id": self.supplier.id, "company_id": self.company.id})

    def test_approval_is_signed_and_unique(self):
        self.assertEqual(self.approval.state, "evaluating")
        with self.assertRaises(ValidationError):
            self.approval.action_approve()                      # no scope, no re-evaluation date
        self.approval.write({"scope_note": "Grey iron castings", "valid_until": fields.Date.today() + timedelta(days=365)})
        action = self.approval.action_approve()
        self.assertEqual(action["res_model"], "tk.iso.sign.wizard")
        self.sign(self.approval.with_user(self.manager).action_approve(), self.manager, "Audit passed")
        self.assertEqual(self.approval.state, "approved")
        with self.assertRaises(ValidationError):
            self.approval.action_probation()                   # needs a reason
        self.approval.reason = "Two late deliveries"
        self.approval.action_probation()
        self.assertEqual(self.supplier.with_user(self.user).tk_iso_supplier_state, "probation")
        with self.assertRaises(IntegrityError), mute_logger("odoo.sql_db"), self.cr.savepoint():
            self.env["tk.iso.supplier.approval"].create({"partner_id": self.supplier.id, "company_id": self.company.id})
            self.env.flush_all()

    def test_conditional_approval_needs_conditions(self):
        self.approval.write({"scope_note": "Coating", "valid_until": fields.Date.today() + timedelta(days=180)})
        with iso_permit(("signed", "approved"), self.approval), self.assertRaises(ValidationError):
            self.approval._iso_move("conditional")
        self.approval.conditions = "Coating thickness report with every lot"
        with iso_permit(("signed", "approved"), self.approval):
            self.approval._iso_move("conditional")

    def test_re_evaluation_reminder(self):
        self.approval.write({"scope_note": "Castings", "valid_until": fields.Date.today() + timedelta(days=20)})
        with iso_permit(("signed", "approved"), self.approval):
            self.approval._iso_move("approved")
        Approval = self.env["tk.iso.supplier.approval"]
        self.assertIn(self.approval, Approval._cron_re_evaluation())
        self.assertNotIn(self.approval, Approval._cron_re_evaluation())

    def test_certificate_expiry_notices(self):
        certificate = self.env["tk.iso.supplier.certificate"].with_user(self.user).create({
            "approval_id": self.approval.id, "name": "ISO 9001:2015", "number": "Q-1234",
            "expires_on": fields.Date.today() + timedelta(days=25)})
        self.assertEqual(certificate.status, "expiring")
        Certificate = self.env["tk.iso.supplier.certificate"]
        Certificate._cron_expiry_notices()
        Certificate._cron_expiry_notices()
        self.assertEqual(certificate.notified_days, 30)
        emails = certificate.message_ids.filtered(lambda message: "expires on" in (message.subject or ""))
        self.assertEqual(len(emails), 1)
        self.assertIn(self.supplier, emails.partner_ids)
        certificate.expires_on = fields.Date.today() + timedelta(days=1095)     # renewed
        self.assertEqual((certificate.notified_days, certificate.status), (0, "valid"))
        with self.assertRaises(ValidationError):
            certificate.write({"issued_on": fields.Date.today(), "expires_on": fields.Date.today() - timedelta(days=1)})

    def test_evaluation_scores(self):
        evaluation = self.env["tk.iso.supplier.evaluation"].with_user(self.auditor).create({
            "approval_id": self.approval.id, "period_from": fields.Date.today() - timedelta(days=180),
            "quality_score": 90, "delivery_score": 70, "responsiveness_score": 80})
        self.assertEqual((evaluation.quality_weight, evaluation.delivery_weight, evaluation.responsiveness_weight),
                         (50, 30, 20))
        self.assertAlmostEqual(evaluation.total_score, 82.0)
        self.assertEqual(evaluation.grade, "b")
        evaluation.quality_weight = 60
        with self.assertRaises(ValidationError):
            evaluation.action_done()                            # weights add up to 110
        evaluation.write({"quality_weight": 50, "quality_score": 30, "delivery_score": 30, "responsiveness_score": 30})
        self.approval.write({"scope_note": "Castings", "valid_until": fields.Date.today() + timedelta(days=300)})
        with iso_permit(("signed", "approved"), self.approval):
            self.approval._iso_move("approved")
        evaluation.action_done()
        self.assertEqual((self.approval.last_score, self.approval.last_grade), (30.0, "d"))
        self.assertTrue(self.approval.activity_ids, "a low score suggests probation")
        with self.assertRaises(UserError):
            evaluation.quality_score = 99

    def test_access(self):
        reader = self.iso_users["reader"]
        self.assertTrue(self.approval.with_user(reader).partner_id)
        with self.assertRaises(AccessError):
            self.approval.with_user(self.user).scope_note = "users cannot approve suppliers"
        with self.assertRaises(AccessError):
            self.env["tk.iso.supplier.evaluation"].with_user(self.user).create({
                "approval_id": self.approval.id, "period_from": fields.Date.today()})


@tagged("post_install", "-at_install")
class TestScar(OperationCommon):

    def new_scar(self):
        nc = self.new_nc(source="supplier", partner_id=self.supplier.id, process_id=False, title="Porous castings")
        action = nc.action_new_scar()
        return self.env["tk.iso.scar"].browse(action["res_id"]), nc

    def test_full_flow(self):
        scar, nc = self.new_scar()
        self.assertEqual((scar.partner_id, scar.nc_id, nc.scar_ids), (self.supplier, nc, scar))
        self.assertEqual(scar.requested_response_by, fields.Date.today() + timedelta(days=14))
        scar.action_send()
        request = scar.message_ids.filtered(lambda message: "Corrective action request" in (message.subject or ""))
        self.assertIn(self.supplier, request.partner_ids)
        self.assertEqual(scar.sent_on, fields.Date.today())
        with self.assertRaises(ValidationError):
            scar.action_responded()                             # the supplier's answer is not recorded
        scar.write({"supplier_containment": "Stock sorted", "supplier_root_cause": "Mould venting blocked",
                    "supplier_actions": "Vents cleaned every shift"})
        scar.action_responded()
        with self.assertRaises(ValidationError):
            scar.action_send()                                  # sending back needs the reason
        scar.review_note = "Show the vent cleaning record"
        scar.action_send()
        self.assertEqual(scar.state, "sent")
        scar.action_responded()
        with self.assertRaises(UserError):
            scar._iso_move("accepted")                          # accepting is signed
        self.sign(scar.with_user(self.manager).action_accept(), self.manager, "Answer complete")
        with iso_permit(("signed", "verified"), scar), self.assertRaises(ValidationError):
            scar._iso_move("closed")                            # effectiveness not verified
        scar.verification_note = "Next 10 lots without porosity"
        self.sign(scar.with_user(self.manager).action_close(), self.manager, "Effective")
        self.assertEqual((scar.state, scar.is_locked), ("closed", True))

    def test_overdue_chase(self):
        scar, _nc = self.new_scar()
        scar.action_send()
        scar.sudo().requested_response_by = fields.Date.today() - timedelta(days=1)
        Scar = self.env["tk.iso.scar"]
        self.assertTrue(scar.overdue)
        self.assertIn(scar, Scar.search([("overdue", "=", True)]))
        self.assertIn(scar, Scar._cron_overdue())
        self.assertNotIn(scar, Scar._cron_overdue())

    def test_needs_an_email(self):
        silent = self.env["res.partner"].create({"name": "No Mail Foundry", "is_company": True})
        nc = self.new_nc(source="supplier", partner_id=silent.id, process_id=False)
        scar = self.env["tk.iso.scar"].browse(nc.action_new_scar()["res_id"])
        with self.assertRaises(ValidationError):
            scar.action_send()


@tagged("post_install", "-at_install")
class TestCostOfQuality(OperationCommon):

    def test_totals_waiver_and_access(self):
        nc = self.new_nc()
        Cost = self.env["tk.iso.cost.entry"].with_user(self.manager)
        Cost.create([
            {"res_model": nc._name, "res_id": nc.id, "category": "internal_failure", "description": "Rework labour",
             "amount": 320, "company_id": self.company.id},
            {"res_model": nc._name, "res_id": nc.id, "category": "internal_failure", "description": "Scrap",
             "amount": 180, "company_id": self.company.id},
        ])
        prevention = Cost.create({"category": "prevention", "description": "Welder training", "amount": 900,
                                  "company_id": self.company.id})
        self.assertEqual((nc.with_user(self.manager).cost_total, nc.with_user(self.manager).cost_count), (500.0, 2))
        self.assertEqual(prevention.source, "other")
        self.assertEqual(Cost.search([("res_id", "=", nc.id), ("res_model", "=", nc._name)])[:1].source,
                         "nonconformity")
        with self.assertRaises(AccessError):
            nc.with_user(self.user).cost_total                  # cost fields: managers and top management
        with self.assertRaises(AccessError):
            self.env["tk.iso.cost.entry"].with_user(self.user).search([])
        with self.assertRaises(ValidationError):
            Cost.create({"res_model": "res.partner", "res_id": self.customer.id, "category": "appraisal",
                         "description": "Not a quality record", "amount": 1, "company_id": self.company.id})
        with self.assertRaises(ValidationError):
            Cost.create({"category": "appraisal", "description": "Negative", "amount": -5,
                         "company_id": self.company.id})
        open_costs = nc.with_user(self.manager).action_open_costs()
        self.assertEqual(open_costs["context"]["default_res_model"], nc._name)
