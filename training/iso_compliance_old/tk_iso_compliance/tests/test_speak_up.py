# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestSpeakUp(HttpCase):
    """The anonymous speak-up page, as a visitor without an account uses it."""

    def form_token(self, url):
        response = self.url_open(url)
        self.assertEqual(response.status_code, 200)
        return re.search(r'name="csrf_token" value="([^"]+)"', response.text).group(1), response.text

    def test_report_and_follow_up(self):
        company = self.env.ref("base.main_company")
        token, page = self.form_token("/iso/speak-up")
        self.assertIn("This page is anonymous", page)
        response = self.url_open("/iso/speak-up", data={
            "csrf_token": token, "company_id": company.id, "category": "ethics",
            "description": "Supplier gifts are accepted without being declared.",
        })
        self.assertEqual(response.status_code, 200)
        code = re.search(r'font-monospace mb-0 text-break">([^<]+)<', response.text).group(1).strip()
        concern = self.env["tk.iso.concern"]._tk_iso_find_by_code(code)
        self.assertEqual((concern.category, concern.channel, concern.anonymous), ("ethics", "speak_up", True))
        self.assertFalse(concern.reporter_user_id)

        token, _page = self.form_token("/iso/speak-up/follow-up")
        response = self.url_open("/iso/speak-up/follow-up", data={"csrf_token": token, "code": code,
                                                                  "reply": "It happened again on Monday."})
        self.assertIn(concern.name, response.text)
        self.assertIn("Your reply was sent", response.text)
        self.assertEqual(concern.dialogue_ids.mapped("author"), ["reporter"])

        response = self.url_open("/iso/speak-up/follow-up", data={"csrf_token": token, "code": "x" * 43})
        self.assertIn("No report matches this code", response.text)
