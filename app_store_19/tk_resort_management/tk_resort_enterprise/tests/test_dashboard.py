# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Resort dashboard: valid (Odoo checks every model and field of its pivots and charts in test mode), shown to
resort managers, editable."""
import json

from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortCase


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestDashboard(TkResortCase):

    def test_the_resort_dashboard(self):
        dashboard = self.env.ref('tk_resort_enterprise.dashboard_resort')
        data = json.loads(dashboard.spreadsheet_data)
        self.assertEqual(data['version'], '18.5.10')
        self.assertEqual({pivot['model'] for pivot in data['pivots'].values()},
                         {'tk.resort.kpi.snapshot', 'tk.resort.reservation'})
        # what Odoo validates when a spreadsheet is saved in test mode: every model, field and menu exists
        dashboard.write({'spreadsheet_data': json.dumps(data)})
        self.assertIn(self.env.ref('tk_resort.group_tk_resort_manager'), dashboard.group_ids)
        self.assertEqual(dashboard.action_edit_dashboard()['tag'], 'action_edit_dashboard')
