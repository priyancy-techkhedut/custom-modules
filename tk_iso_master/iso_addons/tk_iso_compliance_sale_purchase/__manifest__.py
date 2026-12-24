# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Sales and Purchase",
    'summary': """Complaints and NCRs on orders; purchase orders checked against the approved supplier list""",
    'description': """
     - Register a customer complaint from a sales order; its complaints and NCRs on the order.
     - Raise a supplier NCR from a purchase order; NCRs on the order.
     - The vendor's approval status on the purchase order; confirming an order from a disqualified supplier, or
       one overdue for re-evaluation, is blocked or recorded (Settings).
     - Supplier evaluations can take the delivery score from Odoo's on-time delivery rate.
     - Installs by itself when Sales and Purchase are both installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance_product', 'sale', 'purchase'],
    'data': [
        'views/iso_sale_purchase_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
