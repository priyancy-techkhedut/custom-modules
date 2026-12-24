# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Privacy (plan section 9) and the hardening of Phase 10: a guest's data exported and erased, ID photos removed
after the property's retention period, the arrival and departure lists on the business date, postings moved to
another folio."""
import base64
import json
from datetime import timedelta

from odoo.exceptions import UserError
from odoo.tests import new_test_user, tagged

from .common import TkResortFolioCase
from .test_guest_app import SUBSCRIPTION

PNG = base64.b64encode(base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='))


@tagged('post_install', '-at_install', 'tk_resort')
class TestPrivacy(TkResortFolioCase):

    def card(self, stay, **values):
        return self.env['tk.resort.registration'].create(dict({
            'reservation_id': stay.id, 'partner_id': stay.partner_id.id, 'document_type': 'passport',
            'document_number': 'P1234567', 'birthdate': '1985-04-02', 'nationality_id': self.env.ref('base.fr').id,
            'document_image': PNG, 'arriving_from': 'Lyon'}, **values))

    def test_a_guest_gets_their_data(self):
        stay = self.in_house()
        self.card(stay)
        stay.message_post(body='Could we have a quiet room?', author_id=self.guest.id, message_type='comment')
        self.env['tk.resort.guest.request'].create({
            'reservation_id': stay.id, 'type_id': self.env.ref('tk_resort.request_type_towels').id,
            'description': 'Two towels'})
        action = self.guest.with_user(self.user_manager).action_tk_export_guest_data()
        attachment = self.env['ir.attachment'].browse(int(action['url'].split('/')[3].split('?')[0]))
        data = json.loads(base64.b64decode(attachment.datas))
        self.assertEqual(data['profile']['email'], 'ines@example.com')
        self.assertEqual(data['stays'][0]['reference'], stay.name)
        self.assertEqual(data['requests'][0]['details'], 'Two towels')
        self.assertEqual(data['registration_cards'][0]['document_number'], 'P1234567')
        self.assertIn('folios', data)
        with self.assertRaises(UserError):
            self.guest.with_user(self.user_front_desk).action_tk_export_guest_data()

    def test_a_guest_is_forgotten(self):
        stay = self.in_house()
        card = self.card(stay)
        stay.guest_note = 'Honeymoon, flowers please'
        message = stay.message_post(body='My phone is +1 555 0100', author_id=self.guest.id, message_type='comment')
        self.env['mail.push.device']._tk_register_guest_device(self.guest, SUBSCRIPTION)
        rating = self.env['rating.rating'].create({
            'res_model_id': self.env['ir.model']._get('tk.resort.reservation').id, 'res_id': stay.id,
            'partner_id': self.guest.id, 'rating': 4, 'consumed': True, 'feedback': 'Lovely, thank you Ines'})
        self.guest.with_user(self.user_manager).action_tk_forget_guest()
        self.assertTrue(self.guest.tk_erased_on)
        self.assertFalse(self.guest.email)
        self.assertNotEqual(self.guest.name, 'Ines Duarte', "no posted invoice: the name goes too")
        self.assertEqual((card.document_number, card.document_image, card.birthdate, card.arriving_from),
                         ('(erased)', False, False, False))
        self.assertFalse(stay.guest_note)
        self.assertIn('(erased)', str(message.body))
        self.assertNotIn('555', str(message.body))
        self.assertEqual(rating.feedback, '(erased)')
        self.assertFalse(self.env['mail.push.device'].search([('partner_id', '=', self.guest.id)]))
        self.assertEqual(stay.state, 'checked_in', "the stay itself stays")

    def test_the_accounting_keeps_the_name(self):
        self.env['account.move'].create({
            'move_type': 'out_invoice', 'partner_id': self.guest.id,
            'invoice_line_ids': [(0, 0, {'product_id': self.minibar.id, 'quantity': 1, 'price_unit': 18})],
        }).action_post()
        self.guest.with_user(self.user_manager).action_tk_forget_guest()
        self.assertEqual(self.guest.name, 'Ines Duarte', "named on a posted invoice")
        self.assertFalse(self.guest.email)

    def test_staff_are_not_guests_to_erase(self):
        with self.assertRaises(UserError):
            self.user_front_desk.partner_id.with_user(self.user_manager).action_tk_forget_guest()

    def test_id_photos_go_after_the_retention_period(self):
        self.property.tk_id_retention_days = 30
        old = self.book(start=-45, nights=2, unit=self.room_1)
        recent = self.book(start=-5, nights=2, unit=self.room_2)
        self.env.cr.execute("UPDATE tk_resort_reservation SET state = 'checked_out' WHERE id IN %s",
                            [(old.id, recent.id)])
        self.env.invalidate_all()
        old_card, recent_card = self.card(old), self.card(recent)
        self.env['tk.resort.registration']._tk_cron_purge_id_photos()
        self.assertFalse(old_card.document_image, "45 days ago: removed")
        self.assertEqual(old_card.document_number, 'P1234567', "the card itself stays")
        self.assertTrue(recent_card.document_image, "5 days ago: kept")
        self.property.tk_id_retention_days = 0
        self.card(old, document_number='P2')
        self.env['tk.resort.registration']._tk_cron_purge_id_photos()
        self.assertTrue(self.env['tk.resort.registration'].search([('document_number', '=', 'P2')]).document_image)

    def test_arrivals_follow_the_business_date(self):
        today = self.book(start=0, nights=2, unit=self.room_1)
        tomorrow = self.book(start=1, nights=2, unit=self.room_2)
        due = self.env['tk.resort.reservation'].search([('tk_arrival_due', '=', True), ('property_id', '=', self.property.id)])
        self.assertIn(today, due)
        self.assertNotIn(tomorrow, due)
        self.property.business_date += timedelta(days=1)
        due = self.env['tk.resort.reservation'].search([('tk_arrival_due', '=', True), ('property_id', '=', self.property.id)])
        self.assertIn(tomorrow, due, "the night audit moved the day: tomorrow's arrivals are today's")

    def test_move_postings_to_another_folio(self):
        stay = self.in_house()
        line = stay._tk_post('extra', self.minibar, 'Minibar', 18)
        company_folio = self.env['tk.resort.folio'].create({'reservation_id': stay.id, 'partner_id': self.agent.id})
        action = line.with_user(self.user_front_desk).action_tk_move()
        wizard = self.env['tk.resort.folio.move.wizard'].with_user(self.user_front_desk).with_context(
            action['context']).create({'folio_id': company_folio.id})
        wizard.action_move()
        self.assertEqual(line.folio_id, company_folio)

    def test_the_late_filter(self):
        """Odoo 19 first asks a computed filter with `in`: it must answer, not fail (the Late filter did)."""
        stay = self.in_house()
        request = self.env['tk.resort.guest.request'].create({
            'reservation_id': stay.id, 'type_id': self.env.ref('tk_resort.request_type_towels').id})
        request.deadline = '2020-01-01 00:00:00'
        Request = self.env['tk.resort.guest.request']
        self.assertIn(request, Request.search([('is_late', '=', True)]))
        self.assertNotIn(request, Request.search([('is_late', '=', False)]))
        self.assertIn(request, Request.search([('is_late', 'in', [True])]))
