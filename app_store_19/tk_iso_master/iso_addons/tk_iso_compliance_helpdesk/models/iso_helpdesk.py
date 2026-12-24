# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools import html2plaintext

ISO_USER = "tk_iso_compliance.group_iso_user"


class TkIsoComplaint(models.Model):
    _inherit = "tk.iso.complaint"

    channel = fields.Selection(selection_add=[("helpdesk", "Helpdesk ticket")], ondelete={"helpdesk": "set default"})
    ticket_id = fields.Many2one("helpdesk.ticket", string="Helpdesk Ticket", copy=False, index="btree_not_null",
                                readonly=True)

    def _tk_iso_tell_ticket(self, message):
        for complaint in self.filtered("ticket_id"):
            complaint.ticket_id.sudo().message_post(body=message % {"complaint": complaint.name},
                                                    subtype_xmlid="mail.mt_note")

    def _iso_on_enter_responded(self):
        super()._iso_on_enter_responded()
        self._tk_iso_tell_ticket(_("Complaint %(complaint)s: the customer got our answer."))

    def _iso_on_enter_closed(self):
        hook = getattr(super(), "_iso_on_enter_closed", None)      # the core has no hook for closing
        if hook:
            hook()
        self._tk_iso_tell_ticket(_("Complaint %(complaint)s is closed."))


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    tk_iso_complaint_ids = fields.One2many("tk.iso.complaint", "ticket_id", string="Complaints", groups=ISO_USER)
    tk_iso_complaint_status = fields.Char(string="Complaint", compute="_compute_tk_iso_complaint_status")

    def _compute_tk_iso_complaint_status(self):
        """The complaint's reference and status, for every helpdesk agent (ISO rights or not); nothing else of it."""
        Complaint = self.env["tk.iso.complaint"].sudo()
        labels = dict(Complaint._fields["state"]._description_selection(self.env))
        latest = {}
        for complaint in Complaint.search([("ticket_id", "in", self.ids)], order="id"):
            latest[complaint.ticket_id.id] = complaint
        for ticket in self:
            complaint = latest.get(ticket.id)
            ticket.tk_iso_complaint_status = f"{complaint.name} · {labels[complaint.state]}" if complaint else False

    def action_tk_iso_escalate(self):
        """The ticket is a complaint (ISO 9001 9.1.2, 10.2): it gets the ISO handling, deadlines and answer. Helpdesk
        agents usually have no ISO rights, so the complaint is made from the ticket's own data only."""
        self.ensure_one()
        Complaint = self.env["tk.iso.complaint"].sudo()
        if Complaint.search_count([("ticket_id", "=", self.id), ("state", "!=", "cancelled")]):
            raise UserError(_("This ticket is already a complaint."))
        if not self.partner_id:
            raise UserError(_("Set the customer on the ticket first."))
        company = self.company_id or self.env.company
        complaint = Complaint.create({
            "subject": self.name[:200], "description": html2plaintext(self.description or "").strip() or self.name,
            "partner_id": self.partner_id.commercial_partner_id.id, "channel": "helpdesk", "ticket_id": self.id,
            "received_at": self.create_date, "company_id": company.id, "order_ref": self.ticket_ref or False,
        })
        files = self.env["ir.attachment"].sudo().search([("res_model", "=", self._name), ("res_id", "=", self.id)])
        for attachment in files:
            attachment.copy({"res_model": complaint._name, "res_id": complaint.id})
        manager = company._tk_iso_concern_managers()[:1]
        if manager:
            complaint.activity_schedule(
                "mail.mail_activity_data_todo", user_id=manager.id, date_deadline=complaint.ack_due_at.date(),
                summary=_("Complaint from helpdesk ticket %(ticket)s: acknowledge and assign it",
                          ticket=self.display_name))
        self.message_post(body=_("Escalated to complaint %(complaint)s.", complaint=complaint.name),
                          subtype_xmlid="mail.mt_note")
        if self.env.user.has_group(ISO_USER):
            return {"type": "ir.actions.act_window", "res_model": complaint._name, "res_id": complaint.id,
                    "view_mode": "form", "views": [(False, "form")]}
        return True

    def action_tk_iso_open_complaints(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Complaints: %(ticket)s", ticket=self.display_name),
                "res_model": "tk.iso.complaint", "view_mode": "list,form", "domain": [("ticket_id", "=", self.id)]}
