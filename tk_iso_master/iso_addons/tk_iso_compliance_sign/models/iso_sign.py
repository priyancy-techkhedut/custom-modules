# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import logging

from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.fields import Command

from odoo.addons.tk_iso_compliance.tools.permits import iso_permit

_logger = logging.getLogger(__name__)

QUALIFIED_AUTH = ("itsme", "emsigner")       # Sign's qualified-signature providers (SMS is not one)

APPROVER_ROLES = [f"tk_iso_compliance_sign.sign_item_role_tk_iso_approver_{n}" for n in range(1, 6)]


class TkIsoDocumentType(models.Model):
    _inherit = "tk.iso.document.type"

    approve_with_sign = fields.Boolean(string="Approve with Odoo Sign",
                                       help="Approvers sign the version's PDF in Odoo Sign instead of in Odoo.")


class TkIsoDocumentVersion(models.Model):
    _inherit = "tk.iso.document.version"

    approve_with_sign = fields.Boolean(related="type_id.approve_with_sign")
    sign_request_id = fields.Many2one("sign.request", string="Sign Request", readonly=True, copy=False)
    signed_attachment_ids = fields.Many2many("ir.attachment", "tk_iso_version_signed_attachment_rel", "version_id",
                                             "attachment_id", string="Signed PDF", readonly=True, copy=False)

    def _iso_lock_field_writable(self, field_name):
        # the signed PDF arrives after the approval it records
        return field_name in ("sign_request_id", "signed_attachment_ids") or super()._iso_lock_field_writable(field_name)

    def _tk_iso_sign_pdf(self):
        self.ensure_one()
        content = base64.b64decode(self.with_context(bin_size=False).file) if self.file else b""
        if content and (content[:5] == b"%PDF-" or (self.file_name or "").lower().endswith(".pdf")):
            return self.file_name or f"{self.display_name}.pdf", content
        content, kind = self.env["ir.actions.report"].sudo()._render_qweb_pdf(
            "tk_iso_compliance.action_report_tk_iso_document_print", self.ids)
        if kind != "pdf":
            raise UserError(_("%(version)s could not be printed as a PDF to sign.", version=self.display_name))
        return f"{self.display_name}.pdf", content

    def _tk_iso_sign_steps(self):
        """The pending approval steps, each with its named approver: Sign needs a person, not a group."""
        self.ensure_one()
        steps = self.approval_ids.filtered(lambda line: line.state == "pending").sorted("sequence")
        unnamed = steps.filtered(lambda line: not line.user_id)
        if unnamed:
            raise UserError(_("Name an approver on every step to use Odoo Sign: %(steps)s.",
                              steps=", ".join(unnamed.mapped("name"))))
        if len(steps) > len(APPROVER_ROLES):
            raise UserError(_("Odoo Sign takes up to %(count)s approvers per version.", count=len(APPROVER_ROLES)))
        return steps

    def _tk_iso_sign_roles(self, count):
        roles = self.env["sign.item.role"].browse([self.env.ref(xml_id).id for xml_id in APPROVER_ROLES[:count]])
        company = self.company_id
        if (company.tk_iso_signer_totp or company.tk_iso_audit_profile == "regulated") and not all(
                role.auth_method in QUALIFIED_AUTH for role in roles):
            raise UserError(_("This company requires an authenticator code for signatures: Odoo Sign is accepted "
                              "only with a qualified signature on the ISO Approver roles."))
        return roles

    def action_tk_iso_send_to_sign(self):
        self.ensure_one()
        if self.state != "approval" or not self.approve_with_sign:
            raise UserError(_("Only a version in approval, of a type approved with Odoo Sign, goes to Odoo Sign."))
        if self.sign_request_id and self.sign_request_id.state not in ("canceled", "expired"):
            raise UserError(_("%(version)s is already in Odoo Sign.", version=self.display_name))
        steps = self._tk_iso_sign_steps()
        roles = self._tk_iso_sign_roles(len(steps))
        name, content = self._tk_iso_sign_pdf()
        Sign = self.env["sign.template"].sudo()
        attachment = self.env["ir.attachment"].sudo().create({"name": name, "raw": content,
                                                              "mimetype": "application/pdf"})
        template = Sign.create({"name": self.display_name})
        document = self.env["sign.document"].sudo().create({"attachment_id": attachment.id, "template_id": template.id})
        signature_type = self.env.ref("sign.sign_item_type_signature")
        width = min(0.18, 0.9 / len(steps))
        self.env["sign.item"].sudo().create([{
            "document_id": document.id, "type_id": signature_type.id, "responsible_id": role.id, "required": True,
            "page": document.num_pages or 1, "posX": 0.05 + index * (width + 0.01), "posY": 0.88,
            "width": width, "height": 0.06,
        } for index, role in enumerate(roles)])
        sequential = any(steps.mapped("sequential"))
        request = self.env["sign.request"].sudo().create({
            "template_id": template.id, "reference": self.display_name,
            "reference_doc": f"{self._name},{self.id}",
            "subject": _("Approve %(version)s", version=self.display_name),
            "request_item_ids": [Command.create({
                "partner_id": step.user_id.partner_id.id, "role_id": role.id,
                "mail_sent_order": index + 1 if sequential else 1,
            }) for index, (step, role) in enumerate(zip(steps, roles))],
        })
        self.sudo().sign_request_id = request
        self.message_post(body=_("Sent to Odoo Sign for approval by %(approvers)s.",
                                 approvers=", ".join(steps.user_id.mapped("name"))), subtype_xmlid="mail.mt_note")
        return True

    def _tk_iso_signed_in_sign(self, user, request_item):
        """One approver signed in Odoo Sign: their ISO signature, as if signed here (same meaning, hash, trail)."""
        self.ensure_one()
        version = self.with_user(user)
        meaning = self.env["tk.iso.signature.meaning"].sudo().search([("code", "=", "approved")], limit=1)
        method = "sign_qes" if request_item.role_id.auth_method in QUALIFIED_AUTH else "odoo_sign"
        reason = _("Signed in Odoo Sign (%(request)s)", request=request_item.sign_request_id.reference)
        Signature = self.env["tk.iso.signature"]
        names = list(self._iso_signed_fields)
        payload_hash = self._iso_signature_payload_hash(names)
        with iso_permit("sign", Signature.browse()):
            signature = Signature.sudo().create({
                "company_id": self._iso_signature_company().id, "res_model": self._name, "res_id": self.id,
                "res_name": self.display_name, "user_id": user.id, "meaning_id": meaning.id, "reason": reason,
                "method": method, "signed_at": fields.Datetime.now(), "signed_fields": ",".join(names),
                "payload_hash": payload_hash,
            })
        self.env["tk.iso.audit.log"]._append(self, "signature", {
            "signature_id": signature.id, "meaning": "approved", "reason": reason, "method": method,
            "payload_hash": payload_hash, "sign_request_item_id": request_item.id,
        })
        with iso_permit(("signed", "approved"), version):
            version._iso_after_sign("approved", False, reason)


class SignRequestItem(models.Model):
    _inherit = "sign.request.item"

    def _post_fill_request_item(self):
        super()._post_fill_request_item()
        request = self.sign_request_id
        version = request.reference_doc
        if not version or version._name != "tk.iso.document.version":
            return
        version = version.sudo()
        user = self.partner_id.user_ids.filtered(lambda u: not u.share)[:1]
        try:
            if not user:
                raise UserError(_("%(partner)s has no user to approve with.", partner=self.partner_id.display_name))
            with self.env.cr.savepoint():
                version._tk_iso_signed_in_sign(user, self)
        except UserError as error:
            # never break the signing in Sign: the document control sees why the step was not recorded
            _logger.info("Odoo Sign approval not recorded on %s: %s", version.display_name, error)
            version.message_post(body=_("%(partner)s signed in Odoo Sign, but the approval was not recorded: "
                                        "%(error)s", partner=self.partner_id.display_name, error=str(error)),
                                 subtype_xmlid="mail.mt_note")


class SignRequest(models.Model):
    _inherit = "sign.request"

    def _sign(self):
        result = super()._sign()
        for request in self.filtered(lambda r: r.state == "signed"):
            version = request.reference_doc
            if version and version._name == "tk.iso.document.version":
                # Odoo attaches a copy of each signed PDF to the version; keep those, and the certificate if made
                names = request.completed_document_ids.document_id.mapped("name")
                copies = self.env["ir.attachment"].sudo().search(
                    [("res_model", "=", version._name), ("res_id", "=", version.id), ("name", "in", names)],
                    order="id desc", limit=len(names))
                version.sudo().signed_attachment_ids = [
                    Command.set((copies | request.sudo().completed_document_attachment_ids).ids)]
        return result
