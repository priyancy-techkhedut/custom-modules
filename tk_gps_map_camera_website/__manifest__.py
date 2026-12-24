# -*- coding: utf-8 -*-
# Copyright 2024-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.

{
    'name': 'GPS Map Camera Website',
    'version': '1.0.0',
    'category': 'Website',
    'summary': 'GPS Camera: Map & Timestamp - website landing page & policy pages',
    'description': """
        Website module for the GPS Camera: Map & Timestamp mobile app.
        Provides the main landing page and all legal/policy pages:
        - Home (/)
        - Privacy Policy (/privacy-policy)
        - Terms & Conditions (/terms-conditions)
        - GDPR (/gdpr-policy)
        - Cookie Policy (/cookie-policy)
        Also serves /robots.txt, /app-ads.txt, and /sitemap.xml dynamically.
    """,
    'author': 'TechKhedut',
    'website': 'https://www.techkhedut.com',
    'license': 'OPL-1',
    'depends': [
        'web',
        'website',
    ],
    'data': [
        'views/res_company_view.xml',
        'views/res_config_settings_views.xml',
        'views/header.xml',
        'views/footer.xml',
        'views/home.xml',
        'views/privacy_policy.xml',
        'views/terms_conditions.xml',
        'views/gdpr.xml',
        'views/cookie_policy.xml',
    ],
    'assets': {
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
