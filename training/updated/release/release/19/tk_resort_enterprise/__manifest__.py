# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Resort Management for Enterprise | TechKhedut",
    'summary': """Resort Management on Odoo Enterprise: staff shifts from the forecast with Planning, online booking
    of spa treatments and activities with Appointment, cards and contracts signed with Sign, Gantt, Map and Cohort
    views.""",
    'description': """
Resort Management for Enterprise
================================
An add-on to Resort Management (tk_resort) for resorts on Odoo Enterprise.

* Staffing from the forecast: open shifts for housekeeping, the front desk, guides and therapists, from the
  forecast, the arrivals and departures, the activity sessions and the spa bookings (Planning)
* Online booking pages for spa treatments and activities, offering only what the resort can take (therapists,
  rooms, seats left) and charged to the stay's folio (Appointment)
* Registration cards, event quotations, group and owner contracts signed with Odoo Sign
* Gantt views of venues, activity sessions, spa rooms and repairs; properties and meeting points on a map;
  repeat-guest cohorts
""",
    'category': 'Services/Resort',
    'assets': {
        'pos_preparation_display.assets': [
            'tk_resort_enterprise/static/src/prep_display/**/*',
        ],
    },
    'version': '19.0.1.1.0',
    'post_init_hook': '_tk_resort_enterprise_post_init',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'depends': [
        'tk_resort',
        'planning',
        'appointment',
        'website_appointment',
        'sign',
        'whatsapp',
        'documents',
        'knowledge',
        'account_reports',
        'spreadsheet_dashboard_edition',
        'pos_restaurant_preparation_display',
        'web_gantt',
        'web_map',
        'web_cohort',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/tk_resort_enterprise_security.xml',
        'data/tk_resort_enterprise_data.xml',
        'data/tk_resort_documents_data.xml',
        'data/tk_resort_knowledge_data.xml',
        'data/tk_resort_usali_report.xml',
        'data/tk_resort_dashboard_data.xml',
        'views/tk_resort_enterprise_views.xml',
        'views/tk_resort_staffing_views.xml',
        'views/tk_resort_sign_views.xml',
        'views/tk_resort_spa_online_views.xml',
        'views/tk_resort_whatsapp_views.xml',
        'views/tk_resort_documents_views.xml',
        'views/tk_resort_knowledge_views.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
}
