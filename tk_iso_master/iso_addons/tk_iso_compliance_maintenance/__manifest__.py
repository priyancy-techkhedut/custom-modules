# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
{
    'name': "ISO Compliance - Maintenance",
    'summary': """Calibrations scheduled as preventive maintenance requests for the maintenance team""",
    'description': """
     - Measuring equipment linked to a maintenance equipment and team.
     - A preventive maintenance request is created when a calibration falls due (daily job, lead time in Settings),
       once, for the team's technicians.
     - Record the calibration from the request; the calibration links back to it.
     - Installs by itself when Maintenance is installed.
    """,
    'category': 'Supply Chain/Quality',
    'version': '18.0.1.0',
    'author': 'TechKhedut Inc.',
    'company': 'TechKhedut Inc.',
    'maintainer': 'TechKhedut Inc.',
    'website': "https://www.techkhedut.com",
    'support': "info@techkhedut.com",
    'depends': ['tk_iso_compliance', 'maintenance'],
    'data': [
        'data/ir_cron.xml',
        'views/iso_maintenance_view.xml',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': True,
    'currency': 'USD',
}
