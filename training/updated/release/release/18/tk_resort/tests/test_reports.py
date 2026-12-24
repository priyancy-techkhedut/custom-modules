# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Every PDF of the app prints. Odoo checks a report's template only when it is printed: a folio or a confirmation
that cannot print is found by a guest, not by the install."""
import glob
import os

from lxml import etree

from odoo.modules.module import get_module_path
from odoo.tests import tagged

from .common import TkResortFolioCase

# QWeb refuses a t-field on these tags ("QWeb widgets do not work correctly on 'td' elements"): a span inside
CELL_TAGS = {'table', 'tbody', 'thead', 'tfoot', 'tr', 'td', 'li', 'ul', 'ol', 'dl', 'dt', 'dd'}


@tagged('post_install', '-at_install', 'tk_resort')
class TestReports(TkResortFolioCase):

    def test_no_formatted_field_on_a_table_cell(self):
        problems = []
        root = get_module_path('tk_resort')
        for path in glob.glob(os.path.join(root, '**', '*.xml'), recursive=True):
            for element in etree.parse(path).iter():
                if isinstance(element.tag, str) and element.tag in CELL_TAGS and element.get('t-field'):
                    problems.append(f"{os.path.relpath(path, root)}:{element.sourceline} <{element.tag} t-field>")
        self.assertFalse(problems, "put the t-field on a span inside:\n" + "\n".join(problems))

    def test_every_pdf_prints(self):
        stay = self.in_house()
        stay._tk_post('extra', self.minibar, 'Minibar', 18)
        card = self.env['tk.resort.registration'].create({
            'reservation_id': stay.id, 'document_type': 'passport', 'document_number': 'P1234567',
            'nationality_id': self.env.ref('base.fr').id})
        group = self.env['tk.resort.group'].create({
            'name': 'Moser Wedding', 'property_id': self.property.id, 'partner_id': self.agent.id,
            'cut_off_date': self.day(20), 'block_ids': [(0, 0, {
                'unit_type_id': self.type_room.id, 'date_from': self.day(30), 'date_to': self.day(33),
                'quantity': 2})]})
        owner = self.env['res.partner'].create({'name': 'Lena Moser'})
        contract = self.env['tk.resort.owner.contract'].create({
            'owner_id': owner.id, 'property_id': self.property.id, 'unit_ids': [(6, 0, self.villa.ids)]})
        venue = self.env['tk.resort.venue'].create({'name': 'Coral Ballroom', 'property_id': self.property.id})
        event = self.env['tk.resort.event'].create({
            'name': 'Gala Dinner', 'partner_id': self.agent.id, 'property_id': self.property.id,
            'venue_id': venue.id, 'start': '2027-03-10 14:00:00', 'end': '2027-03-10 19:00:00'})
        records = {record._name: record for record in (stay, stay.folio_ids[:1], card, group, contract, event)}
        Report = self.env['ir.actions.report']
        printed = []
        for report in Report.search([('report_name', '=like', 'tk_resort.%')]):
            record = records.get(report.model) or self.env[report.model].search([], limit=1)
            if not record:
                continue  # nothing of that kind in this database (e.g. owner statements without demo data)
            with self.subTest(report=report.report_name):
                html, _kind = Report._render_qweb_html(report.report_name, record.ids)
                self.assertTrue(html)
                printed.append(report.report_name)
        for name in ('reservation', 'folio', 'registration_card', 'group_contract', 'owner_contract',
                     'event_quote', 'event_beo', 'wristbands'):
            self.assertIn(name, ' '.join(printed), f"the {name} PDF printed")
