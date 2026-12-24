# -*- coding: utf-8 -*-
# Copyright 2024-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class InheritResCompany(models.Model):
    """Inherit res.company to add SEO/App-store text fields"""

    _inherit = 'res.company'

    app_ads_description = fields.Text(string="App Ads")
    robots_description = fields.Text(string="Robots")
    ios_app_url = fields.Char(string="iOS App Store URL")
    android_app_url = fields.Char(string="Android Play Store URL")

    def write(self, vals):
        for field in ['ios_app_url', 'android_app_url']:
            if field in vals and vals[field]:
                url = vals[field].strip()
                if url and not (url.startswith('http://') or url.startswith('https://') or url.startswith('//')):
                    vals[field] = 'https://' + url
        return super(InheritResCompany, self).write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            for field in ['ios_app_url', 'android_app_url']:
                if field in vals and vals[field]:
                    url = vals[field].strip()
                    if url and not (url.startswith('http://') or url.startswith('https://') or url.startswith('//')):
                        vals[field] = 'https://' + url
        return super(InheritResCompany, self).create(vals_list)

