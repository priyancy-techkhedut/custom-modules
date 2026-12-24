# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class TkAiUsage(models.Model):
    """One call to a model: tokens and cost. Append-only (written by the client only)."""
    _name = 'tk.ai.usage'
    _description = 'AI Usage'
    _order = 'id desc'

    user_id = fields.Many2one('res.users', string='User', index=True, readonly=True)
    company_id = fields.Many2one('res.company', string='Company', index=True, readonly=True)
    provider_id = fields.Many2one('tk.ai.provider', string='Provider', ondelete='set null', readonly=True)
    model_id = fields.Many2one('tk.ai.model', string='Model', ondelete='set null', readonly=True)
    model_code = fields.Char(string='Model ID', readonly=True, help="The model that answered.")
    feature = fields.Char(string='Feature', index=True, readonly=True)
    res_model = fields.Char(string='Document Model', readonly=True)
    res_id = fields.Many2oneReference(string='Document', model_field='res_model', readonly=True)
    res_name = fields.Char(string='About', readonly=True)
    input_tokens = fields.Integer(readonly=True)
    output_tokens = fields.Integer(readonly=True)
    cache_read_tokens = fields.Integer(string='Cache Reads', readonly=True)
    cost = fields.Float(string='Cost (USD)', digits=(12, 6), readonly=True)
    duration_ms = fields.Integer(string='Duration (ms)', readonly=True)
    status = fields.Selection([
        ('ok', 'Answered'),
        ('refused', 'Declined'),
        ('error', 'Error'),
        ('blocked', 'Over Budget'),
    ], default='ok', required=True, readonly=True, index=True)
    error = fields.Text(readonly=True)
    request_id = fields.Char(string='Request ID', readonly=True)
