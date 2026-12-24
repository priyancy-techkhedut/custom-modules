# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Gantt Master – Enterprise Bridge | TechKhedut",
    'summary': """Gantt Master and the Odoo Enterprise Gantt show the same bars: one set of planned dates.""",
    'description': """
        Gantt Master - Enterprise Bridge
        ================================
        
        * Scheduled Start / Finish are the Enterprise planned dates (planned_date_begin / date_deadline)
        * The committed deadline moves to its own field, so scheduling never hides a missed deadline
        * Existing Gantt Master dates are moved into the Enterprise fields at install
        """,
    'category': 'Services/Project',
    'version': '19.0.1.0.1',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'depends': [
        'tk_gantt_neo',
        'project_enterprise',
    ],
    'data': [
        'views/project_task_views.xml',
    ],
    'pre_init_hook': 'pre_init_hook',
    'post_init_hook': 'post_init_hook',
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
}
