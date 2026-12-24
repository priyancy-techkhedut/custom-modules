# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import email_normalize

WEBSITE_HOURLY_LIMIT = 30


class TkIsoComplaint(models.Model):
    _inherit = "tk.iso.complaint"

    channel = fields.Selection(selection_add=[("website", "Website form")], ondelete={"website": "set default"})

    @api.model
    def _tk_iso_website_submit(self, company, values, files=()):
        """A complaint from the public website form. The sender is matched to a contact by email (created if new);
        a flood of forms is refused."""
        since = fields.Datetime.now() - timedelta(hours=1)
        if self.sudo().search_count([("channel", "=", "website"), ("create_date", ">=", since)]) >= WEBSITE_HOURLY_LIMIT:
            raise ValidationError(_("Too many complaints were sent in the last hour. Please try again later or "
                                    "write to us."))
        email = email_normalize(values.get("email") or "")
        name = (values.get("name") or "").strip()
        subject = (values.get("subject") or "").strip()
        description = (values.get("description") or "").strip()
        if not (email and name and subject and description):
            raise ValidationError(_("Give your name, a valid email, a subject and a description."))
        Partner = self.env["res.partner"].sudo()
        partner = Partner.search([("email_normalized", "=", email)], limit=1)
        if not partner:
            parent = Partner.create({"name": values["company_name"].strip(), "is_company": True}) \
                if (values.get("company_name") or "").strip() else Partner
            partner = Partner.create({"name": name, "email": email, "parent_id": parent.id,
                                      "phone": (values.get("phone") or "").strip() or False})
        complaint = self.sudo().create({
            "subject": subject[:200], "description": description, "partner_id": partner.commercial_partner_id.id,
            "order_ref": (values.get("order_ref") or "").strip() or False, "channel": "website",
            "received_at": fields.Datetime.now(), "company_id": company.id,
        })
        if files:
            self.env["ir.attachment"].sudo().create([
                {"name": file_name, "raw": content, "mimetype": mimetype, "res_model": complaint._name,
                 "res_id": complaint.id} for file_name, content, mimetype in files])
        manager = company._tk_iso_concern_managers()[:1]
        if manager:
            complaint.activity_schedule(
                "mail.mail_activity_data_todo", user_id=manager.id, date_deadline=complaint.ack_due_at.date(),
                summary=_("New complaint from %(customer)s on the website: acknowledge and assign it",
                          customer=partner.display_name))
        return complaint
