# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Resort Management | Hotel Management | Online Booking Engine | Front Desk | Housekeeping | Spa & Activities | All Inclusive | Villa & Glamping",
    'description': """
        - Resort & Hotel Management
        - Multi Property
        - Tape Chart & Reservations
        - Rate Plans, Restrictions & Availability Grid
        - Online Booking Engine & Trip Builder
        - Group Bookings & Allotments
        - Check-in, Check-out & Registration Cards
        - Self Check-in Kiosk & Online Check-in
        - Folios, Deposits, City Ledger & Night Audit
        - Housekeeping & Maintenance
        - Meal Plans, Packages & All Inclusive
        - Restaurant & Room Service (Point of Sale)
        - Activities, Spa & Events
        - Guest App & Guest Requests
        - iCal Channels, Channel API & Travel Agents
        - Loyalty & Guest Reviews
        - Owners Portal & Owner Statements
        - Forecast & Rate Advice
        - Control Room Dashboard
    """,
    'summary': """Run a resort, hotel, villas or glamping site: tape chart, booking engine, front desk, folios and
    night audit, housekeeping, restaurant and room service, spa, activities, events, guest app, owners and a live
    Control Room""",
    'version': "1.0",
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'category': 'Services/Resort',
    'depends': [
        'mail',
        'account_payment',
        'hr',
        'maintenance',
        'pos_restaurant',
        'pos_self_order',
        'website',
        'loyalty',
        'rating',
    ],
    'data': [
        # Security
        'security/tk_resort_security.xml',
        'security/ir.access.csv',
        # Data
        'data/base/tk_resort_data.xml',
        'data/base/tk_resort_portal_entry_data.xml',
        'data/reservation/tk_resort_reservation_data.xml',
        'data/reservation/mail_template_data.xml',
        'data/folio/tk_resort_folio_data.xml',
        'data/frontdesk/tk_resort_frontdesk_data.xml',
        'data/housekeeping/tk_resort_housekeeping_data.xml',
        'data/package/tk_resort_package_data.xml',
        'data/activity/tk_resort_activity_data.xml',
        'data/distribution/tk_resort_distribution_data.xml',
        'data/distribution/tk_resort_website_data.xml',
        'data/guest_app/tk_resort_guest_app_data.xml',
        'data/insight/tk_resort_insight_data.xml',
        # Reports
        'report/reservation/tk_resort_reservation_report.xml',
        'report/reservation/tk_resort_group_report.xml',
        'report/folio/tk_resort_folio_report.xml',
        'report/package/tk_resort_wristband_report.xml',
        'report/pos/tk_resort_room_service_report.xml',
        'report/event/tk_resort_event_report.xml',
        'report/owner/tk_resort_owner_statement_report.xml',
        'report/owner/tk_resort_owner_contract_report.xml',
        'report/frontdesk/tk_resort_registration_report.xml',
        # Data that refers to reports
        'data/event/tk_resort_event_data.xml',
        'data/owner/tk_resort_owner_data.xml',
        # Views
        'views/base/tk_resort_mail_layout.xml',
        'views/base/tk_resort_property_views.xml',
        'views/base/tk_resort_holiday_views.xml',
        'views/base/tk_resort_zone_views.xml',
        'views/base/tk_resort_amenity_views.xml',
        'views/base/tk_resort_unit_category_views.xml',
        'views/base/tk_resort_unit_type_views.xml',
        'views/base/tk_resort_unit_views.xml',
        'views/base/tk_resort_guest_views.xml',
        'views/base/res_config_settings_views.xml',
        'views/reservation/tk_resort_rate_plan_views.xml',
        'views/reservation/tk_resort_restriction_views.xml',
        'views/reservation/tk_resort_reservation_views.xml',
        'views/reservation/tk_resort_group_views.xml',
        'views/reservation/tk_resort_wizard_views.xml',
        'views/reservation/res_config_settings_views.xml',
        'views/reservation/tk_resort_unit_block_views.xml',
        'views/reservation/tk_resort_guest_request_views.xml',
        'views/folio/tk_resort_folio_views.xml',
        'views/frontdesk/tk_resort_frontdesk_views.xml',
        'views/frontdesk/tk_resort_stays_views.xml',
        'views/frontdesk/tk_resort_checkin_templates.xml',
        'views/frontdesk/tk_resort_kiosk_views.xml',
        'views/frontdesk/tk_resort_review_views.xml',
        'views/housekeeping/tk_resort_housekeeping_views.xml',
        'views/housekeeping/hk_app_templates.xml',
        'views/maintenance/tk_resort_maintenance_views.xml',
        'views/package/tk_resort_package_views.xml',
        'views/pos/tk_resort_pos_views.xml',
        'views/insight/tk_resort_leakage_views.xml',
        'views/insight/tk_resort_guest360_views.xml',
        'views/insight/tk_resort_map_views.xml',
        'views/insight/tk_resort_forecast_views.xml',
        'views/insight/tk_resort_rate_advice_views.xml',
        'views/insight/tk_resort_upsell_views.xml',
        'views/activity/tk_resort_activity_views.xml',
        'views/spa/tk_resort_spa_views.xml',
        'views/event/tk_resort_event_views.xml',
        'views/distribution/tk_resort_channel_views.xml',
        'views/distribution/tk_resort_agent_views.xml',
        'views/loyalty/tk_resort_loyalty_views.xml',
        'views/owner/tk_resort_owner_views.xml',
        'views/owner/tk_resort_owner_portal_templates.xml',
        'views/distribution/tk_resort_website_backend_views.xml',
        'views/distribution/tk_resort_website_templates.xml',
        'views/guest_app/tk_resort_guest_app_views.xml',
        'views/guest_app/tk_resort_guest_app_templates.xml',
        'views/guest_app/tk_resort_my_stays_templates.xml',
        # Menus
        'views/menu_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tk_resort/static/src/**/*.js',
            'tk_resort/static/src/**/*.xml',
            'tk_resort/static/src/**/*.scss',
            ('remove', 'tk_resort/static/src/pos/**/*'),
            ('remove', 'tk_resort/static/src/website/**/*'),
            ('remove', 'tk_resort/static/src/frontdesk/checkin/**/*'),
            ('remove', 'tk_resort/static/src/guest_app/**/*'),
            ('remove', 'tk_resort/static/src/owner/**/*'),
        ],
        # the self check-in app (kiosk, online check-in): its own page and bundle
        'tk_resort.assets_checkin': [
            ('include', 'web._assets_helpers'),
            ('include', 'web._assets_backend_helpers'),
            'web/static/src/scss/pre_variables.scss',
            'web/static/lib/bootstrap/scss/_variables.scss',
            'web/static/lib/bootstrap/scss/_variables-dark.scss',
            'web/static/lib/bootstrap/scss/_maps.scss',
            ('include', 'web._assets_bootstrap_backend'),
            ('include', 'web._assets_core'),
            ('include', 'web.icons_fonts'),
            'tk_resort/static/src/frontdesk/checkin/**/*',
        ],
        'web.assets_frontend': [
            'tk_resort/static/src/website/**/*',
            'tk_resort/static/src/guest_app/**/*',
            'tk_resort/static/src/owner/**/*',
        ],
        'point_of_sale._assets_pos': [
            'tk_resort/static/src/pos/**/*',
        ],
    },
    'demo': [
        'demo/base/tk_resort_demo.xml',
        'demo/reservation/tk_resort_reservation_demo.xml',
        'demo/folio/tk_resort_folio_demo.xml',
        'demo/housekeeping/tk_resort_housekeeping_demo.xml',
        'demo/package/tk_resort_package_demo.xml',
        'demo/pos/tk_resort_pos_demo.xml',
        'demo/activity/tk_resort_activity_demo.xml',
        'demo/spa/tk_resort_spa_demo.xml',
        'demo/event/tk_resort_event_demo.xml',
        'demo/distribution/tk_resort_distribution_demo.xml',
        'demo/loyalty/tk_resort_loyalty_demo.xml',
        'demo/insight/tk_resort_experience_demo.xml',
        'demo/insight/tk_resort_forecast_demo.xml',
        'demo/owner/tk_resort_owner_demo.xml',
        'demo/frontdesk/tk_resort_review_demo.xml',
    ],
    'post_init_hook': '_tk_resort_post_init',
    'images': ['static/description/cover.gif'],
    'license': 'OPL-1',
    'installable': True,
    'application': True,
    'auto_install': False,
    'price': 299,
    'currency': 'USD',
}
