# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Inventory",
    'summary': """Lots on NCRs, quarantine, dispositions carried out as scrap, returns and rework transfers""",
    'description': """
     - A lot or serial number on nonconformities, dispositions and complaints; where the lot went (traceability).
     - Raise a nonconformity from a transfer or a lot; their NCRs on each.
     - A quarantine location per warehouse; move the affected stock into it from the NCR.
     - Approved dispositions carried out in Inventory: scrap, return to the supplier, transfers for rework, repair,
       regrading or use as is.
     - Lots possibly measured with an out-of-tolerance instrument, on its assessment.
     - Installs by itself when Inventory is installed (manufacturing orders: the Manufacturing add-on).
    """,
    'category': 'Supply Chain/Quality',
    'version': '20.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance_product', 'stock'],
    'data': [
        'views/iso_stock_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
