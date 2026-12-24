# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _tk_guest_data(self):
        data = super()._tk_guest_data()
        devices = self.env['mail.push.device'].sudo().search([('partner_id', '=', self.id)])
        data['guest_app_notifications'] = [{'registered_on': str(device.create_date)} for device in devices]
        return data

    def _tk_forget(self):
        self.env['mail.push.device'].sudo().search([('partner_id', 'in', self.ids)]).unlink()
        return super()._tk_forget()
