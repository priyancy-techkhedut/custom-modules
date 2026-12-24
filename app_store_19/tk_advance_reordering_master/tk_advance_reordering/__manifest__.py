# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Advance Reordering",
    'summary': """Order the right quantity at the right time: real demand without empty-shelf days and one-off orders,
    order levels that follow the forecast, a purchase planner by vendor within a weekly budget, planned demand, PDFs,
    a dashboard and an optional AI second opinion""",
    'description': """
     - Real demand per product and warehouse: days with an empty shelf are not counted as "no demand", one-off
       orders are cut, returns are taken off.
     - Five ways of guessing, each tested on the last 3 months; the closest one is used, with how close it came.
     - Order levels (minimum and maximum) from the guess, the vendor's real delivery days and a buffer per class
       A, B and C; each reordering rule keeps Odoo's levels, compares only, or follows the forecast.
     - Big changes wait for a manager; every change can be undone.
     - Today: what to order now, what runs out before delivery, too much stock, move stock between warehouses first.
     - Product story: demand chart, stock in the next 60 days, and how each number was made, in plain words.
     - Purchase Planner by vendor: weekly buying budget, vendor minimum, price breaks, order days, real delivery days.
     - Planned demand: promotions, big orders, new products that sell like another one, last buy.
     - PDFs: Reordering Report, Purchase Plan per vendor, Too Much Stock; weekly plan by e-mail.
     - Dashboard: money to order, missed sales, money in too much stock, vendors on time, how good the guesses are.
     - Optional AI second opinion with your own Claude, ChatGPT or Gemini key.
     - Seven colour palettes, light and dark. Community and Enterprise, on top of Odoo's own reordering rules.
    """,
    'category': 'Inventory/Inventory',
    'version': '19.0.1.0.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'license': 'OPL-1',
    'depends': ['purchase_stock'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'security/ir_rules.xml',
        'data/ir_cron_data.xml',
        'views/reorder_profile_views.xml',
        'views/today_views.xml',
        'views/planned_views.xml',
        'views/ai_views.xml',
        'views/res_config_settings_views.xml',
        'report/reorder_report_layout.xml',
        'report/reorder_report.xml',
        'report/reorder_documents.xml',
        'wizard/reorder_report_wizard_views.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_advance_reordering/static/src/backend/reorder_theme.scss',
            'tk_advance_reordering/static/src/backend/reorder_theme.js',
            'tk_advance_reordering/static/src/backend/reorder_app.js',
            'tk_advance_reordering/static/src/backend/reorder_app.scss',
            'tk_advance_reordering/static/src/backend/reorder_ui.scss',
            'tk_advance_reordering/static/src/backend/today_board.js',
            'tk_advance_reordering/static/src/backend/today_board.xml',
            'tk_advance_reordering/static/src/backend/fields.js',
            'tk_advance_reordering/static/src/backend/planner.js',
            'tk_advance_reordering/static/src/backend/planner.xml',
            'tk_advance_reordering/static/src/dashboard/dashboard.js',
            'tk_advance_reordering/static/src/dashboard/dashboard.xml',
            'tk_advance_reordering/static/src/dashboard/dashboard.scss',
            'tk_advance_reordering/static/src/settings/*',
        ],
        'web.report_assets_common': [
            'tk_advance_reordering/static/src/report/reorder_report.scss',
        ],
    },
    'demo': [
        'demo/demo_data.xml',
    ],
    'installable': True,
    'application': True,
}
