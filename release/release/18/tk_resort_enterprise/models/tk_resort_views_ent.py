# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""What the Enterprise views need: guests' first and last stays (the repeat-guest cohort) and the activities'
meeting places as addresses (the map)."""
from odoo import api, fields, models

STAYED = ('checked_in', 'checked_out')


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_stay_ids = fields.One2many('tk.resort.reservation', 'partner_id', string='Stays')
    tk_first_stay = fields.Date(string='First Stay', compute='_compute_tk_stays', store=True, index='btree_not_null')
    tk_last_stay = fields.Date(string='Last Stay', compute='_compute_tk_stays', store=True)
    tk_stay_count = fields.Integer(string='Number of Stays', compute='_compute_tk_stays', store=True)

    @api.depends('tk_stay_ids.state', 'tk_stay_ids.date_from', 'tk_stay_ids.date_to')
    def _compute_tk_stays(self):
        for partner in self:
            stays = partner.tk_stay_ids.filtered(lambda stay: stay.state in STAYED and stay.date_from)
            partner.tk_first_stay = min(stays.mapped('date_from')) if stays else False
            partner.tk_last_stay = max(stays.mapped('date_to')) if stays else False
            partner.tk_stay_count = len(stays)


class TkResortActivity(models.Model):
    _inherit = 'tk.resort.activity'

    tk_meeting_place_id = fields.Many2one('res.partner', string='Meeting Place (Address)',
                                          help="Where guests meet the guide, as an address: shown on the map.")
