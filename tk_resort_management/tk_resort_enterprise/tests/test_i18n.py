# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Translations of the Enterprise app: the five languages of the main app, complete, and safe (the placeholders
and the markup of the English kept), with the same checks."""
import os

import polib

from odoo.modules.module import get_module_path
from odoo.tests import TransactionCase, tagged

from odoo.addons.tk_resort.tests import test_i18n as community


def _po(lang):
    return polib.pofile(os.path.join(get_module_path('tk_resort_enterprise'), 'i18n', f'{lang}.po'))


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestEnterpriseTranslations(TransactionCase):

    def test_every_language_is_complete_and_safe(self):
        template = polib.pofile(os.path.join(get_module_path('tk_resort_enterprise'), 'i18n', 'tk_resort_enterprise.pot'))
        for lang in community.LANGS:
            with self.subTest(lang=lang):
                po = _po(lang)
                self.assertEqual({e.msgid for e in po if e.msgid}, {e.msgid for e in template if e.msgid},
                                 "built from the current template")
                missing = [entry.msgid for entry in po if entry.msgid and not entry.msgstr]
                self.assertFalse(missing, f"{lang}: {missing[:5]}")
                broken = []
                for entry in po:
                    if not entry.msgid:
                        continue
                    source, text = entry.msgid, entry.msgstr
                    if 'python-format' in entry.flags and \
                            sorted(community.PERCENT.findall(source)) != sorted(community.PERCENT.findall(text)):
                        broken.append(('%-placeholders', source))
                    if sorted(community.BRACES.findall(source)) != sorted(community.BRACES.findall(text)):
                        broken.append(('{placeholders}', source))
                    if community._markup(source) != community._markup(text):
                        broken.append(('markup', source))
                self.assertFalse(broken, f"{lang}: {broken[:5]}")

    def test_the_enterprise_screens_speak_french(self):
        self.env['res.lang']._activate_lang('fr_FR')
        self.env['ir.module.module'].search([('name', '=', 'tk_resort_enterprise')])._update_translations(['fr_FR'])
        expected = {entry.msgid: entry.msgstr for entry in _po('fr')}
        menu = self.env.ref('tk_resort_enterprise.tk_resort_menu_staff_shifts').with_context(lang='fr_FR')
        self.assertEqual(menu.name, expected['Staff Shifts'])
        report = self.env.ref('tk_resort_enterprise.usali_report').with_context(lang='fr_FR')
        self.assertEqual(report.name, expected['Resort P&L (USALI)'])
