# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The open channel API, version 1: JSON over HTTPS, one API key per channel (Authorization: Bearer <key>).
Its description, for people and code generators: GET /tk_resort/api/v1/openapi.json."""
from datetime import date

from odoo import http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request

from odoo.addons.tk_resort.models.distribution.tk_resort_channel_api import ARI_MAX_DAYS, ChannelApiError

API = '/tk_resort/api/v1'
ROUTE = {'type': 'http', 'auth': 'tk_channel', 'csrf': False, 'save_session': False}


def _date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


class TkResortChannelApi(http.Controller):

    def _error(self, status, code, message, **extra):
        return request.make_json_response({'error': {'code': code, 'message': message, **extra}}, status=status)

    def _body(self):
        try:
            data = request.get_json_data()
        except ValueError:
            raise ChannelApiError(400, 'invalid_json', "The body is not JSON.")
        if not isinstance(data, dict):
            raise ChannelApiError(400, 'invalid_json', "The body is a JSON object.")
        return data

    def _call(self, run):
        """Run for the key's channel; errors are JSON answers. A refused change leaves nothing behind (only the
        conflict a refused booking records)."""
        channel = request.env['tk.resort.channel']._tk_api_channel(request.env.uid)
        if not channel or not channel.active:
            return self._error(403, 'forbidden', "This key's channel is archived or no longer on the API.")
        try:
            data, status = run(channel)
        except ChannelApiError as error:
            return self._error(error.status, error.code, error.message, **error.extra)
        except (UserError, ValidationError) as error:
            request.env.cr.rollback()
            return self._error(422, 'refused', str(error))
        return request.make_json_response(data, status=status)

    @http.route(f'{API}/channel', methods=['GET'], **ROUTE)
    def channel(self, **kwargs):
        """Who the key is: to test a key."""
        return self._call(lambda channel: ({'id': channel.id, 'name': channel.name,
                                            'property_ids': channel._tk_api_properties().ids}, 200))

    @http.route(f'{API}/properties', methods=['GET'], **ROUTE)
    def properties(self, **kwargs):
        return self._call(lambda channel: ({'properties': channel._tk_api_describe()}, 200))

    @http.route(f'{API}/properties/<int:property_id>/ari', methods=['GET'], **ROUTE)
    def ari(self, property_id, date_from=None, date_to=None, **kwargs):
        def run(channel):
            prop = channel._tk_api_property(property_id)
            return channel._tk_api_ari(prop, _date(date_from), _date(date_to)), 200
        return self._call(run)

    @http.route(f'{API}/reservations', methods=['POST'], **ROUTE)
    def book(self, **kwargs):
        def run(channel):
            reservation, created = channel._tk_api_book(self._body())
            return channel._tk_api_reservation(reservation), 201 if created else 200
        return self._call(run)

    @http.route(f'{API}/reservations/<string:ref>', methods=['GET', 'PUT'], **ROUTE)
    def reservation(self, ref, **kwargs):
        def run(channel):
            if request.httprequest.method == 'PUT':
                reservation = channel._tk_api_modify(ref, self._body())
            else:
                reservation = channel._tk_api_find(ref)
            return channel._tk_api_reservation(reservation), 200
        return self._call(run)

    @http.route(f'{API}/reservations/<string:ref>/cancel', methods=['POST'], **ROUTE)
    def cancel(self, ref, **kwargs):
        def run(channel):
            body = self._body() if request.httprequest.get_data() else {}
            return channel._tk_api_reservation(channel._tk_api_cancel(ref, body.get('reason'))), 200
        return self._call(run)

    @http.route(f'{API}/openapi.json', type='http', auth='public', methods=['GET'], csrf=False, save_session=False)
    def openapi(self, **kwargs):
        base = request.env['ir.config_parameter'].sudo().get_param('web.base.url', '')
        return request.make_json_response(openapi_spec(base))


def openapi_spec(base):
    """OpenAPI 3.0 description of the API."""
    ref = {'$ref': '#/components/schemas/Reservation'}
    error = {'description': 'Error', 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Error'}}}}
    booking = {'required': True, 'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Booking'}}}}
    answer = {'description': 'The booking', 'content': {'application/json': {'schema': ref}}}
    channel_ref = {'name': 'ref', 'in': 'path', 'required': True, 'schema': {'type': 'string'},
                   'description': "Your booking number (channel_ref)."}
    date_param = {'in': 'query', 'required': True, 'schema': {'type': 'string', 'format': 'date'}}
    return {
        'openapi': '3.0.3',
        'info': {
            'title': 'TK Resort channel API', 'version': '1.0.0',
            'description': (
                "Availability, rates and restrictions (ARI) and bookings of the resort, for channel managers. "
                "The resort creates an API channel and gives you its key: send it as `Authorization: Bearer <key>`. "
                "On a server with several databases, name yours in the `X-Odoo-Database` header.\n\n"
                "Webhooks (if the resort sets your URL): POST JSON with `X-Tk-Event` (`ari.changed`: read the ARI "
                "of the property from `date_from` to `date_to`; `reservation.changed`: the resort changed the state "
                "of one of your bookings), `X-Tk-Delivery` (its id) and `X-Tk-Signature: sha256=<hex>`, the "
                "HMAC-SHA256 of the body with the webhook secret the resort gives you. Answer 2xx; failed webhooks "
                "are sent again, less and less often, 8 times."),
        },
        'servers': [{'url': f'{base}{API}'}],
        'components': {
            'securitySchemes': {'key': {'type': 'http', 'scheme': 'bearer'}},
            'schemas': {
                'Error': {'type': 'object', 'properties': {'error': {'type': 'object', 'properties': {
                    'code': {'type': 'string', 'enum': ['unauthorized', 'forbidden', 'not_found', 'invalid',
                                                        'invalid_json', 'not_available', 'not_modifiable',
                                                        'not_cancellable', 'refused']},
                    'message': {'type': 'string'},
                    'conflict_id': {'type': 'integer', 'description': "not_available: the conflict recorded for "
                                                                      "the resort's team."}}}}},
                'Room': {'type': 'object', 'required': ['unit_type_id', 'rate_plan_id', 'date_from', 'date_to'],
                         'properties': {
                             'unit_type_id': {'type': 'integer'}, 'rate_plan_id': {'type': 'integer'},
                             'date_from': {'type': 'string', 'format': 'date', 'description': 'Arrival'},
                             'date_to': {'type': 'string', 'format': 'date', 'description': 'Departure'},
                             'adults': {'type': 'integer', 'default': 1}, 'children': {'type': 'integer', 'default': 0},
                             'total': {'type': 'number', 'description': "What the guest pays for this room, all "
                                                                        "nights. Left out: the resort's price."},
                         }},
                'Guest': {'type': 'object', 'required': ['name'], 'properties': {
                    'name': {'type': 'string'}, 'email': {'type': 'string'}, 'phone': {'type': 'string'},
                    'country': {'type': 'string', 'description': 'ISO 3166-1 alpha-2'}}},
                'Booking': {'type': 'object', 'required': ['channel_ref', 'property_id', 'guest', 'rooms'],
                            'properties': {
                                'channel_ref': {'type': 'string', 'description': "Your booking number: sending it "
                                                                                 "again does not book twice."},
                                'property_id': {'type': 'integer'},
                                'guest': {'$ref': '#/components/schemas/Guest'},
                                'rooms': {'type': 'array', 'items': {'$ref': '#/components/schemas/Room'}},
                                'note': {'type': 'string', 'description': "The guest's requests."}}},
                'Change': {'type': 'object', 'required': ['rooms'], 'properties': {
                    'rooms': {'type': 'array', 'items': {'$ref': '#/components/schemas/Room'},
                              'description': "All the rooms of the booking, as they are now."},
                    'note': {'type': 'string'}}},
                'Reservation': {'type': 'object', 'properties': {
                    'id': {'type': 'integer'}, 'number': {'type': 'string'}, 'channel_ref': {'type': 'string'},
                    'state': {'type': 'string', 'enum': ['draft', 'hold', 'confirmed', 'checked_in', 'checked_out',
                                                         'cancelled', 'no_show']},
                    'property_id': {'type': 'integer'}, 'guest': {'$ref': '#/components/schemas/Guest'},
                    'rooms': {'type': 'array', 'items': {'$ref': '#/components/schemas/Room'}},
                    'note': {'type': 'string'}, 'total': {'type': 'number'}, 'currency': {'type': 'string'}}},
            },
        },
        'security': [{'key': []}],
        'paths': {
            '/channel': {'get': {'summary': 'The channel of the key', 'responses': {
                '200': {'description': 'The channel'}, '401': error, '403': error}}},
            '/properties': {'get': {'summary': 'Properties, unit types and rate plans', 'responses': {
                '200': {'description': 'What you can sell'}, '401': error}}},
            '/properties/{property_id}/ari': {'get': {
                'summary': f'Availability, rates and restrictions per night (at most {ARI_MAX_DAYS} nights)',
                'parameters': [{'name': 'property_id', 'in': 'path', 'required': True, 'schema': {'type': 'integer'}},
                               dict(date_param, name='date_from', description='First night'),
                               dict(date_param, name='date_to', description='Day after the last night')],
                'responses': {'200': {'description': 'Per unit type and night: available units, and per rate plan '
                                                     'the price and restrictions'}, '404': error, '422': error}}},
            '/reservations': {'post': {
                'summary': 'Book', 'requestBody': booking,
                'responses': {'201': answer, '200': dict(answer, description='Already booked with this channel_ref'),
                              '409': dict(error, description='No longer available: the resort has a conflict to '
                                                             'resolve'), '422': error}}},
            '/reservations/{ref}': {
                'get': {'summary': 'A booking', 'parameters': [channel_ref], 'responses': {'200': answer, '404': error}},
                'put': {'summary': 'Change rooms, dates or guests (before arrival)', 'parameters': [channel_ref],
                        'requestBody': {'required': True, 'content': {'application/json': {
                            'schema': {'$ref': '#/components/schemas/Change'}}}},
                        'responses': {'200': answer, '404': error, '409': error, '422': error}},
            },
            '/reservations/{ref}/cancel': {'post': {
                'summary': 'Cancel (no fee at the resort: you collect it)', 'parameters': [channel_ref],
                'requestBody': {'content': {'application/json': {'schema': {
                    'type': 'object', 'properties': {'reason': {'type': 'string'}}}}}},
                'responses': {'200': answer, '404': error, '409': error}}},
        },
    }
