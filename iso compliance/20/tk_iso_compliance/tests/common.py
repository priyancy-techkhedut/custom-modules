# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from contextlib import contextmanager

import psycopg2

from odoo.fields import Command
from odoo.tests import TransactionCase, new_test_user
from odoo.tools import mute_logger

ISO_GROUPS = {
    "reader": "tk_iso_compliance.group_iso_reader",
    "user": "tk_iso_compliance.group_iso_user",
    "process_owner": "tk_iso_compliance.group_iso_process_owner",
    "doc_controller": "tk_iso_compliance.group_iso_doc_controller",
    "auditor": "tk_iso_compliance.group_iso_auditor",
    "top_management": "tk_iso_compliance.group_iso_top_management",
    "manager": "tk_iso_compliance.group_iso_manager",
    "admin": "tk_iso_compliance.group_iso_admin",
}


class IsoSetupMixin:
    """One test user per ISO group (password = login), in their own company so demo data never skews results."""

    @classmethod
    def _iso_setup(cls):
        cls.company = cls.env["res.company"].create({"name": "ISO Test Co"})
        cls.iso_users = {
            key: new_test_user(
                cls.env, login=f"iso_{key}", groups=xmlid, email=f"iso_{key}@example.com",
                company_id=cls.company.id, company_ids=[Command.set(cls.company.ids)],
            )
            for key, xmlid in ISO_GROUPS.items()
        }

    def trail(self, record, event=None):
        domain = [("res_model", "=", record._name), ("res_id", "=", record.id)]
        if event:
            domain.append(("event", "=", event))
        return self.env["tk.iso.audit.log"].sudo().search(domain, order="id")

    def sign(self, action, user, reason="Checked and correct"):
        """Fill in the sign wizard a button opened, as ``user`` (password = login), and press Sign."""
        self.assertEqual(action["res_model"], "tk.iso.sign.wizard")
        wizard = self.env["tk.iso.sign.wizard"].with_user(user).with_context(action["context"]).create(
            {"reason": reason})
        result = wizard.with_context(login=user.login, password=user.login).action_sign()
        self.assertFalse(wizard.error_message, "the signature was refused")
        return result

    @contextmanager
    def assertTrailGuard(self):
        """The DB trigger refuses the statement."""
        with self.assertRaises(psycopg2.errors.RaiseException), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
            yield

    @contextmanager
    def trail_maintenance(self):
        self.env.flush_all()
        self.env.cr.execute("SET LOCAL tk_iso.trail_maintenance = 'on'")
        try:
            yield
        finally:
            self.env.cr.execute("SET LOCAL tk_iso.trail_maintenance = 'off'")
            self.env.invalidate_all()


OPERATIONS = {"c": "create", "r": "read", "u": "write", "d": "unlink"}


class IsoAccessMatrixMixin:
    """The access matrix checks, for the core and every add-on (each passes its own matrix and module)."""

    def check_every_model_is_in_the_matrix(self, access_matrix, module):
        models = {model for model in self.env.registry
                  if model.startswith("tk.iso.") and not self.env[model]._abstract
                  and self.env[model]._original_module == module}
        self.assertEqual(models - set(access_matrix), set(), "add these models to tests/access_matrix.py")

    def check_access_matches_the_matrix(self, access_matrix):
        for model, expected_by_group in access_matrix.items():
            for group, expected in expected_by_group.items():
                Model = self.env[model].with_user(self.iso_users[group])
                for letter, operation in OPERATIONS.items():
                    with self.subTest(model=model, group=group, operation=operation):
                        self.assertEqual(Model.has_access(operation), letter in expected)

    def check_plain_employees_have_no_access(self, access_matrix):
        employee = self.env["res.users"].create({
            "name": "Employee", "login": "iso_plain_employee",
            "group_ids": [Command.set(self.env.ref("base.group_user").ids)],
        })
        for model in access_matrix:
            for operation in OPERATIONS.values():
                self.assertFalse(self.env[model].with_user(employee).has_access(operation), f"{model} {operation}")


class IsoCommon(IsoSetupMixin, TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_setup()


class IsoStandardsMixin:
    """A small test standard with two editions and a known crosswalk, independent of the data add-ons.

    2015: 4 > 4.1, 4.2 · 6 > 6.1 > 6.1.1, 6.1.2 · 8 > 8.3
    2026: same, plus 6.1.3 (split from 6.1.2) and 6.3 (new); 4.2 strengthened.
    Transition lines expected: 4.2 strengthened, 6.1.2 split, 6.1.3 split, 6.3 new.
    """

    @classmethod
    def _iso_standards_setup(cls):
        cls.standard = cls.env["tk.iso.standard"].create({"code": "99001", "name": "Test management systems"})
        Edition = cls.env["tk.iso.standard.edition"]
        cls.edition_old = Edition.create({"standard_id": cls.standard.id, "year": 2015, "status": "superseded"})
        cls.edition_new = Edition.create({"standard_id": cls.standard.id, "year": 2026, "status": "current",
                                          "transition_ends_on": "2029-09-16", "supersedes_id": cls.edition_old.id})
        cls.old = cls._make_clauses(cls.edition_old, ["4", "4.1", "4.2", "6", "6.1", "6.1.1", "6.1.2", "8", "8.3"])
        cls.new = cls._make_clauses(cls.edition_new, ["4", "4.1", "4.2", "6", "6.1", "6.1.1", "6.1.2", "6.1.3", "6.3",
                                                      "8", "8.3"])
        Map = cls.env["tk.iso.clause.map"]
        for number in ("4", "4.1", "6", "6.1", "6.1.1", "8", "8.3"):
            Map.create({"from_clause_id": cls.old[number].id, "to_clause_id": cls.new[number].id, "relation": "same"})
        Map.create({"from_clause_id": cls.old["4.2"].id, "to_clause_id": cls.new["4.2"].id, "relation": "strengthened",
                    "note": "Climate added"})
        Map.create({"from_clause_id": cls.old["6.1.2"].id, "to_clause_id": cls.new["6.1.2"].id, "relation": "split"})
        Map.create({"from_clause_id": cls.old["6.1.2"].id, "to_clause_id": cls.new["6.1.3"].id, "relation": "split"})
        Map.create({"to_clause_id": cls.new["6.3"].id, "relation": "new"})
        cls.certification_body = cls.env["res.partner"].create({"name": "Test Certification Body", "is_company": True})

    @classmethod
    def _make_clauses(cls, edition, numbers):
        clauses = {}
        for number in numbers:
            parent = number.rsplit(".", 1)[0] if "." in number else None
            clauses[number] = cls.env["tk.iso.clause"].create({
                "edition_id": edition.id, "number": number, "title": f"Clause {number}",
                "parent_id": clauses[parent].id if parent else False,
                "guidance": f"<p>Guidance {number}</p>",
            })
        return clauses

    def make_company_standard(self, certified=False, **vals):
        standard = self.env["tk.iso.company.standard"].create({
            "company_id": self.company.id, "standard_id": self.standard.id, "edition_id": self.edition_old.id,
            "certification_body_id": self.certification_body.id, "certificate_no": "CERT-1",
            "climate_relevant": "no", "climate_determination": "No climate-sensitive activity.", **vals,
        })
        standard.action_load_clauses()
        if certified:
            standard._iso_move("certified")
        return standard


class IsoStandardsCommon(IsoStandardsMixin, IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_standards_setup()
