# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Products",
    'summary': """Products on nonconformities, dispositions and complaints; product categories as supplier scope""",
    'description': """
     - A product on nonconformities, dispositions and complaints; its reference, description and unit fill in.
     - Repeat nonconformities found by product.
     - Product categories as the scope of a supplier approval.
     - Nonconformities and complaints on the product form.
     - Installs by itself when Inventory, Sales or Purchase bring the Products app.
    """,
    'category': 'Supply Chain/Quality',
    'version': '19.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'product'],
    'data': [
        'views/iso_product_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
