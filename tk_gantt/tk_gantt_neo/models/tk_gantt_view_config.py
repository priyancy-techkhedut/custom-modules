# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models
from odoo.addons.tk_gantt_neo.tools import create_unique_index_where


class TkGanttViewConfig(models.Model):
    _name = 'tk.gantt.view.config'
    _description = 'Gantt Saved View'
    _order = 'user_id, project_id, id'

    user_id = fields.Many2one('res.users', string='User', required=True, ondelete='cascade', index=True,
                              default=lambda self: self.env.user)
    project_id = fields.Many2one('project.project', string='Project', ondelete='cascade', index=True,
                                 help="Empty = the user's default for every project.")
    theme_id = fields.Many2one('tk.gantt.theme', string='Theme', ondelete='set null')
    zoom = fields.Selection([
        ('hour', 'Hours'),
        ('day', 'Days'),
        ('week', 'Weeks'),
        ('month', 'Months'),
        ('quarter', 'Quarters'),
        ('year', 'Years'),
    ], default='week', required=True)
    group_by = fields.Selection([
        ('none', 'Outline'),
        ('resource', 'Resource'),
        ('stage', 'Stage'),
        ('milestone', 'Project Milestone'),
    ], string='Group By', default='none', required=True)
    column_ids = fields.Many2many('tk.gantt.column', string='Columns')
    show_critical = fields.Boolean(string='Critical Path', default=True)
    show_links = fields.Boolean(string='Links', default=True)
    show_baseline = fields.Boolean(string='Baseline Bars')
    show_float = fields.Boolean(string='Float Bars')
    show_workload = fields.Boolean(string='Workload Panel')
    filter_domain = fields.Char(string='Filter', default='[]')
    ui_state = fields.Json(string='Layout', help="Column order and widths, collapsed rows, panel sizes.")

    def init(self):
        # You already have a saved view for this project.
        create_unique_index_where(self.env.cr, 'tk_gantt_view_config_unique_user_project', self._table,
                                  'user_id, COALESCE(project_id, 0)', '')

    @api.depends('user_id', 'project_id')
    def _compute_display_name(self):
        for config in self:
            config.display_name = '%s – %s' % (config.user_id.name or '?',
                                               config.project_id.display_name or self.env._("All Projects"))

    @api.model
    def _tk_get_for(self, project=None):
        """The current user's saved view for a project, else their default, else empty."""
        domain = [('user_id', '=', self.env.uid)]
        if project:
            config = self.search(domain + [('project_id', '=', project.id)], limit=1)
            if config:
                return config
        return self.search(domain + [('project_id', '=', False)], limit=1)
