# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, fields, models

PENALTY_TYPES = [
    ('none', 'No Fee'),
    ('nights', 'Nights'),
    ('percent', '% of the Stay'),
    ('amount', 'Fixed Amount'),
]


class TkResortCancelPolicy(models.Model):
    _name = 'tk.resort.cancel.policy'
    _description = 'Cancellation Policy'
    _order = 'sequence, name, id'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', string='Company', help="Leave empty to share with all companies.")
    rule_ids = fields.One2many('tk.resort.cancel.policy.rule', 'policy_id', string='Rules', copy=True)
    no_show_type = fields.Selection(PENALTY_TYPES, string='No-show Charge', required=True, default='nights')
    no_show_value = fields.Float(string='No-show Value', default=1.0)
    description = fields.Text(translate=True, help="Wording shown to guests in confirmations and on the booking site.")

    def _tk_rule_for(self, days_before):
        """The rule that applies when cancelling `days_before` days before arrival: the one with the
        greatest threshold the guest still meets; past every threshold, the strictest one."""
        self.ensure_one()
        rules = self.rule_ids.sorted('days_before', reverse=True)
        for rule in rules:
            if days_before >= rule.days_before:
                return rule
        return rules[-1:] if rules else rules

    def _tk_penalty(self, penalty_type, value, night_amounts):
        """Amount of a penalty on a stay whose nights cost `night_amounts` (in stay order)."""
        total = sum(night_amounts)
        if penalty_type == 'nights':
            amount = sum(night_amounts[:int(value)])
        elif penalty_type == 'percent':
            amount = total * value / 100.0
        elif penalty_type == 'amount':
            amount = value
        else:
            amount = 0.0
        return min(amount, total)

    def _tk_cancel_fee(self, night_amounts, days_before):
        self.ensure_one()
        rule = self._tk_rule_for(days_before)
        return self._tk_penalty(rule.penalty_type, rule.penalty_value, night_amounts) if rule else 0.0

    def _tk_no_show_fee(self, night_amounts):
        self.ensure_one()
        return self._tk_penalty(self.no_show_type, self.no_show_value, night_amounts)

    def _tk_free_until(self, arrival):
        """Last day a guest can cancel for free, or False when the policy is never free."""
        self.ensure_one()
        free = self.rule_ids.filtered(lambda rule: rule.penalty_type == 'none')
        if not free or not arrival:
            return False
        return arrival - timedelta(days=min(free.mapped('days_before')))


class TkResortCancelPolicyRule(models.Model):
    _name = 'tk.resort.cancel.policy.rule'
    _description = 'Cancellation Rule'
    _order = 'policy_id, days_before desc, id'

    policy_id = fields.Many2one('tk.resort.cancel.policy', required=True, ondelete='cascade', index=True)
    days_before = fields.Integer(
        string='Cancelled At Least', required=True, default=0,
        help="Days before arrival. The rule applies when the guest cancels at least this many days before arrival.")
    penalty_type = fields.Selection(PENALTY_TYPES, string='Charge', required=True, default='none')
    penalty_value = fields.Float(string='Value')

    _positive = models.Constraint('CHECK(days_before >= 0 AND penalty_value >= 0)',
                                  'Days and charges cannot be negative.')
    _one_rule_per_day = models.Constraint('UNIQUE(policy_id, days_before)',
                                          'A policy has one rule per number of days.')

    @api.depends('days_before', 'penalty_type', 'penalty_value')
    def _compute_display_name(self):
        labels = dict(PENALTY_TYPES)
        for rule in self:
            charge = labels.get(rule.penalty_type) if rule.penalty_type == 'none' else (
                f"{rule.penalty_value:g} {labels.get(rule.penalty_type)}")
            rule.display_name = self.env._("%(days)s+ days before: %(charge)s", days=rule.days_before, charge=charge)
