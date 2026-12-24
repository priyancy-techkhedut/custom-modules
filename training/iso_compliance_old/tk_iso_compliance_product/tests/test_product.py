# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.fields import Command
from odoo.tests import Form, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon


@tagged("post_install", "-at_install")
class TestProductBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = cls.iso_users["user"]
        cls.kg = cls.env.ref("uom.product_uom_kgm")
        cls.frame = cls.env["product.product"].create({"name": "Frame FR-A20", "default_code": "FR-A20",
                                                       "uom_id": cls.kg.id})

    def new_nc(self, **vals):
        return self.env["tk.iso.nonconformity"].with_user(self.user).create({
            "title": "Cracked weld", "company_id": self.company.id, **vals})

    def test_product_fills_reference_and_unit(self):
        nc = self.new_nc(product_id=self.frame.id)
        self.assertEqual((nc.item_ref, nc.item_description, nc.uom_id), ("FR-A20", self.frame.display_name, self.kg))
        explicit = self.new_nc(product_id=self.frame.id, item_ref="FR-A20/rev B")
        self.assertEqual(explicit.item_ref, "FR-A20/rev B", "a given reference is kept")
        with Form(self.env["tk.iso.nonconformity"].with_user(self.user).with_company(self.company)) as form:
            form.title = "Paint run"
            form.product_id = self.frame
            self.assertEqual((form.item_ref, form.uom_id), ("FR-A20", self.kg))

    def test_repeats_found_by_product(self):
        first = self.new_nc(product_id=self.frame.id)
        repeat = self.new_nc(product_id=self.frame.id, title="Cracked weld again")
        self.assertEqual(repeat.recurrence_of_id, first)

    def test_dispositions_complaints_and_supplier_scope(self):
        nc = self.new_nc(product_id=self.frame.id, qty_affected=12)
        disposition = self.env["tk.iso.nc.disposition"].with_user(self.user).create({
            "nc_id": nc.id, "item_description": "12 frames", "qty": 12, "decision": "rework",
            "reason": "Grind and reweld"})
        self.assertEqual((disposition.product_id, disposition.uom_id), (self.frame, self.kg))
        customer = self.env["res.partner"].create({"name": "Machine Builder AG", "email": "buyer@example.com"})
        complaint = self.env["tk.iso.complaint"].with_user(self.user).create({
            "subject": "Scratched frames", "description": "6 of 20", "partner_id": customer.id,
            "company_id": self.company.id, "product_id": self.frame.id, "owner_id": self.user.id})
        self.assertEqual(complaint.item_ref, "FR-A20")
        complaint.action_acknowledge()
        complaint.action_raise_ncr()
        self.assertEqual(complaint.nc_id.product_id, self.frame)
        template = self.frame.product_tmpl_id
        self.assertEqual((template.tk_iso_nc_count, template.tk_iso_complaint_count), (2, 1))
        self.assertEqual(self.env["tk.iso.nonconformity"].search(template.action_tk_iso_open_ncs()["domain"]),
                         nc | complaint.nc_id)
        category = self.env["product.category"].create({"name": "Castings"})
        approval = self.env["tk.iso.supplier.approval"].with_user(self.iso_users["auditor"]).create({
            "partner_id": self.env["res.partner"].create({"name": "Castings Ltd", "is_company": True}).id,
            "company_id": self.company.id, "product_categ_ids": [Command.set(category.ids)]})
        self.assertEqual(approval.product_categ_ids, category)
