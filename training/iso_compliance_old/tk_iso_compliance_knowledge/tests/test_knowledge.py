# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64

from odoo.exceptions import AccessError
from odoo.fields import Command
from odoo.tests import new_test_user, tagged

from odoo.addons.tk_iso_compliance.tests.test_documents import DocumentCommon


@tagged("post_install", "-at_install")
class TestKnowledgeBridge(DocumentCommon):

    def test_effective_procedures_are_published_read_only(self):
        document = self.make_document()
        first = self.publish(document, body="<p>Buy from approved suppliers only.</p>")
        article = document.knowledge_article_id
        root = self.company.tk_iso_knowledge_root_id
        self.assertEqual((article.parent_id, article.name, article.is_locked), (root, f"{document.code} Purchasing procedure", True))
        self.assertIn("approved suppliers only", str(article.body))
        self.assertIn("Revision 1", str(article.body))
        self.assertEqual((root.internal_permission, root.is_article_visible_by_everyone), ("read", True))
        # every employee reads it, nobody but the document control writes it
        employee = new_test_user(self.env, login="iso_knowledge_reader", groups="base.group_user",
                                 company_id=self.company.id, company_ids=[Command.set(self.company.ids)])
        self.assertTrue(article.with_user(employee).has_access("read"))
        with self.assertRaises(AccessError):
            article.with_user(employee).write({"body": "<p>Buy from anyone.</p>"})
        # the next revision replaces the text in the same article
        self.publish(document, revision=2, body="<p>Two quotes above 5000.</p>", change_summary="Quotes")
        self.assertEqual(document.knowledge_article_id, article)
        self.assertIn("Two quotes above 5000", str(article.body))
        self.assertNotIn("approved suppliers only", str(article.body))
        self.assertEqual(first.state, "superseded")

    def test_withdrawn_documents_are_archived(self):
        document = self.make_document()
        version = self.publish(document)
        article = document.knowledge_article_id
        self.sign(version.with_user(self.manager).action_obsolete(), self.manager, "Process discontinued")
        self.assertFalse(article.active)

    def test_external_documents_and_unpublished_types_stay_out(self):
        external = self.make_document("EXT", process_id=False)
        version = self.make_version(external, body=False, file_name="spec.pdf", file={
            "filename": "spec.pdf", "content": base64.b64encode(b"%PDF-1.4 spec").decode()})
        version.with_user(self.controller).action_make_effective()
        self.assertFalse(external.knowledge_article_id)
        self.types["QP"].publish_in_knowledge = False
        document = self.make_document()
        self.publish(document)
        self.assertFalse(document.knowledge_article_id)
