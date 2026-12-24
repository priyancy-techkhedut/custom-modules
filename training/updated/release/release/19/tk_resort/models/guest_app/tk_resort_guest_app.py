# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The guest app: the stay on the guest's phone, from a private link (no account), installable: online
check-in before arrival, then the guest pass, requests, room service, activities and spa, the folio, messages
with the front desk, express check-out, and notifications (web push, with Odoo's own keys)."""
import json
from datetime import timedelta

from odoo import api, fields, models


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_online_checkin_days = fields.Integer(
        string='Online Check-in Link', default=3,
        help="Days before arrival the guest gets the link to check in online. 0: never sent.")
    tk_whatsapp = fields.Char(string='WhatsApp Number', help="Guests start a chat with this number from the guest "
                                                              "app (click to chat). Full international number.")
    tk_wifi_name = fields.Char(string='Wi-Fi Network')
    tk_wifi_password = fields.Char(string='Wi-Fi Password')


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_online_checkin_sent = fields.Datetime(string='Online Check-in Link Sent', readonly=True, copy=False)

    # ------------------------------------------------------------------ the link

    def _tk_guest_app_path(self):
        self.ensure_one()
        self._portal_ensure_token()
        return f"/resort/stay/{self.id}?access_token={self.access_token}"

    def _tk_guest_media_path(self, record):
        """A picture of the resort, a room type or an activity in the guest app (the guest cannot read them)."""
        self.ensure_one()
        kind = {'tk.resort.property': 'property', 'tk.resort.unit.type': 'type', 'tk.resort.activity': 'activity'}
        return f"/resort/stay/{self.id}/media/{kind[record._name]}/{record.id}?access_token={self.access_token}"

    def _tk_guest_app_url(self):
        return f"{self.get_base_url()}{self._tk_guest_app_path()}"

    def _tk_online_checkin_url(self):
        """Straight to the online check-in (its e-mail's button)."""
        self.ensure_one()
        self._portal_ensure_token()
        return f"{self.get_base_url()}/resort/stay/{self.id}/checkin?access_token={self.access_token}"

    def action_open_guest_app(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': self._tk_guest_app_path(), 'target': 'new'}

    def _tk_room_service_url(self):
        """In-room ordering (Point of Sale self-order) of the guest's unit, when it has a room-service table."""
        self.ensure_one()
        if self.state != 'checked_in':
            return False
        table = self.env['restaurant.table'].sudo().search(
            [('tk_unit_id', 'in', self.line_ids.unit_id.ids), ('floor_id.tk_room_service', '=', True),
             ('active', '=', True)], limit=1)
        config = table.floor_id.pos_config_ids[:1] if table else False
        if not config or config.self_ordering_mode == 'nothing':
            return False
        return config.get_base_url() + config._get_self_order_route(table.id)

    # ------------------------------------------------------------------ notifications

    def _tk_push(self, body, url=None):
        """A notification on the guest's phones (those where the guest app asked for them)."""
        for stay in self.sudo():
            devices = self.env['mail.push.device'].sudo().search([('partner_id', '=', stay.partner_id.id)])
            if not devices:
                continue
            payload = json.dumps({
                'title': stay.property_id.name, 'options': {
                    'body': body, 'icon': '/tk_resort/static/description/icon.png', 'tag': f'stay-{stay.id}',
                    'data': {'url': url or stay._tk_guest_app_path()}}})
            self.env['mail.push'].sudo().create([{'mail_push_device_id': device.id, 'payload': payload}
                                                 for device in devices])
            self.env.ref('mail.ir_cron_web_push_notification')._trigger()

    def action_check_in(self):
        res = super().action_check_in()
        for stay in self.filtered(lambda r: r.state == 'checked_in'):
            stay._tk_push(self.env._("Welcome! Your room: %(units)s.", units=stay.unit_names or ''))
        return res

    def message_post(self, **kwargs):
        message = super().message_post(**kwargs)
        # someone of the resort writes to the guest (not a note, not the guest's own message): the phone rings
        staff = message.author_id.user_ids.filtered(lambda user: not user.share)
        if len(self) == 1 and message.message_type == 'comment' and staff \
                and message.subtype_id == self.env.ref('mail.mt_comment') and message.author_id != self.partner_id:
            self._tk_push(self.env._("New message from the front desk."), url=f"{self._tk_guest_app_path()}#chat")
        return message

    # ------------------------------------------------------------------ before arrival

    @api.model
    def _tk_cron_online_checkin(self):
        """Send the online check-in link a few days before arrival (once), when the card is not signed yet."""
        template = self.env.ref('tk_resort.mail_template_online_checkin', raise_if_not_found=False)
        if not template:
            return True
        for prop in self.env['tk.resort.property'].search([('tk_online_checkin_days', '>', 0)]):
            day = prop.business_date
            stays = self.search([('property_id', '=', prop.id), ('state', '=', 'confirmed'),
                                 ('tk_online_checkin_sent', '=', False),
                                 ('date_from', '>=', day), ('date_from', '<=', day + timedelta(days=prop.tk_online_checkin_days))])
            stays = stays.filtered(lambda r: not r.registration_complete)
            for stay in stays:
                stay._portal_ensure_token()
            # by e-mail, and another way when an add-on has one (a guest without e-mail may have a phone)
            reached = stays._tk_send_guest_message('online_checkin')
            for stay in stays:
                if stay.partner_id.email:
                    stay.with_context(lang=stay.partner_id.lang).message_post_with_source(
                        template, subtype_xmlid='mail.mt_comment')
                elif stay not in reached:
                    continue
                stay.tk_online_checkin_sent = fields.Datetime.now()
        return True


class TkResortGuestRequest(models.Model):
    _inherit = 'tk.resort.guest.request'

    def _tk_notify_guest(self, message):
        res = super()._tk_notify_guest(message)
        for request in self:
            request.reservation_id._tk_push(message, url=f"{request.reservation_id._tk_guest_app_path()}#requests")
        return res


class MailPushDevice(models.Model):
    _inherit = 'mail.push.device'

    @api.model
    def _tk_register_guest_device(self, partner, subscription):
        """A guest's phone allowed notifications (Odoo registers devices of users only)."""
        endpoint = (subscription or {}).get('endpoint')
        keys = (subscription or {}).get('keys')
        if not endpoint or not isinstance(keys, dict) or not keys.get('p256dh') or not keys.get('auth'):
            return False
        Device = self.sudo()
        device = Device.search([('endpoint', '=', endpoint)], limit=1)
        values = {'partner_id': partner.id, 'keys': json.dumps(keys), 'endpoint': endpoint}
        if device:
            device.write(values)
        else:
            device = Device.create(values)
        return device
