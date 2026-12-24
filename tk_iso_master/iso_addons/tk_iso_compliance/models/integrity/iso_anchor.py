# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from ...tools.permits import has_permit, iso_permit


class TkIsoAnchor(models.Model):
    """Daily copy of the latest seal hash, sent outside the database."""
    _name = "tk.iso.anchor"
    _description = "ISO Audit Trail Anchor"
    _order = "date desc, id desc"
    _rec_name = "date"

    company_id = fields.Many2one("res.company", string="Company", required=True, readonly=True, index=True,
                                 ondelete="restrict")
    date = fields.Date(string="Date", required=True, readonly=True)
    seal_seq = fields.Integer(string="Seal No.", required=True, readonly=True)
    seal_hash = fields.Char(string="Seal Hash", required=True, readonly=True)
    exported_to = fields.Char(string="Sent To", readonly=True)
    exported_at = fields.Datetime(string="Sent At", readonly=True)

    _sql_constraints = [
        ("company_date_uniq", "unique(company_id, date)", "One anchor per company and day."),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        if not has_permit("anchor", self):
            raise AccessError(_("Anchors are written by the system only."))
        return super().create(vals_list)

    def write(self, vals):
        raise UserError(_("Anchors cannot be changed."))

    def unlink(self):
        raise UserError(_("Anchors cannot be deleted."))

    @api.model
    def _anchor_company(self, company):
        """Anchor the company's latest seal for today; returns the anchor or an empty recordset."""
        today = fields.Date.today()
        if self.sudo().search_count([("company_id", "=", company.id), ("date", "=", today)]):
            return self.browse()
        seal = self.env["tk.iso.audit.seal"].sudo().search(
            [("company_id", "=", company.id)], order="seq desc", limit=1)
        if not seal:
            return self.browse()
        email = company.tk_iso_anchor_email
        with iso_permit("anchor", self.browse()):
            anchor = self.sudo().create({
                "company_id": company.id,
                "date": today,
                "seal_seq": seal.seq,
                "seal_hash": seal.hash,
                "exported_to": email or False,
                "exported_at": fields.Datetime.now() if email else False,
            })
        if email:
            self.env.ref("tk_iso_compliance.mail_template_tk_iso_anchor").sudo().send_mail(
                anchor.id, email_values={"email_to": email})
        self.env["tk.iso.audit.log"]._append(company, "anchor", {
            "date": fields.Date.to_string(today), "seal_seq": seal.seq, "seal_hash": seal.hash,
            "exported_to": email or "",
        })
        return anchor

    @api.model
    def _cron_anchor(self):
        for company in self.env["res.company"].sudo().search([]):
            self._anchor_company(company)
            if self.env.context.get("cron_id"):
                self.env["ir.cron"]._commit_progress(1)
