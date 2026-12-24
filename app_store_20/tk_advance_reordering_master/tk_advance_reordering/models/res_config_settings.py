# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_reorder_history_months = fields.Integer(related='company_id.tk_reorder_history_months', readonly=False)
    tk_reorder_spike_factor = fields.Float(related='company_id.tk_reorder_spike_factor', readonly=False)
    tk_reorder_spike_min_days = fields.Integer(related='company_id.tk_reorder_spike_min_days', readonly=False)
    tk_reorder_service_a = fields.Float(related='company_id.tk_reorder_service_a', readonly=False)
    tk_reorder_service_b = fields.Float(related='company_id.tk_reorder_service_b', readonly=False)
    tk_reorder_service_c = fields.Float(related='company_id.tk_reorder_service_c', readonly=False)
    tk_reorder_class_a = fields.Float(related='company_id.tk_reorder_class_a', readonly=False)
    tk_reorder_class_b = fields.Float(related='company_id.tk_reorder_class_b', readonly=False)
    tk_reorder_cover_days = fields.Integer(related='company_id.tk_reorder_cover_days', readonly=False)
    tk_reorder_default_lead_days = fields.Integer(related='company_id.tk_reorder_default_lead_days', readonly=False)
    tk_reorder_too_much_days = fields.Integer(related='company_id.tk_reorder_too_much_days', readonly=False)
    tk_reorder_dead_days = fields.Integer(related='company_id.tk_reorder_dead_days', readonly=False)
    tk_reorder_spread_days = fields.Integer(related='company_id.tk_reorder_spread_days', readonly=False)
    tk_reorder_auto_limit = fields.Float(related='company_id.tk_reorder_auto_limit', readonly=False)
    tk_reorder_budget = fields.Monetary(related='company_id.tk_reorder_budget', readonly=False)
    tk_reorder_lead_receipts = fields.Integer(related='company_id.tk_reorder_lead_receipts', readonly=False)
    tk_reorder_min_receipts = fields.Integer(related='company_id.tk_reorder_min_receipts', readonly=False)
    tk_reorder_weekly_mail = fields.Boolean(related='company_id.tk_reorder_weekly_mail', readonly=False)
    tk_reorder_mail_user_ids = fields.Many2many(related='company_id.tk_reorder_mail_user_ids', readonly=False)
    tk_reorder_todos = fields.Boolean(related='company_id.tk_reorder_todos', readonly=False)
    tk_reorder_todo_user_id = fields.Many2one(related='company_id.tk_reorder_todo_user_id', readonly=False)
