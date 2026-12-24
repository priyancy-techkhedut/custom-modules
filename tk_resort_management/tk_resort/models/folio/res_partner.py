# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_city_ledger = fields.Boolean(
        string='Direct Billing', help="Companies and agents that pay later: at check-out their folios are "
                                      "invoiced and stay open on the city ledger instead of being paid at the desk.")
