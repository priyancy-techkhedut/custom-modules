# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import html2plaintext
from datetime import timedelta

ISO_READER = "tk_iso_compliance.group_iso_reader"


class TkIsoNonconformity(models.Model):
    _inherit = "tk.iso.nonconformity"

    quality_failure_location_id = fields.Many2one("stock.location", string="Failure Location",
                                                  help="Where Quality moved the failed quantity.")

    def _tk_iso_reference_models(self):
        return super()._tk_iso_reference_models() + [("quality.check", _("Quality Check")),
                                                     ("quality.alert", _("Quality Alert"))]


class TkIsoQualityNcrMixin(models.AbstractModel):
    """One NCR per check or alert, found through the NCR's reference."""
    _name = "tk.iso.quality.ncr.mixin"
    _description = "NCR from a Quality Record"

    tk_iso_nc_id = fields.Many2one("tk.iso.nonconformity", string="Nonconformity",
                                   compute="_compute_tk_iso_nc_id", groups=ISO_READER)

    def _compute_tk_iso_nc_id(self):
        NC = self.env["tk.iso.nonconformity"]
        refs = [f"{self._name},{record.id}" for record in self if record.id]
        found = {f"{nc.reference._name},{nc.reference.id}": nc
                 for nc in NC.search([("reference", "in", refs)])} if refs else {}
        for record in self:
            record.tk_iso_nc_id = found.get(f"{record._name},{record.id}", NC)

    def _tk_iso_ncr_values(self):
        raise NotImplementedError

    def action_tk_iso_raise_ncr(self):
        self.ensure_one()
        if self.tk_iso_nc_id:
            return {"type": "ir.actions.act_window", "res_model": "tk.iso.nonconformity",
                    "res_id": self.tk_iso_nc_id.id, "view_mode": "form"}
        nc, action = self.env["tk.iso.nonconformity"]._tk_iso_raise("product", self, {
            "reference": f"{self._name},{self.id}", "owner_id": self.env.uid, "nc_type": "product",
            **self._tk_iso_ncr_values()})
        self.invalidate_recordset(["tk_iso_nc_id"])       # computed before the NCR existed
        return action


class QualityCheck(models.Model):
    _name = "quality.check"
    _inherit = ["quality.check", "tk.iso.quality.ncr.mixin"]

    def _tk_iso_ncr_values(self):
        if self.quality_state != "fail":
            raise UserError(_("Only a failed check is raised as a nonconformity."))
        description = [html2plaintext(self.failure_message or "").strip()]
        if self.test_type == "measure":
            description.append(_("Measured %(measure)s %(unit)s, tolerance %(low)s to %(high)s.",
                                 measure=self.measure, unit=self.norm_unit or "", low=self.tolerance_min,
                                 high=self.tolerance_max))
        lots = self.lot_ids | self.lot_line_id
        return {
            "title": _("Failed check %(check)s: %(title)s", check=self.name, title=self.title or self.point_id.title or ""),
            "description": "\n".join(part for part in description if part) or self.name,
            "product_id": self.product_id.id, "lot_id": lots[:1].id, "partner_id": self.partner_id.id,
            "qty_affected": self.qty_failed or (1 if self.product_id else 0),
            "quality_failure_location_id": self.failure_location_id.id,
        }

    def _tk_iso_check_equipment(self):
        """ISO 9001 7.1.5: a result from an instrument that is not fit for use is not a result."""
        for check in self:
            equipment = check.point_id.sudo().tk_iso_equipment_ids
            unfit = equipment.filtered(lambda item: item.state != "in_service"
                                       or item.calibration_status in ("overdue", "never"))
            if unfit:
                raise UserError(_("%(check)s needs calibrated equipment: %(equipment)s is not fit for use.",
                                  check=check.name, equipment=", ".join(unfit.mapped("display_name"))))

    def do_pass(self):
        self._tk_iso_check_equipment()
        return super().do_pass()

    def do_fail(self):
        self._tk_iso_check_equipment()
        return super().do_fail()

    def do_measure(self):
        self._tk_iso_check_equipment()
        return super().do_measure()


class QualityAlert(models.Model):
    _name = "quality.alert"
    _inherit = ["quality.alert", "tk.iso.quality.ncr.mixin"]

    def _tk_iso_ncr_values(self):
        return {
            "title": _("Quality alert %(alert)s: %(title)s", alert=self.name, title=self.title or ""),
            "description": html2plaintext(self.description or "").strip() or self.name,
            "product_id": self.product_id.id, "lot_id": self.lot_id.id,
            "partner_id": self.partner_id.id,
            "qty_affected": 1 if self.product_id else 0,
        }


class QualityPoint(models.Model):
    _inherit = "quality.point"

    tk_iso_equipment_ids = fields.Many2many("tk.iso.equipment", "tk_iso_quality_point_equipment_rel", "point_id",
                                            "equipment_id", string="Measuring Equipment",
                                            help="Instruments this control needs: checks are refused while one of "
                                                 "them is not fit for use.")


class TkIsoSupplierEvaluation(models.Model):
    _inherit = "tk.iso.supplier.evaluation"

    def action_use_quality_rate(self):
        """The quality score from the supplier's quality checks on receipts (passed / decided, last 12 months).
        Computed here: Odoo 18 has no vendor quality rate on the partner."""
        since = fields.Datetime.now() - timedelta(days=365)
        Check = self.env["quality.check"].sudo()
        for evaluation in self:
            partner = evaluation.partner_id.sudo().commercial_partner_id
            domain = [("picking_id.partner_id", "child_of", partner.id),
                      ("picking_id.picking_type_code", "=", "incoming"),
                      ("quality_state", "in", ("pass", "fail")),
                      ("create_date", ">=", since)]
            counts = {state: count for state, count in Check._read_group(domain, ["quality_state"], ["__count"])}
            decided = sum(counts.values())
            if not decided:
                raise UserError(_("No quality checks on receipts of %(supplier)s in the last 12 months.",
                                  supplier=partner.display_name))
            evaluation.quality_score = round(100.0 * counts.get("pass", 0) / decided, 1)
        return True
