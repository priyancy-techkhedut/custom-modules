# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import _, api, fields, models
from odoo.addons.tk_gantt_neo.tools import create_unique_index_where
from odoo.exceptions import UserError

CSS_PREFIX = '--gantt-neo-'


class TkGanttTheme(models.Model):
    _name = 'tk.gantt.theme'
    _description = 'Gantt Theme'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, copy=False, help="Technical key, unique.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    is_dark = fields.Boolean(string='Dark Theme')
    is_default = fields.Boolean(string='Default Theme', copy=False,
                                help="Used by users who have not picked a theme.")
    company_id = fields.Many2one('res.company', string='Company', help="Leave empty to share with all companies.")
    token_ids = fields.One2many('tk.gantt.theme.token', 'theme_id', string='Tokens', copy=True)
    token_count = fields.Integer(compute='_compute_token_count', string='Token Count')

    _sql_constraints = [
        ('unique_code', 'UNIQUE(code)',
         'Another theme already uses this code.'),
    ]

    def init(self):
        # Only one theme can be the default.
        create_unique_index_where(self.env.cr, 'tk_gantt_theme_one_default', self._table,
                                  'is_default', 'is_default IS TRUE')

    @api.depends('token_ids')
    def _compute_token_count(self):
        for theme in self:
            theme.token_count = len(theme.token_ids)

    def copy_data(self, default=None):
        vals_list = super().copy_data(default=default)
        for theme, vals in zip(self, vals_list):
            vals.setdefault('code', '%s_copy_%s' % (theme.code, fields.Datetime.now().strftime('%Y%m%d%H%M%S')))
            vals.setdefault('name', _("%s (copy)", theme.name))
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get('is_default') for vals in vals_list):
            self._tk_clear_default()
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('is_default'):
            if len(self) > 1:
                raise UserError(_("Only one theme can be the default."))
            self._tk_clear_default(exclude=self)
        return super().write(vals)

    def _tk_clear_default(self, exclude=None):
        others = self.with_context(active_test=False).search([('is_default', '=', True)])
        if exclude:
            others -= exclude
        if others:
            others.write({'is_default': False})
            # the unique index checks row by row: the old one must be cleared in SQL first
            others.flush_recordset(['is_default'])

    def action_set_default(self):
        self.ensure_one()
        self.is_default = True

    @api.model
    def _tk_default_theme(self):
        return self.search([('is_default', '=', True)], limit=1) or self.search([], limit=1)

    def _tk_css_variables(self):
        """{'--gantt-neo-bar': '#4f7cff', ...}. Values were validated on save."""
        self.ensure_one()
        return {CSS_PREFIX + token.name: token.value for token in self.token_ids}
