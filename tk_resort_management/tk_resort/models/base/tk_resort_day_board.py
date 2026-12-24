# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""A day board (`tk_day_board`, static/src/day_board): Odoo's kanban of one day's records (spa bookings, activity
sessions and bookings), under a strip that says how the day goes. The board asks which day it shows; "today" is the
property's business date (before the night audit, after midnight, the day being worked is still yesterday), and a
day runs from midnight to midnight in each property's time zone."""
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models
from odoo.tools.misc import format_time


class TkResortDayBoard(models.AbstractModel):
    _name = 'tk.resort.day.board'
    _description = 'Day Board'

    @api.model
    def _tk_board_today(self):
        """The day being worked: the business date of the user's property."""
        prop = self.env['tk.resort.property']._tk_default_property()
        return prop.business_date or fields.Date.context_today(self)

    @api.model
    def _tk_day_bounds(self, prop, day):
        """(begin, end) of `day` in the property's time zone, as UTC naive datetimes."""
        tz = pytz.timezone(prop.tz or 'UTC')
        begin = tz.localize(datetime.combine(day, time()))
        end = tz.localize(datetime.combine(day + timedelta(days=1), time()))
        return (begin.astimezone(pytz.utc).replace(tzinfo=None), end.astimezone(pytz.utc).replace(tzinfo=None))

    @api.model
    def _tk_day_domain(self, day, field='start'):
        """The records whose `field` falls on `day`, each in its property's time zone."""
        properties = self.env['tk.resort.property'].search([])
        domain = ['|'] * (len(properties) - 1)
        for prop in properties:
            begin, end = self._tk_day_bounds(prop, day)
            domain += ['&', '&', ('property_id', '=', prop.id), (field, '>=', fields.Datetime.to_string(begin)),
                       (field, '<', fields.Datetime.to_string(end))]
        return domain or [('id', '=', 0)]

    @api.model
    def tk_board_day(self, day=False):
        """What the board needs to show `day` (ISO date; empty: today): the day, today and the domain of its
        records."""
        today = self._tk_board_today()
        day = fields.Date.to_date(day) if day else today
        return {'day': fields.Date.to_string(day), 'today': fields.Date.to_string(today),
                'domain': self._tk_day_domain(day)}

    @api.model
    def tk_board_summary(self, domain=None, day=False):
        """The strip above the board: {ring: {value, total, label}, states: [{key, label, count}], facts: [{icon,
        text, tone}], groups: [{label, items: [{key, name, sub, avatar, tone}]}], book: {label, context} or False}.
        Each board fills it in."""
        return {'ring': False, 'states': [], 'facts': [], 'groups': [], 'book': False}

    # ------------------------------------------------------------------ helpers for the boards

    @api.model
    def _tk_board_states(self, records, labels):
        """[{key, label, count}] for the states in `labels` ({state: label}), in that order."""
        counts = dict.fromkeys(labels, 0)
        for record in records:
            if record.state in counts:
                counts[record.state] += 1
        return [{'key': state, 'label': label, 'count': counts[state]} for state, label in labels.items()]

    @api.model
    def _tk_board_time(self, moment, prop):
        """A UTC naive datetime as the cards show it: "14:30" on the user's clock (else the property's)."""
        tz = self.env.context.get('tz') or self.env.user.tz or prop.tz or 'UTC'
        return format_time(self.env, moment, tz=tz, time_format='short')
