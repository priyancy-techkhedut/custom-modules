# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The exchange add-on in the five languages of the core."""
import os
import re
from collections import Counter

import polib

from odoo.tests import BaseCase, tagged
from odoo.tools.misc import file_path

LANGUAGES = ('es', 'fr', 'ar', 'pt', 'de')
PLACEHOLDER = re.compile(r'%\([A-Za-z_]+\)[sd]|%[sd]|\{[A-Za-z_]*\}')
MODULE = 'tk_gantt_neo_exchange'


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestExchangeTranslations(BaseCase):

    def test_every_term_is_translated(self):
        folder = os.path.join(MODULE, 'i18n')
        terms = {entry.msgid for entry in polib.pofile(file_path(os.path.join(folder, MODULE + '.pot')))
                 if entry.msgid}
        for lang in LANGUAGES:
            po = polib.pofile(file_path(os.path.join(folder, lang + '.po')))
            entries = [entry for entry in po if entry.msgid]
            self.assertEqual({entry.msgid for entry in entries}, terms, "%s.po follows the .pot" % lang)
            for entry in entries:
                with self.subTest(lang=lang, msgid=entry.msgid[:50]):
                    self.assertTrue(entry.msgstr.strip())
                    self.assertEqual(Counter(PLACEHOLDER.findall(entry.msgstr)),
                                     Counter(PLACEHOLDER.findall(entry.msgid)))
