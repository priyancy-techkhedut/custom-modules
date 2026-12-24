# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64

from odoo.exceptions import AccessError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.test_documents import DocumentCommon


@tagged("post_install", "-at_install")
class TestDocumentsBridge(DocumentCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tags = {status: cls.env.ref(f"tk_iso_compliance_documents.documents_tag_tk_iso_{status}")
                    for status in ("effective", "superseded", "obsolete")}

    def test_effective_versions_are_filed_read_only(self):
        document = self.make_document()
        draft = self.make_version(document)
        self.assertFalse(draft.documents_document_id, "nothing is filed before approval")
        self.review(draft)
        self.approve(draft)
        self.assertEqual(draft.state, "effective")
        mirror = draft.documents_document_id
        folder = document.type_id.documents_folder_id
        self.assertEqual((mirror.folder_id, folder.folder_id), (folder, self.company.tk_iso_documents_folder_id))
        self.assertEqual((mirror.access_internal, mirror.access_via_link, mirror.owner_id, mirror.tag_ids),
                         ("view", "none", self.env["res.users"], self.tags["effective"]))
        self.assertTrue(mirror.raw, "the version written in Odoo is filed as its print")
        # the next revision takes over; the old one stays, tagged
        second = self.publish(document, revision=2, change_summary="Two quotes above 5000")
        self.assertEqual(draft.documents_document_id.tag_ids, self.tags["superseded"])
        self.assertEqual((second.documents_document_id.tag_ids, second.documents_document_id.folder_id),
                         (self.tags["effective"], folder))
        # employees read it in Documents and cannot change it
        employee = new_test_user(self.env, login="iso_documents_reader", groups="documents.group_documents_user",
                                 company_id=self.company.id, company_ids=[Command.set(self.company.ids)])
        self.assertIn(mirror, self.env["documents.document"].with_user(employee).search([("folder_id", "=", folder.id)]))
        with self.assertRaises(AccessError):
            mirror.with_user(employee).write({"name": "Edited outside the document control"})

    def test_files_are_filed_as_they_are(self):
        document = self.make_document("EXT", process_id=False)
        content = b"%PDF-1.4 supplier welding specification"
        version = self.make_version(document, body=False, file_name="KS-114.pdf",
                                    file={"filename": "KS-114.pdf", "content": base64.b64encode(content).decode()})
        version.with_user(self.controller).action_make_effective()
        mirror = version.documents_document_id
        self.assertEqual((mirror.name, mirror.raw.content), ("KS-114.pdf", content))
        self.sign(version.with_user(self.manager).action_obsolete(), self.manager, "Withdrawn by the customer")
        self.assertEqual(mirror.tag_ids, self.tags["obsolete"])
