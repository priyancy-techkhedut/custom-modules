# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from ..tools.permits import iso_permit
from .test_nonconformity import OperationCommon


@tagged("post_install", "-at_install")
class TestRootCauseAnalysis(OperationCommon):

    def new_rca(self, method, **vals):
        return self.env["tk.iso.rca"].with_user(self.user).create({
            "company_id": self.company.id, "method": method, "problem": "Cracked welds on frame B", **vals})

    def test_five_whys(self):
        rca = self.new_rca("five_whys")
        self.assertTrue(rca.name.startswith("RCA/"))
        rca.why_ids = [Command.create({"name": "The weld cooled too fast", "sequence": 1}),
                       Command.create({"name": "The plate was cold", "sequence": 2})]
        self.assertEqual(set(rca.why_ids.mapped("kind")), {"why"})
        rca.conclusion = "No preheat"
        with self.assertRaises(ValidationError):
            rca.action_conclude()                                # fewer than three whys
        rca.why_ids = [Command.create({"name": "The instruction has no preheat step", "sequence": 3,
                                       "category": "method", "root_cause": True})]
        with self.assertRaises(ValidationError):
            rca.action_conclude()                                # the root cause is not verified
        rca.why_ids.filtered("root_cause").write({"verified": True, "evidence": "Trial: preheated plates do not crack"})
        self.assertEqual(rca.root_cause_category, "method")
        rca.action_conclude()
        self.assertEqual(rca.state, "concluded")
        with self.assertRaises(UserError):
            rca.why_ids[0].name = "changed afterwards"           # the lines lock with the analysis
        with self.assertRaises(UserError):
            self.env["tk.iso.rca.cause"].create({"rca_id": rca.id, "name": "late", "kind": "why"})
        with self.assertRaises(UserError):
            rca.why_ids[0].unlink()
        # a signed reopen unlocks it
        self.sign(rca.with_user(self.iso_users["admin"]).action_iso_reopen(), self.iso_users["admin"], "New data")
        rca.why_ids[0].name = "The weld cooled too fast in the draught"
        self.assertEqual(rca.state, "analysing")
        # Settings > Signature Required For without "Reopened": the reason is enough, no login and no signature
        admin = self.iso_users["admin"]
        rca.action_conclude()
        with iso_permit("settings", rca.company_id):           # what the signed settings change does
            rca.company_id.sudo().tk_iso_signature_meaning_ids -= self.env.ref(
                "tk_iso_compliance.signature_meaning_reopened")
        action = rca.with_user(admin).action_iso_reopen()
        wizard = self.env["tk.iso.sign.wizard"].with_user(admin).with_context(action["context"]).create(
            {"reason": "Second look"})
        self.assertFalse(wizard.signature_needed)
        signatures = self.env["tk.iso.signature"].search_count([("res_model", "=", rca._name), ("res_id", "=", rca.id)])
        wizard.action_sign()                                     # no login or password in the context
        self.assertEqual(rca.state, "analysing")
        self.assertEqual(signatures, self.env["tk.iso.signature"].search_count(
            [("res_model", "=", rca._name), ("res_id", "=", rca.id)]))

    def test_fishbone_needs_a_verified_root_cause_and_a_category(self):
        rca = self.new_rca("fishbone", conclusion="Worn feeder rolls")
        rca.cause_ids = [Command.create({"name": "Worn feeder rolls", "category": "machine"}),
                         Command.create({"name": "New operator", "category": "people", "verified": True})]
        with self.assertRaises(ValidationError):
            rca.action_conclude()                                # no root cause marked
        rca.cause_ids.filtered(lambda line: line.category == "machine").write({"root_cause": True, "verified": True})
        rca.action_conclude()
        self.assertEqual(rca.root_cause_category, "machine")
        nc = self.new_nc(rca_id=rca.id)
        complaint = self.env["tk.iso.complaint"].create({"subject": "Cracks", "partner_id": self.customer.id,
                                                         "company_id": self.company.id, "description": "x",
                                                         "rca_id": rca.id})
        self.assertEqual(rca.origin, f"{nc.name}, {complaint.name}")

    def test_eight_d_and_is_is_not(self):
        eight_d = self.new_rca("eight_d", conclusion="Supplier changed the alloy", root_cause_category="material")
        with self.assertRaises(ValidationError):
            eight_d.action_conclude()
        eight_d.write({"d5_actions": "Alloy fixed in the purchase spec", "d7_prevention": "Incoming spectrometer check"})
        eight_d.action_conclude()
        is_not = self.new_rca("is_is_not", conclusion="Night shift skips preheat", root_cause_category="people")
        with self.assertRaises(ValidationError):
            is_not.action_conclude()
        is_not.write({"when_is": "Night shift", "when_is_not": "Day shift", "distinction": "No supervisor at night"})
        is_not.action_conclude()


@tagged("post_install", "-at_install")
class TestCapa(OperationCommon):

    def new_capa(self, **vals):
        today = fields.Date.today()
        return self.env["tk.iso.capa"].with_user(self.user).create({
            "title": "Preheat plates over 25 mm", "company_id": self.company.id, "action_type": "corrective",
            "description": "Add a preheat step to WI-PRD-001 and train the welders", "due_date": today,
            "effectiveness_criterion": "No cracked weld in the next 500 frames", "effectiveness_check_on": today,
            "effectiveness_direction": "at_most", "effectiveness_target": 0, "effectiveness_unit": "cracks", **vals})

    def test_ageing_report(self):
        today = fields.Date.today()
        late = self.new_capa(title="Late action", due_date=today - timedelta(days=10))
        recent = self.new_capa(title="Recent action", due_date=today + timedelta(days=5))
        done = self.new_capa(title="Cancelled action")
        done.with_user(self.manager)._iso_move("cancelled")
        self.env.flush_all()
        self.env.cr.execute("UPDATE tk_iso_capa SET create_date = now() - interval '45 days' WHERE id = %s", [late.id])
        Ageing = self.env["tk.iso.capa.ageing"].with_user(self.user)
        rows = {row.capa_id: row for row in Ageing.search([("company_id", "=", self.company.id)])}
        self.assertNotIn(done, rows, "only open actions")
        self.assertEqual((rows[late].age_bucket, rows[late].days_open, rows[late].overdue_days, rows[late].overdue),
                         ("31_60", 45, 10, True))
        self.assertEqual((rows[recent].age_bucket, rows[recent].overdue), ("0_30", False))
        self.assertEqual(rows[late].action_open_capa()["res_id"], late.id)
        groups = dict(Ageing._read_group([("company_id", "=", self.company.id)], ["age_bucket"], ["__count"]))
        self.assertEqual((groups["31_60"], groups["0_30"]), (1, 1))

    def test_planning_rules(self):
        capa = self.new_capa(effectiveness_criterion=False)
        self.assertTrue(capa.name.startswith("CAPA/"))
        with self.assertRaises(ValidationError):
            capa.action_plan()                                   # no effectiveness criterion
        capa.write({"effectiveness_criterion": "No crack",
                    "effectiveness_check_on": fields.Date.today() - timedelta(days=1)})
        with self.assertRaises(ValidationError):
            capa.action_plan()                                   # checked before it is due
        capa.effectiveness_check_on = fields.Date.today()
        capa.action_plan()
        self.assertEqual(capa.state, "planned")

    def test_tasks_block_implementation(self):
        capa = self.new_capa()
        capa.action_plan()
        capa.action_add_task()
        self.assertEqual(capa.task_ids.project_id, self.company.tk_iso_project_id)
        self.assertEqual(capa.task_ids.user_ids, self.user)
        capa.action_start()
        with self.assertRaises(ValidationError):
            capa.action_implemented()
        capa.task_ids.state = "1_done"
        capa.action_implemented()
        self.assertEqual(capa.implemented_on, self.company._tk_iso_today())

    def test_check_date_and_target(self):
        capa = self.new_capa(effectiveness_check_on=fields.Date.today() + timedelta(days=30))
        capa.action_plan()
        capa.action_start()
        capa.action_implemented()
        with self.assertRaises(ValidationError):
            capa.action_check()                                  # the check date has not come
        # the daily cron reminds the owner only once the date has come
        Capa = self.env["tk.iso.capa"]
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_capa_check")
        Capa._cron_effectiveness_due()
        self.assertFalse(capa.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type))
        capa.sudo().effectiveness_check_on = fields.Date.today()
        Capa._cron_effectiveness_due()
        Capa._cron_effectiveness_due()
        self.assertEqual(len(capa.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type)), 1)
        capa.action_check()
        capa.write({"effectiveness_value": 2, "effectiveness_result": "2 cracks in 500 frames"})
        self.assertFalse(capa.target_met)
        with iso_permit(("signed", "verified"), capa), self.assertRaises(ValidationError):
            capa._iso_move("effective")                          # the target is missed
        capa.write({"effectiveness_value": 0, "effectiveness_result": "No crack in 500 frames"})
        with self.assertRaises(UserError):
            capa._iso_move("effective")                          # signed "verified"
        action = capa.with_user(self.manager).action_effective()
        shown = self.env["tk.iso.sign.wizard"].with_user(self.manager).with_context(action["context"]).new({})
        for line in ("Type: Corrective action", "Measure: Measured value at most the target", "Target: 0.0",
                     "Measured: 0.0"):
            self.assertIn(line, shown.signed_values.splitlines(), "labels, and a zero is a value")
        self.sign(action, self.manager, "Data checked")
        self.assertEqual((capa.state, capa.is_locked, capa.signature_status), ("effective", True, "valid"))
        self.assertFalse(capa.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type))

    def test_not_effective_starts_a_new_iteration(self):
        capa = self.new_capa()
        capa.action_plan()
        capa.action_start()
        capa.action_implemented()
        capa.action_check()
        with self.assertRaises(ValidationError):
            capa.action_not_effective()                          # say what the check showed
        capa.write({"effectiveness_value": 3, "effectiveness_result": "3 cracks: preheat not applied on night shift"})
        capa.action_not_effective()
        self.assertEqual(len(capa.iteration_ids), 1)
        history = capa.iteration_ids
        self.assertEqual((history.iteration, history.value, history.checked_by_id), (1, 3.0, self.user))
        with self.assertRaises(ValidationError):
            capa.action_plan()                                   # same check date as the failed check
        capa.write({"description": "Preheat with an interlock on the welding power source",
                    "due_date": fields.Date.today() + timedelta(days=10),
                    "effectiveness_check_on": fields.Date.today() + timedelta(days=40)})
        capa.action_plan()
        self.assertEqual((capa.iteration, capa.implemented_on, capa.effectiveness_result), (2, False, False))
        self.assertEqual(capa.iteration_ids.result, "3 cracks: preheat not applied on night shift")

    def test_correction_needs_no_effectiveness_plan(self):
        capa = self.new_capa(action_type="correction", effectiveness_criterion=False, effectiveness_check_on=False,
                             effectiveness_direction="none")
        self.assertFalse(capa.needs_check)
        capa.action_plan()
        capa.action_start()
        capa.action_implemented()
        capa.action_check()
        capa.effectiveness_result = "Frames reworked and accepted"
        with iso_permit(("signed", "verified"), capa):
            capa._iso_move("effective")

    def test_actions_on_risks_and_opportunities(self):
        risk = self.env["tk.iso.risk"].with_company(self.company).create({"title": "Supplier fails",
                                                                          "company_id": self.company.id})
        action = risk.action_open_capas()
        self.assertEqual(action["context"]["default_action_type"], "risk_action")
        capa = self.env["tk.iso.capa"].with_context(action["context"]).create({"title": "Second supplier"})
        self.assertEqual((capa.risk_id, risk.capa_count), (risk, 1))
        opportunity = self.env["tk.iso.opportunity"].with_company(self.company).create({
            "title": "Repairs", "company_id": self.company.id,
                                                             "benefit": "4", "feasibility": "3"})
        self.assertEqual(opportunity.action_open_capas()["context"]["default_action_type"], "improvement")
        # regression: a realised opportunity can be reopened (the Reopen button used to fail)
        opportunity._iso_move("evaluated")
        opportunity._iso_move("pursuing")
        opportunity.realised_outcome = "Three repair contracts"
        opportunity._iso_move("realised")
        admin = self.iso_users["admin"]
        self.sign(opportunity.with_user(admin).action_iso_reopen(), admin, "More contracts expected")
        self.assertEqual(opportunity.state, opportunity._iso_reopen_state)
