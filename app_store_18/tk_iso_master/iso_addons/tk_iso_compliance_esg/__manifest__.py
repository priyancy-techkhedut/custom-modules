# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - ESG",
    'summary': """Carbon emissions as KPIs for ISO 14001 objectives (Odoo 18, no ESG app needed)""",
    'description': """
     - Record carbon emissions (activity x emission factor = tonnes of CO2e) under Safety and Environment.
     - The emissions become KPIs: scope 1, scope 2, scope 3 and total, in tonnes of CO2e per month.
     - The KPIs are created to approve, like every KPI: set a target and link them to environmental objectives.
     - Odoo 18 has no ESG app, so this add-on keeps its own emission entries; managers and top management read them.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance'],
    'data': [
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        'views/iso_esg_view.xml',
        'data/company_data.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
    'currency': 'USD',
}
