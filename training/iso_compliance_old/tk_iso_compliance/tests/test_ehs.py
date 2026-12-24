# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


class EhsCommon(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.owner = cls.iso_users["process_owner"]
        cls.user = cls.iso_users["user"]
        cls.manager = cls.iso_users["manager"]
        cls.today = fields.Date.today()

    def new_obligation(self, **vals):
        return self.env["tk.iso.compliance.obligation"].with_user(self.owner).create({
            "title": "Air emission permit", "company_id": self.company.id, "source": "permit",
            "requirement": "VOC below 50 mg/Nm3, yearly stack measurement", "owner_id": self.owner.id, **vals})

    def new_plan(self, **vals):
        return self.env["tk.iso.emergency.plan"].with_user(self.owner).create({
            "title": "Fire in the paint store", "company_id": self.company.id, "responsible_id": self.owner.id,
            "scenario": "Solvent vapour ignites", "response": "<p>Alarm, evacuate, close the drain.</p>", **vals})


@tagged("post_install", "-at_install")
class TestComplianceObligations(EhsCommon):

    def test_evaluation_cycle(self):
        obligation = self.new_obligation(evaluation_months=6)
        self.assertTrue(obligation.name.startswith("OBL/"))
        with self.assertRaises(UserError):
            obligation.action_evaluate()                          # not in force yet
        obligation.action_activate()
        self.assertEqual((obligation.compliance_status, obligation.next_evaluation_on),
                         ("not_evaluated", self.today), "due from the day it comes into force")
        self.assertTrue(obligation.evaluation_due)
        evaluation = self.env["tk.iso.compliance.evaluation"].browse(
            obligation.with_user(self.user).action_evaluate()["res_id"]).with_user(self.user)
        self.assertEqual((evaluation.evaluator_id, evaluation.state), (self.user, "draft"))
        with self.assertRaises(ValidationError):
            evaluation.action_done()                              # no result or evidence
        evaluation.write({"result": "compliant", "evidence": "Stack measurement report: 31 mg/Nm3",
                          "date": self.today - timedelta(days=5)})
        self.sign(evaluation.action_done(), self.user)
        self.assertEqual((evaluation.state, evaluation.is_locked), ("done", True))
        self.assertEqual((obligation.compliance_status, obligation.last_evaluated_on),
                         ("compliant", self.today - timedelta(days=5)))
        self.assertEqual(obligation.next_evaluation_on, self.today - timedelta(days=5) + relativedelta(months=6))
        self.assertFalse(obligation.evaluation_due)
        with self.assertRaises(UserError):
            evaluation.evidence = "Rewritten later"

    def test_not_compliant_needs_a_nonconformity(self):
        obligation = self.new_obligation(source="law", title="Hazardous waste labelling")
        obligation.action_activate()
        evaluation = self.env["tk.iso.compliance.evaluation"].with_user(self.user).create({
            "obligation_id": obligation.id, "result": "non_compliant", "evidence": "Two drums without labels"})
        with self.assertRaises(ValidationError):
            evaluation.action_done()
        evaluation.action_raise_ncr()
        nc = evaluation.nc_id
        self.assertEqual((nc.source, nc.severity, nc.reference, nc.owner_id), ("compliance", "major", obligation,
                                                                            self.owner))
        self.sign(evaluation.action_done(), self.user)
        self.assertEqual(obligation.compliance_status, "non_compliant")
        future = self.env["tk.iso.compliance.evaluation"].with_user(self.user).create({
            "obligation_id": obligation.id, "result": "compliant", "evidence": "x",
            "date": self.today + timedelta(days=3)})
        with self.assertRaises(ValidationError):
            future.action_done()

    def test_guards_reminders_and_retirement(self):
        draft = self.new_obligation(requirement=" ")
        with self.assertRaises(ValidationError):
            draft.action_activate()
        with self.assertRaises(UserError):
            self.env["tk.iso.compliance.evaluation"].with_user(self.user).create({"obligation_id": draft.id})
        with self.assertRaises(ValidationError):
            self.new_obligation(evaluation_months=0)
        permit = self.new_obligation(valid_until=self.today + timedelta(days=30))
        permit.action_activate()
        self.assertTrue(permit.permit_expiring)
        Obligation = self.env["tk.iso.compliance.obligation"]
        Obligation._cron_reminders()
        Obligation._cron_reminders()
        self.assertEqual(len(permit.activity_ids), 1, "one reminder")
        self.assertEqual(permit.activity_ids.user_id, self.owner)
        open_evaluation = self.env["tk.iso.compliance.evaluation"].with_user(self.user).create(
            {"obligation_id": permit.id})
        with self.assertRaises(ValidationError):
            permit.action_retire()                                # an evaluation is still open
        open_evaluation.action_cancel()
        permit.action_retire()
        self.assertTrue(permit.is_locked)
        with self.assertRaises(UserError):
            permit.title = "Renamed"
        self.assertFalse(permit.next_evaluation_on)


@tagged("post_install", "-at_install")
class TestEmergencyPreparedness(EhsCommon):

    def test_plan_is_approved_and_revised_by_signature(self):
        plan = self.new_plan(response=False)
        self.assertTrue(plan.name.startswith("EMP/"))
        with self.assertRaises(ValidationError):
            plan.action_approve()                                 # no response yet
        plan.response = "<p>Alarm, evacuate to point B, close the drain.</p>"
        self.sign(plan.action_approve(), self.owner)
        self.assertEqual((plan.state, plan.is_locked, plan.signature_status), ("active", True, "valid"))
        self.assertEqual(plan.next_drill_on, plan.state_date.date() + relativedelta(months=12))
        with self.assertRaises(UserError):
            plan.scenario = "Changed without approval"
        self.sign(plan.action_iso_reopen(), self.iso_users["admin"], reason="New assembly point")
        self.assertEqual((plan.state, plan.is_locked), ("revision", False))
        plan.resources = "Extinguishers, assembly point C"
        self.sign(plan.action_approve(), self.owner)
        self.assertEqual(plan.state, "active")

    def test_drills(self):
        plan = self.new_plan(drill_months=6)
        with self.assertRaises(UserError):
            plan.action_plan_drill()                              # not approved yet
        self.sign(plan.action_approve(), self.owner)
        drill = self.env["tk.iso.emergency.drill"].browse(plan.action_plan_drill()["res_id"]).with_user(self.user)
        self.assertEqual(drill.date, plan.next_drill_on)
        drill.date = self.today - timedelta(days=2)
        with self.assertRaises(ValidationError):
            drill.action_done()                                   # nothing recorded
        drill.write({"result": "partly", "observations": "Evacuation in 6 minutes, alarm not heard in the store"})
        with self.assertRaises(ValidationError):
            drill.action_done()                                   # lessons and an action are needed
        drill.lessons = "Add a flashing beacon in the store"
        with self.assertRaises(ValidationError):
            drill.action_done()
        action = drill.action_create_capa()
        capa = self.env["tk.iso.capa"].browse(action["res_id"])
        self.assertEqual((capa.drill_id, capa.owner_id, capa.action_type), (drill, self.owner, "corrective"))
        drill.action_done()
        self.assertEqual((drill.state, plan.last_drill_on, plan.next_drill_on),
                         ("done", drill.date, drill.date + relativedelta(months=6)))
        with self.assertRaises(UserError):
            drill.lessons = "Rewritten"

    def test_drill_reminders(self):
        plan = self.new_plan(drill_months=1)
        self.sign(plan.action_approve(), self.owner)
        self.env["tk.iso.emergency.plan"]._cron_drill_reminders()
        self.env["tk.iso.emergency.plan"]._cron_drill_reminders()
        self.assertEqual(len(plan.activity_ids), 1)
        self.assertEqual(plan.activity_ids.user_id, self.owner)


@tagged("post_install", "-at_install")
class TestEhsDemo(TransactionCase):

    def test_demo(self):
        permit = self.env.ref("tk_iso_compliance.demo_obligation_air_permit", raise_if_not_found=False)
        if not permit:
            self.skipTest("Demo data not loaded")
        self.assertEqual((permit.state, permit.compliance_status, permit.permit_expiring), ("active", "compliant", True))
        waste = self.env.ref("tk_iso_compliance.demo_obligation_waste")
        self.assertEqual(waste.compliance_status, "partial")
        self.assertEqual(waste.last_evaluation_id.nc_id.source, "compliance")
        self.assertEqual(self.env.ref("tk_iso_compliance.demo_obligation_conflict_minerals").compliance_status,
                         "not_evaluated")
        spill = self.env.ref("tk_iso_compliance.demo_emergency_spill")
        self.assertEqual((spill.state, spill.drill_ids.result), ("active", "partly"))
        self.assertTrue(spill.drill_ids.capa_ids)
        self.assertEqual(self.env.ref("tk_iso_compliance.demo_emergency_gas").state, "draft")
