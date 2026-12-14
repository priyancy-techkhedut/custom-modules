# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""WhatsApp to guests (plan 15.2, item 4), with the resort's own Meta account (Odoo WhatsApp).

Where the resort app e-mails a guest, it also asks other channels (`_tk_send_guest_message`): the booking
confirmation (with its PDF), the online check-in link before arrival, the folio at check-out (the guest's own folios,
with the PDF), the request for feedback. Here, a property with *WhatsApp to Guests* sends the matching approved
WhatsApp template to guests with a phone number. Meta approves each template once per language: the guest's language
is used when the resort has it, English otherwise. The guests' replies arrive in Discuss and in Guest 360. Meta
charges the resort's account for these conversations; TechKhedut pays nothing."""
from odoo import api, fields, models
from odoo.fields import Command

KINDS = [('confirmation', 'Booking Confirmation'), ('online_checkin', 'Online Check-in Link'),
         ('folio', 'Folio at Check-out'), ('feedback', 'Feedback Request')]
FOOTER = "Reply STOP to stop these messages"


class WhatsappTemplate(models.Model):
    _inherit = 'whatsapp.template'

    tk_resort_kind = fields.Selection(
        KINDS, string='Resort Message', index='btree_not_null',
        help="The resort sends this template on its own, at that moment, to guests of properties with WhatsApp to "
             "Guests. One template of a kind per language: the guest's language is used, English otherwise.")

    @api.model
    def _tk_resort_template(self, kind, lang):
        """The approved template of this kind in the guest's language, or English, or any."""
        templates = self.sudo().search([('tk_resort_kind', '=', kind), ('status', '=', 'approved'),
                                        ('wa_account_id', '!=', False)])
        lang = lang or 'en'
        for code in (lang, lang.split('_')[0], 'en'):
            match = templates.filtered(lambda template: template.lang_code == code)
            if match:
                return match[:1]
        return templates[:1]

    @api.model
    def _tk_resort_templates(self):
        """The four templates, in English, as drafts: the resort links its account and submits them to Meta."""
        reservation, folio = 'tk.resort.reservation', 'tk.resort.folio'
        field = lambda name, path, demo: (0, 0, {'name': name, 'line_type': 'body', 'field_type': 'field',
                                                  'field_name': path, 'demo_value': demo})
        specs = [
            ('whatsapp_template_confirmation', 'confirmation', reservation, 'tk_resort.action_report_reservation',
             "Hello {{1}}, your stay at *{{2}}* is confirmed, from {{3}} to {{4}}. Your reference: *{{5}}*.\n\n"
             "The confirmation is attached. We look forward to welcoming you.",
             [field('{{1}}', 'partner_id.name', 'Ines Duarte'), field('{{2}}', 'property_id.name', 'Azure Lagoon'),
              field('{{3}}', 'date_from', '01/03/2027'), field('{{4}}', 'date_to', '04/03/2027'),
              field('{{5}}', 'name', 'RES/2027/0042')], None),
            ('whatsapp_template_online_checkin', 'online_checkin', reservation, False,
             "Hello {{1}}, we look forward to welcoming you at *{{2}}* on {{3}}.\n\n"
             "Check in online now: it takes two minutes on your phone, and on arrival you just collect your key.",
             [field('{{1}}', 'partner_id.name', 'Ines Duarte'), field('{{2}}', 'property_id.name', 'Azure Lagoon'),
              field('{{3}}', 'date_from', '01/03/2027')], ('Check in online', 'tk_wa_checkin_path')),
            ('whatsapp_template_folio', 'folio', folio, 'tk_resort.action_report_folio',
             "Thank you for staying with us at *{{1}}*, {{2}}. Your bill is attached.\n\nWe hope to see you again.",
             [field('{{1}}', 'property_id.name', 'Azure Lagoon'), field('{{2}}', 'partner_id.name', 'Ines Duarte')],
             None),
            ('whatsapp_template_feedback', 'feedback', reservation, False,
             "Thank you for staying at *{{1}}*, {{2}}. How was your stay? Your opinion helps us do better.",
             [field('{{1}}', 'property_id.name', 'Azure Lagoon'), field('{{2}}', 'partner_id.name', 'Ines Duarte')],
             ('Rate your stay', 'tk_wa_rating_path')),
        ]
        names = {'confirmation': 'Resort: Booking Confirmation', 'online_checkin': 'Resort: Check In Online',
                 'folio': 'Resort: Folio', 'feedback': 'Resort: How Was Your Stay'}
        Data = self.env['ir.model.data']
        for xml_name, kind, model, report, body, variables, button in specs:
            if Data._xmlid_to_res_id(f'tk_resort_enterprise.{xml_name}', raise_if_not_found=False):
                continue  # made once, then the resort's own (noupdate)
            values = {
                'name': names[kind], 'template_name': f'tk_resort_{kind}', 'lang_code': 'en',
                'template_type': 'utility', 'tk_resort_kind': kind,
                'model_id': self.env['ir.model']._get_id(model), 'phone_field': 'partner_id.phone',
                'body': body, 'footer_text': FOOTER, 'variable_ids': [Command.clear()] + variables,
                'header_type': 'document' if report else 'none',
            }
            if report:
                values['report_id'] = self.env.ref(report).id
            if button:
                values['button_ids'] = [Command.create({
                    'name': button[0], 'button_type': 'url', 'url_type': 'dynamic', 'website_url': '/'})]
            template = self._load_records([{'xml_id': f'tk_resort_enterprise.{xml_name}', 'values': values,
                                            'noupdate': True}])
            if button:
                # the link's end comes from the stay (Odoo makes the button's variable free text)
                template.button_ids.variable_ids.write({'field_type': 'field', 'field_name': button[1]})
        return True


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_whatsapp_guests = fields.Boolean(
        string='WhatsApp to Guests',
        help="Guests with a phone number also get, on WhatsApp, the booking confirmation, the online check-in link, "
             "their folio at check-out and the request for feedback (the approved templates of WhatsApp > "
             "Templates, Resort Message). Needs a WhatsApp Business account in Odoo, paid by the resort to Meta.")


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_wa_checkin_path = fields.Char(compute='_compute_tk_wa_paths', string='Online Check-in Link (WhatsApp)')
    tk_wa_rating_path = fields.Char(compute='_compute_tk_wa_paths', string='Rating Link (WhatsApp)')

    def _compute_tk_wa_paths(self):
        """The ends of the links of the WhatsApp buttons (Meta adds them to the website address). Read only: the
        tokens are made when the message is sent (reading a stay never creates a rating)."""
        ratings = {(rating.res_id, rating.partner_id.id): rating.access_token
                   for rating in self.env['rating.rating'].sudo().search(
                       [('res_model', '=', self._name), ('res_id', 'in', self.ids), ('consumed', '=', False)],
                       order='id')}
        for stay in self:
            stay.tk_wa_checkin_path = stay._tk_guest_app_path().lstrip('/') if stay.access_token else ''
            token = ratings.get((stay.id, stay.partner_id.id))
            stay.tk_wa_rating_path = f"rate/{token}/3" if token else ''

    def _tk_send_guest_message(self, kind):
        reached = super()._tk_send_guest_message(kind)
        if kind not in dict(KINDS):
            return reached
        stays = self.filtered(lambda stay: stay.property_id.tk_whatsapp_guests and stay.partner_id.phone)
        Template = self.env['whatsapp.template']
        for lang, group in stays.grouped(lambda stay: stay.partner_id.lang or 'en').items():
            template = Template._tk_resort_template(kind, lang)
            if not template:
                continue
            if kind == 'online_checkin':
                for stay in group:
                    stay._portal_ensure_token()
            if kind == 'feedback':
                for stay in group:
                    stay._rating_get_access_token()
            records = group
            if kind == 'folio':  # the guest's own bills: a company's or an agent's go by e-mail
                records = group.folio_ids.filtered(
                    lambda folio: folio.partner_id == folio.reservation_id.partner_id and folio.amount_total)
            if not records:
                continue
            messages = self.env['whatsapp.composer'].sudo().create({
                'batch_mode': True, 'res_model': records._name, 'res_ids': records.ids,
                'wa_template_id': template.id,
            })._send_whatsapp_template(force_send_by_cron=True)
            sent = set(messages.filtered(lambda message: message.state != 'error').mail_message_id.mapped('res_id'))
            for stay in group:
                if sent & set(stay.folio_ids.ids if kind == 'folio' else stay.ids):
                    reached |= stay
        return reached


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _tk_guest360_conversations(self, partner):
        """The guest's WhatsApp conversations the user takes part in (Discuss)."""
        conversations = super()._tk_guest360_conversations(partner)
        channels = self.env['discuss.channel'].search(
            [('channel_type', '=', 'whatsapp'), ('whatsapp_partner_id', '=', partner.id)], limit=5)
        for channel in channels:
            last = self.env['mail.message'].search([('model', '=', 'discuss.channel'), ('res_id', '=', channel.id),
                                                    ('message_type', '!=', 'notification')], limit=1)
            conversations.append({
                'id': f'whatsapp-{channel.id}', 'name': channel.name, 'icon': 'oi_whatsapp',
                'last': (last.preview or '')[:120] if last else '',
                'date': fields.Datetime.to_string(last.date) if last else False,
                'action': {'type': 'ir.actions.client', 'tag': 'mail.action_discuss',
                           'context': {'active_id': channel.id}},
            })
        return conversations
