# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request

from odoo.addons.tk_iso_compliance.controllers.evidence import TkIsoEvidence
from odoo.addons.tk_iso_compliance.controllers.portal import checked_uploads
from odoo.addons.tk_iso_compliance.controllers.speak_up import TkIsoSpeakUp
from odoo.addons.tk_iso_compliance.tools.permits import iso_actor

FORM_FIELDS = ("name", "email", "company_name", "phone", "order_ref", "subject", "description")


class TkIsoWebsiteSpeakUp(TkIsoSpeakUp):
    """The speak-up pages in the website's layout and menu."""

    @http.route("/iso/speak-up", type="http", auth="public", methods=["GET", "POST"], website=True, csrf=True,
                sitemap=False)
    def speak_up(self, company_id=None, category=None, description=None, **kw):
        return super().speak_up(company_id=company_id, category=category, description=description, **kw)

    @http.route("/iso/speak-up/follow-up", type="http", auth="public", methods=["GET", "POST"], website=True,
                csrf=True, sitemap=False)
    def follow_up(self, code=None, reply=None, **kw):
        return super().follow_up(code=code, reply=reply, **kw)


class TkIsoWebsiteEvidence(TkIsoEvidence):
    """The external auditor's evidence page in the website's layout: once Website is installed, the frontend layout
    needs a website, which only website routes have (the PDF and pack routes render no layout)."""

    @http.route("/iso/evidence/<string:token>", type="http", auth="public", website=True, sitemap=False)
    def evidence(self, token, **kw):
        return super().evidence(token, **kw)


class TkIsoWebsiteComplaint(http.Controller):
    """The public complaint form. A logged-in customer is recognised; anyone else is matched by email."""

    @http.route("/complaint", type="http", auth="public", methods=["GET", "POST"], website=True, csrf=True,
                sitemap=True)
    def complaint(self, **post):
        values = {name: post.get(name, "") for name in FORM_FIELDS}
        user = request.env.user
        if not user._is_public() and request.httprequest.method == "GET":
            values.update(name=user.name, email=user.email or "", company_name=user.partner_id.parent_id.name or "")
        if request.httprequest.method == "POST":
            if post.get("website_url"):         # hidden field: only robots fill it in; they get the thanks page
                return self._tk_iso_page("complaint_thanks", complaint=None)
            try:
                files = checked_uploads("attachments")
                with iso_actor("public", "website-complaint"):
                    complaint = request.env["tk.iso.complaint"]._tk_iso_website_submit(
                        request.env.website.company_id, values, files)
            except ValidationError as error:
                return self._tk_iso_page("complaint_form", values=values, error=error.args[0])
            return self._tk_iso_page("complaint_thanks", complaint=complaint)
        return self._tk_iso_page("complaint_form", values=values, error=None)

    def _tk_iso_page(self, template, **values):
        company = request.env.website.company_id.sudo()
        return request.render(f"tk_iso_compliance_website.{template}", {
            **values, "theme_style": company._tk_iso_theme_style(),
            "ack_hours": company.tk_iso_complaint_ack_hours or 24})
