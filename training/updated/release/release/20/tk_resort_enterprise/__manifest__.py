# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Resort Management Enterprise Add-on | Resort Staff Planning | Spa & Activity Online Booking | Sign | WhatsApp | USALI Report",
    'description': """
        - Add-on for Resort Management on Odoo Enterprise
        - Staff Shifts from the Forecast (Planning)
        - Spa Treatments & Activities Booked Online (Appointment)
        - Registration Cards & Contracts Signed Online (Sign)
        - WhatsApp Messages to Guests
        - Resort P&L in USALI Format (Accounting Reports)
        - Resort Documents & Procedures (Documents, Knowledge)
        - Resort Dashboard (Spreadsheet)
        - Room Service on the Kitchen Display
        - Gantt, Map & Cohort Views
    """,
    'summary': """Resort Management on Odoo Enterprise: staff shifts from the forecast, spa and activities booked
    online, cards and contracts signed online, WhatsApp, a USALI P&L, a resort dashboard, the kitchen display, Gantt,
    Map and Cohort views""",
    'version': "1.0",
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'category': 'Services/Resort',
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
        'security/ir.access.csv',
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
    'assets': {
        'pos_preparation_display.assets': [
            'tk_resort_enterprise/static/src/prep_display/**/*',
        ],
    },
    'post_init_hook': '_tk_resort_enterprise_post_init',
    'images': ['static/description/cover.gif'],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
    'price': 99,
    'currency': 'USD',
}
