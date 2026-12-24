# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Phase 7, accessibility: the shipped themes are readable (WCAG 2.2 AA), and High Contrast
reaches AAA (7:1). The screen also corrects any theme a customer edits (static/src/render/
theme.js); this test keeps the shipped data right on its own."""
from odoo.tests import TransactionCase, tagged

TEXT = ('text', 'text-muted')
BACKGROUNDS = ('bg', 'surface', 'weekend-bg')
GRAPHICS = ('bar', 'bar-critical', 'milestone', 'link', 'today-line', 'selection')


def _rgb(value):
    value = value.strip().lstrip('#')
    if len(value) == 3:
        value = ''.join(digit * 2 for digit in value)
    return tuple(int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))


def contrast(a, b):
    def luminance(color):
        r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in _rgb(color))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestThemeContrast(TransactionCase):

    def _tokens(self, theme):
        return {token.name: token.value for token in theme.token_ids}

    def test_shipped_themes_are_readable(self):
        themes = self.env['tk.gantt.theme'].search([])
        self.assertGreaterEqual(len(themes), 9)
        for theme in themes:
            tokens = self._tokens(theme)
            for text in TEXT:
                for ground in BACKGROUNDS:
                    with self.subTest(theme=theme.name, pair='%s on %s' % (text, ground)):
                        self.assertGreaterEqual(contrast(tokens[text], tokens[ground]), 4.5)
            if 'selection-text' in tokens:  # else the screen picks a readable one
                with self.subTest(theme=theme.name, pair='selection-text on selection'):
                    self.assertGreaterEqual(contrast(tokens['selection-text'], tokens['selection']), 4.5)

    def test_high_contrast_is_aaa(self):
        tokens = self._tokens(self.env.ref('tk_gantt_neo.theme_high_contrast'))
        for text in TEXT:
            for ground in BACKGROUNDS:
                with self.subTest(pair='%s on %s' % (text, ground)):
                    self.assertGreaterEqual(contrast(tokens[text], tokens[ground]), 7)
        self.assertGreaterEqual(contrast(tokens.get('selection-text', '#ffffff'), tokens['selection']), 7)
        for graphic in GRAPHICS:
            with self.subTest(graphic=graphic):
                self.assertGreaterEqual(contrast(tokens[graphic], tokens['bg']), 7)
