# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Knowledge",
    'summary': """Effective procedures and work instructions published as read-only Knowledge articles""",
    'description': """
     - An "ISO Procedures" article per company; under it, one locked, read-only article per controlled document
       whose type is published, showing the effective revision.
     - A new effective revision replaces the article's text; a withdrawn document's article is archived.
     - Each article states its revision and date and links back to the controlled document.
     - Installs by itself when Knowledge is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'knowledge'],
    'data': [
        'views/iso_knowledge_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
