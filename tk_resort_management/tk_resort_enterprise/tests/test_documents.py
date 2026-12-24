# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The resort's papers filed per property in Odoo Documents; the ID photos go with the retention period."""
import base64
from datetime import datetime, timedelta

from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase

PNG = base64.b64encode(base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='))


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestDocuments(TkResortFolioCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Document = cls.env['documents.document']

    def tag(self, name):
        return self.env.ref(f'tk_resort_enterprise.documents_tag_{name}')

    def card(self, stay=None, **values):
        stay = stay or self.in_house()
        return self.env['tk.resort.registration'].create(dict({
            'reservation_id': stay.id, 'document_type': 'passport', 'document_number': 'P1234567',
            'nationality_id': self.env.ref('base.fr').id}, **values))

    def filed(self, record):
        return self.Document.search([('res_model', '=', record._name), ('res_id', '=', record.id)])

    def test_one_folder_per_property(self):
        cards = self.property._tk_documents_folder('cards')
        self.assertEqual(self.property._tk_documents_folder('cards'), cards, "made once")
        self.assertEqual(cards.folder_id, self.property.tk_documents_folder_id)
        self.assertEqual(cards.folder_id.folder_id, self.env.ref('tk_resort_enterprise.documents_folder_resort'))
        self.assertEqual(cards.access_internal, 'none', "ID data: closed to staff")
        self.assertEqual(self.property._tk_documents_folder('contracts').access_internal, 'view')
        self.assertNotEqual(self.property_b._tk_documents_folder('cards'), cards)

    def test_what_is_attached_to_a_card_is_filed(self):
        card = self.card()
        card.with_user(self.user_front_desk).message_post(
            body="The signed card", attachments=[('card.pdf', b'%PDF-1.4 card')])
        document = self.filed(card)
        self.assertEqual(len(document), 1)
        self.assertEqual(document.folder_id, self.property.tk_documents_cards_folder_id)
        self.assertEqual((document.partner_id, document.tag_ids), (self.guest, self.tag('card')))
        self.assertEqual(card.tk_document_count, 1)

    def test_the_id_photo_is_filed_and_goes_with_it(self):
        card = self.card().with_user(self.user_front_desk)
        card.document_image = PNG                       # the desk scans the passport
        photo = self.filed(card)
        self.assertEqual(photo.tag_ids, self.tag('id_photo'))
        self.assertEqual(photo.mimetype, 'image/png')
        self.assertEqual(photo.folder_id, self.property.tk_documents_cards_folder_id)
        card.document_image = PNG                       # scanned again: one photo filed
        self.assertEqual(len(self.filed(card)), 1)
        card.document_image = False                     # the retention period, or the desk removed it
        self.assertFalse(self.filed(card))

    def test_the_retention_period_clears_the_filed_photo(self):
        self.property.tk_id_retention_days = 30
        stay = self.book(start=-45, nights=2, unit=self.room_1)
        self.env.cr.execute("UPDATE tk_resort_reservation SET state = 'checked_out' WHERE id = %s", [stay.id])
        self.env.invalidate_all()
        card = self.card(stay, document_image=PNG)
        self.assertTrue(self.filed(card))
        self.env['tk.resort.registration']._tk_cron_purge_id_photos()
        self.assertFalse(self.filed(card), "45 days after departure: the filed photo is gone too")

    def test_a_forgotten_guest_takes_the_card_documents(self):
        card = self.card(document_image=PNG)
        card.message_post(body="The signed card", attachments=[('card.pdf', b'%PDF-1.4 card')])
        self.assertEqual(len(self.filed(card)), 2)
        self.guest.with_user(self.user_manager).action_tk_forget_guest()
        self.assertFalse(self.filed(card))

    def test_contracts_and_events(self):
        group = self.env['tk.resort.group'].create({
            'name': 'Moser Wedding', 'property_id': self.property.id, 'partner_id': self.agent.id,
            'block_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'date_from': self.day(30),
                                  'date_to': self.day(33), 'quantity': 2})]})
        group.message_post(body="Signed", attachments=[('contract.pdf', b'%PDF-1.4 contract')])
        document = self.filed(group)
        self.assertEqual((document.folder_id, document.tag_ids, document.partner_id, document.access_internal),
                         (self.property.tk_documents_contracts_folder_id, self.tag('contract'), self.agent, 'view'))
        venue = self.env['tk.resort.venue'].create({'name': 'Coral Ballroom', 'property_id': self.property.id})
        start = datetime(2027, 3, 10, 14, 0)
        event = self.env['tk.resort.event'].create({
            'name': 'Gala Dinner', 'partner_id': self.agent.id, 'property_id': self.property.id,
            'venue_id': venue.id, 'start': start, 'end': start + timedelta(hours=5)})
        event.action_confirm()
        beo = self.filed(event)
        self.assertEqual(len(beo), 1, "the BEO, filed when the event is confirmed")
        self.assertIn('BEO', beo.name)
        self.assertEqual(beo.folder_id, self.property.tk_documents_events_folder_id)
