# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Translations (plan Phase 10): Spanish, French, German, Portuguese and Arabic. Every translation keeps the
placeholders and the markup of the English, almost everything is translated, and the right-to-left language
gets right-to-left pages."""
import os
import re

import polib

from odoo.modules.module import get_module_path
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

LANGS = {'es': 'es_ES', 'fr': 'fr_FR', 'de': 'de_DE', 'pt': 'pt_PT', 'ar': 'ar_001'}
PERCENT = re.compile(r'%(?:\([a-zA-Z_][a-zA-Z0-9_]*\))?[sdfr%]')
BRACES = re.compile(r'\{\{.*?\}\}|\{[a-zA-Z_][a-zA-Z0-9_]*\}')
TAG = re.compile(r'<\s*(/?)\s*([a-zA-Z][\w:.-]*)([^>]*)>')
CODE_ATTR = re.compile(r'\b(t-[\w-]+|href|src|class|id|name|type|role|data-[\w-]+)\s*=\s*"([^"]*)"')


def _po(lang):
    return polib.pofile(os.path.join(get_module_path('tk_resort'), 'i18n', f'{lang}.po'))


def _markup(text):
    return [(closing, name.lower(), tuple(sorted(CODE_ATTR.findall(attrs)))) for closing, name, attrs in TAG.findall(text)]


@tagged('post_install', '-at_install', 'tk_resort')
class TestTranslations(TransactionCase):

    def test_every_language_is_complete_and_safe(self):
        for lang in LANGS:
            with self.subTest(lang=lang):
                po = _po(lang)
                entries = [entry for entry in po if entry.msgid and not entry.obsolete]
                done = [entry for entry in entries if entry.msgstr]
                self.assertGreaterEqual(len(done) / len(entries), 0.98, f"{lang}: {len(done)} of {len(entries)}")
                broken = []
                for entry in done:
                    source, text = entry.msgid, entry.msgstr
                    if 'python-format' in entry.flags and sorted(PERCENT.findall(source)) != sorted(PERCENT.findall(text)):
                        broken.append(('%-placeholders', source))
                    if sorted(BRACES.findall(source)) != sorted(BRACES.findall(text)):
                        broken.append(('{placeholders}', source))
                    if _markup(source) != _markup(text):
                        broken.append(('markup', source))
                self.assertFalse(broken, f"{lang}: {broken[:5]}")

    def test_the_screens_speak_french(self):
        self.env['res.lang']._activate_lang('fr_FR')
        self.env['ir.module.module'].search([('name', '=', 'tk_resort')])._update_translations(['fr_FR'])
        menu = self.env.ref('tk_resort.tk_resort_menu_frontdesk').with_context(lang='fr_FR')
        expected = {entry.msgid: entry.msgstr for entry in _po('fr')}['Front Desk']
        self.assertEqual(menu.name, expected)
        self.assertNotEqual(menu.name, 'Front Desk')
        field = self.env['tk.resort.reservation'].with_context(lang='fr_FR').fields_get(['date_from'])['date_from']
        self.assertNotEqual(field['string'], 'Arrival', "field labels too")


@tagged('post_install', '-at_install', 'tk_resort')
class TestRightToLeft(HttpCase):

    def test_arabic_pages_run_right_to_left(self):
        self.env['res.lang']._activate_lang('ar_001')
        user = new_test_user(self.env, login='rtl_hk', password='rtl_hk_pass',
                             groups='tk_resort.group_tk_resort_housekeeping')
        user.lang = 'ar_001'
        self.authenticate('rtl_hk', 'rtl_hk_pass')
        page = self.url_open('/tk_resort/hk')
        self.assertIn('dir="rtl"', page.text, "the staff app in Arabic")
        user.lang = 'en_US'
        self.assertIn('dir="ltr"', self.url_open('/tk_resort/hk').text)
