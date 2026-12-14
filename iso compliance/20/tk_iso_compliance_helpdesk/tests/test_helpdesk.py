# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import AccessError, UserError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.common import IsoCommon
from odoo.addons.tk_iso_compliance.tools.permits import iso_permit


@tagged("post_install", "-at_install")
class TestHelpdeskBridge(IsoCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.agent = new_test_user(cls.env, login="iso_helpdesk_agent", groups="helpdesk.group_helpdesk_user",
                                  company_id=cls.company.id, company_ids=[Command.set(cls.company.ids)])
        cls.team = cls.env["helpdesk.team"].create({"name": "ISO Test Support", "company_id": cls.company.id})
        cls.customer = cls.env["res.partner"].create({"name": "Machine Builder AG", "is_company": True})
        cls.contact = cls.env["res.partner"].create({"name": "Eva Lind", "parent_id": cls.customer.id,
                                                     "email": "eva.lind@machines.example.com"})

    def new_ticket(self, **vals):
        return self.env["helpdesk.ticket"].with_user(self.agent).create({
            "name": "Scratched frames", "team_id": self.team.id, "partner_id": self.contact.id,
            "description": "<p>6 of 20 frames delivered with scratched paint</p>", **vals})

    def escalate(self, ticket):
        ticket.with_user(self.agent).action_tk_iso_escalate()
        return self.env["tk.iso.complaint"].search([("ticket_id", "=", ticket.id)])

    def test_agent_without_iso_rights_escalates(self):
        ticket = self.new_ticket()
        self.env["ir.attachment"].create({"name": "photo.png", "raw": b"\x89PNG", "res_model": ticket._name,
                                          "res_id": ticket.id})
        complaint = self.escalate(ticket)
        self.assertEqual(
            (complaint.channel, complaint.partner_id, complaint.subject, complaint.company_id, complaint.received_at),
            ("helpdesk", self.customer, "Scratched frames", self.company, ticket.create_date))
        self.assertEqual(complaint.description, "6 of 20 frames delivered with scratched paint")
        self.assertEqual(self.env["ir.attachment"].search([("res_model", "=", complaint._name),
                                                           ("res_id", "=", complaint.id)]).mapped("name"), ["photo.png"])
        managers = self.company._tk_iso_concern_managers()
        self.assertTrue(complaint.activity_ids.filtered(lambda activity: activity.user_id in managers))
        self.assertIn("Escalated to complaint", ticket.message_ids[0].body)
        # the agent sees the reference and status on the ticket, and nothing else of the complaint
        self.assertEqual(ticket.with_user(self.agent).tk_iso_complaint_status, f"{complaint.name} · New")
        with self.assertRaises(AccessError):
            complaint.with_user(self.agent).check_access("read")
        with self.assertRaises(UserError):
            ticket.with_user(self.agent).action_tk_iso_escalate()          # once per ticket

    def test_a_customer_is_needed(self):
        ticket = self.new_ticket(partner_id=False)
        with self.assertRaises(UserError):
            ticket.with_user(self.agent).action_tk_iso_escalate()

    def test_the_ticket_hears_the_answer_and_the_close(self):
        ticket = self.new_ticket()
        complaint = self.escalate(ticket)
        user = self.iso_users["user"]
        complaint.owner_id = user
        complaint.with_user(user).action_acknowledge()
        complaint.with_user(user).response = "<p>Replacement frames sent.</p>"
        complaint.with_user(user).action_respond()
        complaint.customer_reaction = "accepted"
        with iso_permit(("signed", "closed"), complaint):
            complaint._iso_move("closed")
        notes = " ".join(ticket.message_ids.mapped("body"))
        self.assertIn("got our answer", notes)
        self.assertIn("is closed", notes)
        ticket.invalidate_recordset(["tk_iso_complaint_status"])
        self.assertEqual(ticket.tk_iso_complaint_status, f"{complaint.name} · Closed")

    def test_iso_users_land_on_the_complaint(self):
        ticket = self.new_ticket()
        both = new_test_user(self.env, login="iso_helpdesk_quality", company_id=self.company.id,
                             groups="helpdesk.group_helpdesk_user,tk_iso_compliance.group_iso_user",
                             company_ids=[Command.set(self.company.ids)])
        action = ticket.with_user(both).action_tk_iso_escalate()
        self.assertEqual((action["res_model"], action["res_id"]),
                         ("tk.iso.complaint", ticket.sudo().tk_iso_complaint_ids.id))
