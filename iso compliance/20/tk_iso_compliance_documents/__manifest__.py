# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Documents",
    'summary': """Effective controlled documents in the Documents app, read-only, a folder per document type""",
    'description': """
     - An "ISO Documents" folder per company with a folder per document type, readable by every employee.
     - When a version becomes effective its file (or its PDF) is filed there, tagged "Effective"; the version it
       replaces is tagged "Superseded", an obsolete one "Obsolete". Nothing is filed before approval.
     - The controlled copy stays in ISO Compliance: Documents holds a read-only mirror for people who look there.
     - Installs by itself when Documents is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '20.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'documents'],
    'data': [
        'data/documents_tag_data.xml',
        'views/iso_documents_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
