# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Helpdesk",
    'summary': """Escalate a helpdesk ticket to a customer complaint; its status on the ticket""",
    'description': """
     - "Escalate to Complaint" on helpdesk tickets: the complaint takes the customer, subject, description and
       files of the ticket, and an ISO manager gets an activity to acknowledge it.
     - Every helpdesk agent sees the complaint's reference and status on the ticket, also without ISO rights.
     - The ticket is told when the complaint is answered and when it is closed.
     - Installs by itself when Helpdesk is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'helpdesk'],
    'data': [
        'views/iso_helpdesk_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
