# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, fields, models
from odoo.fields import Command
import base64

TAGS = {
    "effective": "tk_iso_compliance_documents.documents_tag_tk_iso_effective",
    "superseded": "tk_iso_compliance_documents.documents_tag_tk_iso_superseded",
    "obsolete": "tk_iso_compliance_documents.documents_tag_tk_iso_obsolete",
}
# a mirror nobody edits in Documents: readable by employees, no link sharing, owned by the company (no owner)
READ_ONLY = {"access_internal": "view", "access_via_link": "none"}


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_iso_documents_folder_id = fields.Many2one("documents.document", string="ISO Documents Folder", readonly=True,
                                                 copy=False)

    def _tk_iso_documents_folder(self):
        self.ensure_one()
        if not self.tk_iso_documents_folder_id.exists():
            self.sudo().tk_iso_documents_folder_id = self.env["documents.document"].sudo().create({
                "type": "folder", "name": _("ISO Documents"), "company_id": self.id,
                "owner_id": False, **READ_ONLY,     # company folders: no owner (Documents drops OdooBot)
            })
        return self.tk_iso_documents_folder_id


class TkIsoDocumentType(models.Model):
    _inherit = "tk.iso.document.type"

    documents_folder_id = fields.Many2one("documents.document", string="Folder in Documents", readonly=True,
                                          copy=False)

    def _tk_iso_documents_folder(self):
        self.ensure_one()
        if not self.documents_folder_id.exists():
            self.sudo().documents_folder_id = self.env["documents.document"].sudo().create({
                "type": "folder", "name": self.name, "company_id": self.company_id.id,
                "folder_id": self.company_id._tk_iso_documents_folder().id,
                "owner_id": False, **READ_ONLY,     # company folders: no owner (Documents drops OdooBot)
            })
        return self.documents_folder_id


class TkIsoDocumentVersion(models.Model):
    _inherit = "tk.iso.document.version"

    documents_document_id = fields.Many2one("documents.document", string="In Documents", readonly=True, copy=False)

    def _iso_lock_field_writable(self, field_name):
        # filing the effective version in Documents does not change the version
        return field_name == "documents_document_id" or super()._iso_lock_field_writable(field_name)

    def _tk_iso_documents_content(self):
        self.ensure_one()
        if self.file:
            content = base64.b64decode(self.with_context(bin_size=False).file)
            return self.file_name or self.display_name, content
        content, kind = self.env["ir.actions.report"].sudo()._render_qweb_pdf(
            "tk_iso_compliance.action_report_tk_iso_document_print", self.ids)
        return f"{self.display_name}.{'pdf' if kind == 'pdf' else 'html'}", content

    def _tk_iso_file_in_documents(self):
        for version in self:
            name, content = version._tk_iso_documents_content()
            attachment = self.env["ir.attachment"].sudo().create({"name": name, "raw": content})
            version.sudo().documents_document_id = self.env["documents.document"].sudo().create({
                "attachment_id": attachment.id, "name": name, "company_id": version.company_id.id,
                "folder_id": version.type_id._tk_iso_documents_folder().id,
                "owner_id": (version.create_uid or self.env.user).filtered("active").id,
                "tag_ids": [Command.set(self.env.ref(TAGS["effective"]).ids)], **READ_ONLY,
            })

    def _tk_iso_tag_in_documents(self, status):
        for version in self.filtered("documents_document_id"):
            version.documents_document_id.sudo().tag_ids = [Command.set(self.env.ref(TAGS[status]).ids)]

    def _iso_on_enter_effective(self):
        super()._iso_on_enter_effective()
        self._tk_iso_file_in_documents()

    def _iso_on_enter_superseded(self):
        super()._iso_on_enter_superseded()
        self._tk_iso_tag_in_documents("superseded")

    def _iso_on_enter_obsolete(self):
        super()._iso_on_enter_obsolete()
        self._tk_iso_tag_in_documents("obsolete")
