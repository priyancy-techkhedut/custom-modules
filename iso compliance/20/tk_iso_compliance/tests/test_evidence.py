# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io
import json
import zipfile
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged
from odoo.tools import mute_logger

from ..tools.integrity import sha256_hex
from .common import IsoCommon, IsoStandardsCommon

ISO_ADMIN = "tk_iso_compliance.group_iso_admin"


class EvidenceCommon(IsoStandardsCommon):
    """A nonconformity linked to clause 8.3 (with a file) and a risk linked to clause 4.1, in the test standard."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = cls.iso_users["manager"]

    def setUp(self):
        super().setUp()
        self.company_standard = self.make_company_standard()
        self.nc = self.env["tk.iso.nonconformity"].create({
            "title": "Weld crack", "company_id": self.company.id, "clause_ids": [Command.set(self.old["8.3"].ids)]})
        self.env["ir.attachment"].create({"name": "weld photo.txt", "raw": b"crack at the root",
                                          "res_model": self.nc._name, "res_id": self.nc.id})
        matrix = self.env["tk.iso.risk.matrix"].search([("company_id", "=", self.company.id)])
        self.risk = self.env["tk.iso.risk"].create({"title": "Supplier fails", "company_id": self.company.id,
                                                    "matrix_id": matrix.id,
                                                    "clause_ids": [Command.set(self.old["4.1"].ids)]})

    def pack_job(self, **vals):
        wizard = self.env["tk.iso.evidence.pack.wizard"].with_user(self.manager).create({
            "company_standard_id": self.company_standard.id, "date_from": fields.Date.today() - timedelta(days=30),
            "date_to": fields.Date.today(), **vals})
        return self.env["tk.iso.job"].browse(wizard.action_generate()["res_id"])


@tagged("post_install", "-at_install")
class TestEvidencePack(EvidenceCommon):

    def test_pack_holds_the_evidence_and_a_manifest(self):
        job = self.pack_job()
        self.assertEqual((job.state, job.user_id), ("queued", self.manager))
        self.env["tk.iso.job"]._cron_run()
        self.assertEqual(job.state, "done", job.error)
        archive = zipfile.ZipFile(io.BytesIO(job.attachment_id.raw.content))
        names = archive.namelist()
        self.assertIn("readiness.pdf", names)
        self.assertTrue(any(name.startswith("clauses/8.3/nonconformity_") for name in names))
        risk_file = next(name for name in names if name.startswith("clauses/4.1/risk_"))
        self.assertTrue(risk_file.endswith(".json"), "no report for risks: their trail values instead")
        self.assertEqual(json.loads(archive.read(risk_file))["id"], self.risk.id)
        self.assertEqual(archive.read(f"attachments/nonconformity_{self.nc.id}/weld_photo.txt"), b"crack at the root")
        trail = archive.read("audit_trail.csv").decode()
        self.assertIn("tk.iso.nonconformity", trail)
        manifest = json.loads(archive.read("manifest.json"))
        self.assertEqual(manifest["records"], 2)
        self.assertEqual(manifest["generated_by"], self.manager.name)
        for entry in manifest["files"]:
            self.assertEqual(entry["sha256"], sha256_hex(archive.read(entry["path"])), entry["path"])
        self.assertIn("chain_head_hash", manifest["trail"])
        self.assertEqual(job.manifest_hash, sha256_hex(archive.read("manifest.json").decode()))
        # the export itself is in the trail, and the requester is told where to download it
        export = self.trail(self.company_standard, "export")
        self.assertEqual(json.loads(export.payload)["manifest_sha256"], job.manifest_hash)
        self.assertTrue(job.message_ids.filtered(lambda message: self.manager.partner_id in message.partner_ids))

    def test_period_clauses_and_failures(self):
        with self.assertRaises(UserError):
            self.pack_job(date_to=fields.Date.today() - timedelta(days=40))
        # records created after the period are left out; so are the clauses not asked for
        before = self.pack_job(date_to=fields.Date.today() - timedelta(days=1))
        only_83 = self.pack_job(clause_ids=[Command.set(self.old["8.3"].ids)])
        broken = self.pack_job()
        broken.params_json = json.dumps({**broken._params(), "company_standard_id": 0})
        with mute_logger("odoo.addons.tk_iso_compliance.models.evaluation.iso_evidence"):
            self.env["tk.iso.job"]._cron_run()
        self.assertEqual(json.loads(zipfile.ZipFile(io.BytesIO(before.attachment_id.raw.content)).read("manifest.json"))
                         ["records"], 0)
        names = zipfile.ZipFile(io.BytesIO(only_83.attachment_id.raw.content)).namelist()
        self.assertFalse(any(name.startswith("clauses/4.1/") for name in names))
        self.assertEqual(broken.state, "failed")
        self.assertTrue(broken.error)
        with self.assertRaises(UserError):
            broken.action_download()
        self.assertEqual(only_83.action_download()["type"], "ir.actions.act_url")

    def test_only_managers_ask_for_packs(self):
        with self.assertRaises(AccessError):
            self.env["tk.iso.evidence.pack.wizard"].with_user(self.iso_users["user"]).create({
                "company_standard_id": self.company_standard.id})

    def test_job_stopped_by_the_server_is_reported_not_restarted(self):
        job = self.pack_job()
        job.state = "running"   # what a job looks like after the server stopped the cron (time limit)
        self.env["tk.iso.job"].with_context(cron_id=self.env.ref("tk_iso_compliance.ir_cron_tk_iso_jobs").id)._cron_run()
        self.assertEqual(job.state, "failed")
        self.assertIn("longer than the server allows", job.error)
        self.assertFalse(job.attachment_id)


@tagged("post_install", "-at_install")
class TestEvidenceShare(EvidenceCommon):

    def share(self, **vals):
        wizard = self.env["tk.iso.evidence.share.wizard"].with_user(self.manager).create({
            "company_standard_id": self.company_standard.id, "email": "auditor@cert-body.example.com",
            "with_pack": False, **vals})
        wizard.action_share()
        return wizard.share_id, wizard.url.rsplit("/", 1)[1]

    def test_link_is_shown_once_and_stored_as_a_hash(self):
        share, token = self.share()
        self.assertEqual((share.status, share.company_id), ("active", self.company))
        self.assertEqual(share.sudo().token_hash, sha256_hex(token))
        with self.assertRaises(AccessError):
            share.with_user(self.manager).read(["token_hash"])
        mail = self.env["mail.mail"].search([("email_to", "=", "auditor@cert-body.example.com")])
        self.assertIn(token, str(mail.body_html))
        Share = self.env["tk.iso.evidence.share"]
        self.assertEqual(Share._tk_iso_find(token), share)
        self.assertFalse(Share._tk_iso_find(token[:-1] + ("A" if token[-1] != "A" else "B")))
        self.assertFalse(Share._tk_iso_find("short"))
        # a new link replaces the old one
        new_token = share._tk_iso_issue_token()
        self.assertFalse(Share._tk_iso_find(token))
        self.assertEqual(Share._tk_iso_find(new_token), share)
        share.action_revoke()
        self.assertEqual(share.status, "revoked")
        self.assertFalse(Share._tk_iso_find(new_token))

    def test_expiry_scope_and_logged_views(self):
        share, token = self.share(days=1)
        with self.assertRaises(UserError):
            self.share(days=91)
        self.assertTrue(share._tk_iso_in_scope(self.nc._name, self.nc.id))
        other = self.env["tk.iso.nonconformity"].create({"title": "Not linked", "company_id": self.company.id})
        self.assertFalse(share._tk_iso_in_scope(other._name, other.id))
        share._tk_iso_log_view("index", "203.0.113.7")
        view = self.trail(share, "share_view")
        self.assertEqual((view.actor_kind, json.loads(view.payload)["ip"]), ("share", "203.0.113.7"))
        self.assertEqual(share.view_count, 1)
        share.sudo().expires_at = fields.Datetime.now() - timedelta(minutes=1)
        self.assertEqual(share.status, "expired")
        self.assertFalse(self.env["tk.iso.evidence.share"]._tk_iso_find(token))

    def test_share_with_a_pack(self):
        share, _token = self.share(with_pack=True)
        self.assertEqual(share.job_id.state, "queued")


@tagged("post_install", "-at_install")
class TestDisposal(IsoCommon):
    """Nonconformities past a one-year retention, disposed of after two administrators other than the requester sign."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.requester = cls.iso_users["admin"]
        cls.approvers = [new_test_user(cls.env, login=f"iso_admin_{number}", groups=ISO_ADMIN,
                                       company_id=cls.company.id, company_ids=[Command.set(cls.company.ids)])
                         for number in (2, 3)]
        NC = cls.env["tk.iso.nonconformity"]
        cls.rule = cls.env["tk.iso.retention.rule"].create({
            "name": "Nonconformities", "company_id": cls.company.id, "model_id": cls.env["ir.model"]._get_id(NC._name),
            "date_field_id": cls.env["ir.model.fields"]._get(NC._name, "detected_on").id, "years": 1})
        old = fields.Date.today() - relativedelta(years=2)
        cls.old_ncs = NC.create([{"title": f"Old {number}", "company_id": cls.company.id, "detected_on": old}
                                 for number in range(2)])
        cls.recent = NC.create({"title": "Recent", "company_id": cls.company.id})

    def request(self, action=None):
        result = self.rule.with_user(self.requester).action_request_disposal()
        request = self.env["tk.iso.disposal.request"].browse(result["res_id"]).with_user(self.requester)
        self.assertEqual(request.requested_by_id, self.requester)
        if action:
            request.action = action
        request.action_submit()
        return request

    def approve(self, request, user):
        self.sign(request.with_user(user).action_approve(), user)

    def test_two_other_administrators_approve(self):
        request = self.request()
        self.assertEqual((request.state, request.action, request.record_count), ("approval", "archive", 2))
        with self.assertRaises(UserError):
            self.approve(request, self.requester)                 # not their own request
        with self.assertRaises(UserError):
            self.approve(request, self.iso_users["manager"])      # administrators only
        self.approve(request, self.approvers[0])
        with self.assertRaises(UserError):
            self.approve(request, self.approvers[0])              # once each
        self.assertEqual(request.state, "approval")
        self.approve(request, self.approvers[1])
        self.assertEqual(request.state, "approved")
        self.assertEqual(request.approver_ids, self.approvers[0] | self.approvers[1])
        request.with_user(self.iso_users["manager"]).action_execute()
        self.assertEqual(request.state, "done")
        self.assertFalse(any(self.old_ncs.with_context(active_test=False).mapped("active")))
        self.assertTrue(self.recent.active)
        maintenance = self.trail(request, "maintenance")
        self.assertEqual(sorted(json.loads(maintenance.payload)["ids"]), sorted(self.old_ncs.ids))

    def test_deletion_leaves_a_tombstone_and_legal_hold_stops_it(self):
        self.old_ncs[0]._iso_move("cancelled")                    # locked records go too
        request = self.request("delete")
        self.approve(request, self.approvers[0])
        self.approve(request, self.approvers[1])
        self.rule.legal_hold = True
        with self.assertRaises(ValidationError):
            request.action_execute()
        self.rule.legal_hold = False
        ids = self.old_ncs.ids
        request.action_execute()
        self.assertFalse(self.env["tk.iso.nonconformity"].with_context(active_test=False).browse(ids).exists())
        tombstones = self.env["tk.iso.audit.log"].sudo().search([("res_model", "=", "tk.iso.nonconformity"),
                                                                 ("res_id", "in", ids), ("event", "=", "unlink")])
        self.assertEqual(len(tombstones), 2)
        self.assertIn("Old 0", tombstones[0].payload + tombstones[1].payload)

    def test_guards(self):
        self.rule.legal_hold = True
        with self.assertRaises(UserError):
            self.rule.with_user(self.iso_users["manager"]).action_request_disposal()
        self.rule.legal_hold = False
        with self.assertRaises(ValidationError):
            self.env["tk.iso.retention.rule"].create({
                "name": "Trail", "company_id": self.company.id, "model_id": self.env["ir.model"]._get_id(
                    "tk.iso.audit.log"),
                "date_field_id": self.env["ir.model.fields"]._get("tk.iso.audit.log", "at").id, "years": 1})
        request = self.request()
        with self.assertRaises(UserError):
            request.action_execute()                              # not approved
        self.approve(request, self.approvers[0])
        with self.assertRaises(UserError):
            request.record_ids_json = json.dumps(self.recent.ids)   # approvals are given on what was submitted
        request.action_back_to_draft()
        self.assertFalse(request.approver_ids, "a changed request needs new approvals")
        request.reason = "Two old nonconformities, nothing pending."
        self.assertEqual(request.record_count, 2)


@tagged("post_install", "-at_install")
class TestSignedSettingsChange(IsoCommon):

    def settings(self):
        return self.env["res.config.settings"].with_company(self.company).create({})

    def test_weakening_waits_for_an_administrator_signature(self):
        meanings = self.company.tk_iso_signature_meaning_ids
        approved = meanings.filtered(lambda meaning: meaning.code == "approved")
        settings = self.settings()
        self.assertEqual(settings.tk_iso_signature_meaning_ids, meanings)
        settings.tk_iso_signature_meaning_ids = [Command.unlink(approved.id)]
        settings.tk_iso_lockout_attempts = max(1, self.company.tk_iso_lockout_attempts - 1)     # stricter
        action = settings.execute()
        self.assertEqual(action["res_model"], "tk.iso.sign.wizard")
        change = settings.tk_iso_pending_change_id
        self.assertEqual(change.state, "pending")
        self.assertIn("Signature Required For", change.description)
        self.assertIn(approved, self.company.tk_iso_signature_meaning_ids, "not applied before the signature")
        self.assertEqual(self.company.tk_iso_lockout_attempts, settings.tk_iso_lockout_attempts,
                         "a stricter value applies at once")
        with self.assertRaises(UserError):
            self.sign(action, self.iso_users["manager"])          # ISO administrators only
        self.sign(action, self.iso_users["admin"])
        self.assertEqual(change.state, "applied")
        self.assertNotIn(approved, self.company.tk_iso_signature_meaning_ids)
        settings_trail = self.trail(self.company, "settings")
        self.assertTrue(settings_trail)
        self.assertTrue(change.is_locked)

    def test_direct_writes_cannot_weaken(self):
        with self.assertRaises(UserError):
            self.company.tk_iso_audit_profile = "minimal"
        with self.assertRaises(UserError):
            self.company.write({"tk_iso_lockout_minutes": 1})
        self.company.tk_iso_audit_profile = "regulated"           # stricter: fine
        self.assertEqual(self.company.tk_iso_audit_profile, "regulated")


@tagged("post_install", "-at_install")
class TestDocumentImport(IsoCommon):

    def zip_file(self, files):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        return base64.b64encode(buffer.getvalue()).decode()

    def test_import(self):
        self.env["tk.iso.process"].create({"code": "WLD", "name": "Welding", "company_id": self.company.id})
        controller = self.iso_users["doc_controller"]
        Wizard = self.env["tk.iso.document.import.wizard"].with_user(controller).with_company(self.company)
        mapping = ("file,title,type,process\n"
                   "docs/weld.pdf,Welding procedure,QP,WLD\n"
                   "docs/missing.pdf,Missing file,QP,\n"
                   "docs/form.pdf,Inspection form,NOPE,\n")
        wizard = Wizard.create({"zip_file": self.zip_file({"docs/documents.csv": mapping, "docs/weld.pdf": b"%PDF-1.4 weld",
                                                           "docs/form.pdf": b"%PDF-1.4 form"})})
        wizard.action_import()
        self.assertEqual(wizard.created_count, 1)
        self.assertIn("Line 3", wizard.result)
        self.assertIn("Line 4", wizard.result)
        document = self.env["tk.iso.document"].search([("company_id", "=", self.company.id),
                                                       ("title", "=", "Welding procedure")])
        self.assertEqual((document.type_id.prefix, document.process_id.code), ("QP", "WLD"))
        version = document.version_ids
        self.assertEqual((len(version), version.state, version.file_name), (1, "draft", "weld.pdf"))
        with self.assertRaises(UserError):
            Wizard.create({"zip_file": base64.b64encode(b"not a zip").decode()}).action_import()
        with self.assertRaises(UserError):
            Wizard.create({"zip_file": self.zip_file({"weld.pdf": b"%PDF"})}).action_import()
        with self.assertRaises(AccessError):
            self.env["tk.iso.document.import.wizard"].with_user(self.iso_users["user"]).create(
                {"zip_file": self.zip_file({"weld.pdf": b"%PDF"})})
