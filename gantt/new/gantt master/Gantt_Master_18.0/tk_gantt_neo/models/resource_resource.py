# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class ResourceResource(models.Model):
    _inherit = 'resource.resource'

    tk_currency_id = fields.Many2one('res.currency', compute='_compute_tk_currency_id', string='Currency')
    tk_hourly_cost = fields.Monetary(
        string='Hourly Cost', currency_field='tk_currency_id', groups='tk_gantt_neo.group_gantt_viewer',
        help="What an hour of this person or this equipment costs. An assignment can set its own rate.")

    @api.depends('company_id')
    def _compute_tk_currency_id(self):
        for resource in self:
            resource.tk_currency_id = (resource.company_id or self.env.company).currency_id
