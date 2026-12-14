# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon
from odoo.addons.tk_iso_compliance.tools.permits import iso_permit


@tagged("post_install", "-at_install")
class TestStockBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=cls.company.ids))
        cls.warehouse = cls.env["stock.warehouse"].search([("company_id", "=", cls.company.id)], limit=1)
        cls.supplier = cls.env["res.partner"].create({"name": "Castings Ltd", "is_company": True})
        cls.product = cls.env["product.product"].create({
            "name": "Housing CB-220", "default_code": "CB-220", "is_storable": True, "tracking": "lot"})
        cls.lot = cls.env["stock.lot"].create({"name": "LOT-0042", "product_id": cls.product.id,
                                               "company_id": cls.company.id})
        cls.env["stock.quant"]._update_available_quantity(cls.product, cls.warehouse.lot_stock_id, 60,
                                                          lot_id=cls.lot)

    def new_nc(self, **vals):
        return self.env["tk.iso.nonconformity"].create({
            "title": "Porous castings", "company_id": self.company.id, "product_id": self.product.id,
            "lot_id": self.lot.id, "qty_affected": 15, "partner_id": self.supplier.id, "source": "supplier", **vals})

    def approved(self, nc, decision, qty=5):
        disposition = self.env["tk.iso.nc.disposition"].create({
            "nc_id": nc.id, "item_description": "Housings", "qty": qty, "decision": decision,
            "reason": "Decided by the MRB"})
        with iso_permit(("signed", "approved"), disposition):
            disposition._iso_move("approved")
        return disposition

    def test_quarantine(self):
        nc = self.new_nc()
        action = nc.action_tk_iso_quarantine()
        picking = self.env["stock.picking"].browse(action["res_id"])
        quarantine = self.warehouse.tk_iso_quarantine_location_id
        self.assertTrue(quarantine, "created the first time it is needed")
        self.assertEqual((picking.location_id, picking.location_dest_id, picking.tk_iso_nc_id, picking.state),
                         (self.warehouse.lot_stock_id, quarantine, nc, "assigned"))
        self.assertEqual((picking.move_ids.product_uom_qty, picking.move_ids.lot_ids), (15, self.lot))
        self.assertEqual(nc.tk_iso_picking_count, 1)
        picking.move_ids.quantity = 15
        picking.move_ids.picked = True
        picking.button_validate()
        self.assertEqual(self.product.with_context(location=quarantine.id).qty_available, 15)
        nc.action_tk_iso_quarantine()
        self.assertEqual(self.warehouse.tk_iso_quarantine_location_id, quarantine, "one quarantine per warehouse")
        with self.assertRaises(UserError):
            self.new_nc(qty_affected=0).action_tk_iso_quarantine()

    def test_dispositions_in_inventory(self):
        nc = self.new_nc()
        nc.action_tk_iso_quarantine()
        quarantine = self.warehouse.tk_iso_quarantine_location_id
        scrap = self.approved(nc, "scrap", qty=4)
        self.assertEqual(scrap.lot_id, self.lot, "the lot comes from the NCR")
        action = scrap.action_tk_iso_execute_in_inventory()
        self.assertEqual((action["res_model"], action["context"]["default_location_id"],
                          action["context"]["default_tk_iso_disposition_id"]), ("stock.scrap", quarantine.id, scrap.id))
        stock_scrap = self.env["stock.scrap"].with_context(action["context"]).create({})
        self.assertEqual((stock_scrap.product_id, stock_scrap.scrap_qty), (self.product, 4))
        self.assertEqual(scrap.execution_ref, stock_scrap)
        back = self.approved(nc, "return", qty=6)
        picking = self.env["stock.picking"].browse(back.action_tk_iso_execute_in_inventory()["res_id"])
        self.assertEqual((picking.picking_type_id, picking.location_id, picking.location_dest_id, picking.partner_id),
                         (self.warehouse.out_type_id, quarantine, self.supplier.property_stock_supplier,
                          self.supplier))
        self.assertEqual(back.execution_ref, picking)
        rework = self.approved(nc, "rework", qty=5)
        picking = self.env["stock.picking"].browse(rework.action_tk_iso_execute_in_inventory()["res_id"])
        self.assertEqual((picking.location_id, picking.location_dest_id), (quarantine, self.warehouse.lot_stock_id))
        self.assertEqual(len(nc.action_tk_iso_open_pickings()["domain"][0][2]), 3)
        proposed = self.env["tk.iso.nc.disposition"].create({
            "nc_id": nc.id, "item_description": "Rest", "qty": 1, "decision": "scrap", "reason": "x"})
        with self.assertRaises(UserError):
            proposed.action_tk_iso_execute_in_inventory()          # not approved yet

    def test_ncr_from_inventory(self):
        receipt = self.env["stock.picking"].create({
            "picking_type_id": self.warehouse.in_type_id.id, "partner_id": self.supplier.id,
            "location_id": self.supplier.property_stock_supplier.id,
            "location_dest_id": self.warehouse.lot_stock_id.id,
            "move_ids": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 10, "product_uom": self.product.uom_id.id,
                                 "location_id": self.supplier.property_stock_supplier.id,
                                 "location_dest_id": self.warehouse.lot_stock_id.id})]})
        nc = self.env["tk.iso.nonconformity"].browse(receipt.action_tk_iso_raise_ncr()["res_id"])
        self.assertEqual((nc.source, nc.partner_id, nc.product_id, nc.reference), ("supplier", self.supplier,
                                                                                    self.product, receipt))
        self.assertEqual(receipt.tk_iso_nc_count, 1)
        from_lot = self.env["tk.iso.nonconformity"].browse(self.lot.action_tk_iso_raise_ncr()["res_id"])
        self.assertEqual((from_lot.lot_id, from_lot.product_id), (self.lot, self.product))
        self.assertEqual(self.lot.tk_iso_nc_count, 1)
        shared = self.env["stock.lot"].create({"name": "LOT-SHARED", "product_id": self.product.id})  # no company
        from_shared = self.env["tk.iso.nonconformity"].browse(
            shared.with_company(self.company).action_tk_iso_raise_ncr()["res_id"])
        self.assertEqual(from_shared.company_id, self.company)
        trace = from_lot.action_tk_iso_traceability()
        self.assertEqual((trace["context"]["active_id"], trace["context"]["model"]), (self.lot.id, "stock.lot"))
        models = dict(self.env["tk.iso.nonconformity"]._tk_iso_reference_models())
        self.assertLessEqual({"stock.picking", "stock.lot"}, set(models))
        self.assertIn("lot_ids", self.env["tk.iso.oot.assessment"]._fields)
