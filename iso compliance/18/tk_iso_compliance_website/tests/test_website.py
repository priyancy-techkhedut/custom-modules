# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

from odoo.addons.tk_iso_compliance.tests import test_portal

from ..models.iso_website import WEBSITE_HOURLY_LIMIT

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


@tagged("post_install", "-at_install")
class TestWebsiteForms(HttpCase):

    def setUp(self):
        super().setUp()
        self.Complaint = self.env["tk.iso.complaint"]
        self.form = {"name": "Eva Lind", "email": "eva.lind@lindbau.example.com", "company_name": "Lindbau AB",
                     "order_ref": "PO 7788", "subject": "Wrong drilling pattern", "description": "Holes 5 mm off"}

    def post(self, data, files=None):
        if not self.session:
            self.authenticate(None, None)   # a public visitor's session, for the CSRF token
        return self.url_open("/complaint", data={**data, "csrf_token": self.csrf_token()}, files=files)

    def test_public_complaint(self):
        page = self.url_open("/complaint")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Report a problem", page.text)
        response = self.post(self.form, files={"attachments": ("photo.png", PNG, "image/png")})
        complaint = self.Complaint.search([("subject", "=", "Wrong drilling pattern")])
        self.assertIn(complaint.name, response.text)
        self.assertEqual((complaint.channel, complaint.order_ref, complaint.partner_id.name, complaint.company_id),
                         ("website", "PO 7788", "Lindbau AB", self.env.ref("base.default_website").company_id))
        self.assertEqual(complaint.partner_id.child_ids.email, "eva.lind@lindbau.example.com")
        self.assertTrue(self.env["ir.attachment"].search([("res_model", "=", complaint._name),
                                                          ("res_id", "=", complaint.id), ("name", "=", "photo.png")]))
        self.assertTrue(complaint.activity_ids)
        # the same sender again is the same contact
        self.post({**self.form, "subject": "Second problem"})
        second = self.Complaint.search([("subject", "=", "Second problem")])
        self.assertEqual(second.partner_id, complaint.partner_id)

    def test_robots_and_mistakes(self):
        self.post({**self.form, "website_url": "http://spam.example.com", "subject": "Spam"})
        self.assertFalse(self.Complaint.search([("subject", "=", "Spam")]), "the hidden field catches robots")
        response = self.post({**self.form, "description": "", "subject": "Empty"})
        self.assertIn("Give your name", response.text)
        response = self.post({**self.form, "subject": "With a script"},
                             files={"attachments": ("run.exe", b"MZ", "application/octet-stream")})
        self.assertIn("this type of file is not accepted", response.text)
        self.assertFalse(self.Complaint.search([("subject", "in", ("Empty", "With a script"))]))

    def test_flood_limit(self):
        company = self.env.ref("base.default_website").company_id
        # forms the database already received this hour count too
        sent = self.Complaint.search_count([("channel", "=", "website"),
                                            ("create_date", ">=", fields.Datetime.now() - timedelta(hours=1))])
        with mute_logger("odoo.addons.mail"):
            for number in range(WEBSITE_HOURLY_LIMIT - sent):
                self.Complaint._tk_iso_website_submit(company, {**self.form, "subject": f"Flood {number}"})
        with self.assertRaises(ValidationError):
            self.Complaint._tk_iso_website_submit(company, {**self.form, "subject": "One too many"})

    def test_speak_up_in_the_website(self):
        page = self.url_open("/iso/speak-up")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Speak up", page.text)
        self.assertIn("Report a Problem", page.text, "the website menu is shown")


@tagged("post_install", "-at_install")
class TestWebsiteEvidenceShare(test_portal.TestEvidenceShareLinks):
    """The core's evidence share tests again, with Website installed: the auditor's page needs a website route."""
    allow_inherited_tests_method = True
