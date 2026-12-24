# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import api, models
from odoo.exceptions import UserError


class TkResortOwnerContract(models.Model):
    _inherit = 'tk.resort.owner.contract'

    @api.model
    def _tk_demo_owners(self):
        """Demo: an owner stay ahead, an expense, last month's statements (Henrik's sent: see his portal)."""
        henrik = self.env.ref('tk_resort.contract_azl_henrik', raise_if_not_found=False)
        if not henrik:
            return True
        prop = henrik.property_id
        for offset in range(20, 80, 5):  # the first free week ahead
            start = prop.business_date + timedelta(days=offset)
            try:
                with self.env.cr.savepoint():
                    henrik._tk_book_owner_stay(henrik.unit_ids[-1:], start, start + timedelta(days=4),
                                               note=self.env._("Arriving on the evening boat."))
                break
            except UserError:
                continue
        lucia = self.env.ref('tk_resort.contract_azl_lucia')
        end = prop.business_date.replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
        self.env['tk.resort.owner.expense'].create({
            'contract_id': lucia.id, 'unit_id': lucia.unit_ids[:1].id, 'date': end,
            'name': self.env._("Electricity and water"), 'amount': 120.0})
        Statement = self.env['tk.resort.owner.statement']
        for contract in self.search([('state', '=', 'active')]):
            statement = Statement._tk_make(contract, start, end)
            if contract == henrik:
                self._tk_demo_owner_year(henrik, start)
        return True

    @api.model
    def _tk_demo_owner_year(self, contract, last_month):
        """Six months of statements sent to Henrik, as a resort in its second year has: his earnings on the portal.
        The figures are his two bungalows' nights sold, at his share of the room revenue."""
        Statement = self.env['tk.resort.owner.statement']
        share = contract.owner_percent / 100
        for months, (nights, revenue) in enumerate(((44, 21120), (36, 16200), (29, 12760), (41, 19270), (34, 15300),
                                                    (38, 17480))):
            start = last_month - relativedelta(months=months)
            statement = Statement._tk_make(contract, start, start + relativedelta(months=1, days=-1))
            # sent without the e-mail: its PDF needs a running server, and an install has none
            statement.write({'state': 'sent', 'nights_sold': nights, 'nights_available': 60, 'line_ids': [
                (5, 0, 0),
                (0, 0, {'kind': 'revenue', 'name': self.env._("Room revenue"), 'nights': nights, 'amount': revenue}),
                (0, 0, {'kind': 'split', 'name': self.env._("Resort's share"), 'amount': -revenue * (1 - share)}),
            ]})
            statement._portal_ensure_token()
