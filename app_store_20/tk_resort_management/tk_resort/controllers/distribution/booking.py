# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The booking site: /resort (resorts), /resort/<id> (the resort, search and results), /resort/<id>/room/<type> (a unit
type, its rates and price), /resort/<id>/book (the guest, the trip builder), /resort/booking/<id> (the booking, with
its access token)."""
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from odoo import fields, http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request
from odoo.tools import consteq
from odoo.tools.misc import formatLang

# the filters of the rooms: they stay in the links, so a guest comes back to the same list
FILTERS = ('category', 'zone', 'amenity', 'meal', 'min_area', 'max_price', 'free_cancel', 'sort')


def _date(value, default=None):
    try:
        return date.fromisoformat(value) if value else default
    except ValueError:
        return default


def _int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class TkResortBookingSite(http.Controller):

    def _engine(self):
        return request.env['tk.resort.booking.engine']

    def _property(self, property_id):
        prop = request.env['tk.resort.property'].sudo().browse(property_id).exists()
        if not prop or not prop.tk_web_published or prop.company_id != request.env.website.company_id:
            raise request.not_found()
        return prop

    def _stay(self, prop, kwargs):
        today = prop.business_date or fields.Date.context_today(prop)
        date_from = _date(kwargs.get('checkin'), today + timedelta(days=1))
        date_to = _date(kwargs.get('checkout'), date_from + timedelta(days=2))
        return date_from, date_to, max(_int(kwargs.get('adults'), 2), 1), max(_int(kwargs.get('children'), 0), 0)

    def _stay_query(self, date_from, date_to, adults, children, filters=True):
        query = [('checkin', date_from), ('checkout', date_to), ('adults', adults), ('children', children)]
        if filters:
            query += [item for item in request.httprequest.args.items(multi=True) if item[0] in FILTERS]
        return urlencode(query)

    def _whole_amount(self, amount, currency):
        number = formatLang(request.env, amount, digits=0)
        return f'{currency.symbol}\N{NO-BREAK SPACE}{number}' if currency.position == 'before' \
            else f'{number}\N{NO-BREAK SPACE}{currency.symbol}'

    def _filters(self):
        args = request.httprequest.args
        filters = {key: [_int(value) for value in args.getlist(key)] for key in ('category', 'zone', 'amenity', 'meal')}
        filters.update(min_area=_int(args.get('min_area')), max_price=_int(args.get('max_price')),
                       free_cancel=args.get('free_cancel') == '1', sort=args.get('sort') or 'price')
        return filters

    @http.route('/resort', type='http', auth='public', website=True, sitemap=True)
    def resorts(self, **kwargs):
        properties = self._engine()._tk_properties(request.env.website.company_id)
        if len(properties) == 1:
            return request.redirect(f'/resort/{properties.id}')
        return request.render('tk_resort.website_resorts', {'properties': properties})

    @http.route('/resort/<int:property_id>', type='http', auth='public', website=True, sitemap=False)
    def search(self, property_id, **kwargs):
        prop = self._property(property_id)
        date_from, date_to, adults, children = self._stay(prop, kwargs)
        searched = bool(kwargs.get('checkin'))
        values = {'prop': prop, 'date_from': date_from, 'date_to': date_to, 'adults': adults, 'children': children,
                  'nights': (date_to - date_from).days, 'searched': searched, 'results': [], 'error': False,
                  'stay_query': self._stay_query(date_from, date_to, adults, children),
                  'deposit_percent': self._engine()._tk_deposit_percent(prop)}
        try:
            values['results'] = self._engine()._tk_search(prop, date_from, date_to, adults, children)
        except (UserError, ValidationError) as error:
            if searched:
                values['error'] = str(error)
        if not searched:
            # before any search every room shows: priced for the stay in the form when it is free then
            listed = [result['unit_type'] for result in values['results']]
            values['results'] += [
                {'unit_type': unit_type, 'free': 0, 'offers': []} for unit_type in prop.unit_type_ids
                if unit_type.tk_web_published and unit_type.booking_mode == 'night' and unit_type not in listed]
        options = self._engine()._tk_filter_options(values['results'], values['nights'])
        filters = self._filters()
        if filters['max_price'] >= options['price_max']:
            filters['max_price'] = 0  # the slider at its end: any price
        budget = filters['max_price'] or options['price_max']
        values.update(options=options, filters=filters, total=len(values['results']),
                      results=self._engine()._tk_filter(values['results'], filters, values['nights']),
                      active_filters=sum(bool(filters[key]) for key in FILTERS if key != 'sort'), budget=budget,
                      budget_label=self._whole_amount(budget, prop.currency_id),
                      clear_query=self._stay_query(date_from, date_to, adults, children, filters=False))
        return request.render('tk_resort.website_search', values)

    @http.route('/resort/<int:property_id>/room/<int:type_id>', type='http', auth='public', website=True, sitemap=False)
    def room(self, property_id, type_id, **kwargs):
        prop = self._property(property_id)
        unit_type = request.env['tk.resort.unit.type'].sudo().browse(type_id).exists()
        if not unit_type or unit_type.property_id != prop or not unit_type._tk_web_visible() \
                or unit_type.booking_mode != 'night':
            raise request.not_found()
        date_from, date_to, adults, children = self._stay(prop, kwargs)
        values = {'prop': prop, 'unit_type': unit_type, 'date_from': date_from, 'date_to': date_to, 'adults': adults,
                  'children': children, 'nights': (date_to - date_from).days, 'error': False,
                  'stay_query': self._stay_query(date_from, date_to, adults, children),
                  'deposit_percent': self._engine()._tk_deposit_percent(prop)}
        try:
            results = self._engine()._tk_search(prop, date_from, date_to, adults, children)
        except (UserError, ValidationError) as error:
            values['error'] = str(error)
            results = []
        offers = next((result['offers'] for result in results if result['unit_type'] == unit_type), [])
        plan_id = _int(kwargs.get('plan'))
        values.update(offers=offers, offer=next((offer for offer in offers if offer['plan'].id == plan_id),
                                                offers[0] if offers else None))
        return request.render('tk_resort.website_room', values)

    def _offer(self, prop, kwargs):
        date_from, date_to, adults, children = self._stay(prop, kwargs)
        unit_type = request.env['tk.resort.unit.type'].sudo().browse(_int(kwargs.get('type'))).exists()
        plan = request.env['tk.resort.rate.plan'].sudo().browse(_int(kwargs.get('plan'))).exists()
        results = self._engine()._tk_search(prop, date_from, date_to, adults, children)
        result = next((r for r in results if r['unit_type'] == unit_type), None)
        offer = next((o for o in result['offers'] if o['plan'] == plan), None) if result else None
        if not offer:
            raise UserError(request.env._("This offer is no longer available for your dates."))
        return {'prop': prop, 'unit_type': unit_type, 'plan': plan, 'offer': offer, 'date_from': date_from,
                'date_to': date_to, 'adults': adults, 'children': children, 'nights': (date_to - date_from).days,
                'stay_query': self._stay_query(date_from, date_to, adults, children)}

    @http.route('/resort/<int:property_id>/book', type='http', auth='public', website=True, sitemap=False,
                methods=['GET'])
    def book_form(self, property_id, **kwargs):
        prop = self._property(property_id)
        try:
            values = self._offer(prop, kwargs)
        except (UserError, ValidationError) as error:
            return request.redirect(f'/resort/{prop.id}?' + urlencode({'error': str(error)}))
        extras = self._engine()._tk_extras(prop, values['date_from'], values['date_to'])
        values.update(extras=extras, error=kwargs.get('error'),
                      spa_slots=self._engine()._tk_spa_slots(prop, extras['treatments'], values['date_from'],
                                                             values['date_to']),
                      countries=request.env['res.country'].sudo().search([]), guest=kwargs,
                      deposit_percent=self._engine()._tk_deposit_percent(prop),
                      arrival_times=self._engine()._tk_arrival_times())
        return request.render('tk_resort.website_book', values)

    @http.route('/resort/<int:property_id>/book', type='http', auth='public', website=True, sitemap=False,
                methods=['POST'])
    def book(self, property_id, **kwargs):
        prop = self._property(property_id)
        try:
            values = self._offer(prop, kwargs)
            sessions = []
            Session = request.env['tk.resort.activity.session'].sudo()
            for key, value in kwargs.items():
                if key.startswith('session_') and _int(value) > 0:
                    session = Session.browse(_int(key[len('session_'):])).exists()
                    if session and session.property_id == prop:
                        sessions.append((session, _int(value)))
            spa = []
            if kwargs.get('spa_choice'):
                treatment_id, start = kwargs['spa_choice'].split('|', 1)
                treatment = request.env['tk.resort.spa.treatment'].sudo().browse(_int(treatment_id)).exists()
                if treatment and treatment.property_id == prop:
                    spa.append((treatment, datetime.fromisoformat(start)))
            guest = {'name': kwargs.get('name'), 'email': kwargs.get('email'), 'phone': kwargs.get('phone'),
                     'country_id': _int(kwargs.get('country_id')) or False}
            reservation, payment_url = self._engine()._tk_book(
                prop, values['unit_type'], values['plan'], values['date_from'], values['date_to'], values['adults'],
                values['children'], guest, request_note=kwargs.get('requests'), sessions=sessions, spa=spa,
                expected_arrival=kwargs.get('expected_arrival'))
        except (UserError, ValidationError, ValueError) as error:
            query = {k: v for k, v in kwargs.items()
                     if k in ('type', 'plan', 'checkin', 'checkout', 'adults', 'children', 'expected_arrival')}
            return request.redirect(f'/resort/{prop.id}/book?' + urlencode({**query, 'error': str(error)}))
        if payment_url:
            return request.redirect(payment_url, local=False)
        return request.redirect(reservation.get_portal_url())

    @http.route('/resort/booking/<int:reservation_id>', type='http', auth='public', website=True, sitemap=False)
    def booking(self, reservation_id, access_token=None, **kwargs):
        """The guest's page of the booking: reached only with its access token (from the link we send)."""
        reservation = request.env['tk.resort.reservation'].sudo().browse(reservation_id).exists()
        if not reservation or not access_token or not reservation.access_token \
                or not consteq(reservation.access_token, access_token):
            raise request.not_found()
        deposit = reservation.folio_ids.invoice_ids.filtered(
            lambda move: move.tk_is_deposit and move.state == 'posted')[:1]
        unpaid = deposit and deposit.payment_state not in ('paid', 'in_payment')
        return request.render('tk_resort.website_booking', {
            'reservation': reservation, 'deposit': deposit,
            'pay_url': deposit._get_portal_payment_link() if unpaid and reservation.state == 'hold' else False})

    @http.route(['/resort/media/property/<int:record_id>', '/resort/media/type/<int:record_id>',
                 '/resort/media/photo/<int:record_id>'], type='http', auth='public', website=True, sitemap=False)
    def media(self, record_id, size=None, **kwargs):
        """Pictures of what is sold online (the public cannot read the records themselves)."""
        kind = request.httprequest.path.split('/')[3]
        model = {'property': 'tk.resort.property', 'type': 'tk.resort.unit.type', 'photo': 'tk.resort.photo'}[kind]
        record = request.env[model].sudo().browse(record_id).exists()
        if not record or not record._tk_web_visible() or not record.image_1024:
            raise request.not_found()
        field = {'512': 'image_512', '1920': 'image_1920'}.get(size, 'image_1024')
        return request.env['ir.binary']._get_image_stream_from(record, field).get_response(max_age=3600)

    @http.route('/resort/media/logo/<int:property_id>', type='http', auth='public', sitemap=False)
    def logo(self, property_id, **kwargs):
        """A resort's logo, for its e-mails (a logo is shown to anyone; e-mail apps load it by its address)."""
        prop = request.env['tk.resort.property'].sudo().browse(property_id).exists()
        if not prop or not prop.logo_256:
            raise request.not_found()
        return request.env['ir.binary']._get_image_stream_from(prop, 'logo_256').get_response(max_age=86400)
