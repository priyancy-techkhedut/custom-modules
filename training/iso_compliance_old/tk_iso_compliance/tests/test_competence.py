# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from .common import IsoCommon


@tagged("post_install", "-at_install")
class TestCompetence(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.today()
        Resource = cls.env["resource.resource"]
        cls.people = {name: Resource.create({"name": name, "company_id": cls.company.id})
                      for name in ("Ana", "Ben", "Cleo", "Dev", "Eli")}
        cls.welding = cls.env["tk.iso.competence"].create({
            "name": "MAG welding (ISO 9606-1)", "kind": "certificate", "validity_months": 24,
            "company_id": cls.company.id})
        cls.role = cls.env["tk.iso.role"].create({
            "name": "Welder", "company_id": cls.company.id,
            "resource_ids": [Command.set([person.id for person in cls.people.values()])],
            "requirement_ids": [Command.create({"competence_id": cls.welding.id, "level": "2"})],
        })

    def qualify(self, person, **vals):
        return self.env["tk.iso.qualification"].create({
            "resource_id": self.people[person].id, "competence_id": self.welding.id, "company_id": self.company.id,
            **vals})

    def test_qualification_expiry_and_status(self):
        qualification = self.qualify("Ana", obtained_on=self.today - timedelta(days=10))
        self.assertEqual(qualification.expires_on, self.today - timedelta(days=10) + relativedelta(months=24))
        self.assertEqual(qualification.status, "valid")
        qualification.expires_on = self.today + timedelta(days=30)
        self.assertEqual(qualification.status, "expiring")
        qualification.expires_on = self.today - timedelta(days=1)
        self.assertEqual(qualification.status, "expired")
        Qualification = self.env["tk.iso.qualification"]
        self.assertIn(qualification, Qualification.search([("status", "=", "expired")]))
        self.assertNotIn(qualification, Qualification.search([("status", "=", "valid")]))
        with self.assertRaises(ValidationError):
            qualification.expires_on = qualification.obtained_on - timedelta(days=1)

    def test_competence_matrix(self):
        self.qualify("Ana", level="3")
        self.qualify("Ben", level="1")
        self.qualify("Cleo", obtained_on=self.today - timedelta(days=800), expires_on=self.today - timedelta(days=5))
        self.qualify("Dev", expires_on=self.today + timedelta(days=20))
        self.env.flush_all()
        rows = self.env["tk.iso.competence.matrix"].search([("role_id", "=", self.role.id)])
        self.assertEqual({row.resource_id.name: row.status for row in rows},
                         {"Ana": "ok", "Ben": "below", "Cleo": "expired", "Dev": "expiring", "Eli": "missing"})
        self.assertEqual(self.role.gap_count, 3)
        # a plain reader sees no matrix; an ISO user does
        with self.assertRaises(AccessError):
            self.env["tk.iso.competence.matrix"].with_user(self.iso_users["reader"]).search([])
        self.assertEqual(len(self.env["tk.iso.competence.matrix"].with_user(self.iso_users["user"]).search(
            [("role_id", "=", self.role.id)])), 5)

    def test_expiry_notices_once_per_step(self):
        qualification = self.qualify("Ana", expires_on=self.today + timedelta(days=25))
        activity_type = self.env.ref("tk_iso_compliance.mail_activity_type_tk_iso_qualification")
        Qualification = self.env["tk.iso.qualification"]

        def notices():
            return qualification.activity_ids.filtered(lambda activity: activity.activity_type_id == activity_type)

        Qualification._cron_expiry_notices()
        self.assertEqual((len(notices()), qualification.notified_days), (1, 30))
        Qualification._cron_expiry_notices()
        self.assertEqual(len(notices()), 1)
        qualification.expires_on = self.today + timedelta(days=5)
        Qualification._cron_expiry_notices()
        self.assertEqual((len(notices()), qualification.notified_days), (2, 7))

    def test_training_creates_qualifications(self):
        procedure_type = self.env["tk.iso.document.type"].search([("company_id", "=", self.company.id),
                                                                  ("prefix", "=", "WI")])
        instruction = self.env["tk.iso.document"].create({"title": "Welding", "type_id": procedure_type.id,
                                                          "company_id": self.company.id})
        owner = self.iso_users["process_owner"]
        session = self.env["tk.iso.training.session"].with_user(owner).create({
            "name": "MAG welding refresher", "competence_id": self.welding.id, "level": "2",
            "document_ids": [Command.set(instruction.ids)], "trainer": "Weld school",
            "effectiveness_method": "Bend test of a sample weld",
        })
        self.assertEqual(session.state, "planned")
        with self.assertRaises(ValidationError):
            session.action_held()
        held_on = self.today - timedelta(days=1)
        session.write({"held_on": held_on, "attendee_ids": [Command.set([self.people["Ben"].id,
                                                                          self.people["Eli"].id])]})
        session.action_held()
        self.assertEqual(session.qualification_ids.resource_id, self.people["Ben"] | self.people["Eli"])
        self.assertEqual(set(session.qualification_ids.mapped("expires_on")), {held_on + relativedelta(months=24)})
        self.assertEqual(session.effectiveness_due_on, held_on + timedelta(days=90))
        self.assertTrue(session.activity_ids.filtered(lambda activity: activity.activity_type_id == self.env.ref(
            "tk_iso_compliance.mail_activity_type_tk_iso_effectiveness")))
        with self.assertRaises(ValidationError):
            session.action_evaluated()
        session.write({"effective": "yes", "effectiveness_result": "All sample welds passed the bend test."})
        session.action_evaluated()
        self.assertFalse(session.activity_ids)
        self.assertTrue(session.is_locked)
        with self.assertRaises(UserError):
            session.trainer = "changed afterwards"

    def test_auditor_qualification(self):
        qualification = self.env["tk.iso.auditor.qualification"].create({
            "user_id": self.iso_users["auditor"].id, "company_id": self.company.id, "lead": True,
            "valid_until": self.today - timedelta(days=1)})
        self.assertFalse(qualification.is_valid)
        qualification.valid_until = self.today
        self.assertTrue(qualification.is_valid)
