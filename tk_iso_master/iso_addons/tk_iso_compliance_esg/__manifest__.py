# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - ESG",
    'summary': """Carbon emissions from Odoo ESG as KPIs for ISO 14001 objectives""",
    'description': """
     - Odoo ESG's carbon emissions become KPIs: scope 1, scope 2, scope 3 and total, in tonnes of CO2e per month.
     - The KPIs are created to approve, like every KPI: set a target and link them to environmental objectives.
     - Whoever approves or reads them needs read access to ESG.
     - Installs by itself when ESG is installed (it needs Accounting).
    """,
    'category': 'Supply Chain/Quality',
    'version': '20.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'esg'],
    'data': [
        'data/company_data.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
