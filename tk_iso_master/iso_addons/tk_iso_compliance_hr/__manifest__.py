# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Employees and Skills",
    'summary': """Roles linked to job positions, qualifications from employee skills, competence on the employee""",
    'description': """
     - ISO roles linked to job positions: add the employees of a position in one click.
     - A competence mapped to an Odoo skill: qualifications follow the employees' skills and their validity.
     - Qualifications and competence gaps on the employee form.
     - Installs by itself when Employees and Skills are installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '19.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'hr_skills'],
    'data': [
        'data/ir_cron.xml',
        'views/iso_hr_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
