# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
import re

from werkzeug.exceptions import Unauthorized

from odoo import models
from odoo.http import request

from .tk_resort_channel_api import API_SCOPE


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @classmethod
    def _auth_method_tk_channel(cls, routing=None):
        """Routes with auth='tk_channel': a channel API key in "Authorization: Bearer <key>"; the request then runs
        as the channel's integration user, without a session."""
        header = request.httprequest.headers.get('Authorization') or ''
        match = re.match(r'^bearer\s+(.+)$', header, re.IGNORECASE)
        uid = match and request.env['res.users.apikeys']._check_credentials(scope=API_SCOPE, key=match.group(1).strip())
        if not uid:
            body = json.dumps({'error': {'code': 'unauthorized', 'message': "Give the channel's API key: "
                                                                             "Authorization: Bearer <key>."}})
            raise Unauthorized(response=request.make_response(body, status=401, headers=[
                ('Content-Type', 'application/json'), ('WWW-Authenticate', 'Bearer')]))
        request.update_env(user=uid)
        request.session.can_save = False
