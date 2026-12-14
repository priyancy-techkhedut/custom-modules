# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged

from ..tools.permits import iso_permit
from .common import IsoCommon


class DocumentCommon(IsoCommon):
    """Documents of the test company, written by the document controller and reviewed by the process owner."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.types = {doc_type.prefix: doc_type for doc_type in cls.env["tk.iso.document.type"].search(
            [("company_id", "=", cls.company.id)])}
        cls.controller = cls.iso_users["doc_controller"]
        cls.reviewer = cls.iso_users["process_owner"]
        cls.manager = cls.iso_users["manager"]
        cls.purchasing = cls.env["tk.iso.process"].create({"code": "PUR", "name": "Purchasing",
                                                           "company_id": cls.company.id})

    def make_document(self, prefix="QP", author=None, **vals):
        return self.env["tk.iso.document"].with_user(author or self.controller).create({
            "title": "Purchasing procedure", "type_id": self.types[prefix].id, "process_id": self.purchasing.id,
            **vals})

    def make_version(self, document, author=None, **vals):
        return self.env["tk.iso.document.version"].with_user(author or self.controller).create({
            "document_id": document.id, "body": "<p>Buy from approved suppliers only.</p>",
            "reviewer_id": self.reviewer.id, **vals})

    def review(self, version, reviewer=None):
        """Submit to review as the author, pass the review as the reviewer (signed)."""
        reviewer = reviewer or version.reviewer_id
        version.with_user(version.author_id).action_submit_review()
        self.sign(version.with_user(reviewer).action_review_ok(), reviewer, "Content checked")
        self.assertEqual(version.state, "approval")

    def approve(self, version, *approvers):
        for approver in approvers or (self.manager,):
            self.sign(version.with_user(approver).action_approve(), approver, "Approved for use")

    def publish(self, document, **vals):
        version = self.make_version(document, **vals)
        self.review(version)
        self.approve(version)
        return version


@tagged("post_install", "-at_install")
class TestDocumentControl(DocumentCommon):

    def test_company_defaults_and_numbering(self):
        self.assertEqual(set(self.types), {"QM", "QP", "WI", "F", "POL", "EXT"})
        self.assertTrue(self.types["EXT"].external)
        self.assertFalse(self.types["EXT"].approval_route_id)
        self.assertEqual(self.types["QP"].approval_route_id.step_ids.group_id,
                         self.env.ref("tk_iso_compliance.group_iso_manager"))
        first, second = self.make_document(), self.make_document()
        without_process = self.make_document(process_id=False)
        instruction = self.make_document("WI")
        self.assertEqual([first.code, second.code, without_process.code, instruction.code],
                         ["QP-PUR-001", "QP-PUR-002", "QP-003", "WI-PUR-001"])
        self.assertEqual(first.state, "draft")
        with self.assertRaises(ValidationError):
            self.types["QP"].review_months = -1

    def test_full_lifecycle(self):
        document = self.make_document(audience_user_ids=[Command.set(self.iso_users["user"].ids)])
        version = self.make_version(document)
        self.assertEqual((version.revision, version.state, version.author_id), (1, "draft", self.controller))
        self.assertTrue(version.checksum)
        self.review(version)
        self.assertEqual(len(version.approval_ids), 1)
        self.assertTrue(version.with_user(self.manager).can_approve)
        self.assertFalse(version.with_user(self.controller).can_approve)
        self.approve(version)
        # effective at once: its effective date (today) has come
        self.assertEqual(version.state, "effective")
        self.assertEqual((document.state, document.effective_version_id, document.revision_label),
                         ("effective", version, "Rev. 1"))
        self.assertEqual(document.review_on, self.company._tk_iso_today() + relativedelta(months=24))
        signatures = self.env["tk.iso.signature"].search([("res_model", "=", version._name),
                                                          ("res_id", "=", version.id)])
        self.assertEqual(sorted(signatures.meaning_id.mapped("code")), ["approved", "reviewed"])
        self.assertEqual(version.approval_ids.signature_ids, signatures.filtered(
            lambda signature: signature.meaning_id.code == "approved"))
        self.assertEqual(version.signature_status, "valid")
        # locked once approved
        with self.assertRaises(UserError):
            version.with_user(self.controller).body = "<p>Quietly changed</p>"

        # revision 2 copies the content, needs a summary of the change, supersedes revision 1
        document.with_user(self.controller).action_new_version()
        with self.assertRaises(UserError):
            document.with_user(self.controller).action_new_version()       # one version in progress at a time
        second = document.current_version_id
        self.assertEqual((second.revision, second.body), (2, version.body))
        second.with_user(self.controller).write({"body": "<p>Buy from approved suppliers; two quotes above 5000.</p>",
                                                 "reviewer_id": self.reviewer.id})
        with self.assertRaises(ValidationError):
            second.with_user(self.controller).action_submit_review()
        second.with_user(self.controller).change_summary = "Two quotes above 5000"
        self.review(second)
        self.approve(second)
        self.assertEqual((version.state, second.state), ("superseded", "effective"))
        self.assertFalse(version.ack_ids, "pending confirmations of a replaced version are dropped")
        self.assertEqual(second.ack_ids.user_id, self.iso_users["user"])
        self.assertEqual((document.effective_version_id, document.revision_label), (second, "Rev. 2"))
        transitions = self.trail(version, "transition")
        self.assertEqual(json.loads(transitions[-1].payload)["to"], "superseded")

    def test_review_rules(self):
        document = self.make_document()
        version = self.make_version(document, reviewer_id=self.controller.id)
        with self.assertRaises(ValidationError):
            version.with_user(self.controller).action_submit_review()       # the author reviews their own work
        version.with_user(self.controller).write({"reviewer_id": self.reviewer.id, "body": False})
        with self.assertRaises(ValidationError):
            version.with_user(self.controller).action_submit_review()       # nothing to review
        version.with_user(self.controller).body = "<p>Content</p>"
        version.with_user(self.controller).action_submit_review()
        other = self.iso_users["auditor"]
        with self.assertRaises(ValidationError):
            self.sign(version.with_user(other).action_review_ok(), other)   # only the named reviewer
        self.assertEqual(version.state, "review")
        version.with_user(self.reviewer).action_back_to_draft()
        self.assertEqual(version.state, "draft")

    def test_author_never_approves(self):
        author = self.iso_users["admin"]                 # a manager too, so a member of the approving group
        document = self.make_document(author=author)
        version = self.make_version(document, author=author)
        self.review(version)
        self.assertFalse(version.with_user(author).can_approve)
        with self.assertRaises(UserError):
            version.with_user(author).action_approve()
        self.approve(version, self.manager)
        self.assertEqual(version.state, "effective")

    def test_sequential_route_with_quorum_and_delegation(self):
        owner, user, admin = self.reviewer, self.iso_users["user"], self.iso_users["admin"]
        route = self.env["tk.iso.approval.route"].with_user(self.controller).create({
            "name": "Process owner, then two managers", "mode": "sequential",
            "step_ids": [Command.create({"name": "Process owner", "sequence": 10, "user_id": owner.id}),
                         Command.create({"name": "Two managers", "sequence": 20, "quorum": 2,
                                         "group_id": self.env.ref("tk_iso_compliance.group_iso_manager").id})],
        })
        self.types["WI"].with_user(self.controller).approval_route_id = route
        version = self.make_version(self.make_document("WI"), reviewer_id=self.iso_users["auditor"].id)
        self.review(version)
        first, second = version.approval_ids.sorted("sequence")
        self.assertEqual((first.is_active, second.is_active), (True, False))
        with self.assertRaises(UserError):
            version.with_user(self.manager).action_approve()             # the second step waits for the first
        with self.assertRaises(UserError):
            version.with_user(user).action_approve()                     # not an approver (yet)
        self.env["tk.iso.delegation"].with_user(owner).create({
            "delegate_id": user.id, "date_to": fields.Date.today() + timedelta(days=7), "note": "Holiday"})
        self.approve(version, user)                                      # approves in the owner's place
        self.assertEqual((first.state, first.approved_by_ids), ("approved", user))
        self.approve(version, self.manager)
        self.assertEqual((second.state, version.state), ("pending", "approval"))     # 1 of 2
        with self.assertRaises(UserError):
            version.with_user(self.manager).action_approve()             # the same person cannot count twice
        self.approve(version, admin)
        self.assertEqual(second.approved_by_ids, self.manager | admin)
        self.assertEqual(len(second.signature_ids), 2)
        self.assertEqual(version.state, "effective")

    def test_parallel_route(self):
        auditor = self.iso_users["auditor"]
        route = self.env["tk.iso.approval.route"].with_user(self.controller).create({
            "name": "Quality and production", "mode": "parallel",
            "step_ids": [Command.create({"name": "Quality", "user_id": auditor.id}),
                         Command.create({"name": "Production", "user_id": self.manager.id})],
        })
        self.types["F"].with_user(self.controller).approval_route_id = route
        version = self.make_version(self.make_document("F"))
        self.review(version)
        self.assertTrue(all(version.approval_ids.mapped("is_active")))
        self.approve(version, self.manager)
        self.assertEqual(version.state, "approval")
        self.approve(version, auditor)
        self.assertEqual(version.state, "effective")

    def test_sent_back_from_approval(self):
        version = self.make_version(self.make_document())
        self.review(version)
        version.with_user(self.manager).action_back_to_draft()
        self.assertFalse(version.can_approve)
        self.review(version)
        self.assertEqual(sorted(version.approval_ids.mapped("state")), ["cancelled", "pending"])
        self.approve(version)
        self.assertEqual(version.state, "effective")

    def test_change_request_required(self):
        self.types["QP"].requires_change_request = True
        version = self.make_version(self.make_document())
        version.with_user(self.controller).action_submit_review()
        with self.assertRaises(ValidationError):
            self.sign(version.with_user(self.reviewer).action_review_ok(), self.reviewer)
        change = self.env["tk.iso.change.request"].create({
            "title": "Two quotes above 5000", "company_id": self.company.id,
            "description": "Purchases above 5000 need two quotes.", "reason": "Audit finding"})
        change._iso_move("assessing")
        change.impact_ids.write({"assessed": True, "assessment": "Procedure QP-PUR changes."})
        change._iso_move("approval")
        version.with_user(self.controller).change_request_id = change
        with self.assertRaises(ValidationError):
            self.sign(version.with_user(self.reviewer).action_review_ok(), self.reviewer)   # not approved yet
        with iso_permit(("signed", "approved"), change):
            change._iso_move("implementing")
        self.sign(version.with_user(self.reviewer).action_review_ok(), self.reviewer)
        self.assertEqual(version.state, "approval")

    def test_effective_date_follows_the_company_time_zone(self):
        """Kiribati (UTC+14) is always at least a day ahead of American Samoa (UTC-11)."""
        ahead = datetime.now(ZoneInfo("Pacific/Kiritimati")).date()
        self.company.tz = "Pacific/Pago_Pago"
        version = self.publish(self.make_document(), effective_on=ahead)
        self.assertEqual(version.state, "approved")
        self.assertNotIn(version, self.env["tk.iso.document.version"]._cron_effective_versions())
        with self.assertRaises(ValidationError):
            version._iso_move("effective")
        self.company.tz = "Pacific/Kiritimati"
        self.assertIn(version, self.env["tk.iso.document.version"]._cron_effective_versions())
        self.assertEqual(version.state, "effective")

    def test_read_confirmations(self):
        user, reader = self.iso_users["user"], self.iso_users["reader"]
        document = self.make_document(audience_user_ids=[Command.set(reader.ids)],
                                      audience_group_ids=[Command.set(self.env.ref(
                                          "tk_iso_compliance.group_iso_auditor").ids)])
        version = self.publish(document)
        auditors = self.env.ref("tk_iso_compliance.group_iso_auditor").all_user_ids.filtered(
            lambda auditor: self.company in auditor.company_ids)
        self.assertEqual(version.ack_ids.user_id, reader | auditors)
        self.assertNotIn(user, version.ack_ids.user_id)
        self.assertTrue(version.with_user(reader).my_ack_pending)
        version.with_user(reader).action_acknowledge()
        self.assertFalse(version.with_user(reader).my_ack_pending)
        with self.assertRaises(UserError):
            version.with_user(reader).action_acknowledge()
        with self.assertRaises(UserError):
            version.with_user(user).action_acknowledge()
        self.assertEqual(version.ack_done_count, 1)
        self.assertEqual(document.ack_rate, round(100 / len(version.ack_ids)))
        # a reader added after the version became effective gets it in My Reading too
        document.audience_user_ids = [Command.link(user.id)]
        self.assertTrue(version.with_user(user).my_ack_pending)
        self.assertEqual(len(version.ack_ids.filtered(lambda ack: ack.user_id == reader)), 1, "no second ack")
        document.audience_user_ids = [Command.unlink(user.id)]
        version.ack_ids.filtered(lambda ack: ack.user_id == user).sudo().unlink()
        # forms need no confirmation
        form = self.publish(self.make_document("F", audience_user_ids=[Command.set(reader.ids)]))
        self.assertFalse(form.ack_ids)

    def test_external_documents(self):
        external = self.make_document("EXT", title="ISO 9001:2015", issuer="ISO", edition_ref="2015-09",
                                      process_id=False)
        self.assertEqual(external.code, "EXT-001")
        version = self.make_version(external, body=False)
        with self.assertRaises(ValidationError):
            version._iso_move("effective")                # nothing registered
        version.file = {"filename": "iso9001.pdf", "content": base64.b64encode(b"%PDF-1.4 standard").decode()}
        version.file_name = "iso9001.pdf"
        version._iso_move("effective")
        self.assertEqual((external.state, external.effective_version_id), ("effective", version))
        internal = self.make_version(self.make_document())
        with self.assertRaises(ValidationError):
            internal._iso_move("effective")               # internal documents are approved first

    def test_obsolete_needs_a_signature(self):
        document = self.make_document()
        version = self.publish(document)
        with self.assertRaises(UserError):
            version._iso_move("obsolete")
        self.sign(version.with_user(self.manager).action_obsolete(), self.manager, "Process discontinued")
        self.assertEqual((version.state, document.state), ("obsolete", "obsolete"))
        self.assertFalse(document.effective_version_id)

    def test_controlled_copies(self):
        document = self.make_document()
        first = self.publish(document)
        copy = self.env["tk.iso.document.distribution"].with_user(self.controller).create({
            "document_id": document.id, "holder": "Welding cell 3", "version_id": first.id})
        self.assertFalse(copy.outdated)
        document.with_user(self.controller).action_new_version()
        second = document.current_version_id
        second.with_user(self.controller).write({"change_summary": "Clarified", "reviewer_id": self.reviewer.id})
        self.review(second)
        self.approve(second)
        self.assertTrue(copy.outdated)
        activity = document.activity_ids.filtered(lambda activity: activity.activity_type_id == self.env.ref(
            "tk_iso_compliance.mail_activity_type_tk_iso_retrieve_copies"))
        self.assertEqual(activity.user_id, document.owner_id)
        copy.with_user(self.controller).retrieved_on = fields.Date.today()
        self.assertFalse(copy.outdated)

    def test_a_reader_named_on_the_route_approves(self):
        """Top management approving the quality manual: named on the route, they read and approve the version."""
        top = self.iso_users["top_management"]
        self.types["QM"].approval_route_id.step_ids.write({"user_id": top.id, "group_id": False})
        document = self.make_document("QM", title="Quality manual")
        version = self.make_version(document)
        self.assertFalse(version.with_user(top).has_access("read"), "a draft is not theirs to read yet")
        self.review(version)
        self.assertTrue(version.with_user(top).has_access("read"))
        self.sign(version.with_user(top).action_approve(), top, "Approved by top management")
        self.assertIn(version.state, ("approved", "effective"))
        self.assertEqual(version.approval_ids.approved_by_ids, top)
        self.assertFalse(self.make_version(document, revision=2).with_user(self.iso_users["reader"]).has_access("read"),
                         "readers who approve nothing still see effective versions only")

    def test_compare_versions(self):
        document = self.make_document()
        first = self.publish(document, body="<p>Buy from approved suppliers only.</p>")
        document.with_user(self.controller).action_new_version()
        second = document.current_version_id
        second.with_user(self.controller).body = "<p>Buy from approved suppliers; two quotes above 5000.</p>"
        action = second.with_user(self.controller).action_compare()
        wizard = self.env[action["res_model"]].with_user(self.controller).with_context(action["context"]).create({})
        self.assertEqual(wizard.old_version_id, first)
        self.assertRegex(str(wizard.diff_html), r"<added>[^<]*two quotes above 5000")
        self.assertRegex(str(wizard.diff_html), r"<removed>[^<]*suppliers only")
        with self.assertRaises(UserError):
            wizard.action_attach_to_change()              # no change request on this version
        change = self.env["tk.iso.change.request"].create({"title": "Quotes", "company_id": self.company.id})
        second.with_user(self.controller).change_request_id = change
        wizard.action_attach_to_change()
        note = str(change.message_ids[0].body)
        self.assertIn("<ins>", note)
        self.assertIn("<del>", note)
        self.assertEqual(change.message_ids[0].author_id, self.controller.partner_id)

    def test_compare_text_files(self):
        external = self.make_document("EXT", process_id=False)
        old = self.make_version(external, body=False, file={
            "filename": "spec.txt", "content": base64.b64encode(b"Thickness 4 mm\nPaint RAL 7016").decode()})
        new = self.make_version(external, revision=2, body=False, file={
            "filename": "spec.txt", "content": base64.b64encode(b"Thickness 5 mm\nPaint RAL 7016").decode()})
        wizard = self.env["tk.iso.document.compare.wizard"].create({"new_version_id": new.id,
                                                                    "old_version_id": old.id})
        html = str(wizard.diff_html)
        self.assertIn("<removed>Thickness 4 mm</removed>", html)
        self.assertIn("<added>Thickness 5 mm</added>", html)
        self.assertIn("<div>Paint RAL 7016</div>", html)
        self.assertNotEqual(old.checksum, new.checksum)

    def test_compare_pdf_files(self):
        from reportlab.pdfgen import canvas

        def pdf(*lines):
            buffer = io.BytesIO()
            page = canvas.Canvas(buffer)
            for number, line in enumerate(lines):
                page.drawString(72, 750 - 20 * number, line)
            page.save()
            return {"filename": "drawing.pdf", "content": base64.b64encode(buffer.getvalue()).decode()}

        external = self.make_document("EXT", process_id=False)
        old = self.make_version(external, body=False, file=pdf("Weld size a5", "Primer RAL 7016"))
        new = self.make_version(external, revision=2, body=False, file=pdf("Weld size a6", "Primer RAL 7016"))
        wizard = self.env["tk.iso.document.compare.wizard"].create({"new_version_id": new.id,
                                                                    "old_version_id": old.id})
        html = str(wizard.diff_html)
        self.assertIn("<removed>Weld size a5</removed>", html)
        self.assertIn("<added>Weld size a6</added>", html)

    def test_access(self):
        reader, user = self.iso_users["reader"], self.iso_users["user"]
        document = self.make_document()
        effective = self.publish(document)
        document.with_user(self.controller).action_new_version()
        draft = document.current_version_id
        Version = self.env["tk.iso.document.version"]
        self.assertEqual(Version.with_user(reader).search([("document_id", "=", document.id)]), effective)
        self.assertEqual(Version.with_user(user).search([("document_id", "=", document.id)]), effective | draft)
        with self.assertRaises(AccessError):
            self.env["tk.iso.document"].with_user(user).create({"title": "Mine", "type_id": self.types["QP"].id})
        own = self.make_document(owner_id=self.reviewer.id)
        self.make_version(own, author=self.reviewer, reviewer_id=self.controller.id)
        with self.assertRaises(AccessError):
            self.make_version(self.make_document(), author=self.reviewer)    # not the owner of that document


@tagged("post_install", "-at_install")
class TestDocumentSettings(DocumentCommon):

    def test_route_steps(self):
        Route = self.env["tk.iso.approval.route"]
        manager_group = self.env.ref("tk_iso_compliance.group_iso_manager")
        with self.assertRaises(ValidationError):
            Route.create({"name": "Both", "company_id": self.company.id, "step_ids": [Command.create(
                {"name": "x", "user_id": self.manager.id, "group_id": manager_group.id})]})
        with self.assertRaises(ValidationError):
            Route.create({"name": "Neither", "company_id": self.company.id, "step_ids": [Command.create({"name": "x"})]})
        with self.assertRaises(ValidationError):
            Route.create({"name": "One person twice", "company_id": self.company.id, "step_ids": [Command.create(
                {"name": "x", "user_id": self.manager.id, "quorum": 2})]})

    def test_delegations(self):
        Delegation = self.env["tk.iso.delegation"].with_user(self.manager)
        today = fields.Date.today()
        with self.assertRaises(ValidationError):
            Delegation.create({"delegate_id": self.manager.id, "date_to": today})
        with self.assertRaises(ValidationError):
            Delegation.create({"delegate_id": self.reviewer.id, "date_from": today, "date_to": today - timedelta(days=1)})
        Delegation.create({"delegate_id": self.reviewer.id, "date_from": today + timedelta(days=3),
                           "date_to": today + timedelta(days=10)})
        self.assertFalse(Delegation._delegators_of(self.reviewer))
        self.assertEqual(Delegation._delegators_of(self.reviewer, today + timedelta(days=5)), self.manager)
        with self.assertRaises(AccessError):
            self.env["tk.iso.delegation"].with_user(self.iso_users["user"]).create({
                "user_id": self.manager.id, "delegate_id": self.iso_users["user"].id, "date_to": today})

    def test_retention_never_deletes(self):
        document = self.make_document()
        old = self.make_version(document, effective_on=fields.Date.today() - relativedelta(years=11))
        self.make_version(document, revision=2)
        Version = self.env["tk.iso.document.version"]
        rule = self.env["tk.iso.retention.rule"].create({
            "name": "Document versions", "company_id": self.company.id,
            "model_id": self.env["ir.model"]._get_id(Version._name),
            "date_field_id": self.env["ir.model.fields"]._get(Version._name, "effective_on").id, "years": 10,
        })
        self.assertEqual(rule.due_count, 1)
        self.env["tk.iso.retention.rule"]._cron_retention_review()
        self.assertEqual(rule.activity_ids.user_id, self.iso_users["admin"])
        self.env["tk.iso.retention.rule"]._cron_retention_review()
        self.assertEqual(len(rule.activity_ids), 1)
        action = rule.action_open_due()
        self.assertEqual(Version.search(action["domain"]), old)
        rule.legal_hold = True
        self.assertEqual(rule.due_count, 0)
        self.assertTrue(old.exists())
        with self.assertRaises(ValidationError):
            rule.years = 0

    def test_communication_plan(self):
        line = self.env["tk.iso.communication"].with_user(self.reviewer).create({
            "subject": "Quality KPIs", "audience": "All staff", "channel": "notice_board", "frequency": "quarterly"})
        self.assertEqual(line.display_name, "Quality KPIs → All staff")
        line.action_done_today()
        today = fields.Date.context_today(line)
        self.assertEqual((line.last_done_on, line.review_on), (today, today + relativedelta(months=3)))
        line.frequency = "as_needed"
        line.action_done_today()
        self.assertFalse(line.review_on)
