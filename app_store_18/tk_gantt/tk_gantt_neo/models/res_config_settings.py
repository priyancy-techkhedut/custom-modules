# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_gantt_critical_float_days = fields.Float(
        string='Critical Float (days)', config_parameter='tk_gantt_neo.critical_float_days',
        help="Tasks with this much total float or less are critical. 0 = only tasks with no float.")
    tk_gantt_max_baselines = fields.Integer(
        string='Baselines per Project', config_parameter='tk_gantt_neo.max_baselines')
    tk_gantt_default_hours_per_day = fields.Float(
        string='Hours per Day', config_parameter='tk_gantt_neo.default_hours_per_day',
        help="Used when a task has no working calendar.")
    tk_gantt_default_days_per_week = fields.Float(
        string='Days per Week', config_parameter='tk_gantt_neo.default_days_per_week',
        help="Used when a task has no working calendar.")
    tk_gantt_lag_calendar = fields.Selection([
        ('successor', 'Successor Calendar'),
        ('predecessor', 'Predecessor Calendar'),
        ('project', 'Project Calendar'),
        ('24h', '24-Hour Calendar'),
    ], string='Lag Calendar', config_parameter='tk_gantt_neo.lag_calendar',
        help="Which working time counts the lag of a link.")
    tk_gantt_auto_reschedule = fields.Boolean(
        string='Reschedule Automatically', config_parameter='tk_gantt_neo.auto_reschedule')
    tk_gantt_honor_constraints = fields.Boolean(
        string='Honor Constraint Dates', config_parameter='tk_gantt_neo.honor_constraints')
    tk_gantt_undo_limit = fields.Integer(
        string='Undo Steps', config_parameter='tk_gantt_neo.undo_limit')
    tk_gantt_change_log_retention_days = fields.Integer(
        string='Keep Change Log (days)', config_parameter='tk_gantt_neo.change_log_retention_days',
        help="0 = keep forever.")
    tk_gantt_default_theme_id = fields.Many2one(
        'tk.gantt.theme', string='Default Theme',
        compute='_compute_tk_gantt_default_theme_id', inverse='_inverse_tk_gantt_default_theme_id',
        readonly=False)

    @api.depends('company_id')
    def _compute_tk_gantt_default_theme_id(self):
        theme = self.env['tk.gantt.theme']._tk_default_theme()
        for settings in self:
            settings.tk_gantt_default_theme_id = theme

    def _inverse_tk_gantt_default_theme_id(self):
        for settings in self:
            if settings.tk_gantt_default_theme_id and not settings.tk_gantt_default_theme_id.is_default:
                settings.tk_gantt_default_theme_id.is_default = True
