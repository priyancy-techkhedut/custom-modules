# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from markupsafe import Markup, escape

from odoo import _, fields, models
from odoo.fields import Command


class ResCompany(models.Model):
    _inherit = "res.company"

    tk_iso_knowledge_root_id = fields.Many2one("knowledge.article", string="ISO Procedures Article", readonly=True,
                                               copy=False)

    def _tk_iso_knowledge_root(self):
        """Readable by every employee, written only by OdooBot (the document control does the writing)."""
        self.ensure_one()
        if not self.tk_iso_knowledge_root_id.exists():
            self.sudo().tk_iso_knowledge_root_id = self.env["knowledge.article"].sudo().create({
                "name": _("ISO Procedures (%(company)s)", company=self.name), "icon": "📘",
                "internal_permission": "read", "is_article_visible_by_everyone": True, "is_locked": True,
                "article_member_ids": [Command.create({"partner_id": self.env.ref("base.partner_root").id,
                                                       "permission": "write"})],
                "body": Markup("<p>%s</p>") % _("Effective procedures and work instructions, published by the "
                                                "document control. Each article shows the revision in force."),
            })
        return self.tk_iso_knowledge_root_id


class TkIsoDocumentType(models.Model):
    _inherit = "tk.iso.document.type"

    publish_in_knowledge = fields.Boolean(string="Publish in Knowledge", default=True,
                                          help="Effective revisions of internal documents of this type are "
                                               "published as read-only Knowledge articles.")


class TkIsoDocument(models.Model):
    _inherit = "tk.iso.document"

    knowledge_article_id = fields.Many2one("knowledge.article", string="Knowledge Article", readonly=True, copy=False)


class TkIsoDocumentVersion(models.Model):
    _inherit = "tk.iso.document.version"

    def _tk_iso_article_body(self):
        self.ensure_one()
        document = self.document_id
        header = Markup(
            "<div class='alert alert-info' role='status'><strong>%s</strong> %s<br/>%s</div>") % (
            document.code or "", _("Revision %(revision)s, effective since %(day)s.", revision=self.revision,
                                   day=self.effective_on),
            _("Read-only copy for information; the controlled document is in ISO Compliance: %(link)s",
              link=Markup("<a href='/odoo/action-tk_iso_compliance.action_tk_iso_document/%s'>%s</a>") % (
                  document.id, escape(document.display_name))))
        content = self.body if self.body else Markup("<p>%s</p>") % _(
            "This document is kept as a file (%(file)s); open it from the controlled document.",
            file=self.file_name or _("attached file"))
        return header + content

    def _tk_iso_publish_in_knowledge(self):
        for version in self.filtered(lambda v: not v.external and v.type_id.publish_in_knowledge):
            document = version.document_id.sudo()
            values = {"name": f"{document.code} {document.title}", "body": version._tk_iso_article_body(),
                      "is_locked": True, "active": True}
            article = document.knowledge_article_id.with_context(active_test=False)
            if article.exists():
                article.sudo().write(values)
            else:
                document.knowledge_article_id = self.env["knowledge.article"].sudo().create({
                    **values, "parent_id": document.company_id._tk_iso_knowledge_root().id, "icon": "📄"})

    def _iso_on_enter_effective(self):
        super()._iso_on_enter_effective()
        self._tk_iso_publish_in_knowledge()

    def _iso_on_enter_obsolete(self):
        super()._iso_on_enter_obsolete()
        for version in self:
            article = version.document_id.knowledge_article_id
            if article and not version.document_id.version_ids.filtered(lambda v: v.state == "effective"):
                article.sudo().active = False
