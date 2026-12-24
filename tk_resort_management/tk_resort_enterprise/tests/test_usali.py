# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The USALI departmental P&L: departments by account tag, gross operating profit, key figures."""
from datetime import timedelta

from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestUsali(TkResortFolioCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.report = cls.env.ref('tk_resort_enterprise.usali_report')
        tag = lambda name: cls.env.ref(f'tk_resort_enterprise.usali_tag_{name}')
        Account = cls.env['account.account']
        cls.rooms_revenue, cls.spa_revenue, cls.rooms_cost, cls.power = Account.create([
            {'name': 'Room revenue', 'code': '700100', 'account_type': 'income', 'tag_ids': [(6, 0, tag('rooms_revenue').ids)]},
            {'name': 'Spa revenue', 'code': '700200', 'account_type': 'income', 'tag_ids': [(6, 0, tag('spa_revenue').ids)]},
            {'name': 'Housekeeping wages', 'code': '600100', 'account_type': 'expense', 'tag_ids': [(6, 0, tag('rooms_expense').ids)]},
            {'name': 'Electricity', 'code': '600900', 'account_type': 'expense', 'tag_ids': [(6, 0, tag('utilities').ids)]}])
        cls.misc = cls.env['account.journal'].search([('type', '=', 'general'), ('company_id', '=', cls.env.company.id)],
                                                    limit=1)
        cls.bank_account = cls.bank.default_account_id

    def entry(self, account, amount, day=0):
        """A posted entry: income credited (amount > 0 is revenue), expenses debited."""
        revenue = account.account_type == 'income'
        move = self.env['account.move'].create({
            'move_type': 'entry', 'journal_id': self.misc.id, 'date': self.day(day),
            'line_ids': [(0, 0, {'account_id': account.id, 'debit': 0 if revenue else amount,
                                 'credit': amount if revenue else 0}),
                         (0, 0, {'account_id': self.bank_account.id, 'debit': amount if revenue else 0,
                                 'credit': 0 if revenue else amount})]})
        move.action_post()
        return move

    def values(self):
        """{line code: amount} of the report for the month of the business date."""
        start = self.today.replace(day=1)
        end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        options = self.report.get_options({'date': {'date_from': str(start), 'date_to': str(end),
                                                    'mode': 'range', 'filter': 'custom'}})
        codes = {line.id: line.code for line in self.env['account.report.line'].search(
            [('report_id', '=', self.report.id)])}
        result = {}
        for line in self.report._get_lines(options):
            line_id = self.report._get_res_id_from_line_id(line['id'], 'account.report.line')
            if codes.get(line_id) and line['columns']:
                result[codes[line_id]] = line['columns'][0]['no_format']
        return result

    def test_departments_and_gross_operating_profit(self):
        self.entry(self.rooms_revenue, 1000)
        self.entry(self.rooms_cost, 300)
        self.entry(self.spa_revenue, 200)
        self.entry(self.power, 100)
        values = self.values()
        self.assertEqual((values['ROOMS_REV'], values['ROOMS_EXP'], values['ROOMS']), (1000, 300, 700))
        self.assertEqual((values['SPA'], values['REVENUE']), (200, 1200))
        self.assertEqual((values['DEPT'], values['UNDIST'], values['GOP']), (900, 100, 800))

    def test_key_figures_follow_the_closed_nights(self):
        self.in_house(nights=3)
        self.audit()
        self.audit()                                   # two nights closed: the business date is day 2
        self.entry(self.rooms_revenue, 400)
        Snapshot = self.env['tk.resort.kpi.snapshot']
        available = sum(Snapshot._tk_capacity(self.property, [self.day(0), self.day(1)]).values())
        values = self.values()
        self.assertEqual((values['ROOMS_SOLD'], values['ROOMS_AVAILABLE']), (2, available))
        self.assertAlmostEqual(values['ADR'], 200.0)
        self.assertAlmostEqual(values['REVPAR'], 400.0 / available)
        self.assertAlmostEqual(values['OCCUPANCY'], 2 * 100.0 / available)
        self.assertAlmostEqual(values['GOPPAR'], values['GOP'] / available)

    def test_no_night_closed_no_division_by_zero(self):
        values = self.values()
        self.assertEqual((values['ROOMS_AVAILABLE'], values['ROOMS_SOLD']), (0, 0))
        self.assertFalse(values['ADR'])

    def test_income_accounts_of_one_department_are_tagged(self):
        spa = self.env['account.account'].create({'name': 'Spa treatments', 'code': '700300',
                                                  'account_type': 'income'})
        product = self.env['product.product'].create({'name': 'Massage', 'type': 'service',
                                                      'property_account_income_id': spa.id})
        self.env['tk.resort.spa.treatment'].create({'name': 'Massage', 'property_id': self.property.id,
                                                    'product_id': product.id, 'duration': 60})
        self.env['account.account.tag']._tk_usali_suggest_tags()
        self.assertEqual(spa.tag_ids, self.env.ref('tk_resort_enterprise.usali_tag_spa_revenue'))
