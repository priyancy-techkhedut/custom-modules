# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_resort_hold_hours = fields.Integer(
        string='Hold For', config_parameter='tk_resort.hold_hours', default=24,
        help="Hours a hold keeps its units before it expires.")
    tk_resort_send_confirmation = fields.Boolean(
        string='Confirmation E-mail', config_parameter='tk_resort.send_confirmation', default=True,
        help="Send the confirmation to the guest when a reservation is confirmed.")
