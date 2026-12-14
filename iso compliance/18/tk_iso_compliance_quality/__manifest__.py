# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Quality",
    'summary': """NCRs from failed quality checks and alerts, the vendor quality rate in supplier evaluations,
    calibrated equipment on control points""",
    'description': """
     - "Raise NCR" on a failed quality check or a quality alert: product, lots, failed quantity, vendor, failure
       location and the measure against its tolerance go to the nonconformity; one NCR each.
     - Supplier evaluations take the quality score from Odoo's 12-month vendor quality rate.
     - Control points name the measuring equipment they need: a check cannot be passed or failed while that
       equipment is out of service, out of tolerance, overdue or never calibrated (ISO 9001 7.1.5).
     - Installs by itself when Quality is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance_stock', 'quality_control'],
    'data': [
        'views/iso_quality_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
