# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Planning",
    'summary': """Audit teams and calibrations planned as shifts in Planning""",
    'description': """
     - "Plan in Planning" on an audit: a shift with the role "Auditor" for every team member who is an employee, over
       the audit's days; planning again replaces them. Members without an employee are named in the chatter.
     - "Plan Calibration" on measuring equipment: a shift with the role "Calibration" for its responsible on the due
       date.
     - Installs by itself when Planning is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '20.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'planning'],
    'data': [
        'data/planning_role_data.xml',
        'views/iso_planning_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
