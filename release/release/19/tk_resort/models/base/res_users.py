# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    tk_resort_property_ids = fields.Many2many(
        'tk.resort.property', 'tk_resort_property_user_rel', 'user_id', 'property_id', string='Resort Properties',
        help="Properties restricted to a list of people that include this user. Properties without a list are open "
             "to everyone with resort access.")
    tk_hk_all_tasks = fields.Boolean(
        string='Sees All Housekeeping Tasks',
        help="In the housekeeping app. Off: their own tasks and the unassigned ones. On: everyone's, to follow them; "
             "they still work only on their own and the unassigned ones. Supervisors always see all.")
    tk_hk_portal = fields.Boolean(
        string='Housekeeping App', compute='_compute_tk_hk_portal', inverse='_inverse_tk_hk_portal',
        search='_search_tk_hk_portal',
        help="A portal user who cleans units: they work in the housekeeping app, with no backend.")

    @api.depends('group_ids')
    def _compute_tk_hk_portal(self):
        group = self.env.ref('tk_resort.group_tk_resort_hk_portal')
        for user in self:
            user.tk_hk_portal = group in user.all_group_ids

    def _inverse_tk_hk_portal(self):
        group = self.env.ref('tk_resort.group_tk_resort_hk_portal')
        for user in self:
            user.group_ids = [(4 if user.tk_hk_portal else 3, group.id)]

    def _search_tk_hk_portal(self, operator, value):
        if operator not in ('in', 'not in'):
            return NotImplemented
        wanted = (operator == 'in') == (True in value)
        group = self.env.ref('tk_resort.group_tk_resort_hk_portal')
        return [('all_group_ids', 'in' if wanted else 'not in', group.id)]
