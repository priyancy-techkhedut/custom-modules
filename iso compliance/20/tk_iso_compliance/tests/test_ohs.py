# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Command
from odoo.tests import TransactionCase, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


class OhsCommon(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls.iso_users["user"]
        cls.reader = cls.iso_users["reader"]
        cls.person = cls.env["resource.resource"].create({"name": "Welder One", "company_id": cls.company.id})

    def new_hazard(self, **vals):
        return self.env["tk.iso.ohs.hazard"].with_user(self.user).create({
            "title": "Crushing at the press brake", "activity": "Bending", "company_id": self.company.id, **vals})

    def new_incident(self, **vals):
        return self.env["tk.iso.ohs.incident"].with_user(self.user).create({
            "title": "Back strain", "company_id": self.company.id, "kind": "lost_time",
            "occurred_at": fields.Datetime.now() - timedelta(hours=3), "description": "Lifted a frame alone",
            **vals})


@tagged("post_install", "-at_install")
class TestHazards(OhsCommon):

    def test_scores_on_the_company_matrix(self):
        hazard = self.new_hazard(likelihood=4, severity=4)
        self.assertTrue(hazard.name.startswith("HAZ/"))
        self.assertEqual((hazard.inherent_score, hazard.inherent_level, hazard.level), (16, "high", "high"))
        hazard.write({"residual_likelihood": 1, "residual_severity": 4})
        self.assertEqual((hazard.residual_score, hazard.current_score, hazard.level), (4, 4, "low"))
        with self.assertRaises(ValidationError):
            hazard.likelihood = 6                                # outside the 5×5 matrix

    def test_hierarchy_of_controls(self):
        hazard = self.new_hazard(likelihood=4, severity=4)
        with self.assertRaises(ValidationError):
            hazard.action_assess()                               # no controls
        hazard.control_ids = [Command.create({"level": "ppe", "description": "Cut-resistant gloves"}),
                              Command.create({"level": "administrative", "description": "Two-hand operation"})]
        self.assertEqual(hazard.best_control, "administrative")
        with self.assertRaises(ValidationError):
            hazard.action_assess()                               # high risk without a higher control or a reason
        hazard.control_justification = "The press is leased; the owner fits light curtains in March."
        hazard.action_assess()
        self.assertEqual(hazard.state, "assessed")
        engineered = self.new_hazard(likelihood=5, severity=5, control_ids=[
            Command.create({"level": "engineering", "description": "Light curtains"})])
        engineered.action_assess()
        engineered.action_obsolete()
        with self.assertRaises(UserError):
            engineered.control_ids.description = "Changed later"


@tagged("post_install", "-at_install")
class TestIncidents(OhsCommon):

    def test_serious_incident_flow(self):
        incident = self.new_incident(person_ids=[Command.set(self.person.ids)], lost_days=4, reportable=True)
        self.assertTrue(incident.name.startswith("INC/"))
        self.assertTrue(incident.serious)
        with self.assertRaises(ValidationError):
            incident.action_investigate()                        # no immediate actions, no investigator
        incident.write({"immediate_actions": "Sent to the doctor", "owner_id": self.user.id})
        incident.action_investigate()
        incident.action_open_rca()
        rca = incident.rca_id
        self.assertEqual(rca.method, "fishbone")
        incident.action_raise_ncr()
        nc = incident.nc_id
        self.assertEqual((nc.source, nc.severity, nc.reference, nc.rca_id), ("incident", "major", incident, rca))
        incident.action_actions()
        with self.assertRaises(ValidationError):
            incident.action_close()                              # analysis not concluded
        rca.write({"method": "five_whys", "conclusion": "No lifting aid for frames over 25 kg",
                   "why_ids": [Command.create({"name": name, "kind": "why"}) for name in
                               ("Lifted alone", "No colleague free", "No lifting aid")]})
        rca.why_ids[-1:].write({"category": "method", "verified": True, "root_cause": True})
        rca.action_conclude()
        with self.assertRaises(ValidationError):
            incident.action_close()                              # report to the authority missing
        incident.write({"reported_on": fields.Date.today(), "authority_ref": "LAB-77/2026"})
        with self.assertRaises(ValidationError):
            incident.action_close()                              # the nonconformity is still open
        with self.env.cr.savepoint():
            nc.with_user(self.iso_users["manager"])._iso_move("cancelled")
        self.sign(incident.action_close(), self.user)
        self.assertEqual((incident.state, incident.is_locked), ("closed", True))

    def test_near_miss_is_simple_and_readers_report_their_own(self):
        near_miss = self.new_incident(kind="near_miss", immediate_actions="Area marked", owner_id=self.user.id)
        self.assertFalse(near_miss.serious)
        near_miss.action_investigate()
        near_miss.action_actions()
        self.sign(near_miss.action_close(), self.user)
        own = self.env["tk.iso.ohs.incident"].with_user(self.reader).create({
            "title": "Oil on the floor", "company_id": self.company.id, "description": "Slippery near press 2"})
        self.assertEqual(own.kind, "near_miss")
        self.assertEqual(self.env["tk.iso.ohs.incident"].with_user(self.reader).search([]), own)
        with self.assertRaises(AccessError):
            near_miss.with_user(self.reader).read(["title"])
        with self.assertRaises(ValidationError):
            self.new_incident(occurred_at=fields.Datetime.now() + timedelta(days=1))


@tagged("post_install", "-at_install")
class TestConsultation(OhsCommon):

    def test_held_needs_workers(self):
        consultation = self.env["tk.iso.ohs.consultation"].with_user(self.user).create({
            "topic": "Light curtains", "company_id": self.company.id})
        with self.assertRaises(ValidationError):
            consultation.action_held()
        consultation.write({"held_on": fields.Date.today(), "outcome": "Agreed",
                            "worker_ids": [Command.set(self.person.ids)]})
        with self.assertRaises(ValidationError):
            consultation.action_held()                           # non-managerial workers took part?
        consultation.non_managerial = True
        consultation.action_held()
        self.assertTrue(consultation.is_locked)


@tagged("post_install", "-at_install")
class TestOhsDemo(TransactionCase):

    def test_demo(self):
        crushing = self.env.ref("tk_iso_compliance.demo_hazard_crushing", raise_if_not_found=False)
        if not crushing:
            self.skipTest("Demo data not loaded")
        self.assertEqual((crushing.state, crushing.best_control, crushing.level), ("assessed", "engineering", "medium"))
        back = self.env.ref("tk_iso_compliance.demo_incident_back")
        self.assertEqual((back.state, back.serious, back.rca_id.state), ("investigating", True, "analysing"))
        self.assertEqual(self.env.ref("tk_iso_compliance.demo_hazard_handling").incident_count, 1)
