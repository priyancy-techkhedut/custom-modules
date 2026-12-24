# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    tk_resort_deposit_product_id = fields.Many2one(
        'product.product', string='Resort Deposit Product',
        help="Product of deposit invoices. Give it an advance-payments account (a liability) and the taxes "
             "your country applies to advances.")
    tk_resort_fee_product_id = fields.Many2one(
        'product.product', string='Resort Fee Product', help="Product of cancellation and no-show fees.")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_resort_deposit_product_id = fields.Many2one(related='company_id.tk_resort_deposit_product_id', readonly=False)
    tk_resort_fee_product_id = fields.Many2one(related='company_id.tk_resort_fee_product_id', readonly=False)
