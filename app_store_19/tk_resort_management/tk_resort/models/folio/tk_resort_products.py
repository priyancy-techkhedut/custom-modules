# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Products behind the postings, so income accounts and taxes are Odoo's own. Created when first needed:
existing unit types and taxes get theirs without a migration."""
from odoo import fields, models


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    product_id = fields.Many2one(
        'product.product', string='Accommodation Product', ondelete='restrict', copy=False,
        help="Income account and taxes of the nights of this type. Created with the company's sales tax when "
             "first needed; change its taxes and accounts like any product.")

    def _tk_product(self):
        self.ensure_one()
        if not self.product_id:
            self.sudo().product_id = self.env['product.product'].sudo().create({
                'name': self.env._("Accommodation: %(type)s", type=self.name),
                'type': 'service', 'sale_ok': True, 'purchase_ok': False,
                'company_id': self.company_id.id,
            })
        return self.product_id


class TkResortTouristTax(models.Model):
    _inherit = 'tk.resort.tourist.tax'

    product_id = fields.Many2one(
        'product.product', string='Product', ondelete='restrict', copy=False,
        help="Created without sales tax. Point its income account to the tax you owe the authority.")

    def _tk_product(self):
        self.ensure_one()
        if not self.product_id:
            self.sudo().product_id = self.env['product.product'].sudo().create({
                'name': self.name, 'type': 'service', 'sale_ok': True, 'purchase_ok': False, 'taxes_id': False,
                'company_id': self.company_id.id,
            })
        return self.product_id
