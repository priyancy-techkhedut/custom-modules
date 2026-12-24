# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import TransactionCase, tagged

from odoo.addons.tk_iso_compliance.tests.test_ehs import EhsCommon


@tagged("post_install", "-at_install")
class TestEnvironmentalAspects(EhsCommon):

    def new_aspect(self, **vals):
        return self.env["tk.iso.env.aspect"].with_user(self.user).create({
            "title": "VOC emissions", "activity": "Spray painting", "company_id": self.company.id,
            "impact": "Summer smog", **vals})

    def test_significance(self):
        aspect = self.new_aspect(severity="3", frequency="3")
        self.assertTrue(aspect.name.startswith("ASP/"))
        self.assertEqual((aspect.significance_score, aspect.significant), (9, False))
        aspect.frequency = "4"
        self.assertEqual((aspect.significance_score, aspect.significant), (12, True), "threshold 12 by default")
        self.assertIn("12", aspect.significance_reason)
        self.company.tk_iso_env_significance_threshold = 15
        self.assertFalse(aspect.significant, "the company threshold applies")
        with self.assertRaises(ValidationError):
            self.company.tk_iso_env_significance_threshold = 30
        # a compliance obligation or the concern of interested parties makes any aspect significant
        obligation = self.new_obligation()
        low = self.new_aspect(severity="1", frequency="1", obligation_ids=[Command.set(obligation.ids)])
        self.assertTrue(low.significant)
        concerned = self.new_aspect(stakeholder_concern=True)
        self.assertEqual((concerned.significance_score, concerned.significant), (0, True))

    def test_evaluation_guards(self):
        aspect = self.new_aspect(impact=False)
        with self.assertRaises(ValidationError):
            aspect.action_evaluate()                              # not rated
        aspect.write({"severity": "5", "frequency": "4"})
        with self.assertRaises(ValidationError):
            aspect.action_evaluate()                              # no impact described
        aspect.impact = "Summer smog"
        with self.assertRaises(ValidationError):
            aspect.action_evaluate()                              # significant without controls
        aspect.controls = "Carbon filter on the booth"
        aspect.action_evaluate()
        self.assertEqual(aspect.state, "evaluated")
        emergency = self.new_aspect(condition="emergency", severity="2", frequency="1")
        with self.assertRaises(ValidationError):
            emergency.action_evaluate()                           # needs its emergency plan
        emergency.emergency_plan_id = self.new_plan()
        emergency.action_evaluate()
        aspect.action_obsolete()
        self.assertTrue(aspect.is_locked)
        with self.assertRaises(UserError):
            aspect.severity = "1"

    def test_register_report(self):
        aspect = self.new_aspect(severity="5", frequency="5", controls="Filter")
        html, _format = self.env["ir.actions.report"]._render_qweb_pdf(
            "tk_iso_compliance.action_report_tk_iso_env_aspect_register", aspect.ids)
        self.assertIn(b"VOC emissions", html)
        self.assertIn("tk.iso.env.aspect", self.company.tk_iso_kpi_model_ids.mapped("model"))


@tagged("post_install", "-at_install")
class TestEmsDemo(TransactionCase):

    def test_demo(self):
        voc = self.env.ref("tk_iso_compliance.demo_aspect_voc", raise_if_not_found=False)
        if not voc:
            self.skipTest("Demo data not loaded")
        self.assertEqual((voc.state, voc.significant, voc.significance_score), ("evaluated", True, 20))
        noise = self.env.ref("tk_iso_compliance.demo_aspect_noise")
        self.assertFalse(noise.significant)
        self.assertTrue(self.env.ref("tk_iso_compliance.demo_aspect_transport").significant)
        spill = self.env.ref("tk_iso_compliance.demo_aspect_oil_spill")
        self.assertEqual(spill.emergency_plan_id, self.env.ref("tk_iso_compliance.demo_emergency_spill"))
