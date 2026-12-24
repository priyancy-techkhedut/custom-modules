# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields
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
        factor = self.env["esg.emission.factor"].create({
            "name": "Diesel (test)", "source_id": self.env.ref("esg.esg_emission_source_direct_1").id,
            "compute_method": "physically", "esg_emissions_value": 500.0, "company_id": self.company.id,
            "uom_id": self.env.ref("uom.product_uom_unit").id})
        self.env["esg.other.emission"].create({"name": "Generator", "date": fields.Date.today(), "quantity": 4,
                                               "esg_emission_factor_id": factor.id, "company_id": self.company.id})
        manager = new_test_user(self.env, login="iso_esg_manager", company_id=self.company.id,
                                groups="tk_iso_compliance.group_iso_manager,esg.esg_group_user",
                                company_ids=[Command.set(self.company.ids)])
        today = fields.Date.today()
        start = today.replace(day=1)
        values = {code: kpi.with_user(manager).with_company(self.company)._tk_iso_value(start, today)
                  for code, kpi in kpis.items()}
        self.assertEqual((values["CO2E_SCOPE1"], values["CO2E_SCOPE2"], values["CO2E_TOTAL"]), (2.0, 0.0, 2.0))
        # without ESG access the value is unknown, never a wrong zero
        reader = self.iso_users["manager"]
        self.assertIsNone(kpis["CO2E_TOTAL"].with_user(reader).with_company(self.company)._tk_iso_value(start, today))
