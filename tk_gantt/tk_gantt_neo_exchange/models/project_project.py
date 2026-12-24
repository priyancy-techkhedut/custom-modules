# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import secrets

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

FEED_ROUTE = '/gantt_neo/milestones/%s/%s.ics'


class ProjectProject(models.Model):
    _inherit = 'project.project'

    tk_ical_token = fields.Char(string='Milestone Feed Key', copy=False, groups='tk_gantt_neo.group_gantt_manager')
    tk_ical_url = fields.Char(
        string='Milestone Calendar Feed', compute='_compute_tk_ical_url', groups='tk_gantt_neo.group_gantt_manager',
        help="Subscribe to this address in Outlook, Google Calendar or Apple Calendar: the project's milestones "
             "appear there and follow the schedule. Anyone with the address sees the milestone names and dates.")

    @api.depends('tk_ical_token')
    def _compute_tk_ical_url(self):
        for project in self:
            token = project.tk_ical_token
            project.tk_ical_url = project.get_base_url() + FEED_ROUTE % (project.id, token) if token else False

    def _tk_check_feed_rights(self):
        if not self.env.user.has_group('tk_gantt_neo.group_gantt_manager'):
            raise AccessError(_("Only Gantt Master administrators can publish a milestone calendar."))
        self.check_access('read')

    def action_tk_ical_enable(self):
        """Publish the milestones at a secret address (a new address each time)."""
        self._tk_check_feed_rights()
        for project in self:
            # sudo: the key is an administrator's field, the project manager need not edit the project
            project.sudo().tk_ical_token = secrets.token_urlsafe(24)
        return True

    def action_tk_ical_disable(self):
        self._tk_check_feed_rights()
        self.sudo().tk_ical_token = False
        return True
