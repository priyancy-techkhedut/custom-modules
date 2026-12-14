# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Gantt",
    'summary': """Audit schedule and calibration schedule as Gantt charts""",
    'description': """
     - Audit Schedule: audits on their planned days, by programme or lead auditor; move them in the chart.
     - Calibration Schedule: measuring equipment on its next calibration date, overdue ones in red.
     - Installs by itself with the Gantt view of Odoo Enterprise.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'web_gantt'],
    'data': [
        'views/iso_gantt_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
