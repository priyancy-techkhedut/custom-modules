# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import csv
import io
import os
import zipfile

from odoo import _, fields, models
from odoo.exceptions import UserError

MAP_FILE = "documents.csv"
MAX_FILES = 500


class TkIsoDocumentImportWizard(models.TransientModel):
    """Import existing documents in bulk: a zip with the files and documents.csv mapping each file to its title,
    type prefix and process code. Each row becomes a controlled document with a first draft version."""
    _name = "tk.iso.document.import.wizard"
    _description = "Import Documents"

    zip_file = fields.Binary(string="Zip File", required=True)
    zip_name = fields.Char(string="File Name")
    result = fields.Text(string="Result", readonly=True)
    created_count = fields.Integer(readonly=True)

    def _rows(self, archive):
        names = {os.path.basename(name): name for name in archive.namelist() if not name.endswith("/")}
        if MAP_FILE not in names:
            raise UserError(_("The zip needs a %(file)s with the columns file, title, type, process.", file=MAP_FILE))
        text = archive.read(names[MAP_FILE]).decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(text)))
        if len(rows) > MAX_FILES:
            raise UserError(_("Import at most %(count)s documents at a time.", count=MAX_FILES))
        return names, rows

    def action_import(self):
        self.ensure_one()
        try:
            archive = zipfile.ZipFile(io.BytesIO(self.zip_file.content))
        except zipfile.BadZipFile as error:
            raise UserError(_("This is not a zip file.")) from error
        names, rows = self._rows(archive)
        company = self.env.company
        types = {doc_type.prefix.upper(): doc_type for doc_type in self.env["tk.iso.document.type"].search(
            [("company_id", "=", company.id)])}
        processes = {process.code.upper(): process for process in self.env["tk.iso.process"].search(
            [("company_id", "=", company.id), ("code", "!=", False)])}
        created, problems = self.env["tk.iso.document"], []
        for number, row in enumerate(rows, 2):
            row = {key.strip().lower(): (value or "").strip() for key, value in row.items() if key}
            doc_type = types.get(row.get("type", "").upper())
            path = names.get(os.path.basename(row.get("file", "")))
            if not (row.get("title") and doc_type and path):
                problems.append(_("Line %(line)s: needs an existing file, a title and a known type prefix.",
                                  line=number))
                continue
            document = self.env["tk.iso.document"].create({
                "title": row["title"], "type_id": doc_type.id, "company_id": company.id,
                "process_id": processes.get(row.get("process", "").upper(), self.env["tk.iso.process"]).id,
            })
            file_name = os.path.basename(path)
            self.env["tk.iso.document.version"].create({
                "document_id": document.id, "file_name": file_name,
                "file": {"filename": file_name, "content": base64.b64encode(archive.read(path)).decode()},
                "change_summary": _("Imported"),
            })
            created |= document
        self.write({"created_count": len(created),
                    "result": "\n".join([_("%(count)s documents imported as drafts.", count=len(created))]
                                        + problems)})
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id, "view_mode": "form",
                "target": "new", "name": _("Import Documents")}

    def action_open_documents(self):
        return self.env["ir.actions.act_window"]._for_xml_id("tk_iso_compliance.action_tk_iso_document")
