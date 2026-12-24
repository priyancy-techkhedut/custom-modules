# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

TOKEN_NAME_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
# Theme values are injected as CSS custom properties: refuse anything that can
# end the declaration or load content.
FORBIDDEN_VALUE_RE = re.compile(r'[;{}<>\\]|url\s*\(|expression\s*\(|@import|/\*', re.IGNORECASE)


class TkGanttThemeToken(models.Model):
    _name = 'tk.gantt.theme.token'
    _description = 'Gantt Theme Token'
    _order = 'theme_id, sequence, name, id'

    theme_id = fields.Many2one('tk.gantt.theme', string='Theme', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True, copy=True, help="CSS variable name without the --gantt-neo- prefix, e.g. bar-critical.")
    value = fields.Char(required=True, help="A CSS colour or length, e.g. #d93a3a or 2px.")

    _unique_name = models.Constraint(
        'UNIQUE(theme_id, name)',
        'This token is already defined in the theme.',
    )

    @api.constrains('name', 'value')
    def _check_css_safe(self):
        for token in self:
            if not TOKEN_NAME_RE.match(token.name or ''):
                raise ValidationError(_("Token name \"%s\": use lowercase letters, digits and dashes only.", token.name))
            value = (token.value or '').strip()
            if not value or len(value) > 64 or FORBIDDEN_VALUE_RE.search(value):
                raise ValidationError(_("Token \"%(name)s\": \"%(value)s\" is not an allowed CSS value.",
                                        name=token.name, value=token.value))
