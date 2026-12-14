# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


@tagged("post_install", "-at_install")
class TestMrpBridge(IsoCommon):

    def test_ncr_from_a_manufacturing_order(self):
        env = self.env(context=dict(self.env.context, allowed_company_ids=self.company.ids))
        product = env["product.product"].create({"name": "Frame FR-B12", "is_storable": True})
        production = env["mrp.production"].create({"product_id": product.id, "product_qty": 3,
                                                   "company_id": self.company.id})
        nc = env["tk.iso.nonconformity"].browse(production.action_tk_iso_raise_ncr()["res_id"])
        self.assertEqual((nc.source, nc.nc_type, nc.reference, nc.product_id, nc.qty_affected),
                         ("process", "process", production, product, 3))
        self.assertEqual(production.tk_iso_nc_count, 1)
        self.assertIn("mrp.production", dict(env["tk.iso.nonconformity"]._tk_iso_reference_models()))
