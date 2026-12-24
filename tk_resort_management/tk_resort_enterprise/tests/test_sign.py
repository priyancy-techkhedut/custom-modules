# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The registration card, the event quotation, the group and owner contracts signed with Odoo Sign (real PDFs)."""
from datetime import datetime, timedelta

from odoo.exceptions import AccessError, UserError
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

from odoo.addons.tk_resort.tests.common import TkResortFolioCase
from odoo.addons.tk_resort_enterprise.models.tk_resort_sign import SIGN_HERE, signature_place

SIGNATURE = ('data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9a'
             'wAAAABJRU5ErkJggg==')


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestSign(TkResortFolioCase, HttpCase):
    """An HttpCase: wkhtmltopdf fetches the report's assets from the server, which must see the test's data."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.email = cls.env.user.email or 'manager@resort.example'

    def card(self, **values):
        stay = self.in_house()
        return self.env['tk.resort.registration'].create(dict({
            'reservation_id': stay.id, 'document_type': 'passport', 'document_number': 'P1234567',
            'nationality_id': self.env.ref('base.fr').id, 'birthdate': '1985-04-02'}, **values))

    def sign(self, request):
        item = request.request_item_ids
        signature_item = request.template_id.sign_item_ids
        item.sudo().sign({str(signature_item.id): SIGNATURE})

    def test_the_signature_box_is_found_in_the_pdf(self):
        card = self.card()
        Report = self.env['ir.actions.report'].with_context(force_report_rendering=True, tk_sign_here=True)
        pdf, _kind = Report._render_qweb_pdf('tk_resort.action_report_registration_card', card.ids)
        self.assertIn(SIGN_HERE.encode(), pdf, "the report marks its signature box")
        cleaned, place = signature_place(pdf)
        self.assertNotIn(SIGN_HERE.encode(), cleaned, "the mark is gone from the document to sign")
        self.assertGreater(place['posX'], 0.45, "the right half of the page")
        self.assertTrue(0.25 < place['width'] < 0.5)
        self.assertTrue(0 < place['posY'] < 1 and 0 < place['height'] < 0.2)
        printed, _kind = Report.with_context(tk_sign_here=False)._render_qweb_pdf(
            'tk_resort.action_report_registration_card', card.ids)
        self.assertNotIn(SIGN_HERE.encode(), printed, "printed for the desk: no mark")

    def test_a_pdf_without_a_box(self):
        Report = self.env['ir.actions.report'].with_context(force_report_rendering=True)
        pdf, _kind = Report._render_qweb_pdf('tk_resort.action_report_registration_card', self.card().ids)
        same, place = signature_place(pdf)
        self.assertEqual(same, pdf)
        self.assertEqual((place['page'], place['posX']), (1, 0.55), "bottom right of the last page")
        with mute_logger('odoo.addons.tk_resort_enterprise.models.tk_resort_sign'):
            self.assertEqual(signature_place(b'not a pdf')[0], b'not a pdf')

    def test_the_guest_signs_their_card(self):
        card = self.card()
        self.assertFalse(card.is_complete)
        card.action_tk_send_for_signature()
        request = card.tk_sign_request_id
        self.assertEqual((request.state, request.reference_doc), ('sent', card))
        self.assertEqual(request.request_item_ids.partner_id, self.guest)
        self.assertEqual(len(request.template_id.sign_item_ids), 1)
        with self.assertRaises(UserError):
            card.action_tk_send_for_signature()
        self.sign(request)
        self.assertEqual(request.state, 'signed')
        self.assertTrue(card.signature, "the card takes the signature")
        self.assertTrue(card.signed_on)
        self.assertTrue(card.is_complete)
        self.assertEqual(self.guest.tk_nationality_id, self.env.ref('base.fr'), "the profile learns what was declared")
        self.assertTrue(self.env['ir.attachment'].search_count([
            ('res_model', '=', card._name), ('res_id', '=', card.id), ('mimetype', '=', 'application/pdf')]),
            "the signed PDF is filed on the card")

    def test_only_those_who_may_change_it_send_it(self):
        card = self.card()
        with self.assertRaises(AccessError):
            card.with_user(self.user_resort).action_tk_send_for_signature()

    def test_no_email_no_signature_request(self):
        card = self.card()
        self.guest.email = False
        with self.assertRaises(UserError):
            card.action_tk_send_for_signature()

    def test_the_organiser_signs_the_quotation(self):
        product = self.env['product.product'].create({'name': 'Gala dinner', 'type': 'service', 'list_price': 55})
        organiser = self.env['res.partner'].create({'name': 'Atoll Pharma', 'email': 'events@atoll.example'})
        venue = self.env['tk.resort.venue'].create({'name': 'Coral Ballroom', 'property_id': self.property.id})
        start = datetime(2027, 3, 10, 14, 0)
        event = self.env['tk.resort.event'].create({
            'name': 'Gala Dinner', 'partner_id': organiser.id, 'property_id': self.property.id,
            'venue_id': venue.id, 'start': start, 'end': start + timedelta(hours=5), 'attendees': 80,
            'line_ids': [(0, 0, {'product_id': product.id, 'name': 'Gala dinner', 'quantity': 80,
                                 'price_unit': 55})]})
        event.action_tk_send_for_signature()
        self.assertEqual(event.tk_sign_state, 'sent')
        self.assertEqual(event.state, 'quote')
        self.sign(event.tk_sign_request_id)
        self.assertEqual(event.state, 'confirmed', "signed: the event is confirmed")
        self.assertEqual(event.tk_sign_state, 'signed')

    def test_the_organiser_signs_the_group_contract(self):
        organiser = self.env['res.partner'].create({'name': 'Coral Weddings', 'email': 'groups@coral.example'})
        group = self.env['tk.resort.group'].create({
            'name': 'Moser Wedding', 'property_id': self.property.id, 'partner_id': organiser.id,
            'cut_off_date': self.day(20),
            'block_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'date_from': self.day(30),
                                  'date_to': self.day(33), 'quantity': 2})]})
        group.action_tk_send_for_signature()
        self.sign(group.tk_sign_request_id)
        self.assertEqual(group.state, 'confirmed', "signed: the blocks hold their units")

    def test_the_owner_signs_their_contract(self):
        owner = self.env['res.partner'].create({'name': 'Lena Moser', 'email': 'lena@owner.example'})
        contract = self.env['tk.resort.owner.contract'].create({
            'owner_id': owner.id, 'property_id': self.property.id, 'unit_ids': [(6, 0, self.villa.ids)],
            'scheme': 'share', 'owner_percent': 55})
        contract.action_tk_send_for_signature()
        request = contract.tk_sign_request_id
        self.assertEqual(request.request_item_ids.partner_id, owner)
        self.assertGreater(request.template_id.sign_item_ids.posX, 0.45, "the owner's box, on the right")
        self.sign(request)
        self.assertEqual(contract.state, 'active', "signed: the contract runs")
