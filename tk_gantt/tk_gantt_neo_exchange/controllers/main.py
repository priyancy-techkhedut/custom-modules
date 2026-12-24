# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import http
from odoo.http import request
from odoo.tools import consteq


class GanttNeoMilestoneFeed(http.Controller):

    @http.route('/gantt_neo/milestones/<int:project_id>/<string:token>.ics', type='http', auth='public',
                methods=['GET'], sitemap=False, readonly=True)
    def milestones(self, project_id, token):
        """A project's milestones for calendar apps, at the secret address an administrator published."""
        # sudo: the secret address is the access right; it shows milestone names and dates only
        project = request.env['project.project'].sudo().browse(project_id).exists()
        if not project or not project.tk_ical_token or not consteq(project.tk_ical_token, token):
            raise request.not_found()
        body = request.env['tk.gantt.exchange'].sudo().with_context(lang=project.user_id.lang or 'en_US') \
            ._tk_ical(project)
        return request.make_response(body, headers=[
            ('Content-Type', 'text/calendar; charset=utf-8'),
            ('Content-Disposition', 'inline; filename="milestones.ics"'),
            ('Cache-Control', 'no-store'),
        ])
