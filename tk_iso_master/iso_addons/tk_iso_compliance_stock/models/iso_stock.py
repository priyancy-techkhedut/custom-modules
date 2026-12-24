# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

# what each approved disposition becomes in Inventory
BACK_TO_STOCK = ("use_as_is", "regrade", "concession", "rework", "repair")

def _tk_iso_put_lot(picking, lot, quantity):
    """Detailed operation of the transfer on exactly this lot (Odoo 18 does not fill it from move.lot_ids)."""
    move = picking.move_ids[:1]
    move.move_line_ids.unlink()
    picking.env["stock.move.line"].create({
        "move_id": move.id, "picking_id": picking.id, "product_id": move.product_id.id,
        "product_uom_id": move.product_uom.id, "lot_id": lot.id, "quantity": quantity,
        "location_id": move.location_id.id, "location_dest_id": move.location_dest_id.id,
    })

def _reference(record):
    return f"{record._name},{record.id}"


class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    tk_iso_quarantine_location_id = fields.Many2one("stock.location", string="Quarantine Location",
                                                    check_company=True,
                                                    help="Nonconforming stock waits here for its disposition.")

    def _tk_iso_quarantine_location(self):
        """The warehouse's quarantine location, created the first time it is needed."""
        self.ensure_one()
        if not self.tk_iso_quarantine_location_id:
            self.sudo().tk_iso_quarantine_location_id = self.env["stock.location"].sudo().create({
                "name": _("Quarantine"), "location_id": self.view_location_id.id, "usage": "internal",
                "company_id": self.company_id.id,
            })
        return self.tk_iso_quarantine_location_id


class StockPicking(models.Model):
    _inherit = "stock.picking"

    tk_iso_nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity", index="btree_not_null",
                                   readonly=True)
    tk_iso_disposition_id = fields.Many2one("tk.iso.nc.disposition", string="Disposition", index="btree_not_null",
                                            readonly=True)
    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_nc_count")

    def _compute_tk_iso_nc_count(self):
        _set_nc_counts(self)

    def action_tk_iso_raise_ncr(self):
        self.ensure_one()
        move = self.move_ids[:1]
        incoming = self.picking_type_code == "incoming"
        return _raise_ncr(self, "supplier" if incoming else "product", {
            "title": _("Nonconforming goods: %(picking)s", picking=self.name),
            "partner_id": self.partner_id.commercial_partner_id.id, "product_id": move.product_id.id,
            "lot_id": move.move_line_ids.lot_id[:1].id, "qty_affected": move.quantity or move.product_uom_qty,
        })

    def action_tk_iso_open_ncs(self):
        return _open_ncs(self)


class StockScrap(models.Model):
    _inherit = "stock.scrap"

    tk_iso_disposition_id = fields.Many2one("tk.iso.nc.disposition", string="Disposition", index="btree_not_null",
                                            readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        scraps = super().create(vals_list)
        # a scrap made from a disposition is its execution document
        for scrap in scraps.filtered("tk_iso_disposition_id"):
            scrap.tk_iso_disposition_id.sudo().execution_ref = _reference(scrap)
        return scraps


class StockLot(models.Model):
    _inherit = "stock.lot"

    tk_iso_nc_count = fields.Integer(string="Nonconformities", compute="_compute_tk_iso_nc_count")

    def _compute_tk_iso_nc_count(self):
        NC = self.env["tk.iso.nonconformity"]
        counts = dict(NC._read_group([("lot_id", "in", self.ids)], ["lot_id"], ["__count"])) \
            if NC.has_access("read") and self.ids else {}
        for lot in self:
            lot.tk_iso_nc_count = counts.get(lot, 0)

    def action_tk_iso_raise_ncr(self):
        self.ensure_one()
        return _raise_ncr(self, "product", {
            "title": _("Nonconforming lot %(lot)s", lot=self.name), "product_id": self.product_id.id,
            "lot_id": self.id, "qty_affected": self.product_qty})

    def action_tk_iso_open_ncs(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Nonconformities: %(lot)s", lot=self.name),
                "res_model": "tk.iso.nonconformity", "view_mode": "list,form", "domain": [("lot_id", "=", self.id)],
                "context": {"default_lot_id": self.id, "default_product_id": self.product_id.id}}


def _set_nc_counts(records):
    NC = records.env["tk.iso.nonconformity"]
    readable = NC.has_access("read")
    for record in records:
        record.tk_iso_nc_count = NC.search_count([("reference", "=", _reference(record))]) \
            if readable and record.id else 0


def _raise_ncr(record, source, vals):
    vals = {key: value for key, value in vals.items() if value}
    nc, action = record.env["tk.iso.nonconformity"]._tk_iso_raise(source, record, {
        "nc_type": "product", "reference": _reference(record), "owner_id": record.env.uid, **vals})
    return action


def _open_ncs(record):
    record.ensure_one()
    return {"type": "ir.actions.act_window", "name": _("Nonconformities: %(record)s", record=record.display_name),
            "res_model": "tk.iso.nonconformity", "view_mode": "list,form",
            "domain": [("reference", "=", _reference(record))]}


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    lot_id = fields.Many2one("stock.lot", string="Lot/Serial Number", check_company=True, index="btree_not_null",
                             domain="[('product_id', '=', product_id)]", tracking=True)
    tk_iso_picking_ids = fields.One2many("stock.picking", "tk_iso_nc_id", string="Quarantine Transfers")
    tk_iso_picking_count = fields.Integer(string="Transfers", compute="_compute_tk_iso_picking_count")

    @api.model
    def _tk_iso_reference_models(self):
        return super()._tk_iso_reference_models() + [("stock.picking", _("Transfer")), ("stock.lot", _("Lot"))]

    @api.onchange("lot_id")
    def _onchange_lot_id(self):
        if self.lot_id and self.lot_id.product_id != self.product_id:
            self.product_id = self.lot_id.product_id

    @api.depends("tk_iso_picking_ids")
    def _compute_tk_iso_picking_count(self):
        for nc in self:
            nc.tk_iso_picking_count = len(nc.tk_iso_picking_ids)

    def _tk_iso_warehouse(self):
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.company_id.id)], limit=1)
        if not warehouse:
            raise UserError(_("%(company)s has no warehouse.", company=self.company_id.name))
        return warehouse

    def action_tk_iso_quarantine(self):
        """Containment in Inventory: a transfer of the affected quantity from stock into quarantine."""
        self.ensure_one()
        if not (self.product_id and self.qty_affected > 0):
            raise UserError(_("Set the product and the quantity affected first."))
        warehouse = self._tk_iso_warehouse()
        quarantine = warehouse._tk_iso_quarantine_location()
        picking = self.env["stock.picking"].create({
            "picking_type_id": warehouse.int_type_id.id, "location_id": warehouse.lot_stock_id.id,
            "location_dest_id": quarantine.id, "origin": self.name, "tk_iso_nc_id": self.id,
            "company_id": self.company_id.id,
            "move_ids": [Command.create({
                "name": self.product_id.display_name,
                "product_id": self.product_id.id, "product_uom_qty": self.qty_affected,
                "product_uom": (self.uom_id or self.product_id.uom_id).id,
                "location_id": warehouse.lot_stock_id.id,
                "location_dest_id": quarantine.id, "company_id": self.company_id.id,
            })],
        })
        picking.action_confirm()
        if self.lot_id:
            _tk_iso_put_lot(picking, self.lot_id, self.qty_affected)
        return {"type": "ir.actions.act_window", "res_model": "stock.picking", "res_id": picking.id,
                "view_mode": "form", "views": [(False, "form")]}

    def action_tk_iso_open_pickings(self):
        self.ensure_one()
        pickings = self.tk_iso_picking_ids | self.disposition_ids.tk_iso_picking_ids
        return {"type": "ir.actions.act_window", "name": _("Transfers: %(nc)s", nc=self.name),
                "res_model": "stock.picking", "view_mode": "list,form", "domain": [("id", "in", pickings.ids)]}

    def action_tk_iso_traceability(self):
        """Where the lot came from and went (Odoo's traceability report)."""
        self.ensure_one()
        if not self.lot_id:
            raise UserError(_("Set the lot first."))
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_stock_report")
        action["context"] = {"active_id": self.lot_id.id, "model": "stock.lot", "active_model": "stock.lot"}
        return action


class TkIsoNcDisposition(models.Model):
    _inherit = "tk.iso.nc.disposition"

    lot_id = fields.Many2one("stock.lot", string="Lot/Serial Number", check_company=True,
                             domain="[('product_id', '=', product_id)]")
    tk_iso_picking_ids = fields.One2many("stock.picking", "tk_iso_disposition_id", string="Transfers")
    tk_iso_scrap_ids = fields.One2many("stock.scrap", "tk_iso_disposition_id", string="Scraps")

    @api.model
    def _tk_iso_execution_models(self):
        return super()._tk_iso_execution_models() + [("stock.picking", _("Transfer")), ("stock.scrap", _("Scrap"))]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("lot_id") and vals.get("nc_id"):
                vals["lot_id"] = self.env["tk.iso.nonconformity"].browse(vals["nc_id"]).lot_id.id
        return super().create(vals_list)

    def _tk_iso_source_location(self, warehouse):
        quarantine = warehouse.tk_iso_quarantine_location_id
        return quarantine if quarantine and self.nc_id.tk_iso_picking_ids else warehouse.lot_stock_id

    def action_tk_iso_execute_in_inventory(self):
        """The approved decision as an Inventory operation: scrap, return to the supplier,
        or transfer back to stock."""
        self.ensure_one()

        if self.state != "approved":
            raise UserError(_("Only an approved disposition is carried out."))

        product = self.product_id or self.nc_id.product_id
        if not product:
            raise UserError(_("Set the product of the disposition first."))

        warehouse = self.nc_id._tk_iso_warehouse()
        source = self._tk_iso_source_location(warehouse)
        uom = self.uom_id or product.uom_id

        if self.decision == "scrap":
            return {
                "name": _("Scrap: %(disposition)s", disposition=self.nc_id.name),
                "type": "ir.actions.act_window",
                "res_model": "stock.scrap",
                "view_mode": "form",
                "views": [(self.env.ref("stock.stock_scrap_form_view2").id, "form")],
                "target": "new",
                "context": {
                    "default_product_id": product.id,
                    "default_scrap_qty": self.qty,
                    "default_product_uom_id": uom.id,
                    "default_location_id": source.id,
                    "default_lot_id": self.lot_id.id,
                    "default_origin": self.nc_id.name,
                    "default_company_id": self.nc_id.company_id.id,
                    "default_tk_iso_disposition_id": self.id,
                },
            }

        if self.decision == "return":
            partner = self.nc_id.partner_id
            if not partner:
                raise UserError(_("Set the supplier on the nonconformity first."))

            picking_type = warehouse.out_type_id
            destination = partner.property_stock_supplier
        else:
            picking_type = warehouse.int_type_id
            destination = warehouse.lot_stock_id

        picking = self.env["stock.picking"].create({
            "picking_type_id": picking_type.id,
            "location_id": source.id,
            "location_dest_id": destination.id,
            "partner_id": self.nc_id.partner_id.id if self.decision == "return" else False,
            "origin": self.nc_id.name,
            "tk_iso_disposition_id": self.id,
            "company_id": self.nc_id.company_id.id,
            "move_ids": [
                Command.create({
                    "name": product.display_name,
                    "product_id": product.id,
                    "product_uom_qty": self.qty,
                    "product_uom": uom.id,
                    "location_id": source.id,
                    "location_dest_id": destination.id,
                    "company_id": self.nc_id.company_id.id,
                })
            ],
        })

        picking.action_confirm()

        if self.lot_id:
            _tk_iso_put_lot(picking, self.lot_id, self.qty)

        self.execution_ref = _reference(picking)

        return {
            "type": "ir.actions.act_window",
            "res_model": "stock.picking",
            "res_id": picking.id,
            "view_mode": "form",
            "views": [(False, "form")],
        }

class TkIsoComplaint(models.Model):
    _inherit = "tk.iso.complaint"

    lot_id = fields.Many2one("stock.lot", string="Lot/Serial Number", check_company=True,
                             domain="[('product_id', '=', product_id)]")

    def action_raise_ncr(self):
        result = super().action_raise_ncr()
        for complaint in self.filtered(lambda record: record.lot_id and record.nc_id and not record.nc_id.lot_id):
            complaint.nc_id.lot_id = complaint.lot_id
        return result


class TkIsoOotAssessment(models.Model):
    _inherit = "tk.iso.oot.assessment"

    lot_ids = fields.Many2many("stock.lot", "tk_iso_oot_assessment_lot_rel", "assessment_id", "lot_id",
                               string="Lots Possibly Affected",
                               help="Lots measured with the instrument while it was out of tolerance.")
