# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The guest app: /resort/stay/<id>?access_token=… (the private link of the stay), its forms, online check-in,
notifications. No account: the link is the key, like the booking page."""
import json
import re
from datetime import datetime, timedelta

import pytz
from babel.dates import format_date as babel_date, format_skeleton

from odoo import http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request
from odoo.tools import consteq
from odoo.tools.misc import babel_locale_parse, file_open, format_time, get_lang
from odoo.addons.rating.models.rating_data import RATING_HAPPY_VALUE, RATING_NEUTRAL_VALUE, RATING_UNHAPPY_VALUE

APP = '/resort/stay'
LIB = '/tk_resort/static/lib/mrz'


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clock(prop, lang=None):
    """Days and times in the guest's language, on the resort's clock: when(utc) -> {key, day, weekday, date, time};
    day(date) -> "Thu, Oct 15"."""
    lang = lang or request.env.lang or 'en_US'
    locale = babel_locale_parse(lang)
    tz = pytz.timezone(prop.tz or 'UTC')

    def day(value):
        return format_skeleton('MMMEd', value, locale=locale)

    def when(start):
        moment = pytz.utc.localize(start).astimezone(tz)
        return {'key': moment.date().isoformat(), 'day': day(moment),
                'weekday': babel_date(moment, 'EEE', locale=locale), 'date': babel_date(moment, 'd', locale=locale),
                'time': format_time(request.env, start, tz=prop.tz, time_format='short', lang_code=lang)}
    return day, when


class TkResortGuestApp(http.Controller):

    def _stay(self, reservation_id, access_token):
        stay = request.env['tk.resort.reservation'].sudo().browse(_int(reservation_id)).exists()
        if not stay or not access_token or not stay.access_token or not consteq(stay.access_token, str(access_token)) \
                or stay.state in ('draft', 'cancelled'):
            raise request.not_found()
        return stay

    def _back(self, stay, anchor='', message=None, error=None):
        query = f"access_token={stay.access_token}"
        if message:
            query += f"&message={message}"
        if error:
            query += f"&error={error if isinstance(error, str) else 1}"
        return request.redirect(f"{APP}/{stay.id}?{query}{'#' + anchor if anchor else ''}")

    # ------------------------------------------------------------------ what the page shows

    def _tk_duration(self, minutes):
        hours, minutes = divmod(int(round(minutes)), 60)
        if not hours:
            return request.env._("%(minutes)s min", minutes=minutes)
        if not minutes:
            return request.env._("%(hours)s h", hours=hours)
        return request.env._("%(hours)s h %(minutes)s min", hours=hours, minutes=minutes)

    def _tk_sessions(self, stay, sessions, when):
        """The activities to book, with their day (the chips), picture, length and prices."""
        prop = stay.property_id
        rows = []
        for session in sessions:
            activity = session.activity_id
            adult = activity.product_id.lst_price
            child = activity.child_price or adult
            rows.append({
                'session': session, 'activity': activity, 'when': when(session.start),
                'image': stay._tk_guest_media_path(activity) if activity.image_512 else '',
                'length': self._tk_duration(activity.duration * 60) if activity.duration else '',
                'adult': adult, 'child': child, 'adult_label': prop.currency_id.format(adult),
                'child_label': prop.currency_id.format(child) if child != adult else '',
            })
        return rows

    def _tk_spa_menu(self, stay, spa_slots, when):
        """The treatments, each with its free times by day and who gives it."""
        prop = stay.property_id
        menu = []
        for treatment in dict.fromkeys(slot[0] for slot in spa_slots):
            days = {}
            for slot_treatment, start, _label in spa_slots:
                if slot_treatment == treatment:
                    free = {'value': f'{treatment.id}|{start.isoformat()}', **when(start)}
                    days.setdefault((free['key'], free['day']), []).append(free)
            menu.append({
                'treatment': treatment, 'length': self._tk_duration(treatment.duration),
                'price': prop.currency_id.format(treatment.product_id.lst_price * (treatment.persons or 1)),
                'days': [(key, label, times) for (key, label), times in days.items()],
                'count': sum(len(times) for times in days.values()),
            })
        return menu

    def _tk_plans(self, stay, when):
        """What the guest has booked (activities, spa), in time order."""
        prop = stay.property_id
        plans = [{'start': b.start, 'icon': 'fa-compass', 'name': b.activity_id.name, 'when': when(b.start),
                  'where': b.activity_id.meeting_point or '', 'amount': prop.currency_id.format(b.amount)}
                 for b in stay.tk_activity_booking_ids.filtered(lambda b: b.state != 'cancelled')]
        plans += [{'start': b.start, 'icon': 'fa-leaf', 'name': b.treatment_id.name, 'when': when(b.start),
                   'where': ' · '.join(name for name in (b.therapist_id.name, b.room_id.name) if name),
                   'amount': prop.currency_id.format(b.amount)}
                  for b in stay.tk_spa_booking_ids.filtered(lambda b: b.state != 'cancelled')]
        return sorted(plans, key=lambda plan: plan['start'])

    def _tk_bill(self, stay, day):
        """The folio by day: [(day, lines)]."""
        days = {}
        for line in stay.folio_ids.line_ids.sorted(lambda line: (line.date, line.id)):
            days.setdefault(line.date, []).append(line)
        return [(day(date), lines) for date, lines in days.items()]

    # ------------------------------------------------------------------ the app

    @http.route(f'{APP}/<int:reservation_id>', type='http', auth='public', website=True, sitemap=False)
    def app(self, reservation_id, access_token=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        prop = stay.property_id
        today = prop.business_date
        open_stay = stay.state in ('confirmed', 'checked_in')
        # every session of the stay, the full ones too (shown as full): the guest sees the whole programme
        Engine = request.env['tk.resort.booking.engine']
        extras = Engine._tk_extras(prop, max(stay.date_from, today), stay.date_to, full=True, limit=200) \
            if open_stay else {'sessions': [], 'treatments': []}
        spa_slots = Engine._tk_spa_slots(prop, extras['treatments'], max(stay.date_from, today), stay.date_to,
                                         per_day=2) if open_stay else []
        express = request.env.ref('tk_resort.request_type_express_checkout', raise_if_not_found=False)
        deposit = stay.folio_ids.invoice_ids.filtered(
            lambda move: move.state == 'posted' and move.payment_state not in ('paid', 'in_payment', 'reversed'))[:1]
        day, when = _clock(prop)
        sessions = self._tk_sessions(stay, extras['sessions'], when)
        brand = prop._tk_brand()
        cover = prop if prop.image_512 else stay.line_ids.unit_type_id.filtered('image_512')[:1]
        pid = stay.partner_id.id
        return request.render('tk_resort.guest_app', {
            'stay': stay, 'prop': prop, 'token': stay.access_token, 'base': f'{APP}/{stay.id}',
            'in_house': stay.state == 'checked_in', 'open_stay': open_stay,
            'logo': brand['logo'], 'initials': brand['initials'],
            'cover': f"{stay._tk_guest_media_path(cover)}&size=1024" if cover else '',
            'arrive': day(stay.date_from), 'leave': day(stay.date_to),
            # the night of the stay, for the guest in house (1 on the day of arrival)
            'night': min(max((today - stay.date_from).days + 1, 1), stay.nights or 1),
            'request_types': request.env['tk.resort.request.type'].sudo().search(
                [('guest_visible', '=', True)] + ([('id', '!=', express.id)] if express else [])),
            'requests': stay.request_ids.sorted('id', reverse=True),
            'room_service_url': stay._tk_room_service_url(),
            'sessions': sessions,
            'session_days': list(dict.fromkeys((row['when']['key'], row['when']['weekday'], row['when']['date'])
                                               for row in sessions)),
            'spa_menu': self._tk_spa_menu(stay, spa_slots, when),
            # the guest may choose who and where (or leave it to us)
            'spa_rooms': request.env['tk.resort.spa.room'].sudo().search([('property_id', '=', prop.id)])
            if spa_slots else [],
            'plans': self._tk_plans(stay, when),
            'bill': self._tk_bill(stay, day),
            'charged': sum(stay.folio_ids.line_ids.mapped('price_total')),
            'pay_url': deposit._get_portal_payment_link() if deposit else False,
            'can_checkout': stay.state == 'checked_in' and today >= stay.date_to - timedelta(days=1),
            'whatsapp': re.sub(r'\D', '', prop.tk_whatsapp or ''),
            'vapid': request.env['mail.push.device'].sudo().get_web_push_vapid_public_key(),
            'message': kwargs.get('message'), 'error': kwargs.get('error'),
            'offers': stay._tk_guest_offers() if open_stay else [],
            'pid': pid, 'hash': stay._sign_token(pid),
            'my_stays': stay.partner_id._tk_my_stays_url(),
            'no_header': True, 'no_footer': True,
        })

    @http.route(f'{APP}/<int:reservation_id>/media/<string:kind>/<int:record_id>', type='http', auth='public',
                sitemap=False)
    def media(self, reservation_id, kind, record_id, access_token=None, size=None, **kwargs):
        """The pictures of the app: the resort, its room types and activities (the guest cannot read them)."""
        stay = self._stay(reservation_id, access_token)
        model = {'property': 'tk.resort.property', 'type': 'tk.resort.unit.type', 'activity': 'tk.resort.activity'}
        record = request.env[model[kind]].sudo().browse(record_id).exists() if kind in model else None
        if not record or (record if kind == 'property' else record.property_id) != stay.property_id \
                or not record.image_512:
            raise request.not_found()
        field = 'image_1024' if size == '1024' else 'image_512'
        return request.env['ir.binary']._get_image_stream_from(record, field).get_response(max_age=3600)

    @http.route(f'{APP}/<int:reservation_id>/request', type='http', auth='public', website=True, methods=['POST'],
                sitemap=False)
    def request_service(self, reservation_id, access_token=None, type_id=None, description=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        request_type = request.env['tk.resort.request.type'].sudo().browse(_int(type_id)).exists()
        if not request_type or not request_type.guest_visible or stay.state not in ('confirmed', 'checked_in'):
            return self._back(stay, 'requests', error=True)
        request.env['tk.resort.guest.request'].sudo().create({
            'reservation_id': stay.id, 'type_id': request_type.id, 'source': 'guest_app',
            'description': (description or '').strip()[:1000] or False})
        return self._back(stay, 'requests', message='request')

    @http.route(f'{APP}/<int:reservation_id>/upgrade', type='http', auth='public', website=True, methods=['POST'],
                sitemap=False)
    def take_offer(self, reservation_id, access_token=None, offer_id=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        if stay.state not in ('confirmed', 'checked_in') or not stay._tk_guest_take_offer(_int(offer_id)):
            return self._back(stay, 'stay', error=True)
        return self._back(stay, 'stay', message='upgrade')

    @http.route(f'{APP}/<int:reservation_id>/checkout', type='http', auth='public', website=True, methods=['POST'],
                sitemap=False)
    def express_checkout(self, reservation_id, access_token=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        express = request.env.ref('tk_resort.request_type_express_checkout')
        if stay.state == 'checked_in' and not stay.request_ids.filtered(
                lambda r: r.type_id == express and r.state in ('new', 'in_progress')):
            request.env['tk.resort.guest.request'].sudo().create({
                'reservation_id': stay.id, 'type_id': express.id, 'source': 'guest_app',
                'description': request.env._("The guest leaves: invoice by e-mail, key at the desk.")})
        return self._back(stay, 'stay', message='checkout')

    @http.route(f'{APP}/<int:reservation_id>/activity', type='http', auth='public', website=True, methods=['POST'],
                sitemap=False)
    def book_activity(self, reservation_id, access_token=None, session_id=None, adults=None, children=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        session = request.env['tk.resort.activity.session'].sudo().browse(_int(session_id)).exists()
        try:
            if not session or session.property_id != stay.property_id or stay.state not in ('confirmed', 'checked_in'):
                raise UserError(request.env._("This session cannot be booked."))
            request.env['tk.resort.activity.booking'].sudo().create({
                'session_id': session.id, 'reservation_id': stay.id, 'partner_id': stay.partner_id.id,
                'adults': max(_int(adults, 1), 0), 'children': max(_int(children), 0)})
        except (UserError, ValidationError):
            return self._back(stay, 'book', error=True)
        return self._back(stay, 'book', message='booked')

    @http.route(f'{APP}/<int:reservation_id>/spa', type='http', auth='public', website=True, methods=['POST'],
                sitemap=False)
    def book_spa(self, reservation_id, access_token=None, slot=None, therapist_id=None, room_id=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        try:
            treatment_id, start = (slot or '').split('|', 1)
            start = datetime.fromisoformat(start)
            treatment = request.env['tk.resort.spa.treatment'].sudo().browse(_int(treatment_id)).exists()
            if not treatment or treatment.property_id != stay.property_id or stay.state not in ('confirmed', 'checked_in'):
                raise UserError(request.env._("This treatment cannot be booked."))
            Spa = request.env['tk.resort.spa.booking'].sudo()
            # a time the spa offers (within its hours, still free for someone)
            if not any(s[0] == start for s in Spa._tk_free_slots(treatment, start.date(), partner=stay.partner_id)):
                raise UserError(request.env._("This time is no longer free."))
        except (UserError, ValidationError, ValueError):
            return self._back(stay, 'book', error=True)
        therapist = request.env['hr.employee'].sudo().browse(_int(therapist_id)).exists()
        room = request.env['tk.resort.spa.room'].sudo().browse(_int(room_id)).exists()
        if room and room.property_id != stay.property_id:
            room = request.env['tk.resort.spa.room']
        pick = Spa._tk_pick(treatment, start, therapist=therapist, room=room, partner=stay.partner_id)
        if not pick:
            # that therapist or room does not give this treatment then: the guest tries "any" or another time
            return self._back(stay, 'book', error='spa_choice')
        try:
            Spa.create({'treatment_id': treatment.id, 'reservation_id': stay.id, 'partner_id': stay.partner_id.id,
                        'start': start, 'therapist_id': pick[0].id, 'room_id': pick[1].id})
        except (UserError, ValidationError):
            return self._back(stay, 'book', error=True)
        return self._back(stay, 'book', message='booked')

    # ------------------------------------------------------------------ online check-in

    def _tk_arrival_times(self):
        """The times a guest may say they arrive, as the reservation keeps them (every half hour)."""
        return request.env['tk.resort.reservation']._fields['tk_expected_arrival']._description_selection(request.env)

    @http.route(f'{APP}/<int:reservation_id>/checkin', type='http', auth='public', website=True, sitemap=False)
    def online_checkin(self, reservation_id, access_token=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        if stay.state != 'confirmed':
            return self._back(stay, 'stay')
        prop = stay.property_id
        config = {'mode': 'online', 'base': f'{APP}/{stay.id}/checkin', 'lib': LIB, 'property': prop.name,
                  'stay_id': stay.id, 'key': stay.access_token, 'payload': stay._tk_checkin_payload(),
                  'back': f'{APP}/{stay.id}?access_token={stay.access_token}', **prop._tk_brand(),
                  'cover': f"{stay._tk_guest_media_path(prop)}&size=1024" if prop.image_512 else '',
                  # when the guest expects to arrive: optional, empty for the check-in time
                  'arrival': {'value': stay.tk_expected_arrival or '', 'check_in': prop.check_in_label or '',
                              'times': [list(time) for time in self._tk_arrival_times()]}}
        return request.render('tk_resort.checkin_page', {
            'title': request.env._("Check in online · %(property)s", property=stay.property_id.name),
            'manifest': False,
            'session_info': {**request.env['ir.http'].get_frontend_session_info(), 'tk_checkin': config},
        })

    @http.route(f'{APP}/<int:reservation_id>/checkin/register', type='jsonrpc', auth='public')
    def online_register(self, reservation_id, stay_id=None, key=None, card=None, arrival=None, **kwargs):
        """The signed card; with it, when the guest expects to arrive (`arrival`: "15:30", or empty for the
        check-in time; not given: left as it is)."""
        stay = self._stay(reservation_id, key)
        if stay.state != 'confirmed':
            raise UserError(request.env._("This stay cannot be checked in online any more."))
        stay._tk_checkin_register(card, 'online')
        if arrival is not None:
            value = arrival.strip() if isinstance(arrival, str) else ''
            stay.sudo().tk_expected_arrival = value if value in dict(self._tk_arrival_times()) else False
        return {'ok': True}

    # ------------------------------------------------------------------ installable, notifications

    @http.route(f'{APP}/<int:reservation_id>/push', type='jsonrpc', auth='public')
    def push_subscribe(self, reservation_id, access_token=None, subscription=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        device = request.env['mail.push.device']._tk_register_guest_device(stay.partner_id, subscription)
        return {'ok': bool(device)}

    @http.route(f'{APP}/<int:reservation_id>/manifest.webmanifest', type='http', auth='public', sitemap=False)
    def manifest(self, reservation_id, access_token=None, **kwargs):
        stay = self._stay(reservation_id, access_token)
        return request.make_response(json.dumps({
            'name': stay.property_id.name, 'short_name': stay.property_id.name[:12],
            'start_url': f'{APP}/{stay.id}?access_token={stay.access_token}', 'scope': f'{APP}/',
            'display': 'standalone', 'background_color': '#eef7f7', 'theme_color': '#eef7f7',
            'icons': [{'src': '/tk_resort/static/description/icon.png', 'sizes': '256x256', 'type': 'image/png'}],
        }), headers=[('Content-Type', 'application/manifest+json')])

    @http.route(f'{APP}/sw.js', type='http', auth='public', sitemap=False)
    def service_worker(self, **kwargs):
        with file_open('tk_resort/static/pwa/guest/sw.js', 'rb') as f:
            body = f.read()
        return request.make_response(body, headers=[
            ('Content-Type', 'text/javascript'), ('Service-Worker-Allowed', f'{APP}/'), ('Cache-Control', 'no-cache')])


class TkResortStayReview(http.Controller):
    """How was your stay? The links of the e-mail after check-out, in the resort's own page (Odoo's /rate pages for
    everything else). As Odoo's: opening the link shows the choice; only sending it rates (e-mail scanners open
    links)."""

    def _tk_review(self, token):
        rating = request.env['rating.rating'].sudo().search([('access_token', '=', token)], limit=1)
        stay = request.env[rating.res_model].sudo().browse(rating.res_id).exists() if rating else None
        if not stay or stay._name != 'tk.resort.reservation':
            raise request.not_found()
        return rating, stay

    def _tk_review_page(self, rating, stay, rate, sent=False):
        prop = stay.property_id
        user = request.env.user
        if not user._is_public() and user.partner_id.commercial_partner_id != rating.partner_id.commercial_partner_id:
            return request.render('rating.rating_external_page_invalid_partner', {
                'model_name': request.env['ir.model']._get(rating.res_model).display_name,
                'name': stay.display_name, 'web_base_url': rating.get_base_url()})
        lang = rating.partner_id.lang or get_lang(request.env).code
        day, _when = _clock(prop, lang)
        return request.env['ir.ui.view'].with_context(lang=lang) \
            ._render_template('tk_resort.stay_review', {
                'rating': rating, 'stay': stay, 'prop': prop, 'rate': rate, 'sent': sent,
                'token': rating.access_token, **prop._tk_brand(),
                'cover': f'/resort/media/property/{prop.id}' if prop.image_512 and prop._tk_web_visible() else '',
                'arrive': day(stay.date_from), 'leave': day(stay.date_to),
                'faces': [(RATING_HAPPY_VALUE, '😍', request.env._("Loved it")),
                          (RATING_NEUTRAL_VALUE, '🙂', request.env._("It was okay")),
                          (RATING_UNHAPPY_VALUE, '🙁', request.env._("Not good"))],
            })

    @http.route('/resort/review/<string:token>/<int:rate>', type='http', auth='public', website=True, sitemap=False)
    def review(self, token, rate, **kwargs):
        rating, stay = self._tk_review(token)
        if rate not in (RATING_HAPPY_VALUE, RATING_NEUTRAL_VALUE, RATING_UNHAPPY_VALUE):
            rate = RATING_HAPPY_VALUE
        return self._tk_review_page(rating, stay, rate)

    @http.route('/resort/review/<string:token>', type='http', auth='public', website=True, methods=['POST'],
                sitemap=False)
    def review_send(self, token, rate=None, feedback=None, **kwargs):
        rating, stay = self._tk_review(token)
        rate = int(rate) if str(rate).isdigit() else 0
        if rate not in (RATING_HAPPY_VALUE, RATING_NEUTRAL_VALUE, RATING_UNHAPPY_VALUE):
            return self._tk_review_page(rating, stay, RATING_HAPPY_VALUE)
        stay.rating_apply(rate, rating=rating, feedback=(feedback or '').strip()[:2000] or None, subtype_xmlid=None)
        return self._tk_review_page(rating, stay, rate, sent=True)
