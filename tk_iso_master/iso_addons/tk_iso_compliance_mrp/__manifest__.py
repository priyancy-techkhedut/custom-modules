# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Manufacturing",
    'summary': """Raise a nonconformity from a manufacturing order; its NCRs on the order""",
    'description': """
     - "Raise NCR" on a manufacturing order: product, lot produced and quantity go to the nonconformity.
     - The order's nonconformities on the order.
     - Installs by itself when Manufacturing is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '19.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance_stock', 'mrp'],
    'data': [
        'views/iso_mrp_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
