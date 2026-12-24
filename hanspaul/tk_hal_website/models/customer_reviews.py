# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api


class ClientReview(models.Model):
    _name = 'client.review'
    _description = 'Client Review'
    _order = 'id desc'

    company_id = fields.Many2one(
        'res.company', string='Company', required=True, index=True,
        default=lambda self: self.env.company)

    name = fields.Char(
        string='Client Name',
        required=True
    )
    review = fields.Text(
        string='Review',
        required=True
    )
    image = fields.Image(
        string='Client Photo',
        max_width=1920,
        max_height=1920
    )

    theme_config_id = fields.Many2one(
        'hal.theme.config',
        string='Theme Configuration',
        ondelete='cascade'
    )

