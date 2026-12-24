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

    @api.depends('groups_id')
    def _compute_tk_hk_portal(self):
        group = self.env.ref('tk_resort.group_tk_resort_hk_portal')
        for user in self:
            user.tk_hk_portal = group in user.groups_id

    def _inverse_tk_hk_portal(self):
        group = self.env.ref('tk_resort.group_tk_resort_hk_portal')
        for user in self:
            user.groups_id = [(4 if user.tk_hk_portal else 3, group.id)]


    def _search_tk_hk_portal(self, operator, value):
        # Odoo 18 hands the search method `=` / `!=` as written (Odoo 19 turned them into `in` / `not in` first)
        if operator in ('=', '!='):
            wanted = (operator == '=') == bool(value)
        elif operator in ('in', 'not in'):
            wanted = (operator == 'in') == (True in value)
        else:
            raise NotImplementedError(self.env._("Unsupported search operator %s", operator))
        group = self.env.ref('tk_resort.group_tk_resort_hk_portal')
        return [('groups_id', 'in' if wanted else 'not in', group.id)]

    def has_groups(self, group_spec):
        """Odoo 19's `has_groups`, which Odoo 18 does not have: a comma separated list of group xmlids, a leading `!`
        for a group the user must not be in. True when the user is in at least one of the plain groups (or there is
        none) and in none of the `!` ones."""
        self.ensure_one()
        positive, negative = [], []
        for spec in (group_spec or '').split(','):
            spec = spec.strip()
            if not spec:
                continue
            (negative if spec.startswith('!') else positive).append(spec.lstrip('!'))
        if any(self.has_group(xmlid) for xmlid in negative):
            return False
        return not positive or any(self.has_group(xmlid) for xmlid in positive)