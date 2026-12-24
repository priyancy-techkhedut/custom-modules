# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.fields import Command
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger

from .common import IsoSetupMixin, IsoStandardsMixin

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
PDF = b"%PDF-1.4\n%test certificate\n"


class PortalCommon(IsoSetupMixin, HttpCase):
    """Two customers and a supplier of the test company, each with a portal user (password = login)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_setup()
        Partner = cls.env["res.partner"]
        cls.customer_a = Partner.create({"name": "Machine Builder AG", "is_company": True,
                                         "email": "buyer@machines.example.com"})
        cls.customer_b = Partner.create({"name": "Other Customer Ltd", "is_company": True,
                                         "email": "buyer@other.example.com"})
        cls.supplier = Partner.create({"name": "Castings Ltd", "is_company": True,
                                       "email": "quality@castings.example.com"})
        cls.portal_a = cls._portal_user("iso_portal_a", cls.customer_a)
        cls.portal_b = cls._portal_user("iso_portal_b", cls.customer_b)
        cls.portal_supplier = cls._portal_user("iso_portal_supplier", cls.supplier)
        cls.Complaint = cls.env["tk.iso.complaint"]

    @classmethod
    def _portal_user(cls, login, company_partner):
        user = new_test_user(cls.env, login=login, groups="base.group_portal", email=f"{login}@example.com",
                             company_id=cls.company.id, company_ids=[Command.set(cls.company.ids)])
        user.partner_id.parent_id = company_partner
        return user

    def complaint(self, partner, **vals):
        return self.Complaint.create({"subject": "Scratched frames", "description": "6 of 20 frames scratched",
                                      "partner_id": partner.id, "company_id": self.company.id, **vals})

    def post(self, url, data, files=None):
        return self.url_open(url, data={**data, "csrf_token": self.csrf_token()}, files=files)


@tagged("post_install", "-at_install")
class TestPortalAccess(PortalCommon):

    def test_portal_rows_are_read_only_and_own(self):
        # F5: whatever a portal user sends through JSON-RPC reaches the ORM as these calls do
        mine = self.complaint(self.customer_a)
        theirs = self.complaint(self.customer_b)
        as_a = self.Complaint.with_user(self.portal_a)
        self.assertEqual(as_a.search([]), mine)
        self.assertEqual(mine.with_user(self.portal_a).subject, "Scratched frames")
        with self.assertRaises(AccessError):
            mine.with_user(self.portal_a).write({"subject": "Changed by the customer"})
        with self.assertRaises(AccessError):
            as_a.create({"subject": "Direct", "description": "x", "partner_id": self.customer_a.id,
                         "company_id": self.company.id})
        with self.assertRaises(AccessError):
            theirs.with_user(self.portal_a).read(["subject"])
        with self.assertRaises(AccessError):
            mine.with_user(self.portal_a).unlink()
        for model in ("tk.iso.scar", "tk.iso.supplier.certificate", "tk.iso.supplier.evaluation"):
            with self.assertRaises(AccessError):
                self.env[model].with_user(self.portal_supplier).create({})
        # and the real RPC endpoint says the same
        self.authenticate("iso_portal_a", "iso_portal_a")
        with mute_logger("odoo.http"):
            response = self.url_open("/web/dataset/call_kw/tk.iso.complaint/write", json=self.build_rpc_payload({
                "model": "tk.iso.complaint", "method": "write", "args": [mine.ids, {"subject": "Via RPC"}],
                "kwargs": {}}))
        self.assertEqual(response.json()["error"]["data"]["name"], "odoo.exceptions.AccessError")
        self.assertEqual(mine.subject, "Scratched frames")

    def test_lists_show_own_records(self):
        mine = self.complaint(self.customer_a)
        theirs = self.complaint(self.customer_b, subject="Their complaint")
        self.authenticate("iso_portal_a", "iso_portal_a")
        page = self.url_open("/my/iso/complaints").text
        self.assertIn(mine.name, page)
        self.assertNotIn(theirs.name, page)
        response = self.url_open(f"/my/iso/complaints/{theirs.id}", allow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.headers["Location"].endswith("/my"))
        self.assertIn(mine.name, self.url_open(mine.access_url).text)


@tagged("post_install", "-at_install")
class TestPortalComplaints(PortalCommon):

    def test_customer_files_a_complaint(self):
        self.authenticate("iso_portal_a", "iso_portal_a")
        response = self.post("/my/iso/complaints/new", {
            "subject": "Wrong colour", "description": "RAL 5010 instead of RAL 5015", "order_ref": "SO042",
            # not on the form: ignored
            "state": "closed", "partner_id": self.customer_b.id, "justified": "1",
        }, files={"attachments": ("photo.png", PNG, "image/png")})
        self.assertEqual(response.status_code, 200)
        complaint = self.Complaint.search([("subject", "=", "Wrong colour")])
        self.assertEqual((complaint.partner_id, complaint.channel, complaint.state, complaint.company_id,
                          complaint.order_ref, complaint.justified),
                         (self.customer_a, "portal", "new", self.company, "SO042", False))
        self.assertEqual(self.env["ir.attachment"].search([("res_model", "=", complaint._name),
                                                           ("res_id", "=", complaint.id)]).mapped("name"),
                         ["photo.png"])
        self.assertEqual(self.trail(complaint, "create").actor_kind, "portal")
        self.assertIn(complaint.activity_ids.user_id, self.company._tk_iso_concern_managers())
        self.assertIn(complaint.name, response.text)

    def test_unsafe_files_are_refused(self):
        self.authenticate("iso_portal_a", "iso_portal_a")
        for name, content, mimetype in (("tool.exe", b"MZ", "application/octet-stream"),
                                        ("page.html", b"<script>alert(1)</script>", "text/html"),
                                        ("image.svg", b"<svg/>", "image/svg+xml")):
            response = self.post("/my/iso/complaints/new", {"subject": f"With {name}", "description": "x"},
                                 files={"attachments": (name, content, mimetype)})
            self.assertIn("this type of file is not accepted", response.text)
            self.assertFalse(self.Complaint.search([("subject", "=", f"With {name}")]))
        response = self.post("/my/iso/complaints/new", {"subject": "", "description": "x"})
        self.assertIn("Give your complaint a subject", response.text)

    def respond(self, complaint):
        complaint.action_acknowledge()
        complaint.response = "<p>We changed the packaging.</p>"
        complaint.action_respond()

    def test_customer_reacts_to_the_answer(self):
        owner = self.iso_users["user"]
        complaint = self.complaint(self.customer_a, owner_id=owner.id)
        self.respond(complaint)
        self.assertEqual(complaint.state, "responded")
        # another customer cannot react
        self.authenticate("iso_portal_b", "iso_portal_b")
        with mute_logger("odoo.http"):
            response = self.post(f"/my/iso/complaints/{complaint.id}/reaction", {"reaction": "accepted"})
        self.assertEqual(response.status_code, 404)
        self.authenticate("iso_portal_a", "iso_portal_a")
        self.post(f"/my/iso/complaints/{complaint.id}/reaction", {
            "reaction": "not_accepted", "rating": "2", "comment": "Still scratched <b>again</b>"})
        self.assertEqual((complaint.state, complaint.customer_reaction, complaint.rating),
                         ("investigating", "not_accepted", "2"))
        comment = complaint.message_ids.filtered(lambda message: "Still scratched" in str(message.body))
        self.assertEqual(comment.author_id, self.portal_a.partner_id)
        self.assertNotIn("<b>", str(comment.body), "the customer's text is escaped")
        transition = self.trail(complaint, "transition")[-1]
        self.assertEqual((transition.actor_kind, json.loads(transition.payload)["to"]), ("portal", "investigating"))
        self.assertEqual(complaint.activity_ids.user_id, owner)

    def test_reaction_is_kept_when_nobody_owns_the_complaint(self):
        complaint = self.complaint(self.customer_a)
        self.respond(complaint)
        self.authenticate("iso_portal_a", "iso_portal_a")
        response = self.post(f"/my/iso/complaints/{complaint.id}/reaction", {"reaction": "not_accepted"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual((complaint.state, complaint.customer_reaction), ("responded", "not_accepted"))
        self.assertIn(complaint.activity_ids.user_id, self.company._tk_iso_concern_managers())


@tagged("post_install", "-at_install")
class TestPortalSuppliers(PortalCommon):

    def sent_scar(self):
        nc = self.env["tk.iso.nonconformity"].create({"title": "Porous castings", "company_id": self.company.id,
                                                      "source": "supplier", "partner_id": self.supplier.id})
        scar = self.env["tk.iso.scar"].browse(nc.action_new_scar()["res_id"])
        scar.action_send()
        return scar

    def test_supplier_answers_a_corrective_action_request(self):
        scar = self.sent_scar()
        problem = scar.problem
        self.authenticate("iso_portal_a", "iso_portal_a")
        response = self.url_open(f"/my/iso/scars/{scar.id}", allow_redirects=False)
        self.assertEqual(response.status_code, 303, "a customer never sees a supplier's request")
        self.authenticate("iso_portal_supplier", "iso_portal_supplier")
        self.assertIn(scar.name, self.url_open("/my/iso/scars").text)
        self.post(f"/my/iso/scars/{scar.id}", {
            "supplier_containment": "Stock sorted, 40 parts quarantined.",
            "supplier_root_cause": "Mould temperature drifted.",
            "supplier_actions": "Temperature alarm added to the mould.",
            "problem": "Rewritten by the supplier",
        }, files={"attachments": ("8d.pdf", PDF, "application/pdf")})
        self.assertEqual(scar.state, "responded")
        self.assertEqual((scar.supplier_root_cause, scar.problem), ("Mould temperature drifted.", problem))
        self.assertTrue(self.env["ir.attachment"].search([("res_model", "=", scar._name), ("res_id", "=", scar.id),
                                                          ("name", "=", "8d.pdf")]))
        # answered once: a second post changes nothing
        self.post(f"/my/iso/scars/{scar.id}", {"supplier_containment": "Changed", "supplier_root_cause": "x",
                                               "supplier_actions": "x"})
        self.assertEqual(scar.supplier_containment, "Stock sorted, 40 parts quarantined.")

    def test_supplier_uploads_a_certificate(self):
        auditor = self.iso_users["auditor"]
        approval = self.env["tk.iso.supplier.approval"].with_user(auditor).create({
            "partner_id": self.supplier.id, "company_id": self.company.id})
        expiry = fields.Date.today() + timedelta(days=365)
        # a customer has no supplier approval: nothing to upload against
        self.authenticate("iso_portal_a", "iso_portal_a")
        self.post("/my/iso/certificates", {"name": "ISO 9001", "expires_on": str(expiry)},
                  files={"file": ("cert.pdf", PDF, "application/pdf")})
        self.assertFalse(approval.certificate_ids)
        self.authenticate("iso_portal_supplier", "iso_portal_supplier")
        response = self.post("/my/iso/certificates", {"name": "ISO 9001", "number": "Q-123", "issuer": "Cert Body",
                                                      "expires_on": str(expiry), "approval_id": str(approval.id)},
                             files={"file": ("cert.pdf", PDF, "application/pdf")})
        self.assertEqual(response.status_code, 200)
        certificate = approval.certificate_ids
        self.assertEqual((certificate.name, certificate.expires_on, certificate.verified,
                          certificate.submitted_on_portal, certificate.file_name),
                         ("ISO 9001", expiry, False, True, "cert.pdf"))
        self.assertEqual(certificate.file.content, PDF)
        self.assertEqual(certificate.activity_ids.user_id, auditor)
        self.assertIn("ISO 9001", response.text)
        certificate.with_user(auditor).action_verify()
        self.assertTrue(certificate.verified)
        self.assertFalse(certificate.activity_ids)


@tagged("post_install", "-at_install")
class TestEvidenceShareLinks(IsoSetupMixin, IsoStandardsMixin, HttpCase):
    """An external auditor reads the evidence through the share link, without an account."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_setup()
        cls._iso_standards_setup()

    def setUp(self):
        super().setUp()
        self.company_standard = self.make_company_standard()
        NC = self.env["tk.iso.nonconformity"]
        self.nc = NC.create({"title": "Weld crack", "company_id": self.company.id,
                             "clause_ids": [Command.set(self.old["8.3"].ids)]})
        self.unlinked = NC.create({"title": "Not shared", "company_id": self.company.id})
        wizard = self.env["tk.iso.evidence.share.wizard"].with_user(self.iso_users["manager"]).create({
            "company_standard_id": self.company_standard.id, "email": "auditor@cert-body.example.com",
            "with_pack": True})
        wizard.action_share()
        self.share = wizard.share_id
        self.token = wizard.url.rsplit("/", 1)[1]

    def get(self, path):
        with mute_logger("odoo.http", "werkzeug"):
            return self.url_open(f"/iso/evidence/{self.token}{path}")

    def test_auditor_reads_only_what_is_shared(self):
        page = self.get("")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Evidence:", page.text)
        self.assertIn(self.nc.name, page.text)
        self.assertNotIn(self.unlinked.name, page.text)
        record = self.get(f"/record/tk.iso.nonconformity/{self.nc.id}")
        self.assertEqual(record.status_code, 200)
        self.assertIn(self.nc.name, record.text)
        self.assertEqual(self.get(f"/record/tk.iso.nonconformity/{self.unlinked.id}").status_code, 404)
        self.assertEqual(self.get(f"/record/res.users/{self.iso_users['admin'].id}").status_code, 404)
        self.assertEqual(self.get("/pack").status_code, 404, "the pack is not ready yet")
        self.env["tk.iso.job"]._cron_run()
        pack = self.get("/pack")
        self.assertEqual((pack.status_code, pack.headers["Content-Type"]), (200, "application/zip"))
        self.assertTrue(pack.content.startswith(b"PK"))
        # every view is in the trail, with the visitor's address
        views = self.env["tk.iso.audit.log"].sudo().search([("res_model", "=", self.share._name),
                                                            ("res_id", "=", self.share.id),
                                                            ("event", "=", "share_view")], order="id")
        self.assertEqual([json.loads(view.payload)["what"] for view in views],
                         ["index", f"tk.iso.nonconformity,{self.nc.id}", "pack"])
        self.assertTrue(all(json.loads(view.payload)["ip"] for view in views))
        self.assertEqual(self.share.view_count, 3)

    def test_wrong_expired_and_revoked_links(self):
        with mute_logger("odoo.http", "werkzeug"):
            self.assertEqual(self.url_open("/iso/evidence/not-a-valid-token-at-all-0000").status_code, 404)
        self.share.sudo().expires_at = fields.Datetime.now() - timedelta(minutes=1)
        self.assertEqual(self.get("").status_code, 404)
        self.share.sudo().expires_at = fields.Datetime.now() + timedelta(days=1)
        self.assertEqual(self.get("").status_code, 200)
        self.share.with_user(self.iso_users["manager"]).action_revoke()
        self.assertEqual(self.get("").status_code, 404)
        self.assertEqual(self.share.view_count, 1, "refused views are not served")
