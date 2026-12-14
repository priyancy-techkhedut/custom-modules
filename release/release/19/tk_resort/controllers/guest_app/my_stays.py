# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""My Stays: the page of a guest's bookings (from the link e-mailed on request) and the page to ask for the link."""
import time

from odoo import http
from odoo.http import request

from .guest_app import _clock

PAST = ('checked_out', 'no_show', 'cancelled')


class TkResortMyStays(http.Controller):

    @http.route('/resort/my-stays', type='http', auth='public', website=True, methods=['GET', 'POST'], sitemap=False)
    def ask(self, email=None, **kwargs):
        """The e-mail address of the bookings; the link goes there (the visitor is told the same either way)."""
        sent = request.httprequest.method == 'POST'
        if sent:
            request.env['res.partner']._tk_send_my_stays(email)
        return request.render('tk_resort.my_stays_ask', {'sent': sent, 'expired': False,
                                                          'email': (email or '').strip()[:200]})

    @http.route('/resort/my-stays/<string:token>', type='http', auth='public', website=True, sitemap=False)
    def stays(self, token, **kwargs):
        guest = request.env['res.partner']._tk_my_stays_guest(token)
        if not guest:
            return request.render('tk_resort.my_stays_ask', {'sent': False, 'expired': True, 'email': ''})
        stays = guest._tk_my_stays()
        rows = [self._tk_row(stay) for stay in stays]
        guests = stays.partner_id | guest
        cards = request.env['loyalty.card'].sudo().search([('partner_id', 'in', guests.ids), ('points', '>', 0)])
        days = max(int((int(token.split('-')[1]) - time.time()) // 86400), 0)
        return request.render('tk_resort.my_stays', {
            'guest': guest, 'any': bool(rows),
            'now': [row for row in rows if row['stay'].state == 'checked_in'],
            'coming': sorted((row for row in rows if row['stay'].state in ('hold', 'confirmed')),
                             key=lambda row: row['stay'].date_from),
            'past': [row for row in rows if row['stay'].state in PAST],
            'cards': [{'program': card.program_id.name, 'points': card._format_points(card.points)} for card in cards],
            'vip': (stays.partner_id | guest).tk_vip_level_id[:1],
            'works': request.env._("It works for %(days)s more days.", days=days) if days
            else request.env._("It works until today."),
        })

    def _tk_row(self, stay):
        """What a stay shows: its picture, days, and what the guest can do with it (open it, pay, check in, invoices,
        book again, rate it)."""
        prop = stay.property_id
        unit_type = stay.line_ids.unit_type_id[:1]
        day, _when = _clock(prop)
        stay._portal_ensure_token()
        state = stay.state
        photo = ''
        for record, kind in ((unit_type, 'type'), (prop, 'property')):
            if record and record.image_512:
                if record._tk_web_visible():
                    photo = f'/resort/media/{kind}/{record.id}?size=512'
                elif state != 'cancelled':
                    photo = stay._tk_guest_media_path(record)
                if photo:
                    break
        invoices = []
        for move in stay.folio_ids.invoice_ids.filtered(
                lambda m: m.state == 'posted' and m.move_type in ('out_invoice', 'out_refund')).sorted('invoice_date'):
            due = move.move_type == 'out_invoice' and move.payment_state not in ('paid', 'in_payment', 'reversed')
            invoices.append({'move': move, 'amount': move.currency_id.format(move.amount_total), 'due': due,
                             'pdf': move.get_portal_url(report_type='pdf', download=True),
                             'pay': move._get_portal_payment_link() if due else ''})
        again = ''
        if prop._tk_web_visible():
            again = f'/resort/{prop.id}/room/{unit_type.id}?adults={stay.adults}&children={stay.children}' \
                if unit_type and unit_type._tk_web_visible() else f'/resort/{prop.id}'
        rated = stay.rating_ids.filtered('consumed')
        return {
            'stay': stay, 'prop': prop, 'photo': photo, 'arrive': day(stay.date_from), 'leave': day(stay.date_to),
            'types': ', '.join(stay.line_ids.unit_type_id.mapped('name')),
            'booking': f'/resort/booking/{stay.id}?access_token={stay.access_token}',
            'app': stay._tk_guest_app_path() if state in ('confirmed', 'checked_in') else '',
            'checkin': f'/resort/stay/{stay.id}/checkin?access_token={stay.access_token}'
            if state == 'confirmed' and not stay.registration_complete else '',
            'invoices': invoices, 'again': again if state in PAST else '',
            'rate': stay._rating_get_access_token() if state == 'checked_out' and prop.tk_rating_request
            and not rated else '',
            'rating': rated[:1].rating if rated else 0,
        }
