# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon
from odoo.addons.tk_iso_compliance.tools.permits import iso_permit


@tagged("post_install", "-at_install")
class TestSalePurchaseBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls.iso_users["user"]
        cls.supplier = cls.env["res.partner"].create({"name": "Castings Ltd", "is_company": True,
                                                      "email": "quality@castings.example.com"})
        cls.customer = cls.env["res.partner"].create({"name": "Machine Builder AG", "is_company": True,
                                                      "email": "buyer@machines.example.com"})
        cls.product = cls.env["product.product"].create({"name": "Housing CB-220", "default_code": "CB-220",
                                                         "purchase_ok": True, "sale_ok": True})
        cls.buyer = new_test_user(cls.env, login="iso_buyer", groups="purchase.group_purchase_user,sales_team.group_sale_salesman,"
                                  "tk_iso_compliance.group_iso_user", company_id=cls.company.id,
                                  company_ids=[Command.set(cls.company.ids)])
        cls.approval = cls.env["tk.iso.supplier.approval"].create({
            "partner_id": cls.supplier.id, "company_id": cls.company.id, "scope_note": "Grey iron castings"})

    def new_po(self):
        return self.env["purchase.order"].with_user(self.buyer).create({
            "partner_id": self.supplier.id, "company_id": self.company.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_qty": 10, "price_unit": 5})]})

    def disqualify(self):
        self.approval.reason = "Repeated porosity"
        with iso_permit("transition", self.approval):
            self.approval.write({"state": "disqualified"})

    def test_purchase_order_checks_the_supplier(self):
        order = self.new_po()
        self.assertEqual((order.tk_iso_supplier_state, order.tk_iso_supplier_issue), ("evaluating", False))
        self.disqualify()
        order.invalidate_recordset(["tk_iso_supplier_state", "tk_iso_supplier_issue"])
        self.assertIn("disqualified", order.tk_iso_supplier_issue)
        self.company.tk_iso_po_supplier_check = "block"
        with self.assertRaises(UserError):
            order.button_confirm()
        self.company.tk_iso_po_supplier_check = "warn"
        order.button_confirm()
        self.assertEqual(order.state, "purchase")
        self.assertTrue(order.message_ids.filtered(lambda message: "not approved" in str(message.body)))
        self.company.tk_iso_po_supplier_check = "off"
        silent = self.new_po()
        silent.button_confirm()
        self.assertFalse(silent.message_ids.filtered(lambda message: "not approved" in str(message.body)))

    def test_overdue_re_evaluation_and_ncr_from_the_order(self):
        with iso_permit("transition", self.approval):
            self.approval.write({"state": "approved"})
        self.approval.valid_until = fields.Date.today() - timedelta(days=1)
        order = self.new_po()
        self.assertIn("re-evaluation", order.tk_iso_supplier_issue)
        self.company.tk_iso_po_supplier_check = "block"
        with self.assertRaises(UserError):
            order.button_confirm()
        nc = self.env["tk.iso.nonconformity"].browse(order.action_tk_iso_raise_ncr()["res_id"])
        self.assertEqual((nc.source, nc.partner_id, nc.reference), ("supplier", self.supplier, order))
        self.assertEqual(order.tk_iso_nc_count, 1)
        self.assertEqual(self.env["tk.iso.nonconformity"].search(order.action_tk_iso_open_ncs()["domain"]), nc)

    def test_complaints_from_sales_orders(self):
        order = self.env["sale.order"].with_user(self.buyer).create({
            "partner_id": self.customer.id, "company_id": self.company.id, "client_order_ref": "PO 4500123",
            "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 20})]})
        action = order.action_tk_iso_register_complaint()
        complaint = self.env["tk.iso.complaint"].with_user(self.buyer).with_context(action["context"]).create({
            "subject": "Porous housings", "description": "3 of 20 leak"})
        self.assertEqual((complaint.sale_order_id, complaint.partner_id, complaint.order_ref),
                         (order, self.customer, "PO 4500123"))
        self.assertEqual(order.tk_iso_complaint_count, 1)
        complaint.owner_id = self.buyer
        complaint.action_acknowledge()
        nc = self.env["tk.iso.nonconformity"].browse(complaint.action_raise_ncr()["res_id"])
        nc.reference = f"{order._name},{order.id}"
        order.invalidate_recordset(["tk_iso_nc_count"])
        self.assertEqual(order.tk_iso_nc_count, 1)

    def test_on_time_rate(self):
        evaluation = self.env["tk.iso.supplier.evaluation"].create({
            "approval_id": self.approval.id, "period_from": fields.Date.today() - timedelta(days=180)})
        with self.assertRaises(UserError):
            evaluation.action_use_on_time_rate()                   # no Inventory, or no receipts yet
