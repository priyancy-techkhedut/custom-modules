# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Phase 7, translations (es, fr, ar, pt, de): every term of the .pot is translated, the
placeholders and the markup survive, and Odoo loads them (field labels from the database,
messages from the code)."""
import os
import re
from collections import Counter

import polib

from odoo.tests import TransactionCase, tagged
from odoo.tools.misc import file_path

LANGUAGES = ('es', 'fr', 'ar', 'pt', 'de')
PLACEHOLDER = re.compile(r'%\([A-Za-z_]+\)[sd]|%[sd]|\{[A-Za-z_]*\}')
TAG = re.compile(r'</?([a-zA-Z][a-zA-Z0-9]*)\b')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestTranslations(TransactionCase):

    def _po(self, name):
        return polib.pofile(file_path(os.path.join('tk_gantt_neo', 'i18n', name)))

    def test_every_term_is_translated_with_its_placeholders(self):
        terms = {entry.msgid for entry in self._po('tk_gantt_neo.pot') if entry.msgid}
        self.assertGreater(len(terms), 600)
        for lang in LANGUAGES:
            po = self._po(lang + '.po')
            self.assertEqual(po.metadata.get('Language'), lang)
            entries = [entry for entry in po if entry.msgid]
            self.assertEqual({entry.msgid for entry in entries}, terms, "%s.po follows the .pot" % lang)
            for entry in entries:
                with self.subTest(lang=lang, msgid=entry.msgid[:60]):
                    self.assertTrue(entry.msgstr.strip())
                    self.assertNotIn('fuzzy', entry.flags)
                    self.assertEqual(Counter(PLACEHOLDER.findall(entry.msgstr)), Counter(PLACEHOLDER.findall(entry.msgid)))
                    self.assertEqual(Counter(TAG.findall(entry.msgstr)), Counter(TAG.findall(entry.msgid)))

    def test_french_is_loaded(self):
        po = {entry.msgid: entry.msgstr for entry in self._po('fr.po') if entry.msgid}
        self.env['res.lang']._activate_lang('fr_FR')
        self.env['ir.module.module']._load_module_terms(['tk_gantt_neo'], ['fr_FR'], overwrite=True)
        field = self.env['ir.model.fields']._get('project.task', 'tk_is_critical')
        self.assertEqual(field.with_context(lang='fr_FR').field_description, po['Critical'], "a field label")
        lines = self.env['tk.gantt.kpi'].with_context(lang='fr_FR')._tk_kpi_lines({
            'status_date': 0, 'finish': 0, 'baseline': False, 'progress': 10.0, 'planned_progress': 20.0,
            'critical': 1, 'late': 0, 'overdue': 0})
        self.assertEqual(lines[0][0], po['Status date'], "a message of the code")
