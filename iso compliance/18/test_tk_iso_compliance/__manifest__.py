# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance Tests",
    'summary': """Test-only add-on: a dummy record that uses every ISO mixin. Never published.""",
    'description': """
     - One stateful record with workflow, lock, audited and signable mixins.
     - Tests for permits, guards, locks, field history, signatures and JSON-RPC bypass attempts.
    """,
    'category': 'Hidden/Tests',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'depends': ['tk_iso_compliance'],
    'data': [
        # Security
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        # Views
        'views/test_record_view.xml',
    ],
    'assets': {
        'web.assets_tests': [
            'test_tk_iso_compliance/static/tests/tours/**/*',
        ],
    },
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
}
