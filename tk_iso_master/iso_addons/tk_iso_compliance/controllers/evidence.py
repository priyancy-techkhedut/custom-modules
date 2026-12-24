# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request

from ..models.evaluation.iso_evidence import EVIDENCE_REPORTS


class TkIsoEvidence(http.Controller):
    """Read-only evidence pages for an external auditor holding a share link. Nothing here writes business data;
    each view is logged in the trail with the visitor's IP address."""

    def _share(self, token):
        share = request.env["tk.iso.evidence.share"].sudo()._tk_iso_find(token)
        if not share:
            raise NotFound()
        return share

    def _ip(self):
        return request.httprequest.remote_addr if request else ""

    @http.route("/iso/evidence/<string:token>", type="http", auth="public", website=False, sitemap=False)
    def evidence(self, token, **kw):
        share = self._share(token)
        share._tk_iso_log_view("index", self._ip())
        standard = share.company_standard_id.sudo()
        readiness = request.env["tk.iso.readiness"].sudo().search([("company_standard_id", "=", standard.id),
                                                                  ("edition_id_is_current", "=", True)])
        readiness = readiness.sorted(lambda line: line.clause_id.sort_key or "")
        scope = share._tk_iso_scope()
        chapters, others = self._chapters(readiness, scope)
        counts = {key: len(readiness.filtered(lambda line, key=key: line.readiness == key))
                  for key in ("ready", "partial", "gap")}
        total = len(readiness) or 1
        return request.render("tk_iso_compliance.evidence_share_page", {
            "share": share, "standard": standard, "readiness": readiness, "scope": scope,
            "chapters": chapters, "other_evidence": others, "counts": counts,
            "ring": {"ready": round(100 * counts["ready"] / total),
                     "covered": round(100 * (counts["ready"] + counts["partial"]) / total)},
            "record_count": sum(len(records) for _clause, records in scope),
            "token": token, "reports": EVIDENCE_REPORTS,
            "labels": dict(request.env["tk.iso.readiness"]._fields["readiness"]._description_selection(request.env)),
            "theme_style": standard.company_id.sudo()._tk_iso_theme_style(),
        })

    def _chapters(self, readiness, scope):
        """The clauses grouped by chapter (the first number of the clause), each with the records shared for it;
        records of clauses outside the readiness lines come back apart, so nothing shared is hidden."""
        evidence = {clause.id: records for clause, records in scope}
        edition = readiness[:1].clause_id.edition_id
        titles = {clause.number: clause.title for clause in request.env["tk.iso.clause"].sudo().search(
            [("edition_id", "=", edition.id), ("parent_id", "=", False)])} if edition else {}
        chapters, shown = [], set()
        for line in readiness:
            number = (line.clause_id.number or "").split(".")[0]
            if not chapters or chapters[-1]["number"] != number:
                chapters.append({"number": number, "title": titles.get(number, ""), "lines": []})
            records = evidence.get(line.clause_id.id, [])
            shown.add(line.clause_id.id)
            chapters[-1]["lines"].append({"line": line, "records": records})
        others = [(clause, records) for clause, records in scope if clause.id not in shown and records]
        return chapters, others

    @http.route("/iso/evidence/<string:token>/record/<string:model>/<int:record_id>", type="http", auth="public",
                website=False, sitemap=False)
    def evidence_record(self, token, model, record_id, **kw):
        share = self._share(token)
        report = EVIDENCE_REPORTS.get(model)
        if not report or not share._tk_iso_in_scope(model, record_id):
            raise NotFound()
        share._tk_iso_log_view(f"{model},{record_id}", self._ip())
        content, kind = request.env["ir.actions.report"].sudo()._render_qweb_pdf(report, [record_id])
        content_type = "application/pdf" if kind == "pdf" else "text/html; charset=utf-8"
        return request.make_response(content, headers=[("Content-Type", content_type),
                                                       ("Content-Length", str(len(content))),
                                                       ("X-Content-Type-Options", "nosniff")])

    @http.route("/iso/evidence/<string:token>/pack", type="http", auth="public", website=False, sitemap=False)
    def evidence_pack(self, token, **kw):
        share = self._share(token)
        job = share.job_id.sudo()
        if job.state != "done" or not job.attachment_id:
            raise NotFound()
        share._tk_iso_log_view("pack", self._ip())
        attachment = job.attachment_id
        return request.make_response(attachment.raw.content, headers=[
            ("Content-Type", "application/zip"), ("Content-Disposition", f'attachment; filename="{attachment.name}"'),
            ("X-Content-Type-Options", "nosniff")])
