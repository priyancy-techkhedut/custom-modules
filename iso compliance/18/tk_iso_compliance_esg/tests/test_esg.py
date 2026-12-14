# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields
from odoo.exceptions import AccessError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon

from ..models.iso_esg import EMISSIONS


@tagged("post_install", "-at_install")
class TestEsgBridge(IsoCommon):

    def test_emission_kpis(self):
        kpis = {kpi.code: kpi for kpi in self.env["tk.iso.kpi"].search([("company_id", "=", self.company.id),
                                                                        ("code", "=like", "CO2E_%")])}
        self.assertEqual(set(kpis), {"CO2E_SCOPE1", "CO2E_SCOPE2", "CO2E_SCOPE3", "CO2E_TOTAL"})
        self.assertIn(EMISSIONS, self.company.tk_iso_kpi_model_ids.mapped("model"))
        self.assertFalse(any(kpi.approved_by_id for kpi in kpis.values()), "to approve, like every KPI")
        # 4 units of a scope 1 factor of 500 kg CO2e: 2 t this month
        entry = self.env[EMISSIONS].create({"name": "Generator (test)", "date": fields.Date.today(), "scope": "direct",
                                            "quantity": 4, "factor": 500.0, "company_id": self.company.id})
        self.assertEqual(entry.emissions_t, 2.0)
        manager = new_test_user(self.env, login="iso_esg_manager", company_id=self.company.id,
                                groups="tk_iso_compliance.group_iso_manager",
                                company_ids=[Command.set(self.company.ids)])
        today = fields.Date.today()
        start = today.replace(day=1)
        values = {code: kpi.with_user(manager).with_company(self.company)._tk_iso_value(start, today)
                  for code, kpi in kpis.items()}
        self.assertEqual((values["CO2E_SCOPE1"], values["CO2E_SCOPE2"], values["CO2E_TOTAL"]), (2.0, 0.0, 2.0))
        # without access to the emissions the value is unknown, never a wrong zero
        reader = self.iso_users["reader"]
        self.assertIsNone(kpis["CO2E_TOTAL"].with_user(reader).with_company(self.company)._tk_iso_value(start, today))

    def test_only_managers_and_top_management_read_the_entries(self):
        entry = self.env[EMISSIONS].create({"name": "Electricity (test)", "scope": "indirect", "quantity": 1000,
                                            "factor": 400.0, "company_id": self.company.id})
        self.assertEqual(entry.emissions_t, 0.4)
        self.assertTrue(entry.with_user(self.iso_users["top_management"]).name)
        with self.assertRaises(AccessError):
            entry.with_user(self.iso_users["reader"]).name
