# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import mimetypes
import os

from markupsafe import Markup
from werkzeug.exceptions import NotFound

from odoo import _, fields, http
from odoo.exceptions import AccessError, MissingError, ValidationError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager

from ..tools.permits import iso_actor

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_MIME_PREFIXES = ("image/", "application/pdf", "text/plain", "text/csv",
                         "application/vnd.openxmlformats-officedocument", "application/msword",
                         "application/vnd.ms-excel")
REFUSED_EXTENSIONS = (".exe", ".bat", ".cmd", ".com", ".js", ".msi", ".ps1", ".sh", ".vbs", ".jar", ".scr", ".html",
                      ".htm", ".svg")
COMPLAINT_FIELDS = ("subject", "description", "order_ref", "item_ref")
SCAR_ANSWER_FIELDS = ("supplier_containment", "supplier_root_cause", "supplier_actions")


def checked_uploads(field="attachments"):
    """Uploaded files of the current request, checked: size, type, never an executable or active content.
    Returns [(name, content, mimetype)]; raises ValidationError for a file that is refused."""
    files = []
    for upload in request.httprequest.files.getlist(field):
        if not upload or not upload.filename:
            continue
        name = os.path.basename(upload.filename)
        content = upload.read(MAX_UPLOAD_BYTES + 1)
        mimetype = upload.mimetype or mimetypes.guess_type(name)[0] or ""
        if len(content) > MAX_UPLOAD_BYTES:
            raise ValidationError(_("%(file)s is larger than 10 MB.", file=name))
        if name.lower().endswith(REFUSED_EXTENSIONS) or not mimetype.startswith(ALLOWED_MIME_PREFIXES):
            raise ValidationError(_("%(file)s: this type of file is not accepted.", file=name))
        files.append((name, content, mimetype))
    return files


class TkIsoPortal(CustomerPortal):
    """Customer and supplier pages. Portal users only ever read their own records (read-only access rows); every
    change goes through these routes, which write a fixed list of fields under sudo (F5)."""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _tk_iso_partner(self):
        return request.env.user.partner_id.commercial_partner_id

    def _tk_iso_own(self):
        return [("partner_id", "child_of", self._tk_iso_partner().id)]

    def _tk_iso_files(self, field="attachments"):
        return checked_uploads(field)

    def _tk_iso_attach(self, record, files):
        request.env["ir.attachment"].sudo().create([
            {"name": name, "raw": content, "mimetype": mimetype, "res_model": record._name, "res_id": record.id}
            for name, content, mimetype in files])

    def _tk_iso_post(self, record, body):
        """A message on the record's portal chatter, written as the portal user's contact."""
        if body:
            record.sudo().message_post(body=body, author_id=request.env.user.partner_id.id, message_type="comment",
                                       subtype_xmlid="mail.mt_comment")

    def _tk_iso_shell(self):
        """What the ISO pages' frame shows: the partner's card, the menu with counts, the contact, the colours."""
        partner = self._tk_iso_partner()
        own = self._tk_iso_own()
        env = request.env
        counts = {
            "scars": env["tk.iso.scar"].search_count(own + [("state", "not in", ("draft", "cancelled"))]),
            "certificates": env["tk.iso.supplier.certificate"].search_count(own),
            "evaluations": env["tk.iso.supplier.evaluation"].search_count(own + [("state", "=", "done")]),
            "complaints": env["tk.iso.complaint"].search_count(own),
        }
        approval = env["tk.iso.supplier.approval"].sudo().search(
            [("partner_id", "=", partner.id), ("state", "!=", "disqualified")], limit=1)
        contact = approval.owner_id.partner_id
        return {
            "partner": partner, "initials": "".join(word[0] for word in (partner.name or "?").split()[:2]).upper(),
            "approval": approval and {
                "state": dict(approval._fields["state"]._description_selection(env)).get(approval.state),
                "score": approval.last_score and round(approval.last_score)},
            "supplier": bool(approval or counts["scars"] or counts["certificates"] or counts["evaluations"]),
            "counts": counts,
            "contact": contact and {"name": contact.name, "email": contact.email, "phone": contact.phone},
            "style": env.company.sudo()._tk_iso_theme_style(),
        }

    def _tk_iso_list(self, model, url, page, domain, order, template, key, extra=None):
        Model = request.env[model]
        count = Model.search_count(domain)
        pager = portal_pager(url=url, total=count, page=page, step=self._items_per_page)
        records = Model.search(domain, order=order, limit=self._items_per_page, offset=pager["offset"])
        request.session[f"my_{key}_history"] = records.ids[:100]
        values = self._prepare_portal_layout_values()
        values.update({key: records, "pager": pager, "page_name": f"tk_iso_{key}", "default_url": url,
                       "tk_iso_shell": self._tk_iso_shell(), **(extra or {})})
        return request.render(template, values)

    def _prepare_portal_counter_values(self, counter):
        own = self._tk_iso_own()
        counters = {
            "tk_iso_complaint_count": ("tk.iso.complaint", own),
            "tk_iso_scar_count": ("tk.iso.scar", own + [("state", "not in", ("draft", "cancelled"))]),
            "tk_iso_certificate_count": ("tk.iso.supplier.certificate", own),
            "tk_iso_evaluation_count": ("tk.iso.supplier.evaluation", own + [("state", "=", "done")]),
        }
        if counter in counters:
            model, domain = counters[counter]
            return model, domain, "read"
        return super()._prepare_portal_counter_values(counter)

    # ------------------------------------------------------------------
    # Customers: complaints
    # ------------------------------------------------------------------
    @http.route(["/my/iso/complaints", "/my/iso/complaints/page/<int:page>"], type="http", auth="user",
                website=True)
    def tk_iso_complaints(self, page=1, **kw):
        return self._tk_iso_list("tk.iso.complaint", "/my/iso/complaints", page, self._tk_iso_own(),
                                 "received_at desc, id desc", "tk_iso_compliance.portal_my_complaints", "complaints")

    @http.route("/my/iso/complaints/new", type="http", auth="user", website=True, methods=["GET", "POST"])
    def tk_iso_complaint_new(self, **post):
        values = self._prepare_portal_layout_values()
        values.update(page_name="tk_iso_complaints", post=post, tk_iso_shell=self._tk_iso_shell())
        if request.httprequest.method == "POST":
            data = {name: (post.get(name) or "").strip() for name in COMPLAINT_FIELDS}
            try:
                if not (data["subject"] and data["description"]):
                    raise ValidationError(_("Give your complaint a subject and describe it."))
                files = self._tk_iso_files()
            except ValidationError as error:
                values["error"] = error.args[0]
                return request.render("tk_iso_compliance.portal_complaint_new", values)
            partner = self._tk_iso_partner()
            with iso_actor("portal", str(partner.id)):
                complaint = request.env["tk.iso.complaint"].sudo().create({
                    **data, "partner_id": partner.id, "channel": "portal", "received_at": fields.Datetime.now(),
                    "company_id": request.env.user.company_id.id,
                })
                self._tk_iso_attach(complaint, files)
                # nobody owns a portal complaint yet: an ISO manager acknowledges and assigns it
                manager = complaint.company_id._tk_iso_concern_managers()[:1]
                if manager:
                    complaint.activity_schedule(
                        "mail.mail_activity_data_todo", user_id=manager.id, date_deadline=complaint.ack_due_at.date(),
                        summary=_("New complaint from %(customer)s on the portal: acknowledge and assign it",
                                  customer=partner.name))
            return request.redirect(complaint.access_url)
        return request.render("tk_iso_compliance.portal_complaint_new", values)

    @http.route("/my/iso/complaints/<int:complaint_id>", type="http", auth="user", website=True)
    def tk_iso_complaint(self, complaint_id, access_token=None, **kw):
        try:
            complaint = self._document_check_access("tk.iso.complaint", complaint_id, access_token)
        except (AccessError, MissingError):
            return request.redirect("/my")
        values = self._get_page_view_values(complaint, access_token, {
            "complaint": complaint, "page_name": "tk_iso_complaint",
            "states": dict(complaint._fields["state"]._description_selection(request.env)),
            "message": kw.get("message"), "tk_iso_shell": self._tk_iso_shell(),
        }, "my_complaints_history", False)
        return request.render("tk_iso_compliance.portal_complaint_page", values)

    @http.route("/my/iso/complaints/<int:complaint_id>/reaction", type="http", auth="user", website=True,
                methods=["POST"])
    def tk_iso_complaint_reaction(self, complaint_id, reaction=None, rating=None, comment=None, access_token=None,
                                  **kw):
        """The customer accepts the answer, or asks us to look again."""
        try:
            complaint = self._document_check_access("tk.iso.complaint", complaint_id, access_token)
        except (AccessError, MissingError):
            raise NotFound()
        if complaint.state != "responded" or reaction not in ("accepted", "not_accepted"):
            return request.redirect(complaint.access_url)
        partner = self._tk_iso_partner()
        with iso_actor("portal", str(partner.id)):
            vals = {"customer_reaction": reaction}
            if rating in ("1", "2", "3", "4", "5"):
                vals["rating"] = rating
            complaint.write(vals)
            self._tk_iso_post(complaint, Markup("<p>%s</p>") % (comment.strip()) if comment and comment.strip() else None)
            if reaction == "not_accepted":
                # the reaction is never lost: the complaint reopens when it can (it needs an owner), and
                # its owner, or an ISO manager, is asked to look again
                try:
                    with request.env.cr.savepoint():
                        complaint._iso_move("investigating", reason=_("The customer did not accept the answer"))
                except ValidationError:
                    pass
                handler = complaint.owner_id or complaint.company_id._tk_iso_concern_managers()[:1]
                if handler:
                    complaint.activity_schedule(
                        "mail.mail_activity_data_todo", user_id=handler.id,
                        summary=_("%(customer)s did not accept the answer: look again", customer=partner.name))
        return request.redirect(f"{complaint.access_url}?message=thanks")

    # ------------------------------------------------------------------
    # Suppliers: SCARs, certificates, evaluations
    # ------------------------------------------------------------------
    @http.route(["/my/iso/scars", "/my/iso/scars/page/<int:page>"], type="http", auth="user", website=True)
    def tk_iso_scars(self, page=1, **kw):
        domain = self._tk_iso_own() + [("state", "not in", ("draft", "cancelled"))]
        return self._tk_iso_list("tk.iso.scar", "/my/iso/scars", page, domain, "id desc",
                                 "tk_iso_compliance.portal_my_scars", "scars")

    @http.route("/my/iso/scars/<int:scar_id>", type="http", auth="user", website=True, methods=["GET", "POST"])
    def tk_iso_scar(self, scar_id, access_token=None, **post):
        try:
            scar = self._document_check_access("tk.iso.scar", scar_id, access_token)
        except (AccessError, MissingError):
            return request.redirect("/my")
        if scar.state in ("draft", "cancelled"):
            return request.redirect("/my")
        error = None
        if request.httprequest.method == "POST" and scar.state == "sent":
            answer = {name: (post.get(name) or "").strip() for name in SCAR_ANSWER_FIELDS}
            try:
                files = self._tk_iso_files()
                partner = self._tk_iso_partner()
                with iso_actor("portal", str(partner.id)):
                    scar.write(answer)
                    self._tk_iso_attach(scar, files)
                    scar._iso_move("responded", reason=_("Answered on the supplier portal"))
                self._tk_iso_post(scar, _("Answer submitted on the portal."))
                return request.redirect(f"{scar.access_url}?message=thanks")
            except ValidationError as error_:
                error = error_.args[0]
        title, _sep, details = (scar.problem or "").strip().partition("\n")
        due = scar.requested_response_by
        values = self._get_page_view_values(scar, access_token, {
            "scar": scar, "page_name": "tk_iso_scar", "error": error, "post": post,
            "states": dict(scar._fields["state"]._description_selection(request.env)),
            "message": post.get("message"), "tk_iso_shell": self._tk_iso_shell(),
            "problem_title": title, "problem_details": details.strip(),
            "days_left": (due - fields.Date.context_today(scar)).days if due else None,
        }, "my_scars_history", False)
        return request.render("tk_iso_compliance.portal_scar_page", values)

    @http.route("/my/iso/certificates", type="http", auth="user", website=True, methods=["GET", "POST"])
    def tk_iso_certificates(self, **post):
        values = self._prepare_portal_layout_values()
        approvals = request.env["tk.iso.supplier.approval"].sudo().search(
            [("partner_id", "=", self._tk_iso_partner().id), ("state", "!=", "disqualified")])
        if request.httprequest.method == "POST" and approvals:
            try:
                expires_on = fields.Date.to_date(post.get("expires_on") or None)
                name = (post.get("name") or "").strip()
                files = self._tk_iso_files("file")
                if not (name and expires_on and files):
                    raise ValidationError(_("Give the certificate's name, its expiry date and the file."))
                approval = approvals.filtered(lambda approval: str(approval.id) == post.get("approval_id"))[:1] \
                    or approvals[:1]
                file_name, content, _mimetype = files[0]
                with iso_actor("portal", str(self._tk_iso_partner().id)):
                    certificate = request.env["tk.iso.supplier.certificate"].sudo().create({
                        "approval_id": approval.id, "name": name, "number": (post.get("number") or "").strip(),
                        "issuer": (post.get("issuer") or "").strip(), "expires_on": expires_on,
                        "file": {"filename": file_name, "content": base64.b64encode(content).decode()},
                        "file_name": file_name, "verified": False, "submitted_on_portal": True,
                    })
                    certificate.activity_schedule(
                        "tk_iso_compliance.mail_activity_type_tk_iso_supplier",
                        user_id=(approval.owner_id or approval.create_uid).id,
                        summary=_("Check the certificate %(name)s uploaded by %(supplier)s", name=name,
                                  supplier=approval.partner_id.name))
                values["message"] = "thanks"
            except (ValidationError, ValueError) as error:
                values["error"] = error.args[0] if error.args else str(error)
        certificates = request.env["tk.iso.supplier.certificate"].search(self._tk_iso_own(),
                                                                          order="expires_on desc")
        values.update(page_name="tk_iso_certificates", certificates=certificates, approvals=approvals, post=post,
                      tk_iso_shell=self._tk_iso_shell())
        return request.render("tk_iso_compliance.portal_my_certificates", values)

    @http.route("/my/iso/evaluations", type="http", auth="user", website=True)
    def tk_iso_evaluations(self, **kw):
        values = self._prepare_portal_layout_values()
        evaluations = request.env["tk.iso.supplier.evaluation"].search(self._tk_iso_own() + [("state", "=", "done")],
                                                                        order="period_to desc")
        values.update(page_name="tk_iso_evaluations", evaluations=evaluations, tk_iso_shell=self._tk_iso_shell())
        return request.render("tk_iso_compliance.portal_my_evaluations", values)
