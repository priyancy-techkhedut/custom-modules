# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The lobby kiosk: /tk_resort/kiosk/<token> (the page) and its steps. The token is the kiosk's secret
address; each step after "find" carries the stay and a key proving it was found on this kiosk today."""
import json

from odoo import http
from odoo.exceptions import UserError
from odoo.http import request

LIB = '/tk_resort/static/lib/mrz'


class TkResortKiosk(http.Controller):

    def _kiosk(self, token):
        kiosk = request.env['tk.resort.kiosk'].sudo().search([('token', '=', token), ('active', '=', True)], limit=1)
        if not kiosk or not kiosk.property_id.active:
            raise request.not_found()
        return kiosk

    @http.route('/tk_resort/kiosk/<string:token>', type='http', auth='public', methods=['GET'], website=True,
                sitemap=False)
    def page(self, token, **kwargs):
        kiosk = self._kiosk(token)
        prop = kiosk.property_id
        config = {'mode': 'kiosk', 'base': f'/tk_resort/kiosk/{token}', 'lib': LIB, 'property': prop.name,
                  'idle': kiosk.idle_seconds or 90, 'payment': kiosk.payment, **prop.sudo()._tk_brand(),
                  'cover': f'/tk_resort/kiosk/{token}/photo' if prop.image_512 else ''}
        return request.render('tk_resort.checkin_page', {
            'title': request.env._("Check-in · %(property)s", property=prop.name),
            'manifest': f'/tk_resort/kiosk/{token}/manifest.webmanifest',
            'session_info': {**request.env['ir.http'].get_frontend_session_info(), 'tk_checkin': config},
        })

    @http.route('/tk_resort/kiosk/<string:token>/photo', type='http', auth='public', methods=['GET'], sitemap=False)
    def photo(self, token, **kwargs):
        """The resort's photo behind the kiosk's screens."""
        prop = self._kiosk(token).property_id
        if not prop.image_512:
            raise request.not_found()
        return request.env['ir.binary']._get_image_stream_from(prop, 'image_1024').get_response(max_age=3600)

    @http.route('/tk_resort/mrz-test', type='http', auth='user', methods=['GET'], website=True, sitemap=False)
    def mrz_test(self, **kwargs):
        """The passport reader's field test, for staff, on the tablets guests will use."""
        if not request.env.user.has_group('tk_resort.group_tk_resort_front_desk'):
            raise request.not_found()
        config = {'mode': 'mrz_test', 'lib': LIB, 'property': request.env._("Passport reader test"),
                  'summary': request.env['tk.resort.mrz.trial'].tk_summary([('user_id', '=', request.env.uid)])}
        return request.render('tk_resort.checkin_page', {
            'title': request.env._("Passport reader test"), 'manifest': False,
            'session_info': {**request.env['ir.http'].get_frontend_session_info(), 'tk_checkin': config},
        })

    @http.route('/tk_resort/kiosk/<string:token>/manifest.webmanifest', type='http', auth='public', methods=['GET'],
                sitemap=False)
    def manifest(self, token, **kwargs):
        kiosk = self._kiosk(token)
        return request.make_response(json.dumps({
            'name': request.env._("Check-in · %(property)s", property=kiosk.property_id.name),
            'short_name': request.env._("Check-in"), 'start_url': f'/tk_resort/kiosk/{token}',
            'display': 'fullscreen', 'orientation': 'any', 'background_color': '#eef7f7', 'theme_color': '#eef7f7',
            'icons': [{'src': '/tk_resort/static/description/icon.png', 'sizes': '256x256', 'type': 'image/png'}],
        }), headers=[('Content-Type', 'application/manifest+json')])

    @http.route('/tk_resort/kiosk/<string:token>/find', type='jsonrpc', auth='public')
    def find(self, token, name=None, reference=None, **kwargs):
        kiosk = self._kiosk(token)
        stay = kiosk._tk_find(name, reference)
        return {'stay_id': stay.id, 'key': kiosk._tk_stay_key(stay), 'payload': stay._tk_checkin_payload()}

    @http.route('/tk_resort/kiosk/<string:token>/register', type='jsonrpc', auth='public')
    def register(self, token, stay_id=None, key=None, card=None, **kwargs):
        kiosk = self._kiosk(token)
        kiosk._tk_stay(stay_id, key)._tk_checkin_register(card, 'kiosk')
        return {'ok': True}

    @http.route('/tk_resort/kiosk/<string:token>/pay', type='jsonrpc', auth='public')
    def pay(self, token, stay_id=None, key=None, **kwargs):
        kiosk = self._kiosk(token)
        stay = kiosk._tk_stay(stay_id, key)
        if kiosk.payment == 'none':
            return {'paid': True, 'due': 0.0, 'url': False}
        return stay._tk_checkin_payment()

    @http.route('/tk_resort/kiosk/<string:token>/checkin', type='jsonrpc', auth='public')
    def checkin(self, token, stay_id=None, key=None, **kwargs):
        kiosk = self._kiosk(token)
        stay = kiosk._tk_stay(stay_id, key)
        if kiosk.payment == 'required' and stay._tk_checkin_due():
            payment = stay._tk_checkin_payment()
            if not payment['paid']:
                raise UserError(request.env._("There is something left to pay: please see the front desk."))
        return stay._tk_self_check_in('kiosk')
