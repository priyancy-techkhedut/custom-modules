# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Gantt Master – MS Project & Primavera | TechKhedut",
    'summary': """Import MS Project XML and Primavera P6 XER plans into Gantt Master: map calendars and people,
    preview the result, import, undo. Export projects to MS Project and milestones to calendar apps.""",
    'description': """
        Gantt Master – MS Project & Primavera
        =====================================
        
        * Import MS Project XML (every version since 2002: File > Save As > XML) and Primavera P6 XER files
        * Tasks, summary tasks (WBS), milestones, links with type and lag, constraints, deadlines, progress,
          actual dates, calendars with their days off, resources, assignments and the baseline
        * Mapping step: their calendars to your working times, their resources to your users and resources
        * Preview: the whole import runs, the scheduler included, and is rolled back; it shows how Gantt Master's
          dates compare with the file's, task by task
        * Every import creates a new project, all or nothing; an import can be undone
        * Export a project to MS Project XML (round trip checked), milestones to iCalendar (Outlook, Google,
          Apple) as a file or as a feed that follows the schedule
        """,
    'category': 'Services/Project',
    'version': '18.0.1.0.1',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'depends': ['tk_gantt_neo'],
    'data': [
        'security/ir.model.access.csv',
        'security/tk_gantt_exchange_security.xml',
        'views/tk_gantt_exchange_templates.xml',
        'views/tk_gantt_exchange_job_views.xml',
        'views/project_project_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_gantt_neo_exchange/static/src/**/*.js',
            'tk_gantt_neo_exchange/static/src/**/*.xml',
            'tk_gantt_neo_exchange/static/src/**/*.scss',
        ],
    },
    'images': ['static/description/banner.png'],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
    'price': 69,
    'currency': 'USD',
}
