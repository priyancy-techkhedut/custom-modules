# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


@tagged("post_install", "-at_install")
class TestQualityBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.inspector = new_test_user(cls.env, login="iso_quality_inspector", company_id=cls.company.id,
                                      groups="stock.group_stock_user,tk_iso_compliance.group_iso_user",
                                      company_ids=[Command.set(cls.company.ids)])
        cls.vendor = cls.env["res.partner"].create({"name": "Castings Ltd", "is_company": True})
        cls.product = cls.env["product.product"].create({"name": "Housing CB-220", "is_storable": True})
        cls.receipts = cls.env["stock.picking.type"].search([("code", "=", "incoming"),
                                                             ("company_id", "=", cls.company.id)], limit=1)
        cls.point = cls.env["quality.point"].create({
            "title": "Visual check of castings", "company_id": cls.company.id,
            "picking_type_ids": [Command.set(cls.receipts.ids)], "product_ids": [Command.set(cls.product.ids)],
            "test_type_id": cls.env.ref("quality_control.test_type_passfail").id,
            "failure_message": "<p>Porosity on the flange</p>"})

    def new_check(self, **vals):
        picking = self.env["stock.picking"].create({
            "picking_type_id": self.receipts.id, "partner_id": self.vendor.id, "company_id": self.company.id,
            "move_ids": [Command.create({"product_id": self.product.id, "product_uom_qty": 10,
                                         "location_id": self.receipts.default_location_src_id.id,
                                         "location_dest_id": self.receipts.default_location_dest_id.id})]})
        return self.env["quality.check"].create({"point_id": self.point.id, "product_id": self.product.id,
                                                 "picking_id": picking.id, "company_id": self.company.id,
                                                 "team_id": self.point.team_id.id, **vals})

    def test_failed_check_raises_one_ncr(self):
        check = self.new_check()
        with self.assertRaises(UserError):
            check.with_user(self.inspector).action_tk_iso_raise_ncr()           # not failed
        check.do_fail()
        self.assertEqual(check.quality_state, "fail")
        action = check.with_user(self.inspector).action_tk_iso_raise_ncr()
        nc = self.env["tk.iso.nonconformity"].browse(action["res_id"])
        self.assertEqual((nc.source, nc.product_id, nc.partner_id, nc.reference),
                         ("product", self.product, self.vendor, check))
        self.assertIn("Porosity on the flange", nc.description)
        self.assertEqual(check.with_user(self.inspector).tk_iso_nc_id, nc)
        again = check.with_user(self.inspector).action_tk_iso_raise_ncr()
        self.assertEqual(again["res_id"], nc.id, "one check, one NCR")

    def test_checks_need_fit_equipment(self):
        gauge = self.env["tk.iso.equipment"].create({"code": "PG-01", "name": "Porosity gauge", "tolerance": 0.1,
                                                     "company_id": self.company.id})
        self.point.tk_iso_equipment_ids = gauge
        check = self.new_check()
        with self.assertRaises(UserError):
            check.do_pass()                                      # never calibrated
        calibration = self.env["tk.iso.calibration"].create({
            "equipment_id": gauge.id, "as_found_error": 0.01, "as_left_error": 0.01,
            "performed_on": fields.Date.today() - timedelta(days=10)})
        calibration.action_done()
        check.do_pass()
        self.assertEqual(check.quality_state, "pass")

    def test_supplier_quality_rate(self):
        approval = self.env["tk.iso.supplier.approval"].create({"partner_id": self.vendor.id,
                                                                "company_id": self.company.id})
        evaluation = self.env["tk.iso.supplier.evaluation"].create({
            "approval_id": approval.id, "period_from": fields.Date.today() - timedelta(days=180)})
        with self.assertRaises(UserError):
            evaluation.action_use_quality_rate()                 # no checks yet
        self.new_check().do_pass()
        self.new_check().do_pass()
        self.new_check().do_fail()
        self.vendor.invalidate_recordset()
        evaluation.action_use_quality_rate()
        self.assertAlmostEqual(evaluation.quality_score, 66.7)
