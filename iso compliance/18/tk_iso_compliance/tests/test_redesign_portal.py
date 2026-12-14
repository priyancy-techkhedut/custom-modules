# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re
from datetime import timedelta

from odoo import fields
from odoo.fields import Command
from odoo.tests import HttpCase, tagged

from .common import IsoSetupMixin, IsoStandardsMixin
from .test_portal import PortalCommon


@tagged("post_install", "-at_install")
class TestRedesignPortal(PortalCommon):
    """The supplier and customer pages in one frame: the partner's card, a menu with counts, the colours."""

    def sent_scar(self):
        nc = self.env["tk.iso.nonconformity"].create({"title": "Porous castings", "company_id": self.company.id,
                                                      "source": "supplier", "partner_id": self.supplier.id})
        scar = self.env["tk.iso.scar"].browse(nc.action_new_scar()["res_id"])
        scar.action_send()
        return scar

    def test_supplier_frame_counts_and_days(self):
        scar = self.sent_scar()
        self.company.tk_iso_theme_preset = "ember"
        scar.requested_response_by = fields.Date.context_today(scar) + timedelta(days=5)
        self.authenticate("iso_portal_supplier", "iso_portal_supplier")
        page = self.url_open(f"/my/iso/scars/{scar.id}").text
        self.assertIn("o_tkp_shell", page)
        self.assertIn("Castings Ltd", page, "the partner's card")
        menu = re.search(r'<nav class="o_tkp_card o_tkp_menu".*?</nav>', page, re.S).group(0)
        self.assertIn('href="/my/iso/scars"', menu)
        self.assertIn('aria-current="page"', menu, "the open page is marked in the menu")
        self.assertRegex(menu, r"Corrective action requests\s*<span>1</span>")
        self.assertIn("5 days left", page)
        self.assertIn("--tki-ac: #ea580c", page, "the company's palette")
        self.assertIn('class="o_tkp_stepper"', page)
        for name in ("supplier_containment", "supplier_root_cause", "supplier_actions", "attachments"):
            self.assertIn(f'name="{name}"', page, "the answer is still one form")
        scar.requested_response_by = fields.Date.context_today(scar) - timedelta(days=2)
        self.assertIn("2 days late", self.url_open(f"/my/iso/scars/{scar.id}").text)

    def test_customer_frame_has_no_supplier_pages(self):
        self.complaint(self.customer_a)
        self.authenticate("iso_portal_a", "iso_portal_a")
        page = self.url_open("/my/iso/complaints").text
        menu = re.search(r'<nav class="o_tkp_card o_tkp_menu".*?</nav>', page, re.S).group(0)
        self.assertNotIn("/my/iso/scars", menu)
        self.assertRegex(menu, r"Complaints\s*<span>1</span>")
        self.assertIn("Machine Builder AG", page)
        self.assertIn("o_tk_iso_portal_form", self.url_open("/my/iso/complaints/new").text)


@tagged("post_install", "-at_install")
class TestRedesignSpeakUp(HttpCase):

    def test_topic_cards_and_promise(self):
        page = self.url_open("/iso/speak-up").text
        self.assertIn("This page is anonymous", page)
        for key in ("quality", "safety", "environment", "ethics", "other"):
            self.assertIn(f'value="{key}"', page)
        self.assertRegex(page, r'value="quality"\s+checked', "Quality is chosen until the visitor picks a topic")
        self.assertIn("--tki-ac:", page)


@tagged("post_install", "-at_install")
class TestRedesignEvidence(IsoSetupMixin, IsoStandardsMixin, HttpCase):
    """The auditor's page groups the clauses by chapter and lists the shared records under their clause."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_setup()
        cls._iso_standards_setup()

    def test_chapters_ring_and_filters(self):
        company_standard = self.make_company_standard()
        nc = self.env["tk.iso.nonconformity"].create({"title": "Weld crack", "company_id": self.company.id,
                                                      "clause_ids": [Command.set(self.old["8.3"].ids)]})
        wizard = self.env["tk.iso.evidence.share.wizard"].with_user(self.iso_users["manager"]).create({
            "company_standard_id": company_standard.id, "email": "auditor@cert-body.example.com"})
        wizard.action_share()
        page = self.url_open(wizard.url).text
        self.assertIn("Evidence:", page)
        self.assertIn('class="o_tkp_ring"', page)
        for key in ("all", "ready", "partial", "gap"):
            self.assertIn(f'data-filter="{key}"', page)
        readiness = self.env["tk.iso.readiness"].search([("company_standard_id", "=", company_standard.id),
                                                         ("edition_id_is_current", "=", True)])
        chapters = {(line.clause_id.number or "").split(".")[0] for line in readiness}
        self.assertEqual(page.count('class="o_tkp_chapter"'), len(chapters), "one section per chapter")
        self.assertEqual(page.count('class="o_tkp_clause_row"'), len(readiness))
        self.assertIn(nc.name, page, "the shared record is listed")
