# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Surveys",
    'summary': """Satisfaction survey after a complaint, a quality culture survey, their scores as KPIs""",
    'description': """
     - A satisfaction survey is sent when a complaint is closed; its score shows on the complaint (9.1.2).
     - An anonymous quality culture survey for employees.
     - Both scores as KPIs, to approve like any KPI.
     - Installs by itself when Surveys is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'survey'],
    'data': [
        'data/survey_data.xml',
        'data/company_data.xml',
        'views/iso_survey_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
