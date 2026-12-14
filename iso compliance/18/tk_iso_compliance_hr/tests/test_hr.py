# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon

from ..models.iso_hr import level_from_progress


@tagged("post_install", "-at_install")
class TestHrBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        skill_type = cls.env["hr.skill.type"].create({
            "name": "Welding processes",
            "skill_ids": [Command.create({"name": "MAG welding"})],
            "skill_level_ids": [Command.create({"name": "Learner", "level_progress": 30}),
                                Command.create({"name": "Certified", "level_progress": 75}),
                                Command.create({"name": "Expert", "level_progress": 100})],
        })
        cls.skill = skill_type.skill_ids
        cls.levels = {level.level_progress: level for level in skill_type.skill_level_ids}
        cls.skill_type = skill_type
        cls.job = cls.env["hr.job"].create({"name": "Welder", "company_id": cls.company.id})
        cls.welder = cls.env["hr.employee"].create({"name": "Jonas Weber", "company_id": cls.company.id,
                                                    "job_id": cls.job.id})
        cls.competence = cls.env["tk.iso.competence"].create({"name": "MAG welding to ISO 9606",
                                                              "company_id": cls.company.id,
                                                              "skill_id": cls.skill.id})

    def employee_skill(self, progress, **vals):
        return self.env["hr.employee.skill"].create({
            "employee_id": self.welder.id, "skill_id": self.skill.id, "skill_type_id": self.skill_type.id,
            "skill_level_id": self.levels[progress].id, **vals})

    def test_level_mapping(self):
        self.assertEqual([level_from_progress(progress) for progress in (0, 49, 50, 89, 90, 100)],
                         ["1", "1", "2", "2", "3", "3"])

    def test_qualifications_follow_the_skills(self):
        # a skill's validity dates exist in newer Odoo versions only
        has_validity = "valid_to" in self.env["hr.employee.skill"]._fields
        valid_to = fields.Date.today() + timedelta(days=400) if has_validity else False
        skill = self.employee_skill(100, **({"valid_to": valid_to} if has_validity else {}))
        self.competence.action_sync_from_skills()
        qualification = self.env["tk.iso.qualification"].search([("resource_id", "=", self.welder.resource_id.id),
                                                                  ("competence_id", "=", self.competence.id)])
        self.assertEqual((qualification.level, qualification.expires_on, qualification.tk_iso_from_skill,
                          qualification.employee_id), ("3", valid_to, True, self.welder))
        skill.skill_level_id = self.levels[75]
        self.env["tk.iso.competence"]._cron_sync_from_skills()
        self.assertEqual(qualification.level, "2", "follows the skill")
        # a qualification recorded by hand is never changed by the skills
        qualification.tk_iso_from_skill = False
        qualification.level = "3"
        self.competence._tk_iso_sync_from_skills()
        self.assertEqual(qualification.level, "3")
        self.assertEqual(self.env["tk.iso.qualification"].search([("employee_id", "=", self.welder.id)]),
                         qualification)

    def test_roles_from_job_positions_and_the_employee_form(self):
        role = self.env["tk.iso.role"].create({"name": "Welder", "company_id": self.company.id})
        with self.assertRaises(UserError):
            role.action_add_job_employees()
        role.write({"job_ids": [Command.set(self.job.ids)],
                    "requirement_ids": [Command.create({"competence_id": self.competence.id, "level": "2"})]})
        role.action_add_job_employees()
        self.assertEqual(role.resource_ids, self.welder.resource_id)
        self.env.flush_all()
        self.assertEqual((self.welder.tk_iso_qualification_count, self.welder.tk_iso_gap_count), (0, 1))
        self.employee_skill(75)
        self.competence.action_sync_from_skills()
        self.env.flush_all()
        self.welder.invalidate_recordset(["tk_iso_qualification_count", "tk_iso_gap_count"])
        self.assertEqual((self.welder.tk_iso_qualification_count, self.welder.tk_iso_gap_count), (1, 0))
        self.assertEqual(self.welder.action_tk_iso_qualifications()["domain"],
                         [("resource_id", "=", self.welder.resource_id.id)])
