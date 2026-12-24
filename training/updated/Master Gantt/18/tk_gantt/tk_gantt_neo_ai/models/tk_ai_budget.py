# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Monthly spending caps, per company and per user. A call that could go over a cap is refused
before it is made (its cost estimate counts at its maximum), with the figures in the message."""
from datetime import datetime, time

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_amount


class TkAiBudget(models.Model):
    _name = 'tk.ai.budget'
    _description = 'AI Budget'
    _order = 'company_id, user_id, id'

    name = fields.Char(compute='_compute_name', store=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, index=True,
                                 default=lambda self: self.env.company)
    user_id = fields.Many2one('res.users', string='User', index=True,
                              help="Empty: the whole company. Set: this person only (both caps apply).")
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.ref('base.USD'), required=True)
    monthly_limit = fields.Monetary(string='Monthly Limit', currency_field='currency_id', required=True)
    warn_percent = fields.Integer(string='Warn At (%)', default=80)
    active = fields.Boolean(default=True)
    spent = fields.Monetary(string='Spent This Month', currency_field='currency_id', compute='_compute_spent')
    remaining = fields.Monetary(string='Remaining', currency_field='currency_id', compute='_compute_spent')

    _sql_constraints = [
        ('limit_positive', 'CHECK(monthly_limit >= 0)',
         'A budget cannot be negative.'),
    ]

    @api.depends('company_id', 'user_id')
    def _compute_name(self):
        for budget in self:
            budget.name = '%s – %s' % (budget.company_id.name, budget.user_id.name) if budget.user_id \
                else budget.company_id.name

    def _compute_spent(self):
        for budget in self:
            budget.spent = budget._tk_spent()
            budget.remaining = max(0.0, budget.monthly_limit - budget.spent)

    @api.model
    def _tk_month_start(self):
        today = fields.Date.context_today(self)
        return datetime.combine(today.replace(day=1), time.min)

    def _tk_spent(self):
        """Cost logged this calendar month for the budget's company (and user)."""
        self.ensure_one()
        domain = [('company_id', '=', self.company_id.id), ('create_date', '>=', self._tk_month_start())]
        if self.user_id:
            domain.append(('user_id', '=', self.user_id.id))
        [(total,)] = self.env['tk.ai.usage'].sudo()._read_group(domain, aggregates=['cost:sum'])
        return total or 0.0

    @api.model
    def _tk_budgets(self, user, company):
        return self.sudo().search([('company_id', '=', company.id), '|', ('user_id', '=', False),
                                   ('user_id', '=', user.id)])

    @api.model
    def _tk_status(self, user, company, pending=0.0):
        """The tightest cap for this user: {limit, spent, remaining, warn, currency} or None (no cap).
        `pending`: cost of this request's earlier rounds, not visible in the log yet."""
        best = None
        for budget in self._tk_budgets(user, company):
            spent = budget._tk_spent() + pending
            remaining = budget.monthly_limit - spent
            if best is None or remaining < best['remaining']:
                best = {
                    'name': budget.name,
                    'limit': budget.monthly_limit,
                    'spent': round(spent, 6),
                    'remaining': round(remaining, 6),
                    'warn': budget.monthly_limit > 0
                    and spent >= budget.monthly_limit * (budget.warn_percent or 100) / 100.0,
                    'currency': budget.currency_id.name,
                    'user_cap': bool(budget.user_id),
                }
        return best

    @api.model
    def _tk_check(self, user, company, estimate, pending=0.0):
        """Refuse a call that could take a budget over its limit."""
        status = self._tk_status(user, company, pending)
        if status and status['spent'] + estimate > status['limit']:
            currency = self.env.ref('base.USD')
            money = lambda amount: format_amount(self.env, amount, currency)
            raise UserError(_(
                "This would go over the AI budget “%(name)s” for this month: %(spent)s spent of %(limit)s, "
                "and this request may cost up to %(estimate)s. An administrator can raise the limit in "
                "Settings > TechKhedut AI > Budgets.",
                name=status['name'], spent=money(status['spent']), limit=money(status['limit']),
                estimate=money(estimate)))
        return status
