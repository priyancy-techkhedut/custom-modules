# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Our calendars for the channels: one secret address per unit and channel, nights taken only (no guest data)."""
import hashlib

from odoo import http
from odoo.http import request


class TkResortIcal(http.Controller):

    @http.route('/tk_resort/ical/<string:token>.ics', type='http', auth='public', methods=['GET'], csrf=False,
                save_session=False)
    def calendar(self, token, **kwargs):
        feed = request.env['tk.resort.ical.feed'].sudo().search([('export_token', '=', token), ('active', '=', True)],
                                                                limit=1)
        if not feed or not feed.channel_id.active:
            raise request.not_found()
        text = feed._tk_export_text()
        # the same nights give the same ETag (DTSTAMP changes on every request)
        stable = '\n'.join(line for line in text.splitlines() if not line.startswith('DTSTAMP'))
        etag = '"%s"' % hashlib.sha256(stable.encode()).hexdigest()[:32]
        if request.httprequest.headers.get('If-None-Match') == etag:
            return request.make_response('', status=304, headers=[('ETag', etag)])
        return request.make_response(text, headers=[
            ('Content-Type', 'text/calendar; charset=utf-8'), ('ETag', etag), ('Cache-Control', 'no-cache'),
            ('Content-Disposition', f'inline; filename="{feed.unit_id.name}.ics"')])
