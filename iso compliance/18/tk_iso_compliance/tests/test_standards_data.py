# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import TransactionCase, tagged

from ..models.standards.iso_clause import clause_sort_key


@tagged("post_install", "-at_install")
class TestStandardsData(TransactionCase):
    """Integrity of the standards data (ISO 9001, 14001, 45001 in data/standards; later packs add theirs)."""

    def setUp(self):
        super().setUp()
        self.editions = self.env["tk.iso.standard.edition"].search([("clause_ids", "!=", False)])
        if not self.editions:
            self.skipTest("No standards add-on installed")

    def test_clause_tree(self):
        for edition in self.editions:
            numbers = edition.clause_ids.mapped("number")
            with self.subTest(edition=edition.display_name):
                self.assertEqual(len(numbers), len(set(numbers)))
                for clause in edition.clause_ids:
                    if "." in clause.number:
                        self.assertEqual(clause.parent_id.number, clause.number.rsplit(".", 1)[0], clause.number)
                    self.assertEqual(clause.sort_key, clause_sort_key(clause.number))

    def test_requirements_have_own_words_guidance(self):
        for edition in self.editions:
            with self.subTest(edition=edition.display_name):
                missing = edition.clause_ids.filtered(lambda c: not c.is_heading and not c.guidance)
                self.assertFalse(missing.mapped("number"))
                self.assertFalse(edition.clause_ids.filtered("licensed_text"), "the app never ships licensed text")

    def test_every_new_clause_is_in_the_crosswalk(self):
        Map = self.env["tk.iso.clause.map"]
        for edition in self.editions.filtered("supersedes_id"):
            with self.subTest(edition=edition.display_name):
                mapped = Map.search([("to_edition_id", "=", edition.id)]).to_clause_id
                self.assertFalse((edition.clause_ids - mapped).mapped("number"))
                old = edition.supersedes_id.clause_ids
                old_mapped = Map.search([("from_edition_id", "=", edition.supersedes_id.id)]).from_clause_id
                self.assertFalse((old - old_mapped).mapped("number"), "every old clause leads somewhere")

    def test_one_current_edition_and_review_flag(self):
        for standard in self.editions.standard_id:
            with self.subTest(standard=standard.display_name):
                self.assertLessEqual(len(standard.edition_ids.filtered(lambda e: e.status == "current")), 1)
        # Gate 2: content ships unreviewed until a lead auditor confirms it
        self.assertTrue(all(not edition.content_reviewed for edition in self.editions))

