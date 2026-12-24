# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import difflib
import io
import logging
import base64

from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from odoo.addons.html_editor.models.diff_utils import generate_comparison

_logger = logging.getLogger(__name__)


def version_text(version):
    """Plain text of a version's file (PDF or text), for line-by-line comparison."""
    if not version.file:
        return ""
    content = base64.b64decode(version.file)
    name = (version.file_name or "").lower()
    if name.endswith(".pdf") or content[:5] == b"%PDF-":
        try:
            from odoo.tools.pdf import PdfReader
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:  # noqa: BLE001 - an unreadable PDF just cannot be compared
            _logger.info("Could not read the text of %s", version.display_name, exc_info=True)
            return ""
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return ""


class TkIsoDocumentCompareWizard(models.TransientModel):
    """Redline between two versions of a document: HTML content compared as HTML, files by their text."""
    _name = "tk.iso.document.compare.wizard"
    _description = "Compare Document Versions"

    new_version_id = fields.Many2one("tk.iso.document.version", string="Newer Version", required=True)
    document_id = fields.Many2one(related="new_version_id.document_id")
    old_version_id = fields.Many2one("tk.iso.document.version", string="Older Version",
                                     domain="[('document_id', '=', document_id), ('id', '!=', new_version_id)]")
    diff_html = fields.Html(string="Changes", compute="_compute_diff_html", sanitize=False)
    change_request_id = fields.Many2one(related="new_version_id.change_request_id")

    @api.depends("new_version_id", "old_version_id")
    def _compute_diff_html(self):
        for wizard in self:
            new, old = wizard.new_version_id, wizard.old_version_id
            if not new or not old:
                wizard.diff_html = Markup("<p class='text-muted'>%s</p>") % _("Choose two versions.")
            elif new.body or old.body:
                # Odoo's comparison shows how to get back to its second argument: passing the old version
                # first makes text added by the new version <added> and text it dropped <removed>
                wizard.diff_html = Markup(generate_comparison(str(old.body or ""), str(new.body or "")))
            else:
                old_lines, new_lines = version_text(old).splitlines(), version_text(new).splitlines()
                if not old_lines and not new_lines:
                    wizard.diff_html = Markup("<p class='text-muted'>%s</p>") % _(
                        "These files have no readable text (scanned images?). Compare them side by side.")
                    continue
                rows = Markup("")
                for line in difflib.ndiff(old_lines, new_lines):
                    tag, text = line[:2], escape(line[2:])
                    if tag == "+ ":
                        rows += Markup("<div><added>%s</added></div>") % text
                    elif tag == "- ":
                        rows += Markup("<div><removed>%s</removed></div>") % text
                    elif tag == "  ":
                        rows += Markup("<div>%s</div>") % text
                wizard.diff_html = rows

    def action_attach_to_change(self):
        """Keep the redline as evidence on the version's change request."""
        self.ensure_one()
        change = self.change_request_id
        if not change:
            raise UserError(_("This version is not linked to a change request."))
        name = _("Redline %(document)s Rev. %(old)s to %(new)s", document=self.document_id.code,
                 old=self.old_version_id.revision, new=self.new_version_id.revision)
        # the chatter keeps standard <ins>/<del> marks only, not the editor's <added>/<removed>
        redline = str(self.diff_html)
        for tag, standard in (("added", "ins"), ("removed", "del")):
            redline = redline.replace(f"<{tag}>", f"<{standard}>").replace(f"</{tag}>", f"</{standard}>")
        # whoever may read the change request and the versions may add the redline to it as a note
        change.check_access("read")
        change.sudo().message_post(body=Markup("<p><strong>%s</strong></p>%s") % (name, Markup(redline)),
                                   author_id=self.env.user.partner_id.id, message_type="comment",
                                   subtype_xmlid="mail.mt_note")
        return {"type": "ir.actions.act_window_close"}
