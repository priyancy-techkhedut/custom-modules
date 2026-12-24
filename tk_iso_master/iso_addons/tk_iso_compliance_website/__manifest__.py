# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Website",
    'summary': """Public complaint form and the speak-up page on your website""",
    'description': """
     - A public complaint form on the website (/complaint): files checked, protected against bots and floods;
       the customer gets the reference and the usual acknowledgement.
     - The anonymous speak-up page shown in the website's layout, with its menu entries.
     - Installs by itself when Website is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '19.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'website'],
    'data': [
        'views/website_templates.xml',
        'data/website_menu_data.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
