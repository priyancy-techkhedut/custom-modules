# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request

from ..tools.permits import iso_actor


class TkIsoSpeakUp(http.Controller):
    """Anonymous speak-up page. Nothing about the reporter is stored: no user, IP address, browser or
    email. The follow-up code shown after sending is the only link back to the report.
    Public forms with captcha come with the website bridge."""

    def _company(self, company_id=None):
        Company = request.env["res.company"].sudo()
        company = Company.browse(int(company_id)).exists() if company_id and str(company_id).isdigit() else None
        return company or Company.search([], order="sequence, id", limit=1)

    def _render(self, template, values):
        company = values.get("company") or self._company()
        return request.render(template, dict(values, page_name="tk_iso_speak_up",
                                             theme_style=company._tk_iso_theme_style()))
   

    @http.route("/iso/speak-up", type="http", auth="public", methods=["GET", "POST"], website=True, csrf=True,
            sitemap=False)
    def speak_up(self, company_id=None, category=None, description=None, **kw):
        company = self._company(company_id)
        values = {"company": company, "category": category or "quality", "description": description or ""}
        if request.httprequest.method == "POST":
            try:
                with iso_actor("public", "speak-up"):
                    concern, code = request.env["tk.iso.concern"].sudo()._tk_iso_report(
                        company, category, description, channel="speak_up")
            except ValidationError as error:
                values["error"] = error.args[0]
                return self._render("tk_iso_compliance.speak_up_page", values)
            return self._render("tk_iso_compliance.speak_up_done", {"company": company, "concern": concern, "code": code})
        return self._render("tk_iso_compliance.speak_up_page", values)

    @http.route("/iso/speak-up/follow-up", type="http", auth="public", methods=["GET", "POST"], website=True,
            csrf=True, sitemap=False)
    def follow_up(self, code=None, reply=None, **kw):
        values = {"code": code or ""}
        if request.httprequest.method == "POST" and code:
            concern = request.env["tk.iso.concern"]._tk_iso_find_by_code(code)
            if not concern:
                values["error"] = request.env._("No report matches this code.")
            else:
                if reply and reply.strip():
                    with iso_actor("public", "speak-up"):
                        concern._tk_iso_reporter_reply(reply)
                    values["sent"] = True
                values["concern"] = concern
        return self._render("tk_iso_compliance.speak_up_follow_up", values)
