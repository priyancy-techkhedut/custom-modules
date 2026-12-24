# -*- coding: utf-8 -*-
# Copyright 2024-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    ios_app_url = fields.Char(
        related='company_id.ios_app_url',
        readonly=False,
        string="iOS App Store URL"
    )
    android_app_url = fields.Char(
        related='company_id.android_app_url',
        readonly=False,
        string="Android Play Store URL"
    )
