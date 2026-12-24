# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Sign",
    'summary': """Approve controlled documents with Odoo Sign; the signed PDF is kept on the version""",
    'description': """
     - Document types can be approved with Odoo Sign: the version's PDF goes to its named approvers, in the route's
       order, with one signature field each.
     - Each completed signature is the approver's ISO signature ("approved"), bound to the version's content and
       logged in the sealed trail; when every step is signed the version is approved as usual.
     - The signed PDF and Odoo's certificate of completion are kept on the version.
     - Identity checks are those of the "ISO Approver" roles in Sign (SMS, or a qualified signature with itsme when
       installed). A company that requires authenticator codes for signing only accepts qualified signatures.
     - Installs by itself when Sign is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '19.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'sign'],
    'data': [
        'data/sign_role_data.xml',
        'views/iso_sign_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
