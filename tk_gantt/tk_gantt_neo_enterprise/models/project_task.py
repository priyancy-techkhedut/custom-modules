# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # ADR-001: on Enterprise the schedule lives in the native planned dates, so
    # the native Gantt and Gantt Master draw the same bars.
    tk_start = fields.Datetime(related='planned_date_begin', readonly=False, store=True)
    tk_end = fields.Datetime(related='date_deadline', readonly=False, store=True)
    # Enterprise uses date_deadline as the planned end: the committed deadline needs its own field
    tk_deadline = fields.Datetime(
        string='Committed Deadline', copy=False,
        help="The date promised to the customer. Finishing later shows as negative float.")

    @api.model
    def _tk_gantt_date_fields(self):
        return dict(super()._tk_gantt_date_fields(), deadline='tk_deadline')

    @api.model
    def _tk_gantt_version_fields(self):
        # writing tk_start writes planned_date_begin (related inverse): watch the
        # native fields only, so native Gantt edits count and nothing counts twice
        return (super()._tk_gantt_version_fields() - {'tk_start', 'tk_end'}) | {'planned_date_begin', 'date_deadline'}

    @api.model
    def _tk_gantt_log_aliases(self):
        return dict(super()._tk_gantt_log_aliases(), planned_date_begin='tk_start', date_deadline='tk_end')
