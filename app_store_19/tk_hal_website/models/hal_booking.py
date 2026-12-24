"""D5: showroom visits booked on the website (/book-a-visit, controllers/booking.py).

- Settings per office (hal.office, tab "Showroom Booking"): switch, visit length, visits at the same time, days
  ahead, minimum notice, time zone, staff receiving the visits, closed dates. The bookable days and hours are the
  office's opening hours (hal.office.hours: weekdays + from / to); a visit must fit inside them.
- Texts per website: hal.page 'booking' (page, buttons, confirmation email = form_ack_*, reminder = bk_reminder_*).
- A visit = a hal.booking + an Odoo Calendar meeting for the office staff + a CRM lead + the confirmation email to
  the visitor (HAL layout, .ics file, cancel link); a scheduled action sends the reminder before the visit.
Visitors never read or write these records: the website routes check everything and work as the system.
"""
import base64
import hmac
import logging
import re
import secrets
from datetime import datetime, time, timedelta
from urllib.parse import urlsplit

import pytz
from babel import Locale, UnknownLocaleError
from babel.dates import format_date
from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.addons.base.models.res_partner import _tz_get
from odoo.exceptions import UserError, ValidationError
from odoo.tools import email_normalize, formataddr

_logger = logging.getLogger(__name__)

MAIL_DAILY_LIMIT = 3          # confirmation emails per address a day (as the forms, D2)
UPCOMING_PER_EMAIL = 3        # visits booked ahead per address and website (one visitor cannot fill the agenda)
NAME_MAX = 80
TOKEN_RE = re.compile(r'^[A-Za-z0-9_-]{20,80}$')
STATES = [('booked', 'Booked'), ('done', 'Visited'), ('cancelled', 'Cancelled')]


class HalBookingError(Exception):
    """A visit that cannot be booked: `code` = 'slot' (taken or not bookable any more) or 'limit'."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _babel_locale(lang):
    """A babel locale for the dates of the emails and the page (English when the language is unknown)."""
    try:
        return Locale.parse((lang or 'en_US').replace('-', '_'))
    except (ValueError, UnknownLocaleError):
        return Locale.parse('en_US')


def _ics_text(value):
    """A text value of an iCalendar file (RFC 5545 3.3.11)."""
    value = str(value or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
    return value.replace('\r\n', '\\n').replace('\n', '\\n').replace('\r', '')


def _ics_fold(line):
    """Lines of an iCalendar file are at most 75 octets: longer ones go on with a space."""
    raw = line.encode()
    parts = []
    while len(raw) > (75 if not parts else 74):       # continuation lines start with a space
        cut = 75 if not parts else 74
        while cut and (raw[cut] & 0xC0) == 0x80:      # never cut a UTF-8 character
            cut -= 1
        parts.append(raw[:cut])
        raw = raw[cut:]
    parts.append(raw)
    return b'\r\n '.join(parts)


class HalOffice(models.Model):
    _inherit = 'hal.office'

    booking_on = fields.Boolean(
        string='Take Showroom Visits',
        help='Visitors can book a visit of this office on the website (/book-a-visit). Off for every office: the page '
             'and its buttons are not shown.')
    booking_duration = fields.Integer(string='Visit Length (minutes)', default=60,
                                      help='Visits start one after the other, from the opening time.')
    booking_capacity = fields.Integer(string='Visits at the Same Time', default=1,
                                      help='How many visitors the office can welcome at the same time.')
    booking_days_ahead = fields.Integer(string='Bookable Days Ahead', default=30,
                                        help='Visitors can book up to this many days from today.')
    booking_notice_hours = fields.Integer(string='Minimum Notice (hours)', default=24,
                                          help='A visit must be booked at least this many hours before it starts.')
    booking_tz = fields.Selection(
        _tz_get, string='Time Zone', compute='_compute_booking_tz', store=True, readonly=False,
        help='The opening hours and the times offered to visitors are in this time zone. Default: the company\'s, '
             'else the one of the website\'s country.')
    booking_user_ids = fields.Many2many(
        'res.users', 'hal_office_booking_user_rel', 'office_id', 'user_id', string='Staff Receiving the Visits',
        domain=[('share', '=', False)], groups='base.group_user',
        help='They are invited to the calendar meeting of each visit (and get an email with it).')
    booking_closed_ids = fields.One2many('hal.office.closed', 'office_id', string='Closed Dates',
                                         groups='base.group_user')
    booking_count = fields.Integer(compute='_compute_booking_count', groups='base.group_user')
    booking_issue = fields.Char(compute='_compute_booking_issue', groups='base.group_user')

    @api.depends('website_id')
    def _compute_booking_tz(self):
        for office in self:
            if not office.booking_tz:
                office.booking_tz = office._hal_default_tz()

    def _hal_default_tz(self):
        """The company's time zone, else the main one of the website's country (Tanzania: Africa/Dar_es_Salaam,
        Kenya: Africa/Nairobi), else UTC."""
        website = self.sudo().website_id or self.env['website'].sudo().get_current_website()
        company = website.company_id
        if company.partner_id.tz:
            return company.partner_id.tz
        country = website.hal_country_id or company.country_id
        zones = pytz.country_timezones.get(country.code or '') if country else None
        return zones[0] if zones else 'UTC'

    def _hal_tz(self):
        self.ensure_one()
        try:
            return pytz.timezone(self.sudo().booking_tz or self._hal_default_tz())
        except pytz.UnknownTimeZoneError:
            return pytz.utc

    def _compute_booking_count(self):
        counts = dict(self.env['hal.booking']._read_group(
            [('office_id', 'in', self.ids), ('state', '=', 'booked'), ('start', '>=', fields.Datetime.now())],
            ['office_id'], ['__count']))
        for office in self:
            office.booking_count = counts.get(office._origin, 0)

    @api.depends('booking_on', 'booking_user_ids', 'hours_ids.weekday_from', 'hours_ids.days', 'hours_ids.hour_from',
                 'hours_ids.hour_to', 'booking_duration')
    def _compute_booking_issue(self):
        for office in self:
            issue = ''
            if office.booking_on:
                if not any(line.hal_weekdays() for line in office.hours_ids):
                    issue = _('No visiting time: give the opening hours their first and last day (tab Opening Hours).')
                elif not any((line.hour_to - line.hour_from) * 60 >= office.booking_duration
                             for line in office.hours_ids if line.hal_weekdays()):
                    issue = _('No visiting time: the visit is longer than every opening-hours line.')
                elif not office.booking_user_ids:
                    issue = _('Nobody receives the visits: choose the staff below (the meetings would have no '
                              'attendee).')
            office.booking_issue = issue

    @api.constrains('booking_duration', 'booking_capacity', 'booking_days_ahead', 'booking_notice_hours')
    def _check_booking_settings(self):
        for office in self:
            if not 15 <= office.booking_duration <= 480:
                raise ValidationError(_('A showroom visit lasts between 15 and 480 minutes.'))
            if not 1 <= office.booking_capacity <= 50:
                raise ValidationError(_('The visits at the same time must be between 1 and 50.'))
            if not 1 <= office.booking_days_ahead <= 365:
                raise ValidationError(_('Visits can be booked between 1 and 365 days ahead.'))
            if not 0 <= office.booking_notice_hours <= 720:
                raise ValidationError(_('The minimum notice must be between 0 and 720 hours (30 days).'))

    def action_hal_open_bookings(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('tk_hal_website.action_hal_booking')
        action['domain'] = [('office_id', '=', self.id)]
        action['context'] = {'default_office_id': self.id, 'search_default_filter_upcoming': 1}
        return action

    # ------------------------------------------------------------------ free visiting times
    def _hal_free_slots(self, now=None, day=None):
        """Free visiting times of the office: {local date: [local start (naive datetime), ...]}, only the days with
        at least one free time. A time is offered when the visit fits in an opening-hours line of that weekday,
        starts after the minimum notice, falls within the bookable days and outside the closed dates, and the
        visits already booked at that time leave room (visits at the same time).

        :param now: the current time (UTC, naive), for tests
        :param day: only this local date
        """
        self.ensure_one()
        office = self.sudo()
        if not office.booking_on or not office.active:
            return {}
        tz = office._hal_tz()
        now = now or fields.Datetime.now()
        today = pytz.utc.localize(now).astimezone(tz).date()
        last = today + timedelta(days=office.booking_days_ahead)
        if day:
            if not today <= day <= last:
                return {}
            days = [day]
        else:
            days = [today + timedelta(days=n) for n in range((last - today).days + 1)]
        earliest = now + timedelta(hours=office.booking_notice_hours)
        duration = timedelta(minutes=office.booking_duration)
        closed = [(c.date_from, c.date_to or c.date_from) for c in office.booking_closed_ids]
        lines = [(set(line.hal_weekdays()), line.hour_from, line.hour_to) for line in office.hours_ids]

        candidates = {}             # local start -> (start UTC, stop UTC)
        for current in days:
            if any(first <= current <= until for first, until in closed):
                continue
            midnight = datetime.combine(current, time())
            for weekdays, hour_from, hour_to in lines:
                if current.weekday() not in weekdays:
                    continue
                start = midnight + timedelta(minutes=round(hour_from * 60))
                end = midnight + timedelta(minutes=round(hour_to * 60))
                while start + duration <= end:
                    begin = tz.localize(start).astimezone(pytz.utc).replace(tzinfo=None)
                    if begin >= earliest:
                        candidates.setdefault(start, (begin, begin + duration))     # as _hal_slot_bounds
                    start += duration
        if not candidates:
            return {}
        first_start = min(begin for begin, _stop in candidates.values())
        last_stop = max(stop for _begin, stop in candidates.values())
        booked = self.env['hal.booking'].sudo().search_read(
            [('office_id', '=', office.id), ('state', '!=', 'cancelled'), ('start', '<', last_stop),
             ('stop', '>', first_start)], ['start', 'stop'])
        free = {}
        for local, (begin, stop) in sorted(candidates.items()):
            taken = sum(1 for b in booked if b['start'] < stop and b['stop'] > begin)
            if taken < office.booking_capacity:
                free.setdefault(local.date(), []).append(local)
        return free

    def _hal_slot_bounds(self, local_start):
        """(start, stop) in UTC (naive) of a visit starting at this local time."""
        self.ensure_one()
        tz = self._hal_tz()
        begin = tz.localize(local_start).astimezone(pytz.utc).replace(tzinfo=None)
        return begin, begin + timedelta(minutes=self.sudo().booking_duration)


class HalOfficeClosed(models.Model):
    _name = 'hal.office.closed'
    _description = 'HAL Office Closed Dates (showroom booking)'
    _order = 'date_from, id'

    office_id = fields.Many2one('hal.office', required=True, ondelete='cascade', index=True)
    date_from = fields.Date(string='From', required=True)
    date_to = fields.Date(string='Until', help='Empty: one day.')
    reason = fields.Char(string='Reason', translate=True, help='For the staff, e.g. Christmas, stock taking.')

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for line in self:
            if line.date_to and line.date_to < line.date_from:
                raise ValidationError(_('A closed period cannot end before it starts.'))


class HalBooking(models.Model):
    _name = 'hal.booking'
    _inherit = ['mail.thread']
    _description = 'HAL Showroom Visit'
    _order = 'start desc, id desc'

    name = fields.Char(string='Visitor', required=True, tracking=True)
    email = fields.Char(string='Email', required=True)
    email_normalized = fields.Char(compute='_compute_email_normalized', store=True, index=True)
    phone = fields.Char(string='Phone')
    website_id = fields.Many2one('website', string='Website', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='website_id.company_id', store=True, index=True, string='Company')
    office_id = fields.Many2one('hal.office', string='Office', required=True, ondelete='restrict', index=True,
                                tracking=True)
    start = fields.Datetime(string='Start', required=True, index=True, tracking=True)
    stop = fields.Datetime(string='End', required=True)
    local_time = fields.Char(string='Office Time', compute='_compute_local_time',
                             help='Date and time of the visit in the office\'s time zone.')
    vehicle_id = fields.Many2one('hal.vehicle', string='Vehicle of Interest', ondelete='set null')
    message = fields.Text(string='Message')
    state = fields.Selection(STATES, string='Status', default='booked', required=True, index=True, tracking=True)
    lead_id = fields.Many2one('crm.lead', string='Lead', ondelete='set null', readonly=True, copy=False)
    event_id = fields.Many2one('calendar.event', string='Meeting', ondelete='set null', readonly=True, copy=False)
    cancel_token = fields.Char(copy=False, index='btree_not_null', groups='base.group_system')
    consent_date = fields.Datetime(string='Consent Given On', readonly=True, copy=False)
    mail_date = fields.Datetime(string='Confirmation Sent', readonly=True, copy=False)
    reminder_date = fields.Datetime(string='Reminder Sent', readonly=True, copy=False)
    cancel_date = fields.Datetime(string='Cancelled On', readonly=True, copy=False)
    lang = fields.Char(string='Language', readonly=True, help='The website language of the visitor (emails).')

    @api.depends('email')
    def _compute_email_normalized(self):
        for booking in self:
            booking.email_normalized = email_normalize(booking.email) or False

    @api.depends('start', 'stop', 'office_id.booking_tz')
    def _compute_local_time(self):
        for booking in self:
            if booking.start and booking.office_id:
                when = booking._hal_when()
                booking.local_time = '%s, %s' % (when['date'], when['time_zone'])
            else:
                booking.local_time = False

    @api.depends('name', 'start', 'office_id')
    def _compute_display_name(self):
        for booking in self:
            if booking.start and booking.office_id:
                when = booking._hal_when()
                booking.display_name = '%s · %s %s' % (booking.name or '', when['short'], when['time'])
            else:
                booking.display_name = booking.name or ''

    @api.constrains('start', 'stop')
    def _check_times(self):
        for booking in self:
            if booking.stop <= booking.start:
                raise ValidationError(_('A visit must end after it starts.'))

    # ------------------------------------------------------------------ labels
    def _hal_when(self, lang=None):
        """Labels of the visit in the office's time zone: date ("Friday 9 October 2026"), short ("Fri 9 Oct"),
        time ("10:00"), time_zone ("10:00 – 11:00 EAT")."""
        self.ensure_one()
        tz = self.office_id._hal_tz()
        start = pytz.utc.localize(self.start).astimezone(tz)
        stop = pytz.utc.localize(self.stop).astimezone(tz)
        locale = _babel_locale(lang or self.lang or self.env.lang)
        return {
            'date': format_date(start.date(), 'EEEE d MMMM y', locale=locale),
            'short': format_date(start.date(), 'EEE d MMM', locale=locale),
            'time': start.strftime('%H:%M'),
            'time_zone': '%s – %s %s' % (start.strftime('%H:%M'), stop.strftime('%H:%M'), start.tzname() or ''),
        }

    def _hal_rows(self, lang=None):
        """(label, value) details of the visit: emails, lead and meeting."""
        self.ensure_one()
        office = self.office_id.sudo()
        when = self._hal_when(lang)
        rows = [(_('Office'), office.hal_title()), (_('Date'), when['date']), (_('Time'), when['time_zone'])]
        if office.address_inline or office.address:
            rows.append((_('Address'), office.address_inline or ', '.join(office.hal_address_lines(True))))
        if office.phone_ids:
            rows.append((_('Phone'), office.phone_ids[0].number))
        if self.vehicle_id:
            rows.append((_('Vehicle of interest'), self.vehicle_id.sudo().name))
        return rows

    def hal_cancel_url(self):
        self.ensure_one()
        return '%s/book-a-visit/cancel/%s' % (self.website_id.get_base_url(), self.sudo().cancel_token or '')

    # ------------------------------------------------------------------ booking (website)
    @api.model
    def _hal_book(self, website, office, local_start, vals, page=None):
        """Book a visit for a visitor of `website` (called by the website route as the system, after the spam
        checks and the validation of the answers).

        The office row is updated first: two visitors booking the same office at the same moment are handled one
        after the other (the second request is retried by Odoo and then sees the first visit), so the last place
        of a time can never be given twice.

        :param local_start: start of the visit in the office's local time (naive datetime)
        :param vals: name, email, phone, vehicle_id, message
        :raise HalBookingError: 'slot' (the time is no longer free / bookable) or 'limit'
        """
        office = office.sudo()
        self.env.cr.execute('UPDATE hal_office SET write_date = write_date WHERE id = %s', [office.id])
        if local_start not in office._hal_free_slots(day=local_start.date()).get(local_start.date(), []):
            raise HalBookingError('slot')
        now = fields.Datetime.now()
        email = email_normalize(vals['email'])
        if self.sudo().search_count([('website_id', '=', website.id), ('email_normalized', '=', email),
                                     ('state', '=', 'booked'), ('start', '>', now)]) >= UPCOMING_PER_EMAIL:
            raise HalBookingError('limit')
        start, stop = office._hal_slot_bounds(local_start)
        booking = self.sudo().with_context(mail_create_nosubscribe=True, mail_create_nolog=True).create({
            'name': ' '.join(vals['name'].split())[:NAME_MAX],
            'email': vals['email'],
            'phone': vals.get('phone') or False,
            'website_id': website.id,
            'office_id': office.id,
            'start': start,
            'stop': stop,
            'vehicle_id': vals.get('vehicle_id') or False,
            'message': vals.get('message') or False,
            'cancel_token': secrets.token_urlsafe(32),
            'consent_date': now,
            'lang': vals.get('lang') or False,
        })
        page = page or website.hal_page('booking').sudo()
        lang = vals.get('lang')
        booking.lead_id = booking._hal_create_lead(page, lang)
        booking.event_id = booking._hal_create_event(lang)
        try:
            with self.env.cr.savepoint():
                booking._hal_send_mail(page, 'confirm', lang)
        except Exception:
            _logger.exception("HAL showroom visit %s: the confirmation email could not be prepared", booking.id)
        return booking

    @api.model
    def _hal_lead_type(self, team):
        """A lead when the CRM (or the team) uses leads, else an opportunity (like the website forms)."""
        if team:
            return 'lead' if team.use_leads else 'opportunity'
        use_leads = self.env.ref('crm.group_use_lead', raise_if_not_found=False)
        user_group = self.env.ref('base.group_user')
        return 'lead' if use_leads and use_leads in user_group.sudo().all_implied_ids else 'opportunity'

    def _hal_create_lead(self, page, lang=None):
        self.ensure_one()
        website = self.website_id
        team = page.sudo().form_team_id or website.crm_default_team_id
        when = self._hal_when(lang)
        rows = [(_('Email'), self.email), (_('Phone'), self.phone or '')] + self._hal_rows(lang)
        body = Markup('').join(Markup('<p>%s</p>') % line for line in (self.message or '').split('\n') if line.strip())
        table = Markup('<table>%s</table>') % Markup('').join(
            Markup('<tr><td><b>%s</b></td><td>%s</td></tr>') % (label, value) for label, value in rows)
        tag = self.env.ref('tk_hal_website.crm_tag_booking', raise_if_not_found=False)
        tags = (tag.ids if tag else []) + page.sudo().form_tag_ids.ids
        medium = self.env.ref('utm.utm_medium_website', raise_if_not_found=False)
        source = self.env.ref('tk_hal_website.utm_source_hal_website', raise_if_not_found=False)
        return self.env['crm.lead'].sudo().with_context(mail_create_nosubscribe=True).create({
            'name': _('Showroom visit: %(name)s, %(date)s %(time)s', name=self.name, date=when['short'],
                      time=when['time']),
            'hal_form': 'booking',
            'type': self._hal_lead_type(team),
            'company_id': website.company_id.id,
            'team_id': team.id,
            'user_id': website.crm_default_user_id.id,
            'contact_name': self.name,
            'email_from': self.email,
            'phone': self.phone,
            'hal_office_id': self.office_id.id,
            'hal_vehicle_id': self.vehicle_id.id,
            'hal_consent_date': self.consent_date,
            'description': body + table,
            'tag_ids': [(6, 0, tags)],
            'medium_id': medium.id if medium else False,
            'source_id': source.id if source else False,
        })

    def _hal_create_event(self, lang=None):
        """The Odoo Calendar meeting of the visit: the office staff are invited (Odoo sends them the invitation)."""
        self.ensure_one()
        office = self.office_id.sudo()
        staff = office.booking_user_ids
        name = _('Showroom visit: %s', self.name)
        if self.vehicle_id:
            name = '%s (%s)' % (name, self.vehicle_id.sudo().name)
        details = [(_('Visitor'), self.name), (_('Email'), self.email), (_('Phone'), self.phone or '')]
        if self.vehicle_id:
            details.append((_('Vehicle of interest'), self.vehicle_id.sudo().name))
        description = Markup('<p>%s</p>') % Markup('<br/>').join(
            Markup('<b>%s</b>: %s') % (label, value) for label, value in details)
        if self.message:
            description += Markup('<p>%s</p>') % Markup('<br/>').join(escape(line) for line in self.message.split('\n'))
        return self.env['calendar.event'].sudo().with_context(
            skip_contact_description=True, mail_create_nosubscribe=True,
        ).create({
            'name': name,
            'start': self.start,
            'stop': self.stop,
            'user_id': staff[:1].id or False,
            'partner_ids': [(6, 0, staff.partner_id.ids)],
            'location': office.address_inline or office.hal_title(),
            'description': description,
            'event_tz': office._hal_tz().zone,
            'opportunity_id': self.lead_id.id or False,
            'res_model_id': self.env['ir.model']._get_id('hal.booking'),
            'res_id': self.id,
        })

    # ------------------------------------------------------------------ emails to the visitor
    def _hal_ics(self):
        """The visit as an iCalendar file (attached to the confirmation email)."""
        self.ensure_one()
        office = self.office_id.sudo()
        website = self.website_id
        stamp = '%Y%m%dT%H%M%SZ'
        host = urlsplit(website.get_base_url()).hostname or 'localhost'
        lines = [
            'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//HAL//Showroom Booking//EN', 'CALSCALE:GREGORIAN',
            'METHOD:PUBLISH', 'BEGIN:VEVENT',
            'UID:hal-booking-%s@%s' % (self.id, host),
            'DTSTAMP:%s' % fields.Datetime.now().strftime(stamp),
            'DTSTART:%s' % self.start.strftime(stamp),
            'DTEND:%s' % self.stop.strftime(stamp),
            'SUMMARY:%s' % _ics_text(_('Showroom visit at %(company)s (%(office)s)',
                                       company=website.company_id.name or website.name, office=office.hal_title())),
            'LOCATION:%s' % _ics_text(office.address_inline or office.hal_title()),
            'DESCRIPTION:%s' % _ics_text('\n'.join('%s: %s' % row for row in self._hal_rows())),
            'STATUS:CONFIRMED', 'END:VEVENT', 'END:VCALENDAR',
        ]
        return b'\r\n'.join(_ics_fold(line) for line in lines) + b'\r\n'

    def _hal_send_mail(self, page, kind, lang=None):
        """Queue the confirmation ('confirm'), the reminder ('reminder') or the cancellation by the staff
        ('cancelled') of the visit to the visitor, in the HAL email layout, with the texts of the booking page of the
        website. The email is kept on the visit.

        :return: the mail.mail, empty when nothing is sent (switched off, no / blacklisted address, daily limit,
                 no sender address)
        """
        self.ensure_one()
        Mail = self.env['mail.mail'].sudo()
        page = page.sudo()
        email = self.email_normalized
        confirm = kind == 'confirm'
        if not email or (confirm and page and not page.form_ack_send):
            return Mail
        if self.env['mail.blacklist'].sudo().search_count([('email', '=', email)]):
            return Mail
        if confirm:
            since = fields.Datetime.now() - timedelta(days=1)
            if self.sudo().search_count([('email_normalized', '=', email), ('mail_date', '>', since)]) \
                    >= MAIL_DAILY_LIMIT:
                _logger.info("HAL showroom visit %s: no confirmation, daily limit of the address reached", self.id)
                return Mail
        website = self.website_id
        company = website.company_id
        sender = company.email_formatted or self.env['ir.mail_server'].sudo()._get_default_from_address()
        if not sender:
            _logger.warning("HAL showroom visit %s: no email sent, the company %s has no email address",
                            self.id, company.name)
            return Mail
        when = self._hal_when(lang)
        office = self.office_id.sudo()
        words = {'{name}': self.name, '{office}': office.hal_title(), '{date}': when['date'], '{time}': when['time'],
                 '{website}': website.name or '', '{company}': company.name or ''}
        subject_field, body_field = {
            'confirm': ('form_ack_subject', 'form_ack_body'),
            'reminder': ('bk_reminder_subject', 'bk_reminder_body'),
            'cancelled': ('bk_cancel_mail_subject', 'bk_cancel_mail_body'),
        }[kind]
        subject = ' '.join(str(page.hal_v(subject_field) or '').split()) or _('Your showroom visit')
        body = str(page.hal_v(body_field) or '')
        for key, value in words.items():
            subject = subject.replace(key, value)
            body = body.replace(key, escape(value))
        body = Markup(body)
        rows = self._hal_rows(lang)
        link = '<a href="%s" style="color:#E9282B;font-weight:bold;">%s</a>'
        if kind == 'cancelled':
            # a cancelled visit: a link to book again (while the website takes visits) instead of the cancel link
            extra = [(_('New visit'), Markup(link) % (website.get_base_url() + website.hal_booking_url(),
                                                      _('Book a new visit')))] if website.hal_booking_offices() else []
        else:
            # the private cancel link: last line of the visit details, only in what the visitor gets
            extra = [(_("Can't make it?"), Markup(link) % (self.hal_cancel_url(), _('Cancel the visit')))]
        summary = Markup('<table>%s</table>') % Markup('').join(
            Markup('<tr><td><b>%s</b></td><td>%s</td></tr>') % (label, value) for label, value in rows)
        vals = {
            'subject': subject,
            'body': body + summary,                                            # shown on the visit (chatter)
            'body_html': website._hal_mail_html(subject, body, rows + extra, _('Your visit')),   # the visitor's
            'email_from': sender,
            'email_to': formataddr((self.name, email)),
            'reply_to': page.form_ack_reply_to or sender,
            'model': self._name,
            'res_id': self.id,
            'author_id': company.partner_id.id,
            'auto_delete': False,
        }
        if confirm:
            attachment = self.env['ir.attachment'].sudo().create({
                'name': 'showroom-visit.ics', 'mimetype': 'text/calendar', 'res_model': self._name, 'res_id': self.id,
                'datas': base64.b64encode(self._hal_ics()),
            })
            vals['attachment_ids'] = [(4, attachment.id)]
        mail = Mail.create(vals)
        if kind != 'cancelled':
            self.sudo().write({'mail_date' if confirm else 'reminder_date': fields.Datetime.now()})
        return mail

    @api.model
    def _cron_hal_booking_reminder(self, now=None):
        """Reminder emails, once per visit, the hours set on the booking page of each website before the visit.
        Visits booked inside that time only get the confirmation."""
        now = now or fields.Datetime.now()
        for website in self.env['website'].sudo().search([]):
            page = website.hal_page('booking').sudo()
            if page and not page.bk_reminder_on:
                continue
            hours = page.hal_v('bk_reminder_hours') or 24
            window = timedelta(hours=hours)
            visits = self.sudo().search([('website_id', '=', website.id), ('state', '=', 'booked'),
                                         ('reminder_date', '=', False), ('start', '>', now),
                                         ('start', '<=', now + window)])
            for visit in visits:
                if visit.create_date > visit.start - window:
                    continue
                try:
                    with self.env.cr.savepoint():
                        lang = visit.lang or website.default_lang_id.code
                        visit.with_context(lang=lang)._hal_send_mail(page.with_context(lang=lang), 'reminder', lang)
                        visit.reminder_date = now
                except Exception:
                    _logger.exception("HAL showroom visit %s: the reminder could not be sent", visit.id)

    # ------------------------------------------------------------------ cancel / done
    @api.model
    def _hal_from_token(self, token):
        """The visit of a cancel link, or an empty record."""
        if not token or not TOKEN_RE.match(token):
            return self.browse()
        booking = self.sudo().search([('cancel_token', '=', token)], limit=1)
        if booking and hmac.compare_digest(booking.cancel_token or '', token):
            return booking
        return self.browse()

    def hal_can_cancel(self):
        """The visitor can still cancel online: booked and not started."""
        self.ensure_one()
        return self.state == 'booked' and self.start > fields.Datetime.now()

    def _hal_cancel(self, by_visitor=False):
        """Cancel the visits: the time is free again, the meeting is archived, the lead gets a note and the staff
        are told."""
        now = fields.Datetime.now()
        for booking in self.filtered(lambda b: b.state == 'booked').sudo():
            booking.write({'state': 'cancelled', 'cancel_date': now})
            when = booking._hal_when()
            who = _('The visitor') if by_visitor else (self.env.user.name or _('The staff'))
            note = _('%(who)s cancelled the showroom visit of %(date)s, %(time)s (%(office)s).', who=who,
                     date=when['date'], time=when['time_zone'], office=booking.office_id.hal_title())
            event = booking.event_id
            if event:
                event.with_context(no_mail_to_attendees=True).write({'active': False})
            if booking.lead_id:
                booking.lead_id.message_post(body=note, subtype_xmlid='mail.mt_note')
            staff = booking.office_id.booking_user_ids.partner_id
            booking.message_post(body=note, subtype_xmlid='mail.mt_note', partner_ids=staff.ids)
            if not by_visitor and booking.start > now:
                booking._hal_tell_cancelled()
        return True

    def _hal_tell_cancelled(self):
        """The staff cancelled a coming visit: tell the visitor (setting of the booking page). Never blocks the
        cancellation: an email problem is logged."""
        self.ensure_one()
        page = self.website_id.hal_page('booking').sudo()
        if page and not page.bk_cancel_mail_on:
            return
        lang = self.lang or self.website_id.default_lang_id.code
        try:
            with self.env.cr.savepoint():
                self.with_context(lang=lang)._hal_send_mail(page.with_context(lang=lang), 'cancelled', lang)
        except Exception:
            _logger.exception("HAL showroom visit %s: the cancellation email could not be sent", self.id)

    def action_hal_cancel(self):
        if any(b.state != 'booked' for b in self):
            raise UserError(_('Only booked visits can be cancelled.'))
        return self._hal_cancel()

    def action_hal_done(self):
        self.filtered(lambda b: b.state == 'booked').write({'state': 'done'})
        return True

    def action_hal_reset(self):
        """Back to booked (a visit marked as visited by mistake). A cancelled visit stays cancelled: its time may
        have been given to someone else."""
        self.filtered(lambda b: b.state == 'done').write({'state': 'booked'})
        return True
