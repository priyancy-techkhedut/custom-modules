# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""WhatsApp to guests: confirmation, online check-in link, folio at check-out, feedback (Meta mocked by Odoo's own
test tools: nothing leaves the machine)."""
from datetime import timedelta

from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.tk_resort.tests.common import TkResortFolioCase
from odoo.addons.whatsapp.tests.common import MockOutgoingWhatsApp


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestWhatsApp(TkResortFolioCase, MockOutgoingWhatsApp):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.account = cls.env['whatsapp.account'].create({
            'name': 'Lagoon WhatsApp', 'account_uid': 'resort123', 'app_secret': 'secret', 'app_uid': 'resort',
            'phone_uid': '9600000000', 'token': 'resort-token', 'notify_user_ids': cls.user_front_desk.ids})
        cls.whatsapp_account = cls.account  # the name Odoo's WhatsApp mock uses
        cls.templates = cls.env['whatsapp.template'].search([('tk_resort_kind', '!=', False)])
        cls.templates.write({'wa_account_id': cls.account.id, 'status': 'approved'})
        # as Meta approved them: on submission Odoo turns the buttons' '/' into the website's address
        cls.templates.button_ids.website_url = cls.env['ir.config_parameter'].get_param('web.base.url') + '/'
        cls.property.write({'tk_whatsapp_guests': True, 'tk_rating_request': True})
        cls.guest.phone = '+32 499 12 34 56'
        cls.Message = cls.env['whatsapp.message']

    def sent(self, record, kind):
        """The WhatsApp message of this resort template on this record."""
        return self.Message.search([('mail_message_id.model', '=', record._name),
                                    ('mail_message_id.res_id', '=', record.id),
                                    ('wa_template_id.tk_resort_kind', '=', kind)])

    def test_the_four_templates_are_ready_to_submit(self):
        self.assertEqual(sorted(self.templates.mapped('tk_resort_kind')),
                         ['confirmation', 'feedback', 'folio', 'online_checkin'])
        confirmation = self.templates.filtered(lambda t: t.tk_resort_kind == 'confirmation')
        self.assertEqual((confirmation.header_type, confirmation.report_id),
                         ('document', self.env.ref('tk_resort.action_report_reservation')))
        checkin = self.templates.filtered(lambda t: t.tk_resort_kind == 'online_checkin')
        self.assertEqual(checkin.button_ids.variable_ids.field_name, 'tk_wa_checkin_path')

    def test_the_confirmation(self):
        stay = self.book(start=10, nights=2, unit=self.room_1)      # confirmed: the confirmation goes
        message = self.sent(stay, 'confirmation')
        self.assertEqual(len(message), 1)
        self.assertEqual(message.state, 'outgoing', "queued: Odoo sends it at once from its queue")
        self.assertTrue(stay.confirmation_sent_on)
        with self.mockWhatsappGateway():
            message._send_message()
        self.assertEqual(message.state, 'sent')
        components = self._wa_msg_sent_vals[0]['components']
        self.assertEqual(components[0]['type'], 'header', "the confirmation PDF")
        self.assertIn(stay.name, str(components))

    def test_the_guest_language(self):
        self.env['res.lang']._activate_lang('fr_FR')
        confirmation = self.templates.filtered(lambda t: t.tk_resort_kind == 'confirmation')
        french = confirmation.copy({'lang_code': 'fr', 'status': 'approved', 'tk_resort_kind': 'confirmation',
                                    'wa_account_id': self.account.id})
        self.guest.lang = 'fr_FR'
        stay = self.book(start=10, nights=2, unit=self.room_1)
        self.assertEqual(self.sent(stay, 'confirmation').wa_template_id, french)

    def test_not_without_the_switch_or_a_phone(self):
        self.property.tk_whatsapp_guests = False
        stay = self.book(start=10, nights=2, unit=self.room_1)
        self.assertFalse(self.sent(stay, 'confirmation'))
        self.property.tk_whatsapp_guests = True
        self.guest.phone = False
        stay._tk_send_confirmation()
        self.assertFalse(self.sent(stay, 'confirmation'))
        self.assertTrue(stay.confirmation_sent_on, "the e-mail still went")

    def test_a_guest_without_email_gets_the_checkin_link(self):
        self.property.tk_online_checkin_days = 3
        self.guest.email = False
        stay = self.book(start=2, nights=2, unit=self.room_1)
        self.env['tk.resort.reservation']._tk_cron_online_checkin()
        message = self.sent(stay, 'online_checkin')
        self.assertEqual(len(message), 1)
        self.assertTrue(stay.tk_online_checkin_sent, "WhatsApp reached the guest")
        with self.mockWhatsappGateway():
            message._send_message()
        button = next(c for c in self._wa_msg_sent_vals[0]['components'] if c['type'] == 'button')
        self.assertEqual(button['parameters'][0]['text'], f"resort/stay/{stay.id}?access_token={stay.access_token}")

    def test_the_folio_at_checkout_and_the_feedback(self):
        stay = self.in_house()
        stay._tk_post('extra', self.minibar, 'Minibar', 18)
        guest_folio = stay.folio_ids.filtered(lambda f: f.partner_id == self.guest)
        company = self.env['tk.resort.folio'].create({'reservation_id': stay.id, 'partner_id': self.agent.id})
        stay._tk_post('extra', self.minibar, 'Minibar for the company', 18).folio_id = company
        stay._tk_check_out({company.id: ('ledger', None), guest_folio.id: ('pay', self.bank)})
        self.assertTrue(self.sent(guest_folio, 'folio'), "the guest's bill, with its PDF")
        self.assertFalse(self.sent(company, 'folio'), "a company's bill goes by e-mail")
        feedback = self.sent(stay, 'feedback')
        self.assertTrue(feedback)
        with self.mockWhatsappGateway():
            feedback._send_message()
        button = next(c for c in self._wa_msg_sent_vals[0]['components'] if c['type'] == 'button')
        self.assertRegex(button['parameters'][0]['text'], r'^rate/[\w-]+/3$')

    def test_reading_a_stay_creates_no_rating(self):
        stay = self.book(start=10, nights=2, unit=self.room_1)
        Rating = self.env['rating.rating'].sudo()
        before = Rating.search_count([('res_model', '=', stay._name), ('res_id', '=', stay.id)])
        stay.read()                                         # an export, a generic read: every field
        self.assertEqual(Rating.search_count([('res_model', '=', stay._name), ('res_id', '=', stay.id)]), before)
        self.assertFalse(stay.tk_wa_rating_path)

    def test_replies_in_guest_360(self):
        channel = self.env['discuss.channel'].create({
            'name': 'Ines Duarte', 'channel_type': 'whatsapp', 'whatsapp_number': '+32499123456',
            'whatsapp_partner_id': self.guest.id, 'wa_account_id': self.account.id,
            'channel_member_ids': [Command.create({'partner_id': self.env.user.partner_id.id})]})
        channel.message_post(body='Can we check in at noon?', author_id=self.guest.id, message_type='comment')
        conversations = self.env['res.partner'].tk_guest360(self.guest.id)['conversations']
        self.assertEqual(len(conversations), 1)
        self.assertIn('noon', conversations[0]['last'])
        self.assertEqual(conversations[0]['action']['context']['active_id'], channel.id)
