# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The open channel API (/tk_resort/api/v1): what a channel manager, or any system the resort chooses, reads and
books. Nothing to pay and no partner to sign with: the resort gives the channel manager an API key.

Each API channel has its own integration user (no password, no backend) and keys scoped to this API only: they
do not open Odoo's RPC. The channel sees the properties and rate plans it is given, books idempotently on its own
reference, and is told by webhook when availability, rates or restrictions change ("ari.changed": it then reads
the ARI of the range) and when the resort changes the state of one of its bookings ("reservation.changed").
Webhooks are signed with HMAC-SHA256 of the body (header X-Tk-Signature: sha256=<hex>)."""
import hashlib
import hmac
import json
import logging
import secrets
from collections import defaultdict
from datetime import date, timedelta

import requests

from odoo import Command, api, fields, models, modules
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

API_SCOPE = 'tk_resort.channel'
ARI_MAX_DAYS = 400
WEBHOOK_TRIES = 8
PRECOMMIT_KEY = 'tk_resort.channel.ari'


class ChannelApiError(Exception):
    """An answer other than 2xx to the API client: HTTP status, a stable code, a message for people."""

    def __init__(self, status, code, message, **extra):
        super().__init__(message)
        self.status, self.code, self.message, self.extra = status, code, message, extra


def _date(value):
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class TkResortChannel(models.Model):
    _inherit = 'tk.resort.channel'

    api_user_id = fields.Many2one('res.users', string='Integration User', readonly=True, copy=False,
                                  ondelete='restrict', help="Who the channel manager is in the history of its bookings.")
    api_key_date = fields.Datetime(string='Key Issued', readonly=True, copy=False)
    property_ids = fields.Many2many('tk.resort.property', string='Properties', check_company=True,
                                    help="What the channel manager reads and sells. Empty: every property of the company.")
    rate_plan_ids = fields.Many2many('tk.resort.rate.plan', string='Rate Plans', check_company=True,
                                     help="The plans it sells. Empty: every plan of its properties.")
    webhook_url = fields.Char(string='Webhook', help="Where to tell the channel manager what changed (HTTPS POST).")
    webhook_secret = fields.Char(readonly=True, copy=False, groups='tk_resort.group_tk_resort_manager',
                                 default=lambda self: secrets.token_hex(32),
                                 help="Signs each webhook: X-Tk-Signature is sha256=HMAC-SHA256(secret, body).")
    event_ids = fields.One2many('tk.resort.channel.event', 'channel_id', string='Webhooks')
    event_error_count = fields.Integer(compute='_compute_event_error_count')
    api_url = fields.Char(string='API Address', compute='_compute_api_url')

    @api.constrains('webhook_url')
    def _check_webhook_url(self):
        for channel in self:
            if channel.webhook_url and not channel.webhook_url.startswith(('https://', 'http://')):
                raise ValidationError(self.env._("The webhook is a web address (https://…)."))

    def _compute_event_error_count(self):
        counts = dict(self.env['tk.resort.channel.event']._read_group(
            [('channel_id', 'in', self.ids), ('state', '=', 'failed')], ['channel_id'], ['__count']))
        for channel in self:
            channel.event_error_count = counts.get(channel, 0)

    def _compute_api_url(self):
        base = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        for channel in self:
            channel.api_url = f"{base}/tk_resort/api/v1" if channel.kind == 'api' else False

    # ------------------------------------------------------------------ keys

    def action_new_api_key(self):
        """A new key for the channel manager, shown once; the old ones stop working."""
        self.ensure_one()
        if self.kind != 'api':
            raise UserError(self.env._("Only channel managers on the API use a key."))
        channel = self.sudo()
        if not channel.api_user_id:
            channel.api_user_id = self.env['res.users'].sudo().with_context(no_reset_password=True).create({
                'name': self.env._("%(channel)s (channel API)", channel=self.name),
                'login': f"tk_channel_{self.id}_{secrets.token_hex(4)}",
                'company_id': self.company_id.id, 'company_ids': [Command.set(self.company_id.ids)],
                'group_ids': [Command.set(self.env.ref('base.group_portal').ids)],
            })
        user = channel.api_user_id
        Keys = self.env['res.users.apikeys'].sudo()
        Keys.search([('user_id', '=', user.id), ('scope', '=', API_SCOPE)]).unlink()
        key = Keys.with_user(user).sudo()._generate(API_SCOPE, self.name, None)
        channel.api_key_date = fields.Datetime.now()
        self.message_post(body=self.env._("A new API key was issued; the previous one no longer works."))
        return {
            'type': 'ir.actions.act_window', 'res_model': 'res.users.apikeys.show', 'name': self.env._("API Key"),
            'views': [(False, 'form')], 'target': 'new', 'context': {'default_key': key},
        }

    def action_revoke_api_key(self):
        for channel in self.sudo().filtered('api_user_id'):
            self.env['res.users.apikeys'].sudo().search(
                [('user_id', '=', channel.api_user_id.id), ('scope', '=', API_SCOPE)]).unlink()
            channel.api_key_date = False
            channel.message_post(body=self.env._("The API key was revoked."))
        return True

    def action_new_webhook_secret(self):
        for channel in self.sudo():
            channel.webhook_secret = secrets.token_hex(32)
        return True

    @api.model
    def _tk_api_channel(self, uid):
        """The channel of an integration user (the key was already checked)."""
        return self.sudo().search([('api_user_id', '=', uid), ('kind', '=', 'api')], limit=1)

    # ------------------------------------------------------------------ read

    def _tk_api_properties(self):
        self.ensure_one()
        domain = [('company_id', '=', self.company_id.id)]
        if self.property_ids:
            domain.append(('id', 'in', self.property_ids.ids))
        return self.env['tk.resort.property'].sudo().search(domain)

    def _tk_api_property(self, property_id):
        prop = self._tk_api_properties().filtered(lambda p: p.id == _int(property_id))
        if not prop:
            raise ChannelApiError(404, 'not_found', "No such property for this channel.")
        return prop

    def _tk_api_plans(self, prop):
        plans = self.env['tk.resort.rate.plan'].sudo().search([('property_id', '=', prop.id), ('tk_internal', '=', False)])
        return plans & self.rate_plan_ids if self.rate_plan_ids else plans

    def _tk_api_describe(self):
        """The properties, their unit types and their rate plans: the ids to book with."""
        result = []
        for prop in self._tk_api_properties():
            result.append({
                'id': prop.id, 'code': prop.code, 'name': prop.name, 'currency': prop.currency_id.name,
                'timezone': prop.tz, 'business_date': str(prop.business_date or ''),
                'check_in': prop.check_in_label, 'check_out': prop.check_out_label,
                'unit_types': [{
                    'id': unit_type.id, 'code': unit_type.code, 'name': unit_type.name, 'units': unit_type.unit_count,
                    'standard_occupancy': unit_type.standard_occupancy, 'max_adults': unit_type.max_adults,
                    'max_children': unit_type.max_children, 'max_occupancy': unit_type.max_occupancy,
                } for unit_type in prop.unit_type_ids],
                'rate_plans': [{
                    'id': plan.id, 'code': plan.code, 'name': plan.name, 'description': plan.description or '',
                    'unit_type_ids': [t.id for t in prop.unit_type_ids if plan._tk_sells(t)],
                    'min_lead_days': plan.min_lead_days, 'max_lead_days': plan.max_lead_days,
                    'cancellation_policy': plan.cancel_policy_id.name or None,
                } for plan in self._tk_api_plans(prop)],
            })
        return result

    def _tk_api_ari(self, prop, date_from, date_to):
        """Availability, rates and restrictions per unit type, night and rate plan. Available counts leave out
        the units kept from channels (the type's buffer)."""
        if not date_from or not date_to or date_to <= date_from:
            raise ChannelApiError(422, 'invalid', "Give date_from and date_to (YYYY-MM-DD), date_to after date_from.")
        if (date_to - date_from).days > ARI_MAX_DAYS:
            raise ChannelApiError(422, 'invalid', f"At most {ARI_MAX_DAYS} nights per request.")
        days = [date_from + timedelta(days=i) for i in range((date_to - date_from).days)]
        unit_types = prop.unit_type_ids
        plans = self._tk_api_plans(prop)
        free = self.env['tk.resort.availability']._tk_free(unit_types, date_from, date_to)
        rows = self.env['tk.resort.restriction'].sudo().search(
            [('property_id', '=', prop.id), ('date', '>=', date_from), ('date', '<', date_to)])
        by_day = defaultdict(list)
        for row in rows:
            by_day[row.date].append(row)
        result = []
        for unit_type in unit_types:
            sold_plans = plans.filtered(lambda plan: plan._tk_sells(unit_type))
            prices = {plan: plan._tk_prices(unit_type, days) for plan in sold_plans}
            scope = {plan: set(plan._tk_restriction_plans().ids) for plan in sold_plans}
            nights = []
            for index, day in enumerate(days):
                rates = []
                for plan in sold_plans:
                    applying = [row for row in by_day[day]
                                if (not row.unit_type_id or row.unit_type_id == unit_type)
                                and (not row.rate_plan_id or row.rate_plan_id.id in scope[plan])]
                    price = prices[plan].get(day)
                    max_stays = [row.max_stay for row in applying if row.max_stay]
                    outside = (plan.date_start and day < plan.date_start) or (plan.date_end and day > plan.date_end)
                    rates.append({
                        'rate_plan_id': plan.id, 'price': price[0] if price else None,
                        'extra_adult': price[1] if price else None, 'extra_child': price[2] if price else None,
                        'min_stay': max([row.min_stay for row in applying] or [0]),
                        'max_stay': min(max_stays) if max_stays else 0,
                        'closed_arrival': any(row.closed_arrival for row in applying),
                        'closed_departure': any(row.closed_departure for row in applying),
                        'stop_sell': bool(outside or not price or any(row.stop_sell for row in applying)),
                    })
                available = free[unit_type.id][index] - unit_type.tk_channel_buffer
                nights.append({'date': str(day), 'available': max(available, 0), 'rates': rates})
            result.append({'unit_type_id': unit_type.id, 'code': unit_type.code, 'nights': nights})
        return {'property_id': prop.id, 'currency': prop.currency_id.name, 'date_from': str(date_from),
                'date_to': str(date_to), 'unit_types': result}

    def _tk_api_reservation(self, reservation):
        reservation = reservation.sudo()
        partner = reservation.partner_id
        return {
            'id': reservation.id, 'number': reservation.name, 'channel_ref': reservation.external_ref,
            'state': reservation.state, 'property_id': reservation.property_id.id,
            'guest': {'name': partner.name, 'email': partner.email or None, 'phone': partner.phone or None,
                      'country': partner.country_id.code or None},
            'rooms': [{
                'unit_type_id': line.unit_type_id.id, 'rate_plan_id': line.rate_plan_id.id,
                'date_from': str(line.date_from), 'date_to': str(line.date_to), 'adults': line.adults,
                'children': line.children, 'unit': line.unit_id.name or None, 'total': line.amount_total,
            } for line in reservation.line_ids.sorted('id')],
            'note': reservation.guest_note or '', 'total': reservation.amount_total,
            'currency': reservation.currency_id.name,
        }

    def _tk_api_find(self, ref):
        reservation = self.env['tk.resort.reservation'].sudo().search(
            [('channel_id', '=', self.id), ('external_ref', '=', str(ref))], limit=1)
        if not reservation:
            raise ChannelApiError(404, 'not_found', "No booking of this channel with this reference.")
        return reservation

    # ------------------------------------------------------------------ book

    def _tk_api_rooms(self, prop, rooms):
        if not isinstance(rooms, list) or not rooms:
            raise ChannelApiError(422, 'invalid', "rooms: give at least one room.")
        unit_types = {unit_type.id: unit_type for unit_type in prop.unit_type_ids}
        plans = {plan.id: plan for plan in self._tk_api_plans(prop)}
        result = []
        for index, room in enumerate(rooms):
            room = room if isinstance(room, dict) else {}
            unit_type = unit_types.get(_int(room.get('unit_type_id')))
            plan = plans.get(_int(room.get('rate_plan_id')))
            date_from, date_to = _date(room.get('date_from')), _date(room.get('date_to'))
            if not unit_type or not plan or not date_from or not date_to or date_to <= date_from:
                raise ChannelApiError(422, 'invalid', f"rooms[{index}]: give unit_type_id and rate_plan_id of this "
                                                      f"property, date_from and date_to (after date_from).")
            total = room.get('total')
            if total is not None and (isinstance(total, bool) or not isinstance(total, (int, float)) or total < 0):
                raise ChannelApiError(422, 'invalid', f"rooms[{index}].total: a positive number, or leave it out.")
            result.append({'total': total, 'vals': {
                'unit_type_id': unit_type.id, 'rate_plan_id': plan.id, 'date_from': date_from, 'date_to': date_to,
                'adults': max(_int(room.get('adults'), 1), 1), 'children': max(_int(room.get('children')), 0)}})
        return result

    def _tk_api_guest(self, guest):
        guest = guest if isinstance(guest, dict) else {}
        name = str(guest.get('name') or '').strip()
        if not name:
            raise ChannelApiError(422, 'invalid', "guest.name is required.")
        email = str(guest.get('email') or '').strip().lower()
        code = str(guest.get('country') or '').strip().upper()
        country = self.env['res.country'].sudo().search([('code', '=', code)], limit=1) if code else False
        values = {'phone': guest.get('phone') or False, 'country_id': country.id if country else False}
        Partner = self.env['res.partner'].sudo()
        partner = Partner.search([('email', '=ilike', email), ('tk_is_guest', '=', True)], limit=1) if email else False
        if partner:
            partner.write({key: value for key, value in values.items() if value and not partner[key]})
            return partner
        return Partner.create({'name': name, 'email': email or False, 'tk_is_guest': True, **values})

    def _tk_api_totals(self, reservation, rooms):
        """The prices the channel sold: spread over the nights of each room (the last night takes the rounding)."""
        for line, room in zip(reservation.line_ids.sorted('id'), rooms):
            nights = line.night_ids.sorted('date')
            if room['total'] is None or not nights:
                continue
            each = line.currency_id.round(room['total'] / len(nights))
            last = line.currency_id.round(room['total'] - each * (len(nights) - 1))
            for night, amount in zip(nights, [each] * (len(nights) - 1) + [last]):
                night.amount = amount

    def _tk_api_conflict(self, prop, ref, rooms, reason):
        room = rooms[0]['vals']
        return self._tk_conflict({
            'property_id': prop.id, 'unit_type_id': room['unit_type_id'], 'uid': str(ref),
            'date_from': min(r['vals']['date_from'] for r in rooms), 'date_to': max(r['vals']['date_to'] for r in rooms),
            'summary': self.env._("%(rooms)s room(s) from the channel API", rooms=len(rooms)), 'reason': reason})

    def _tk_api_book(self, payload):
        """(reservation, created). The same channel_ref twice is the same booking: it is not booked again.
        Channels have sold the stay already: restrictions are not checked again, but nothing is overbooked; a
        booking that does not fit is refused (409) and becomes a conflict for the team."""
        self.ensure_one()
        payload = payload if isinstance(payload, dict) else {}
        ref = str(payload.get('channel_ref') or '').strip()
        if not ref:
            raise ChannelApiError(422, 'invalid', "channel_ref (your booking number) is required.")
        existing = self.env['tk.resort.reservation'].sudo().search(
            [('channel_id', '=', self.id), ('external_ref', '=', ref)], limit=1)
        if existing:
            return existing, False
        prop = self._tk_api_property(payload.get('property_id'))
        rooms = self._tk_api_rooms(prop, payload.get('rooms'))
        partner = self._tk_api_guest(payload.get('guest'))
        Reservation = self.env['tk.resort.reservation'].with_user(self.api_user_id or self.env.user).sudo().with_context(
            tk_resort_skip_checks=True, tk_resort_no_confirmation=True, tk_resort_channel_api=True)
        try:
            with self.env.cr.savepoint():
                reservation = Reservation.create({
                    'property_id': prop.id, 'partner_id': partner.id, 'rate_plan_id': rooms[0]['vals']['rate_plan_id'],
                    'source_id': self.source_id.id, 'channel_id': self.id, 'external_ref': ref,
                    'guest_note': str(payload.get('note') or '') or False,
                    'line_ids': [Command.create(room['vals']) for room in rooms],
                })
                self._tk_api_totals(reservation, rooms)
                reservation.action_confirm()
        except UserError as error:
            conflict = self._tk_api_conflict(prop, ref, rooms, str(error))
            raise ChannelApiError(409, 'not_available', str(error), conflict_id=conflict.id) from error
        return reservation.with_env(self.env), True

    def _tk_api_modify(self, ref, payload):
        """New rooms, dates or guests for a booking not yet checked in; a change that does not fit is refused."""
        self.ensure_one()
        reservation = self._tk_api_find(ref)
        if reservation.state not in ('hold', 'confirmed'):
            raise ChannelApiError(409, 'not_modifiable', f"The booking is {reservation.state}: it cannot change.")
        payload = payload if isinstance(payload, dict) else {}
        rooms = self._tk_api_rooms(reservation.property_id, payload.get('rooms'))
        reservation = reservation.with_user(self.api_user_id or self.env.user).sudo().with_context(
            tk_resort_skip_checks=True, tk_resort_channel_api=True)
        try:
            with self.env.cr.savepoint():
                lines = reservation.line_ids.sorted('id')
                for line, room in zip(lines, rooms):
                    self._tk_api_move_line(line, room['vals'])
                if len(rooms) > len(lines):
                    reservation.line_ids = [Command.create(room['vals']) for room in rooms[len(lines):]]
                lines[len(rooms):].unlink()
                self._tk_api_totals(reservation, rooms)
                if 'note' in payload:
                    reservation.guest_note = str(payload.get('note') or '') or False
                reservation.message_post(body=self.env._("Changed by %(channel)s.", channel=self.name))
        except UserError as error:
            conflict = self._tk_api_conflict(reservation.property_id, ref, rooms, str(error))
            raise ChannelApiError(409, 'not_available', str(error), conflict_id=conflict.id) from error
        return reservation.with_env(self.env)

    def _tk_api_move_line(self, line, vals):
        changes = {key: value for key, value in vals.items()
                   if (line[key].id if key in ('unit_type_id', 'rate_plan_id') else line[key]) != value}
        if not changes:
            return
        if 'unit_type_id' in changes or not line.unit_id:
            line.write(dict(changes, unit_id=False))
            return
        try:
            with self.env.cr.savepoint():
                line.write(changes)
        except UserError:
            line.write(dict(changes, unit_id=False))  # the unit is taken on the new dates: another one of its type

    def _tk_api_cancel(self, ref, reason=None):
        self.ensure_one()
        reservation = self._tk_api_find(ref)
        if reservation.state == 'cancelled':
            return reservation
        if reservation.state not in ('draft', 'hold', 'confirmed'):
            raise ChannelApiError(409, 'not_cancellable', f"The booking is {reservation.state}: it cannot be cancelled.")
        reservation.with_user(self.api_user_id or self.env.user).sudo().with_context(tk_resort_channel_api=True)._tk_cancel(
            reason=str(reason or '') or self.env._("Cancelled by %(channel)s", channel=self.name), fee=0.0)
        return reservation


class TkResortChannelEvent(models.Model):
    """A webhook to send: what changed, for the channel manager to read again."""
    _name = 'tk.resort.channel.event'
    _description = 'Channel Webhook'
    _order = 'id desc'

    channel_id = fields.Many2one('tk.resort.channel', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='channel_id.company_id', store=True)
    event = fields.Selection([('ari.changed', 'Availability, rates or restrictions changed'),
                              ('reservation.changed', 'Booking changed by the resort')], required=True)
    property_id = fields.Many2one('tk.resort.property', ondelete='cascade')
    reservation_id = fields.Many2one('tk.resort.reservation', ondelete='cascade')
    date_from = fields.Date()
    date_to = fields.Date()
    state = fields.Selection([('pending', 'To Send'), ('sent', 'Sent'), ('failed', 'Failed')], default='pending',
                             required=True, index=True)
    attempts = fields.Integer(readonly=True)
    next_try = fields.Datetime(default=fields.Datetime.now, index=True)
    last_error = fields.Text(readonly=True)

    # ------------------------------------------------------------------ what changed

    @api.model
    def _tk_ari_changed(self, changes):
        """Note {property id: (first night, last night)} changed. The changes are gathered until the transaction
        commits (or a savepoint flushes it), then one webhook per channel and property; pending ones are merged
        again when sent."""
        if not changes:
            return
        data = self.env.cr.precommit.data.setdefault(PRECOMMIT_KEY, {})
        if not data:
            self.env.cr.precommit.add(self._tk_create_ari_events)
        for property_id, (start, end) in changes.items():
            if property_id in data:
                start, end = min(start, data[property_id][0]), max(end, data[property_id][1])
            data[property_id] = (start, end)

    @api.model
    def _tk_property_horizon(self, properties):
        """Every night from the business date on: a default price or a buffer changed."""
        return {prop.id: (prop.business_date, prop.business_date + timedelta(days=ARI_MAX_DAYS - 1))
                for prop in properties.sudo() if prop.business_date}

    def _tk_create_ari_events(self):
        data = self.env.cr.precommit.data.pop(PRECOMMIT_KEY, {})
        channels = self.env['tk.resort.channel'].sudo().search(
            [('kind', '=', 'api'), ('webhook_url', '!=', False)]) if data else []
        values = []
        for channel in channels:
            allowed = set(channel._tk_api_properties().ids)
            values += [{'channel_id': channel.id, 'event': 'ari.changed', 'property_id': property_id,
                        'date_from': start, 'date_to': end + timedelta(days=1)}
                       for property_id, (start, end) in data.items() if property_id in allowed]
        if values:
            self.sudo().create(values)

    # ------------------------------------------------------------------ sending

    def _tk_payload(self):
        self.ensure_one()
        payload = {'id': self.id, 'event': self.event, 'channel_id': self.channel_id.id,
                   'created_at': fields.Datetime.to_string(self.create_date)}
        if self.event == 'ari.changed':
            payload.update(property_id=self.property_id.id, date_from=str(self.date_from), date_to=str(self.date_to))
        else:
            payload['reservation'] = self.channel_id._tk_api_reservation(self.reservation_id)
        return payload

    @api.model
    def _tk_merge(self, events):
        """Pending ari.changed of a channel and property are sent as one, over the whole range."""
        groups = defaultdict(lambda: self.browse())
        for event in events:
            key = (event.channel_id, event.event, event.property_id if event.event == 'ari.changed' else event.id)
            groups[key] |= event
        result = []
        for (_channel, kind, _key), group in groups.items():
            head = group.sorted('id')[-1]
            payload = head._tk_payload()
            if kind == 'ari.changed':
                payload.update(date_from=str(min(group.mapped('date_from'))), date_to=str(max(group.mapped('date_to'))))
            result.append((group, payload))
        return result

    def _tk_send(self):
        """POST each (merged) event to its channel; a failure is tried again later, less and less often."""
        for group, payload in self._tk_merge(self):
            channel = group.channel_id[:1].sudo()
            body = json.dumps(payload, separators=(',', ':')).encode()
            signature = hmac.new(channel.webhook_secret.encode(), body, hashlib.sha256).hexdigest()
            try:
                response = requests.post(channel.webhook_url, data=body, timeout=10, headers={
                    'Content-Type': 'application/json', 'User-Agent': 'tk_resort (Odoo) webhook',
                    'X-Tk-Event': payload['event'], 'X-Tk-Delivery': str(payload['id']),
                    'X-Tk-Signature': f"sha256={signature}"})
                response.raise_for_status()
            except requests.RequestException as error:
                attempts = max(group.mapped('attempts')) + 1
                group.write({
                    'attempts': attempts, 'last_error': str(error)[:1000],
                    'state': 'failed' if attempts >= WEBHOOK_TRIES else 'pending',
                    'next_try': fields.Datetime.now() + timedelta(minutes=2 ** attempts)})
                continue
            group.write({'state': 'sent', 'attempts': max(group.mapped('attempts')) + 1, 'last_error': False})

    @api.model
    def _tk_cron_send(self):
        events = self.sudo().search([('state', '=', 'pending'), ('next_try', '<=', fields.Datetime.now()),
                                     ('channel_id.webhook_url', '!=', False), ('channel_id.active', '=', True)],
                                    order='id', limit=500)
        for channel in events.channel_id:
            try:
                events.filtered(lambda event: event.channel_id == channel)._tk_send()
                if not modules.module.current_test:
                    self.env.cr.commit()
            except Exception:
                _logger.exception("Webhooks of %s failed", channel.name)
                if not modules.module.current_test:
                    self.env.cr.rollback()
        return True

    def action_retry(self):
        self.write({'state': 'pending', 'attempts': 0, 'next_try': fields.Datetime.now()})
        return True

    @api.autovacuum
    def _gc_sent(self):
        self.sudo().search([('state', '=', 'sent'), ('write_date', '<', fields.Datetime.now() - timedelta(days=7))]).unlink()


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    def write(self, vals):
        res = super().write(vals)
        if 'state' in vals and not self.env.context.get('tk_resort_channel_api'):
            told = self.sudo().filtered(lambda r: r.channel_id.kind == 'api' and r.channel_id.webhook_url)
            if told:
                self.env['tk.resort.channel.event'].sudo().create([{
                    'channel_id': reservation.channel_id.id, 'event': 'reservation.changed',
                    'reservation_id': reservation.id, 'property_id': reservation.property_id.id,
                } for reservation in told])
        return res


class TkResortAvailability(models.AbstractModel):
    _inherit = 'tk.resort.availability'

    @api.model
    def _tk_recount(self, type_ids, days):
        res = super()._tk_recount(type_ids, days)
        changes = {}
        types = {unit_type.id: unit_type.property_id.id
                 for unit_type in self.env['tk.resort.unit.type'].sudo().browse(set(type_ids))}
        for type_id, day in zip(type_ids, days):
            property_id = types[type_id]
            start, end = changes.get(property_id, (day, day))
            changes[property_id] = (min(start, day), max(end, day))
        self.env['tk.resort.channel.event']._tk_ari_changed(changes)
        return res

    @api.model
    def _tk_refresh_totals(self, unit_types, from_date=None):
        res = super()._tk_refresh_totals(unit_types, from_date)
        Event = self.env['tk.resort.channel.event']
        Event._tk_ari_changed(Event._tk_property_horizon(unit_types.exists().property_id))
        return res


class TkResortAriMixin(models.AbstractModel):
    """Prices and restrictions: any change is an ari.changed for the nights it touches."""
    _name = 'tk.resort.ari.mixin'
    _description = 'Changes Told To Channels'

    def _tk_ari_changes(self):
        if 'date' in self._fields:
            changes = {}
            for record in self.sudo():
                start, end = changes.get(record.property_id.id, (record.date, record.date))
                changes[record.property_id.id] = (min(start, record.date), max(end, record.date))
            return changes
        return self.env['tk.resort.channel.event']._tk_property_horizon(self.sudo().property_id)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        self.env['tk.resort.channel.event']._tk_ari_changed(records._tk_ari_changes())
        return records

    def write(self, vals):
        before = self._tk_ari_changes()
        res = super().write(vals)
        Event = self.env['tk.resort.channel.event']
        Event._tk_ari_changed(before)
        Event._tk_ari_changed(self._tk_ari_changes())
        return res

    def unlink(self):
        self.env['tk.resort.channel.event']._tk_ari_changed(self._tk_ari_changes())
        return super().unlink()


class TkResortRate(models.Model):
    _name = 'tk.resort.rate'
    _inherit = ['tk.resort.rate', 'tk.resort.ari.mixin']


class TkResortRatePlanPrice(models.Model):
    _name = 'tk.resort.rate.plan.price'
    _inherit = ['tk.resort.rate.plan.price', 'tk.resort.ari.mixin']


class TkResortRestriction(models.Model):
    _name = 'tk.resort.restriction'
    _inherit = ['tk.resort.restriction', 'tk.resort.ari.mixin']


class TkResortRatePlan(models.Model):
    _inherit = 'tk.resort.rate.plan'

    def write(self, vals):
        res = super().write(vals)
        if vals.keys() & {'adjustment_type', 'adjustment_value', 'rounding', 'parent_id', 'unit_type_ids',
                          'date_start', 'date_end', 'inherit_restrictions', 'active'}:
            Event = self.env['tk.resort.channel.event']
            Event._tk_ari_changed(Event._tk_property_horizon(self.property_id))
        return res


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    def write(self, vals):
        res = super().write(vals)
        if 'tk_channel_buffer' in vals:
            Event = self.env['tk.resort.channel.event']
            Event._tk_ari_changed(Event._tk_property_horizon(self.property_id))
        return res
