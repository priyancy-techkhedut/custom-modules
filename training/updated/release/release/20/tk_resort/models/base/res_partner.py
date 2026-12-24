# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_is_guest = fields.Boolean(string='Resort Guest', index=True, copy=False)
    tk_vip_level_id = fields.Many2one('tk.resort.vip.level', string='VIP Level', ondelete='restrict')
    tk_guest_tag_ids = fields.Many2many('tk.resort.guest.tag', 'tk_resort_partner_guest_tag_rel', 'partner_id',
                                        'tag_id', string='Preferences')
    tk_preferences = fields.Text(string='Preference Notes')
    tk_allergies = fields.Text(string='Allergies & Diet',
                               help="Shown to the kitchen, the spa and housekeeping. Keep it factual.")
    tk_birthdate = fields.Date(string='Date of Birth')
    tk_nationality_id = fields.Many2one('res.country', string='Nationality')
    tk_marketing_consent = fields.Boolean(string='Marketing Consent', tracking=True,
                                          help="The guest agreed to receive offers and news.")
    tk_marketing_consent_date = fields.Datetime(string='Consent Changed On', readonly=True, copy=False)
    tk_marketing_consent_source = fields.Char(string='Consent Source',
                                              help="Where the guest gave or withdrew consent: booking site, front desk…")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('tk_marketing_consent'):
                vals['tk_marketing_consent_date'] = fields.Datetime.now()
        return super().create(vals_list)

    def write(self, vals):
        if 'tk_marketing_consent' in vals:
            changed = self.filtered(lambda partner: partner.tk_marketing_consent != bool(vals['tk_marketing_consent']))
            res = super().write(vals)
            if changed:
                super(ResPartner, changed).write({'tk_marketing_consent_date': fields.Datetime.now()})
            return res
        return super().write(vals)
