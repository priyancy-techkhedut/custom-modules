# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Channels: where bookings come from besides the desk and the website — OTAs through iCal calendars (one per
physical unit: Airbnb, Booking.com, Vrbo, Agoda) and channel managers through the open channel API.

iCal carries dates only and OTAs read it every 30 minutes to 3 hours, so an overbooking can happen: calendars
are read often, units of a type can be held back from OTAs (buffer), and every clash becomes a conflict to
resolve, never a double booking (the availability ledger refuses it)."""
import logging
import secrets
from datetime import timedelta

import requests

from odoo import api, fields, models, modules
from odoo.exceptions import UserError

from . import ical

_logger = logging.getLogger(__name__)

MAX_ICAL_BYTES = 2 * 1024 * 1024
EXPORT_DAYS = 400


class TkResortChannel(models.Model):
    _name = 'tk.resort.channel'
    _description = 'Channel'
    _inherit = ['mail.thread']
    _order = 'sequence, name'
    _check_company_auto = True

    name = fields.Char(required=True, translate=True, tracking=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    kind = fields.Selection([('ical', 'iCal Calendars (OTA, one per unit)'), ('api', 'Channel Manager (API)')],
                            required=True, default='ical', tracking=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company, index=True)
    source_id = fields.Many2one('tk.resort.booking.source', string='Booking Source', required=True,
                                ondelete='restrict', default=lambda self: self.env.ref(
                                    'tk_resort.booking_source_ota', raise_if_not_found=False))
    partner_id = fields.Many2one('res.partner', string='Booked In The Name Of', ondelete='restrict',
                                 help="Guest of the bookings imported from calendars (they carry no guest data). "
                                      "Empty: a contact named after the channel.")
    user_id = fields.Many2one('res.users', string='Conflicts To',
                              default=lambda self: self.env.user if not self.env.user._is_superuser() else False,
                              help="Who gets a to-do when a channel booking clashes with another one. Empty: the "
                                   "property's general manager, or the administrator.")
    commission = fields.Float(string='Commission %', help="What the channel keeps, for revenue reports.")
    feed_ids = fields.One2many('tk.resort.ical.feed', 'channel_id', string='Calendars')
    feed_count = fields.Integer(compute='_compute_counts')
    conflict_count = fields.Integer(compute='_compute_counts')

    def _compute_counts(self):
        Conflict = self.env['tk.resort.channel.conflict']
        for channel in self:
            channel.feed_count = len(channel.feed_ids)
            channel.conflict_count = Conflict.search_count([('channel_id', '=', channel.id), ('state', '=', 'open')])

    def _tk_conflict(self, vals):
        """A booking of this channel that does not fit: recorded, and a to-do for whoever handles conflicts."""
        self.ensure_one()
        conflict = self.env['tk.resort.channel.conflict'].sudo().create(dict(vals, channel_id=self.id))
        user = self.user_id or conflict.property_id.manager_id or self.env.ref('base.user_admin')
        conflict.activity_schedule(
            'mail.mail_activity_data_todo', user_id=user.id,
            summary=self.env._("Overbooking from %(channel)s on %(unit)s", channel=self.name,
                               unit=(conflict.unit_id or conflict.unit_type_id).name),
            note=vals.get('reason'))
        return conflict

    def _tk_partner(self):
        self.ensure_one()
        if not self.partner_id:
            self.sudo().partner_id = self.env['res.partner'].sudo().create({
                'name': self.env._("%(channel)s guest", channel=self.name), 'company_id': self.company_id.id})
        return self.partner_id


class TkResortIcalFeed(models.Model):
    """One unit on one channel: its calendar for the channel (export) and the channel's calendar of it (import)."""
    _name = 'tk.resort.ical.feed'
    _description = 'iCal Calendar'
    _inherit = ['mail.thread']
    _order = 'unit_id, channel_id'
    _check_company_auto = True

    name = fields.Char(compute='_compute_name', store=True)
    channel_id = fields.Many2one('tk.resort.channel', required=True, ondelete='cascade', index=True,
                                 domain="[('kind', '=', 'ical')]")
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='unit_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='unit_id.company_id', store=True, index=True)
    active = fields.Boolean(default=True)
    rate_plan_id = fields.Many2one('tk.resort.rate.plan', string='Priced With', check_company=True,
                                   domain="[('property_id', '=', property_id)]",
                                   help="Calendars carry no price: imported nights are priced with this plan until "
                                        "you set the channel's payout.")
    import_url = fields.Char(string="Channel's Calendar (Import)",
                             help="The .ics address the channel gives for this listing.")
    export_token = fields.Char(copy=False, readonly=True, default=lambda self: secrets.token_urlsafe(24))
    export_url = fields.Char(string='Our Calendar (Export)', compute='_compute_export_url',
                             help="Give this address to the channel: the nights this unit is not available.")
    interval = fields.Integer(string='Read Every', default=30, help="Minutes. 15 at least.")
    last_import = fields.Datetime(readonly=True, copy=False)
    last_status = fields.Selection([('ok', 'Read'), ('not_modified', 'Unchanged'), ('error', 'Error')],
                                   readonly=True, copy=False)
    last_error = fields.Text(readonly=True, copy=False)
    etag = fields.Char(readonly=True, copy=False)
    last_modified = fields.Char(readonly=True, copy=False)
    reservation_ids = fields.One2many('tk.resort.reservation', 'tk_ical_feed_id', string='Imported Bookings')

    _sql_constraints = [
        ('one_per_unit', 'UNIQUE(channel_id, unit_id)', 'This unit already has a calendar on this channel.'),
    ]

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_token_idx" ON "%s" ' % (self._table, self._table)
            + '(export_token)')

    @api.depends('channel_id.name', 'unit_id.name')
    def _compute_name(self):
        for feed in self:
            feed.name = f"{feed.unit_id.name} · {feed.channel_id.name}" if feed.unit_id else ''

    def _compute_export_url(self):
        base = self.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        for feed in self:
            feed.export_url = f"{base}/tk_resort/ical/{feed.export_token}.ics" if feed.export_token else False

    @api.onchange('unit_id')
    def _onchange_unit_id(self):
        if self.unit_id and not self.rate_plan_id:
            self.rate_plan_id = self.env['tk.resort.rate.plan'].search(
                [('property_id', '=', self.unit_id.property_id.id), ('plan_type', '=', 'base'),
                 ('tk_internal', '=', False)], limit=1)

    def action_new_export_url(self):
        """The channel had the address and should not any more: a new one."""
        for feed in self:
            feed.export_token = secrets.token_urlsafe(24)
        return True

    # ------------------------------------------------------------------ export

    def _tk_export_text(self):
        """The unit's calendar for the channel: the nights it is taken (except the channel's own bookings, so
        nothing echoes back) and the nights its type has no more than its buffer of free units."""
        self.ensure_one()
        unit = self.unit_id.sudo()
        start = unit.property_id.business_date or fields.Date.context_today(self)
        end = start + timedelta(days=EXPORT_DAYS)
        self.env.flush_all()
        self.env.cr.execute("""
            SELECT n.date FROM tk_resort_unit_night n
              LEFT JOIN tk_resort_reservation_line l ON l.id = n.line_id
              LEFT JOIN tk_resort_reservation r ON r.id = l.reservation_id
             WHERE n.unit_id = %s AND n.date >= %s AND n.date < %s
               AND (r.tk_ical_feed_id IS NULL OR r.tk_ical_feed_id != %s)""", [unit.id, start, end, self.id])
        busy = {row[0] for row in self.env.cr.fetchall()}
        buffer = unit.unit_type_id.tk_channel_buffer
        if buffer:
            free = self.env['tk.resort.availability']._tk_free(unit.unit_type_id, start, end)[unit.unit_type_id.id]
            busy |= {start + timedelta(days=i) for i, count in enumerate(free) if count <= buffer}
        events = [{'uid': f"{self.export_token[:12]}-{run_start:%Y%m%d}-{run_end:%Y%m%d}@tk_resort",
                   'start': run_start, 'end': run_end, 'summary': 'Not available'}
                  for run_start, run_end in ical.runs(busy)]
        return ical.build(events, prodid='-//TechKhedut//tk_resort//EN', name=unit.name)

    # ------------------------------------------------------------------ import

    def _tk_import(self):
        """Read the channel's calendar (conditional GET) and apply it. Returns 'ok', 'not_modified' or 'error'."""
        self.ensure_one()
        headers = {'User-Agent': 'tk_resort (Odoo) iCal'}
        if self.etag:
            headers['If-None-Match'] = self.etag
        if self.last_modified:
            headers['If-Modified-Since'] = self.last_modified
        now = fields.Datetime.now()
        try:
            response = requests.get(self.import_url, headers=headers, timeout=20, stream=True)
            if response.status_code == 304:
                self.write({'last_import': now, 'last_status': 'not_modified', 'last_error': False})
                return 'not_modified'
            response.raise_for_status()
            content = response.raw.read(MAX_ICAL_BYTES + 1, decode_content=True)
            if len(content) > MAX_ICAL_BYTES:
                raise ValueError("calendar larger than 2 MB")
            text = content.decode(response.encoding or 'utf-8', errors='replace')
            events = ical.parse(text)
        except (requests.RequestException, ValueError) as error:
            _logger.warning("iCal %s not read: %s", self.name, error)
            self.write({'last_import': now, 'last_status': 'error', 'last_error': str(error)})
            return 'error'
        self._tk_apply(events)
        self.write({'last_import': now, 'last_status': 'ok', 'last_error': False,
                    'etag': response.headers.get('ETag') or False,
                    'last_modified': response.headers.get('Last-Modified') or False})
        return 'ok'

    def _tk_apply(self, events):
        """Bookings for the events (new, moved), cancellations for the events gone; a clash is a conflict."""
        self.ensure_one()
        feed = self.sudo()
        day = feed.unit_id.property_id.business_date
        events = [event for event in events if event['status'] != 'CANCELLED' and event['end'] > day]
        Reservation = self.env['tk.resort.reservation'].sudo().with_context(
            tk_resort_skip_checks=True, tk_resort_no_confirmation=True)
        existing = {r.tk_ical_uid: r for r in Reservation.search([('tk_ical_feed_id', '=', feed.id),
                                                                   ('state', 'not in', ('cancelled', 'no_show'))])}
        for event in events:
            reservation = existing.get(event['uid'])
            try:
                with self.env.cr.savepoint():
                    if not reservation:
                        feed._tk_create_booking(Reservation, event)
                    elif reservation.state != 'checked_out' and (
                            reservation.date_from, reservation.date_to) != (event['start'], event['end']):
                        feed._tk_move_booking(reservation, event)
            except UserError as error:
                feed._tk_conflict(event, str(error))
        gone = [r for uid, r in existing.items() if uid not in {e['uid'] for e in events}
                and r.state in ('hold', 'confirmed') and r.date_to > day]
        for reservation in gone:
            reservation._tk_cancel(reason=self.env._("Gone from %(channel)s's calendar", channel=feed.channel_id.name),
                                   fee=0.0)
        return True

    def _tk_create_booking(self, Reservation, event):
        unit = self.unit_id
        plan = self.rate_plan_id or self.env['tk.resort.rate.plan'].sudo().search(
            [('property_id', '=', unit.property_id.id), ('tk_internal', '=', False)], limit=1)
        if not plan:
            raise UserError(self.env._("%(feed)s needs a rate plan to price its bookings.", feed=self.name))
        reservation = Reservation.create({
            'property_id': unit.property_id.id, 'partner_id': self.channel_id._tk_partner().id,
            'rate_plan_id': plan.id, 'source_id': self.channel_id.source_id.id, 'channel_id': self.channel_id.id,
            'tk_ical_feed_id': self.id, 'tk_ical_uid': event['uid'],
            'note': self.env._("From %(channel)s's calendar: %(summary)s", channel=self.channel_id.name,
                               summary=event['summary'] or '-'),
            'line_ids': [(0, 0, {'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': event['start'], 'date_to': event['end'], 'adults': 1})],
        })
        reservation.action_confirm()
        return reservation

    def _tk_move_booking(self, reservation, event):
        if reservation.state == 'checked_in':
            if reservation.date_from != event['start']:
                raise UserError(self.env._("%(reservation)s is in house: its arrival cannot move.",
                                           reservation=reservation.name))
        reservation.line_ids.write({'date_from': event['start'], 'date_to': event['end']})
        reservation.message_post(body=self.env._("Dates changed by %(channel)s: %(start)s → %(end)s.",
                                                 channel=self.channel_id.name, start=event['start'], end=event['end']))

    def _tk_conflict(self, event, reason):
        Conflict = self.env['tk.resort.channel.conflict'].sudo()
        known = Conflict.search([('feed_id', '=', self.id), ('uid', '=', event['uid']), ('date_from', '=', event['start']),
                                 ('date_to', '=', event['end']), ('state', '=', 'open')], limit=1)
        if known:
            return known
        return self.channel_id._tk_conflict({
            'feed_id': self.id, 'property_id': self.property_id.id, 'unit_type_id': self.unit_id.unit_type_id.id,
            'unit_id': self.unit_id.id, 'uid': event['uid'], 'date_from': event['start'], 'date_to': event['end'],
            'summary': event['summary'], 'reason': reason})

    @api.model
    def _tk_cron_import(self):
        """Calendars due: each read and applied in its own transaction (a slow channel does not hold the others)."""
        now = fields.Datetime.now()
        feeds = self.search([('active', '=', True), ('import_url', '!=', False), ('channel_id.active', '=', True)])
        for feed in feeds:
            if feed.last_import and feed.last_import + timedelta(minutes=max(feed.interval, 15)) > now:
                continue
            try:
                feed._tk_import()
                if not modules.module.current_test:
                    self.env.cr.commit()
            except Exception:
                _logger.exception("iCal %s failed", feed.name)
                if not modules.module.current_test:
                    self.env.cr.rollback()
        return True

    def action_import_now(self):
        for feed in self:
            if not feed.import_url:
                raise UserError(self.env._("%(feed)s has no calendar address to read.", feed=feed.name))
            feed._tk_import()
        return True


class TkResortChannelConflict(models.Model):
    """A booking a channel made on dates the unit is already taken: someone must call the guest or the channel."""
    _name = 'tk.resort.channel.conflict'
    _description = 'Channel Conflict'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'state, date_from, id'

    channel_id = fields.Many2one('tk.resort.channel', required=True, ondelete='cascade', index=True)
    feed_id = fields.Many2one('tk.resort.ical.feed', string='Calendar', ondelete='cascade', index='btree_not_null')
    property_id = fields.Many2one('tk.resort.property', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='property_id.company_id', store=True, index=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', string='Unit Type', ondelete='cascade')
    unit_id = fields.Many2one('tk.resort.unit', string='Unit', ondelete='cascade')
    uid = fields.Char(string='Channel Reference', required=True)
    date_from = fields.Date(string='Arrival', required=True)
    date_to = fields.Date(string='Departure', required=True)
    summary = fields.Char(string="Channel's Note")
    reason = fields.Text(readonly=True)
    state = fields.Selection([('open', 'To Resolve'), ('resolved', 'Resolved')], default='open', required=True,
                             tracking=True, index=True)

    @api.depends('unit_id', 'unit_type_id', 'date_from', 'channel_id')
    def _compute_display_name(self):
        for conflict in self:
            conflict.display_name = f"{conflict.channel_id.name}: {(conflict.unit_id or conflict.unit_type_id).name} " \
                                    f"{conflict.date_from} → {conflict.date_to}"

    def action_resolve(self):
        self.write({'state': 'resolved'})
        self.activity_ids.action_done()
        return True


class TkResortUnitType(models.Model):
    _inherit = 'tk.resort.unit.type'

    tk_channel_buffer = fields.Integer(
        string='Kept From Channels', help="When this many units of the type (or fewer) are left on a night, the "
                                          "calendars show every unit taken: the last ones are sold direct.")


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    channel_id = fields.Many2one('tk.resort.channel', string='Channel', index='btree_not_null', tracking=True,
                                 ondelete='restrict')
    tk_ical_feed_id = fields.Many2one('tk.resort.ical.feed', string='From Calendar', readonly=True, copy=False,
                                      index='btree_not_null', ondelete='set null')
    tk_ical_uid = fields.Char(readonly=True, copy=False)

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_channel_booking_idx" ON "%s" ' % (self._table, self._table)
            + '(channel_id, external_ref) WHERE channel_id IS NOT NULL AND external_ref IS NOT NULL')
