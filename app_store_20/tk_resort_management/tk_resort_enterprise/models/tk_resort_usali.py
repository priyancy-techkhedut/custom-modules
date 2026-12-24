# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The USALI departmental P&L (plan 15.2, item 6), an Odoo accounting report: Accounting > Reporting > Resort P&L.

Each operated department (Rooms, Food and Beverage, Spa, Activities, Other) shows its revenue, its expenses and its
profit; the undistributed operating expenses (administrative and general, sales and marketing, property operation and
maintenance, utilities) come off the departmental profit: the gross operating profit. The amounts are the journal
items of the accounts carrying each line's tag (USALI: ...), which the accountant puts on the chart of accounts; the
app tags the income accounts that only one department uses. Below, the key figures: rooms available and sold (the
resort's own count of the closed nights, out-of-order units taken off), occupancy, ADR, RevPAR, GOPPAR."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, fields, models


class TkResortUsaliReportHandler(models.AbstractModel):
    _name = 'tk.resort.usali.report.handler'
    _inherit = 'account.report.custom.handler'
    _description = 'Resort P&L (USALI) Report Handler'

    def _tk_rooms(self, options, date_scope):
        """(rooms available, rooms sold) in the report's period, for its companies: the nights closed by the night
        audit (before each property's business date), as the revenue is posted then."""
        report = self.env['account.report'].browse(options['report_id'])
        date_from, date_to = report._get_date_bounds_info(options, date_scope)
        date_to = fields.Date.to_date(date_to)
        date_from = fields.Date.to_date(date_from) if date_from else date_to.replace(month=1, day=1)
        Snapshot = self.env['tk.resort.kpi.snapshot'].sudo()
        available = sold = 0
        for prop in self.env['tk.resort.property'].sudo().search(
                [('company_id', 'in', report.get_report_company_ids(options))]):
            last = min(date_to, (prop.business_date or fields.Date.context_today(self)) - timedelta(days=1))
            if last < date_from:
                continue
            dates = [date_from + timedelta(days=offset) for offset in range((last - date_from).days + 1)]
            available += sum(Snapshot._tk_capacity(prop, dates).values())
            sold += sum(units for units, _revenue in Snapshot._tk_books(prop, dates).values())
        return available, sold

    # 20.0: a custom engine is a '_report_engine_' method that answers a batch of formulas at once
    def _report_engine_tk_rooms_available(self, options, date_scope, formulas_dict, current_groupby, warnings=None):
        value = self._tk_rooms(options, date_scope)[0]
        return {expressions: {'result': value, 'has_sublines': False} for expressions in formulas_dict.values()}

    def _report_engine_tk_rooms_sold(self, options, date_scope, formulas_dict, current_groupby, warnings=None):
        value = self._tk_rooms(options, date_scope)[1]
        return {expressions: {'result': value, 'has_sublines': False} for expressions in formulas_dict.values()}

class AccountAccountTag(models.Model):
    _inherit = 'account.account.tag'

    @api.model
    def _tk_usali_suggest_tags(self, companies=None):
        """Tag the income accounts that only one operated department uses (its products'): an account shared by
        several departments is left to the accountant (tagging it twice would count it twice)."""
        departments = {
            'rooms': lambda company: self.env['tk.resort.unit.type'].sudo().search(
                [('property_id.company_id', '=', company.id)]).product_id,
            'spa': lambda company: self.env['tk.resort.spa.treatment'].sudo().search(
                [('company_id', '=', company.id)]).product_id,
            'activities': lambda company: self.env['tk.resort.activity'].sudo().search(
                [('company_id', '=', company.id)]).product_id,
        }
        usali = self.browse(self.env['ir.model.data'].sudo().search([
            ('module', '=', 'tk_resort_enterprise'), ('model', '=', 'account.account.tag')]).mapped('res_id'))
        tagged = self.browse()
        for company in companies or self.env['res.company'].search([]):
            users = defaultdict(set)
            for department, products in departments.items():
                for product in products(company).with_company(company):
                    account = product.product_tmpl_id._get_product_accounts()['income']
                    if account:
                        users[account].add(department)
            for account, used_by in users.items():
                if len(used_by) != 1:
                    continue
                tag = self.env.ref(f'tk_resort_enterprise.usali_tag_{next(iter(used_by))}_revenue')
                if not account.tag_ids & usali:
                    account.sudo().tag_ids = [(4, tag.id)]
                    tagged |= tag
        return tagged
