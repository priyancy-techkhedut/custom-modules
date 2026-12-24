# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Dashboards",
    'summary': """Ready-made quality dashboard in Odoo Dashboards: NCRs, CAPAs, complaints, audit findings, cost of quality""",
    'description': """
     - A quality dashboard in the Dashboards app, filtered by period.
     - Nonconformities by month and severity, corrective actions by status, complaints by month, audit findings by
       grade and cost of quality by category.
     - Shown to ISO managers and top management.
     - Installs by itself when Dashboards is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'spreadsheet_dashboard'],
    'data': [
        'data/dashboards.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'uninstall_hook': 'uninstall_hook',
    'currency': 'USD',
}
