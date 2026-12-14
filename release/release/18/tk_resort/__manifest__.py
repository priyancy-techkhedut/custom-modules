# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "Resort Management | TechKhedut",
    'summary': """Run a resort on Odoo: a tape chart of rooms, villas, tents and cabanas, a booking site with a trip
    builder, iCal calendars and an open channel API, folios with night audit, housekeeping, outlets with charge to
    room, all-inclusive, activities, spa, events, travel agents, loyalty, and a forecast with rate advice.""",
    'description': """
Resort Management
=================
A resort operating system for Odoo Community and Enterprise. Free to run: no paid service behind it.

* Several properties, each with its own time zone, check-in and check-out times and business date; one search
  across all of them at the desk
* Unit types for rooms, suites, villas, cottages, tents and day-use cabanas; multi-key villas, connecting rooms
* Rate plans (own or derived prices), restrictions, a Rates & Availability grid, cancellation policies, tourist taxes
* An availability ledger that refuses double bookings; holds, groups and blocks with cut-off
* A tape chart: drag to move, stretch to extend, click to book; live housekeeping status
* Folios per payer with routing, deposits, invoices at check-out, city ledger, night audit with a business date
* Check-in and check-out, registration cards with a signature, room moves
* Housekeeping and repairs, with an offline staff app for phones
* Meal plans and packages, all-inclusive entitlements and wristbands, Point of Sale charge to room, room service,
  a leakage report
* Activities (sessions, guides, equipment, waivers, weather alerts), spa (therapists, rooms), events and banquet
  event orders
* A booking site on Odoo Website: search, trip builder (stay, activities, spa), deposit paid online with your own
  payment provider
* Channels: iCal calendars per unit for OTAs (in and out, units kept back, overbookings as conflicts), an open
  REST API with signed webhooks for channel managers
* Travel agents and their commission, billed after departure
* Self check-in on a lobby kiosk and online before arrival: passport read by the camera (in the browser, nothing
  sent anywhere), signature, payment on the guest's phone, room number and guest pass
* A guest app on the guest's phone, from a private link: requests, room service, activities and spa, the bill,
  messages with the front desk, express check-out, notifications
* Guest 360, the resort map (your own site plan, units coloured live) and the Control Room: a live console of the
  resort for its managers (its health, what needs attention, tonight, the month), light or dark, in five colours
* Guest requests routed to housekeeping or maintenance, stay ratings after check-out, guest reviews answered by
  e-mail
* A forecast of occupancy and room revenue for the year ahead, learnt from your own bookings, with the public
  holidays of 250 countries; rate advice from it, applied by hand or every night
* Upgrade offers ranked by how likely the guest says yes, in the guest app and Guest 360
* Housekeeping rounds planned in one click: balanced, zone by zone, arrivals first
* Loyalty points on stays with Odoo Loyalty, folios paid from eWallets
* Owners: revenue share, rental pool or fixed rent, owner stays, monthly statements paid by vendor bill, an owners'
  portal with their calendar and statements
* Built for size: 1,000 units on the tape chart in under a second, the night audit of 1,000 units in seconds
* Nothing tied to one country: categories, amenities, VIP levels and tags are records you edit
""",
    'category': 'Services/Resort',
    'version': '18.0.1.10.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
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
        'security/ir.model.access.csv',
        'security/tk_resort_reservation_security.xml',
        'security/tk_resort_frontdesk_security.xml',
        'security/tk_resort_housekeeping_security.xml',
        'security/tk_resort_package_security.xml',
        'security/tk_resort_activity_security.xml',
        'security/tk_resort_distribution_security.xml',
        'security/tk_resort_owner_security.xml',
        # Data
        'data/base/tk_resort_data.xml',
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
            ('remove', 'tk_resort/static/src/shared/**/*'),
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
            'web/static/src/libs/fontawesome/css/font-awesome.css',
            'tk_resort/static/src/frontdesk/checkin/**/*',
        ],
        'web.assets_frontend': [
            'tk_resort/static/src/shared/**/*',
            'tk_resort/static/src/website/**/*',
            'tk_resort/static/src/guest_app/**/*',
            'tk_resort/static/src/owner/**/*',
        ],
        'point_of_sale._assets_pos': [
            'tk_resort/static/src/pos/**/*',
        ],
        'web.assets_tests': [
            'tk_resort/static/tests/tours/**/*.js',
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
    'images': ['static/description/banner.png'],
    'license': 'OPL-1',
    'installable': True,
    'application': True,
    'auto_install': False,
    'price': 299,
    'currency': 'USD',
}
