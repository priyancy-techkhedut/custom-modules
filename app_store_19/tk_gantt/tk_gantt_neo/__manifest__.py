# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Gantt Master | TechKhedut",
    'summary': """Critical path, total and free float, workload in hours on real calendars, resource
    levelling, baselines with variance, earned value (SPI, CPI, S-curve) and PDF / Excel export for Odoo
    Project.""",
    'description': """
        Gantt Master
        ============
        The scheduling engine Odoo Project never had.
        
        * Critical path method on working calendars: four link types with lag and lead, eight constraint
          types, deadlines, auto or manual scheduling, automatic or previewed rescheduling
        * Total and free float, negative float, driving path, project summary
        * Fast Gantt chart (10,000 tasks): drag, resize, link, keyboard, undo / redo, conflict handling
        * Workload in hours for people and equipment, net of time off and other projects; resource
          levelling with a preview; effort-driven durations
        * Baselines with ghost bars and variance in working days
        * Earned value: hourly costs per person, equipment or assignment, fixed costs, cost baselines;
          PV, EV, AC, SPI, CPI, EAC, ETC, VAC, TCPI, weekly snapshots and the S-curve. With Timesheets,
          the timesheets are the actual cost and the employee's hourly cost is the rate
        * PDF (A3 / A4), PNG, SVG and Excel exports; audit log of every schedule change
        * Keeps Odoo's Blocked By, deadlines, assignees and allocated time in sync; on Enterprise, shares
          the planned dates of the native Gantt (bridge module)
        * Nine themes (WCAG 2.2 AA, High Contrast AAA); English, Spanish, French, Arabic, Portuguese,
          German; right-to-left layouts
        """,
    'category': 'Services/Project',
    'version': '19.0.1.2.1',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'depends': [
        'project',
        'resource',
        'web',
        'mail',
    ],
    'data': [
        # Security
        'security/tk_gantt_neo_security.xml',
        'security/ir.model.access.csv',
        'security/tk_gantt_evm_security.xml',
        # Data
        'data/ir_config_parameter_data.xml',
        'data/tk_gantt_theme_data.xml',
        'data/tk_gantt_column_data.xml',
        'data/ir_cron_data.xml',
        # Wizards
        'wizard/tk_gantt_reschedule_wizard_views.xml',
        'wizard/tk_gantt_level_wizard_views.xml',
        'wizard/tk_gantt_baseline_wizard_views.xml',
        'report/tk_gantt_report.xml',
        # Views
        'views/tk_gantt_link_views.xml',
        'views/tk_gantt_assignment_views.xml',
        'views/tk_gantt_baseline_views.xml',
        'views/tk_gantt_theme_views.xml',
        'views/tk_gantt_column_views.xml',
        'views/tk_gantt_view_config_views.xml',
        'views/tk_gantt_change_log_views.xml',
        'views/project_task_views.xml',
        'views/project_project_views.xml',
        'views/res_config_settings_views.xml',
        'views/tk_gantt_client_action.xml',
        # Menus
        'views/tk_gantt_evm_snapshot_views.xml',
        'views/project_project_evm_views.xml',
        'views/project_task_evm_views.xml',
        'views/resource_resource_views.xml',
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_gantt_neo/static/src/**/*.js',
            'tk_gantt_neo/static/src/**/*.xml',
            'tk_gantt_neo/static/src/**/*.scss',
        ],
        'web.assets_unit_tests': [
            'tk_gantt_neo/static/tests/helpers/**/*.js',
            'tk_gantt_neo/static/tests/**/*.test.js',
        ],
        'web.assets_tests': [
            'tk_gantt_neo/static/tests/tours/**/*.js',
        ],
    },
    'demo': [
        'demo/tk_gantt_demo.xml',
        'demo/tk_gantt_evm_demo.xml',
    ],
    'post_init_hook': 'post_init_hook',
    'images': ['static/description/banner.png'],
    'license': 'OPL-1',
    'installable': True,
    'application': True,
    'auto_install': False,
    'price': 189,
    'currency': 'USD',
}
