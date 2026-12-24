# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import csv
import io
import json
import logging
import re
import zipfile
from datetime import datetime, time

from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ...tools.integrity import canonical_json, sha256_hex

_logger = logging.getLogger(__name__)

# the PDF an auditor gets for one record of each kind; other records are exported as JSON
EVIDENCE_REPORTS = {
    "tk.iso.nonconformity": "tk_iso_compliance.action_report_tk_iso_nonconformity",
    "tk.iso.capa": "tk_iso_compliance.action_report_tk_iso_capa",
    "tk.iso.rca": "tk_iso_compliance.action_report_tk_iso_rca",
    "tk.iso.document": "tk_iso_compliance.action_report_tk_iso_document_history",
    "tk.iso.equipment": "tk_iso_compliance.action_report_tk_iso_calibration_log",
    "tk.iso.audit": "tk_iso_compliance.action_report_tk_iso_audit_report",
    "tk.iso.management.review": "tk_iso_compliance.action_report_tk_iso_management_review",
    "tk.iso.supplier.approval": "tk_iso_compliance.action_report_tk_iso_supplier_scorecard",
}


def safe_name(text, limit=60):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text or "").strip("_")[:limit] or "record"


class TkIsoJob(models.Model):
    """A long export run by the background job cron (Odoo has no job queue in core, F10): queued → running →
    done or failed. The requester is notified in their inbox with the download link."""
    _name = "tk.iso.job"
    _description = "ISO Background Job"
    _inherit = ["mail.thread"]
    _order = "id desc"

    name = fields.Char(string="Job", required=True)
    company_id = fields.Many2one("res.company", string="Company", required=True, index=True,
                                 default=lambda self: self.env.company)
    user_id = fields.Many2one("res.users", string="Requested By", required=True, default=lambda self: self.env.user,
                              index=True)
    kind = fields.Selection([("evidence_pack", "Evidence pack")], string="Kind", required=True)
    params_json = fields.Text(string="Parameters", required=True, default="{}")
    state = fields.Selection([("queued", "Queued"), ("running", "Running"), ("done", "Done"), ("failed", "Failed")],
                             string="Status", required=True, default="queued", index=True, tracking=True)
    attachment_id = fields.Many2one("ir.attachment", string="Result", readonly=True)
    manifest_hash = fields.Char(string="Manifest Hash", readonly=True)
    error = fields.Text(string="Error", readonly=True)
    finished_at = fields.Datetime(string="Finished", readonly=True)

    def _params(self):
        return json.loads(self.params_json or "{}")

    def action_download(self):
        self.ensure_one()
        if not self.attachment_id:
            raise UserError(_("The job has no result yet."))
        return {"type": "ir.actions.act_url", "url": f"/web/content/{self.attachment_id.id}?download=true",
                "target": "self"}

    def _tk_iso_run(self):
        """Run the queued jobs in ``self``, each in its own savepoint so one failure does not stop the others."""
        for job in self.filtered(lambda job: job.state in ("queued", "running")):
            job.state = "running"
            try:
                with self.env.cr.savepoint():
                    content, filename, manifest_hash = getattr(job, f"_run_{job.kind}")()
                    job.attachment_id = self.env["ir.attachment"].create({
                        "name": filename, "raw": content, "mimetype": "application/zip",
                        "res_model": job._name, "res_id": job.id,
                    })
                    job.write({"state": "done", "manifest_hash": manifest_hash, "finished_at": fields.Datetime.now()})
            except Exception as error:  # noqa: BLE001 - a failed export is reported on the job, never lost
                _logger.exception("ISO job %s failed", job.id)
                job.write({"state": "failed", "error": str(error), "finished_at": fields.Datetime.now()})
            link = Markup('<a href="/web/content/%s?download=true">%s</a>') % (job.attachment_id.id,
                                                                               job.attachment_id.name) \
                if job.state == "done" else _("The job failed: %(error)s", error=job.error)
            job.message_post(body=Markup("%s: %s") % (job.name, link), partner_ids=job.user_id.partner_id.ids,
                             message_type="comment", subtype_xmlid="mail.mt_comment")

    @api.model
    def _cron_run(self):
        in_cron = bool(self.env.context.get("cron_id"))
        if in_cron:
            # the cron runs one at a time, so a job still "running" here was stopped by the server (time limit):
            # report it once instead of starting it again at every run
            for job in self.sudo().search([("state", "=", "running")]):
                job.write({"state": "failed", "finished_at": fields.Datetime.now(), "error": _(
                    "The server stopped the job: it took longer than the server allows. Choose a shorter period, "
                    "some clauses or one process, or ask the administrator to raise the time limit.")})
                job.message_post(body=_("The job failed: %(error)s", error=job.error),
                                 partner_ids=job.user_id.partner_id.ids, message_type="comment",
                                 subtype_xmlid="mail.mt_comment")
        jobs = self.sudo().search([("state", "=", "queued")], order="id", limit=20)
        for job in jobs:
            if in_cron:
                job.state = "running"
                self.env["ir.cron"]._commit_progress()  # saved before it starts: see above
            # each job runs as its requester, in their company (their access rights apply to the scope)
            job.with_user(job.user_id).with_company(job.company_id)._tk_iso_run()
            if self.env.context.get("cron_id"):
                self.env["ir.cron"]._commit_progress(1)
        return jobs

    # ------------------------------------------------------------------
    # Evidence pack
    # ------------------------------------------------------------------
    def _run_evidence_pack(self):
        params = self._params()
        standard = self.env["tk.iso.company.standard"].browse(params["company_standard_id"])
        date_from = fields.Date.to_date(params["date_from"])
        date_to = fields.Date.to_date(params["date_to"])
        scope = standard._tk_iso_evidence_scope(date_from, date_to, params.get("clause_ids"), params.get("process_id"))
        Report = self.env["ir.actions.report"].sudo()
        files, buffer, rendered = [], io.BytesIO(), {}
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            def add(path, content, record=None):
                content = content.encode() if isinstance(content, str) else content
                archive.writestr(path, content)
                entry = {"path": path, "sha256": sha256_hex(content)}
                if record is not None:
                    entry.update(model=record._name, id=record.id, name=record.display_name,
                                 signature_status=record.signature_status if "signature_status" in record._fields
                                 else "none")
                files.append(entry)

            readiness, _format = Report._render_qweb_pdf("tk_iso_compliance.action_report_tk_iso_readiness",
                                                         standard.ids)
            add("readiness.pdf", readiness)
            seen = set()
            for clause, records in scope:
                folder = f"clauses/{clause.number}"
                for record in records:
                    report = EVIDENCE_REPORTS.get(record._name)
                    stem = f"{folder}/{record._name.replace('tk.iso.', '')}_{safe_name(record.display_name)}"
                    if report:
                        # a record linked to several clauses is printed once and filed under each of them
                        if (record._name, record.id) not in rendered:
                            rendered[record._name, record.id] = Report._render_qweb_pdf(report, record.ids)
                        content, kind = rendered[record._name, record.id]
                        add(f"{stem}.{'pdf' if kind == 'pdf' else 'html'}", content, record)
                    else:
                        values = record._iso_trail_values(record._iso_audited_field_names()) \
                            if hasattr(record, "_iso_trail_values") else {"name": record.display_name}
                        add(f"{stem}.json", canonical_json({"model": record._name, "id": record.id,
                                                            "name": record.display_name, "values": values}), record)
                    if (record._name, record.id) in seen:
                        continue
                    seen.add((record._name, record.id))
                    for attachment in self.env["ir.attachment"].sudo().search([("res_model", "=", record._name),
                                                                              ("res_id", "=", record.id)]):
                        add(f"attachments/{record._name.replace('tk.iso.', '')}_{record.id}/"
                            f"{safe_name(attachment.name, 80)}", attachment.raw.content if attachment.raw else b"")
            trail = self.env["tk.iso.audit.log"].sudo()
            entries = trail.browse()
            for model in {model for model, _id in seen}:
                entries |= trail.search([("res_model", "=", model),
                                         ("res_id", "in", [record_id for name, record_id in seen if name == model])],
                                        order="id")
            stream = io.StringIO()
            writer = csv.writer(stream)
            writer.writerow(["id", "at_utc", "user", "actor", "model", "record_id", "event", "payload", "entry_hash",
                             "seal"])
            for entry in entries.sorted("id"):
                writer.writerow([entry.id, fields.Datetime.to_string(entry.at), entry.user_id.name, entry.actor_kind,
                                 entry.res_model, entry.res_id, entry.event, entry.payload, entry.entry_hash,
                                 entry.seal_id.seq if entry.seal_id else ""])
            add("audit_trail.csv", stream.getvalue())
            for snapshot in self.env["tk.iso.kpi.snapshot"].sudo().search([
                    ("company_id", "=", standard.company_id.id), ("date_to", ">=", date_from),
                    ("date_from", "<=", date_to)]):
                add(f"kpi_snapshots/{snapshot.period}_{snapshot.kind}_{snapshot.id}.json",
                    canonical_json({"period": snapshot.period, "kind": snapshot.kind, "hash": snapshot.hash,
                                    "values": snapshot._tk_iso_values()}))
            seal = self.env["tk.iso.audit.seal"].sudo().search([("company_id", "=", standard.company_id.id)],
                                                              order="seq desc", limit=1)
            anchor = self.env["tk.iso.anchor"].sudo().search([("company_id", "=", standard.company_id.id)],
                                                            order="id desc", limit=1)
            manifest = {
                "company": standard.company_id.name, "standard": standard.display_name,
                "edition": standard.edition_id.display_name, "period": [str(date_from), str(date_to)],
                "generated_at": fields.Datetime.to_string(fields.Datetime.now()), "generated_by": self.user_id.name,
                "records": len(seen), "files": files,
                "trail": {"chain_head_seq": seal.seq, "chain_head_hash": seal.hash,
                          "last_anchor": anchor.seal_hash if anchor else None},
            }
            manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False)
            archive.writestr("manifest.json", manifest_text)
        manifest_hash = sha256_hex(manifest_text)
        self.env["tk.iso.audit.log"]._append(standard, "export", {
            "kind": "evidence_pack", "manifest_sha256": manifest_hash, "records": len(seen),
            "period": [str(date_from), str(date_to)], "job": self.id,
        })
        code = (standard.standard_id.code or "ISO") + "-" + str(standard.edition_id.year or "")
        return buffer.getvalue(), f"evidence_ISO{code}_{date_from}_{date_to}.zip", manifest_hash


class TkIsoEvidencePackWizard(models.TransientModel):
    """Ask for an evidence pack: a standard, a period and optionally clauses or a process."""
    _name = "tk.iso.evidence.pack.wizard"
    _description = "Evidence Pack"

    company_standard_id = fields.Many2one("tk.iso.company.standard", string="Standard", required=True,
                                          domain="[('company_id', 'in', allowed_company_ids)]")
    date_from = fields.Date(string="From", required=True,
                            default=lambda self: fields.Date.context_today(self).replace(month=1, day=1))
    date_to = fields.Date(string="To", required=True, default=fields.Date.context_today)
    clause_ids = fields.Many2many("tk.iso.clause", string="Only These Clauses",
                                 domain="[('edition_id', '=', edition_id)]")
    edition_id = fields.Many2one(related="company_standard_id.edition_id")
    process_id = fields.Many2one("tk.iso.process", string="Only This Process")

    def action_generate(self):
        self.ensure_one()
        if self.date_to < self.date_from:
            raise UserError(_("The period ends before it starts."))
        job = self.env["tk.iso.job"].create({
            "name": _("Evidence pack %(standard)s, %(start)s to %(end)s", standard=self.company_standard_id.display_name,
                      start=self.date_from, end=self.date_to),
            "company_id": self.company_standard_id.company_id.id, "kind": "evidence_pack",
            "params_json": json.dumps({
                "company_standard_id": self.company_standard_id.id, "date_from": str(self.date_from),
                "date_to": str(self.date_to), "clause_ids": self.clause_ids.ids, "process_id": self.process_id.id,
            }),
        })
        self.env.ref("tk_iso_compliance.ir_cron_tk_iso_jobs")._trigger()
        return {"type": "ir.actions.act_window", "res_model": job._name, "res_id": job.id, "view_mode": "form"}


class TkIsoCompanyStandard(models.Model):
    _inherit = "tk.iso.company.standard"

    def _tk_iso_evidence_scope(self, date_from, date_to, clause_ids=None, process_id=None):
        """[(clause, records)] of the edition in force: the records linked to each clause that existed by the end
        of the period, in clause order. Read with sudo: an evidence pack shows the whole system."""
        self.ensure_one()
        Clause = self.env["tk.iso.clause"].sudo()
        clauses = Clause.browse(clause_ids) if clause_ids else Clause.search([("edition_id", "=", self.edition_id.id)])
        clauses = clauses.filtered(lambda clause: clause.edition_id == self.edition_id).sorted("sort_key")
        self.env.flush_all()
        evidence = self.env["tk.iso.clause.evidence"].sudo().search([("clause_id", "in", clauses.ids),
                                                                    ("company_id", "=", self.company_id.id)])
        end = datetime.combine(date_to, time.max)
        found = {}          # clause id -> {model: records}
        for line in evidence:
            if line.res_model not in self.env:
                continue
            record = self.env[line.res_model].sudo().browse(line.res_id).exists()
            if not record or record.create_date > end:
                continue
            if process_id and "process_id" in record._fields and record.process_id.id != process_id:
                continue
            by_model = found.setdefault(line.clause_id.id, {})
            by_model[line.res_model] = by_model.get(line.res_model, record.browse()) | record
        return [(clause, [record for model in sorted(found[clause.id]) for record in found[clause.id][model]])
                for clause in clauses if clause.id in found]

    def action_share_evidence(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Share Evidence"), "res_model": "tk.iso.evidence.share.wizard",
                "view_mode": "form", "target": "new", "context": {"default_company_standard_id": self.id}}

    def action_evidence_pack(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "name": _("Evidence Pack"), "res_model": "tk.iso.evidence.pack.wizard",
                "view_mode": "form", "target": "new", "context": {"default_company_standard_id": self.id}}
