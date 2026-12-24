# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Services: the spa's hours booked by weekday, today's activity seats, outlet spend per
occupied night by outlet, package leakage and the events of the next 30 days; and what needs attention: package
guests beyond their allowance, outdoor sessions under a weather alert, events still a quotation close to the day.

Each part is shown to the roles whose menus show its data (spa and activities: the activities team; outlets,
packages and events: food and beverage; a manager sees everything), and only when its feature is on: Spa,
Activities and Events are switched on in Settings, outlets need a point of sale linked to the property, leakage a
package with allowances. A part switched off is said so, calmly; it never shows an error."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, models

PAST_WEEKS = 4
AHEAD_DAYS = 7
SPARK = 14
LEAK_DAYS = 30
EVENT_DAYS = 30
QUOTE_DAYS = 14           # an event still a quotation this close to its day is to chase
BOOKED = ('confirmed', 'done', 'no_show')     # a no-show still held the therapist's time
SERVICE_GROUPS = 'tk_resort.group_tk_resort_activities,tk_resort.group_tk_resort_front_desk,' \
                 'tk_resort.group_tk_resort_revenue'
OUTLET_GROUPS = 'tk_resort.group_tk_resort_fnb,tk_resort.group_tk_resort_front_desk,' \
                'tk_resort.group_tk_resort_revenue'
# the views a click opens
# spa and activity bookings open in their list: their day board (the actions' first view) shows one day only
SPA_BOOKINGS = ACTIVITY_BOOKINGS = None
REDEMPTIONS = 'tk_resort.tk_resort_redemption_action'
EVENTS = 'tk_resort.tk_resort_event_action'
GROUPS = 'tk_resort.tk_resort_group_action'
SEATED = ('confirmed', 'attended')    # the bookings that take a seat (as the session counts them)


class TkResortControlRoomServices(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    # ------------------------------------------------------------------ the branch

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'services', 'sequence': 40, 'icon': 'spa', 'label': self.env._("Services"),
            'sub': self.env._("Spa, activities, outlets, packages, events"),
            'groups': 'tk_resort.group_tk_resort_activities,tk_resort.group_tk_resort_fnb,'
                      'tk_resort.group_tk_resort_manager',
        }]

    @api.model
    def _tk_cr_actions_services(self):
        """The services' lists (the frame drops those this user cannot open); the primary one is the first of this
        user's role with its feature on: the spa's for the activities team, the events' for food and beverage."""
        _ = self.env._
        user = self.env.user
        actions = [
            ({'label': _("Spa bookings"), 'icon': 'spa', 'xmlid': 'tk_resort.tk_resort_spa_booking_action'},
             (SERVICE_GROUPS, 'tk_resort.group_tk_resort_feature_spa')),
            ({'label': _("Activity sessions"), 'icon': 'calendar',
              'xmlid': 'tk_resort.tk_resort_activity_session_action'},
             (SERVICE_GROUPS, 'tk_resort.group_tk_resort_feature_activities')),
            ({'label': _("Events"), 'icon': 'calendar', 'xmlid': 'tk_resort.tk_resort_event_action'},
             (OUTLET_GROUPS, 'tk_resort.group_tk_resort_feature_events')),
            ({'label': _("Outlets"), 'icon': 'receipt', 'xmlid': 'tk_resort.tk_resort_pos_config_action'},
             ('tk_resort.group_tk_resort_manager',)),
            ({'label': _("Package leakage"), 'icon': 'gift', 'xmlid': 'tk_resort.tk_resort_leakage_report_action'},
             (OUTLET_GROUPS,)),
        ]
        primary = next((action for action, needs in actions if all(user.has_groups(groups) for groups in needs)),
                       None)
        if primary:
            primary['primary'] = True
        return [action for action, _needs in actions]

    @api.model
    def _tk_cr_book_services(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('spa_util', _("Spa hours booked"),
                  _("treatment minutes booked / therapist minutes within the spa's hours, by weekday over the last "
                    "4 weeks; the next 7 days on the books; no-shows count as booked"),
                  _("Spa bookings: their start, the treatment's length, their state · the therapists who give the "
                    "property's treatments and their working hours (none, or flexible: the spa's hours) · the "
                    "spa's opening hours"),
                  'spa_util', _("The bookings of the weekday clicked: the last 4 weeks (a bar) or the day ahead (a "
                                "point); the tile: the bookings of the last 4 weeks")),
            entry('act_fill', _("Activity seats filled"),
                  _("seats taken / capacity of today's sessions, by activity; the last 14 days for the trend"),
                  _("Activity sessions: their start, seats taken, capacity, state and weather alert · the bookings "
                    "that take a seat (confirmed or attended)"),
                  'act_fill', _("The bookings of today's sessions; an activity: its sessions' bookings")),
            entry('outlet_por', _("Outlet spend per occupied night"),
                  _("outlet charges to rooms / units sold, month to date (today included), by outlet, against the "
                    "same days of last month"),
                  _("Folio postings from the outlets (points of sale), by outlet; a corrected posting left out · "
                    "reserved nights (units sold)"),
                  'revpar_var', _("The folios charged by the outlets; a bar: those of its outlet, this month or "
                                  "last")),
            entry('leakage', _("Package leakage"),
                  _("value served beyond the package allowance / value served under packages, the last 30 days, at "
                    "menu prices"),
                  _("What package guests were served at the outlets: its value at menu prices, its day, beyond "
                    "the allowance or not (the package leakage report)"),
                  'leakage', _("What was served beyond the allowance, the last 30 days")),
            entry('events', _("Events ahead"),
                  _("events in the next 30 days (quotations and confirmed), their value before tax and the units of "
                    "their room blocks"),
                  _("Events: their start, state and value before tax, their group · the rooms blocked for the "
                    "group"),
                  None, _("The events; their rooms: the groups holding the blocks")),
            entry('queue', _("Services: needs attention"),
                  _("a row when a rule fires: a package guest in house served beyond the allowance; an outdoor "
                    "session today or tomorrow under a weather alert with guests booked; an event within 14 days "
                    "still a quotation"),
                  _("What was served beyond a package's allowance · activity sessions with a weather alert and "
                    "seats taken · events, their state and start"),
                  None, _("The record of the row")),
        ]

    @api.model
    def _tk_cr_services_word(self, state):
        _ = self.env._
        return {'good': _("on track"), 'warn': _("watch"), 'bad': _("act now")}.get(state, '')

    @api.model
    def _tk_cr_services_open(self, ctx, model, ids, name, xmlid):
        """What a click on a figure opens: exactly the records `ids` of `model`; nothing (False) when there are
        none."""
        return ctx.records(self.env[model].browse(sorted(set(ids))), name, xmlid=xmlid) if ids else False

    # ------------------------------------------------------------------ which parts this user sees

    @api.model
    def _tk_cr_services_parts(self, prop, ctx):
        """{part: 'on' | 'off' | False}: on (shown), off (this user's part, switched off: said so), False (not
        this user's). The roles are the groups of the Services menus (spa and activities: SERVICE_GROUPS; outlets,
        packages, events: OUTLET_GROUPS), the features those of their parent menus: group checks only, as these
        run on every call of the console."""
        if 'services.parts' not in ctx.cache:
            service_role = ctx.has_groups(SERVICE_GROUPS)
            outlet_role = ctx.has_groups(OUTLET_GROUPS)

            def part(role, on):
                return ('on' if on else 'off') if role else False
            outlets = outlet_role and ctx.can_read('pos.config') and bool(
                self.env['pos.config'].search_count([('tk_property_id', '=', prop.id)], limit=1))
            packages = outlet_role and bool(self.env['tk.resort.entitlement'].search_count(
                [('package_id.rate_plan_ids.property_id', '=', prop.id)], limit=1))
            ctx.cache['services.parts'] = {
                'spa': part(service_role, ctx.has_groups('tk_resort.group_tk_resort_feature_spa')),
                'activities': part(service_role, ctx.has_groups('tk_resort.group_tk_resort_feature_activities')),
                'events': part(outlet_role, ctx.has_groups('tk_resort.group_tk_resort_feature_events')),
                'outlets': part(outlet_role and ctx.can_read('tk.resort.folio.line'), outlets),
                'packages': part(outlet_role, packages),
            }
        return ctx.cache['services.parts']

    # ------------------------------------------------------------------ shared reads (one call: ctx.cache)

    @api.model
    def _tk_cr_services_spa(self, prop, ctx):
        """The spa: therapist hours by weekday and minutes booked by day, the last 4 weeks and the next 7 days.
        {'therapists', 'hours': [7 floats, Monday first], 'booked': {date: minutes}, 'ids': {date: booking ids},
        'ever': booked before}."""
        if 'services.spa' not in ctx.cache:
            therapists = self.env['hr.employee.public'].search([('tk_spa_treatment_ids.property_id', '=', prop.id)])
            opening, closing = prop.tk_spa_open, prop.tk_spa_close
            hours = [0.0] * 7
            for therapist in therapists:
                calendar = therapist.resource_calendar_id
                # 20.0: only a fixed calendar repeats every week (flexible ones are 'undefined', rotations 'variable')
                if not calendar or calendar.calendar_type != 'fixed':
                    for weekday in range(7):
                        hours[weekday] += max(closing - opening, 0.0)
                    continue
                for attendance in calendar.attendance_ids:
                    if attendance.day_period == 'lunch':
                        continue
                    span = min(attendance.hour_to, closing) - max(attendance.hour_from, opening)
                    if span > 0:
                        hours[int(attendance.dayofweek)] += span
            first = ctx.day - timedelta(days=7 * PAST_WEEKS)
            Booking = self.env['tk.resort.spa.booking'].with_context(tz=prop.tz or 'UTC')
            base = [('property_id', '=', prop.id), ('state', 'in', BOOKED)]
            booked, ids = defaultdict(float), defaultdict(list)
            for day, treatment, count, booking_ids in Booking._read_group(
                    base + [('start', '>=', ctx.utc(first)),
                            ('start', '<', ctx.utc(ctx.day + timedelta(days=AHEAD_DAYS)))],
                    ['start:day', 'treatment_id'], ['__count', 'id:array_agg']):
                booked[day.date()] += treatment.duration * count
                ids[day.date()] += booking_ids
            past = sum(minutes for day, minutes in booked.items() if day < ctx.day)
            ever = bool(past) or bool(Booking.search_count(base + [('start', '<', ctx.utc(first))], limit=1))
            ctx.cache['services.spa'] = {'therapists': therapists, 'hours': hours, 'booked': dict(booked),
                                         'ids': dict(ids), 'first': first, 'ever': ever}
        return ctx.cache['services.spa']

    @api.model
    def _tk_cr_services_spa_share(self, prop, ctx):
        """% of therapist hours booked over the last 4 weeks, or None (no therapist, or the spa never used)."""
        spa = self._tk_cr_services_spa(prop, ctx)
        available = sum(spa['hours']) * 60 * PAST_WEEKS
        if not available or not spa['ever']:
            return None
        past = sum(minutes for day, minutes in spa['booked'].items() if day < ctx.day)
        return 100.0 * past / available

    @api.model
    def _tk_cr_services_sessions(self, prop, ctx):
        """Today's sessions by activity: [(activity, seats taken, capacity, sessions)]."""
        if 'services.sessions' not in ctx.cache:
            ctx.cache['services.sessions'] = self.env['tk.resort.activity.session']._read_group(
                [('property_id', '=', prop.id), ('start', '>=', ctx.day_start), ('start', '<', ctx.day_end),
                 ('state', '!=', 'cancelled')], ['activity_id'], ['seats_taken:sum', 'capacity:sum', '__count'])
        return ctx.cache['services.sessions']

    @api.model
    def _tk_cr_services_seated(self, prop, ctx):
        """{activity: booking ids}: the bookings taking a seat in today's sessions (not cancelled), as the seats
        taken count them; what the seats tile and an activity's row open."""
        if 'services.seated' not in ctx.cache:
            ctx.cache['services.seated'] = dict(self.env['tk.resort.activity.booking']._read_group(
                [('property_id', '=', prop.id), ('start', '>=', ctx.day_start), ('start', '<', ctx.day_end),
                 ('session_id.state', '!=', 'cancelled'), ('state', 'in', SEATED)],
                ['activity_id'], ['id:array_agg']))
        return ctx.cache['services.seated']

    @api.model
    def _tk_cr_services_fill(self, prop, ctx):
        sessions = self._tk_cr_services_sessions(prop, ctx)
        capacity = sum(row[2] for row in sessions)
        return 100.0 * sum(row[1] for row in sessions) / capacity if capacity else None

    @api.model
    def _tk_cr_services_leakage_domain(self, prop, ctx):
        """What package guests were served at the outlets, the last 30 days."""
        return [('property_id', '=', prop.id), ('date', '>', ctx.day - timedelta(days=LEAK_DAYS)),
                ('date', '<=', ctx.day)]

    @api.model
    def _tk_cr_services_leakage(self, prop, ctx):
        """(% of package value served beyond the allowance, value beyond, value served) over 30 days, or None."""
        if 'services.leakage' not in ctx.cache:
            values = dict(self.env['tk.resort.redemption']._read_group(
                self._tk_cr_services_leakage_domain(prop, ctx), ['over_allowance'], ['amount:sum']))
            total = sum(values.values())
            beyond = values.get(True, 0.0)
            ctx.cache['services.leakage'] = (100.0 * beyond / total, beyond, total) if total else None
        return ctx.cache['services.leakage']

    # ------------------------------------------------------------------ signals and rows

    @api.model
    def _tk_cr_signals_services(self, prop, ctx):
        _ = self.env._
        parts = self._tk_cr_services_parts(prop, ctx)
        signals = []
        if parts['spa'] == 'on':
            share = self._tk_cr_services_spa_share(prop, ctx)
            signals.append(ctx.signal('spa_util', _("Spa hours booked, 4 weeks"), share,
                                      ctx.pct(share) if share is not None else '—'))
        if parts['activities'] == 'on':
            fill = self._tk_cr_services_fill(prop, ctx)
            signals.append(ctx.signal('act_fill', _("Activity seats filled today"), fill,
                                      ctx.pct(fill) if fill is not None else '—'))
        if parts['packages'] == 'on':
            leakage = self._tk_cr_services_leakage(prop, ctx)
            signals.append(ctx.signal('leakage', _("Package leakage, 30 days"), leakage[0] if leakage else None,
                                      ctx.pct(leakage[0], 1) if leakage else '—'))
        return signals

    @api.model
    def _tk_cr_queue_services(self, prop, ctx):
        _ = self.env._
        parts = self._tk_cr_services_parts(prop, ctx)
        rows = []
        if parts['packages'] == 'on':
            rows += self._tk_cr_services_leakage_rows(prop, ctx)
        if parts['activities'] == 'on':
            sessions = self.env['tk.resort.activity.session'].search(
                [('property_id', '=', prop.id), ('weather_alert', '=', True), ('seats_taken', '>', 0),
                 ('state', '=', 'scheduled'), ('start', '>=', ctx.now),
                 ('start', '<', ctx.utc(ctx.day + timedelta(days=2)))],
                order='start', limit=10)
            for session in sessions:
                start = ctx.local(session.start)
                when = _("today %(time)s", time=start.strftime('%H:%M')) if start.date() == ctx.day else \
                    _("%(day)s %(time)s", day=ctx.date_label(start.date()), time=start.strftime('%H:%M'))
                rows.append(ctx.row(
                    'warn', 'services', _("%(activity)s · %(time)s", activity=session.activity_id.name,
                                          time=start.strftime('%H:%M')),
                    sub=session.weather_summary or _("Weather alert"), clock=when,
                    impact=_("1\u00a0guest booked") if session.seats_taken == 1
                    else _("%(count)s\u00a0guests booked", count=session.seats_taken),
                    why=_("Weather alert on an outdoor session"), open=ctx.record(session),
                    sort=(session.start - ctx.now).total_seconds() / 60, ref=session.name))
        if parts['events'] == 'on':
            for event in self.env['tk.resort.event'].search(
                    [('property_id', '=', prop.id), ('state', '=', 'quote'), ('start', '>=', ctx.day_start),
                     ('start', '<', ctx.utc(ctx.day + timedelta(days=QUOTE_DAYS)))], order='start', limit=10):
                day = ctx.local(event.start).date()
                days = (day - ctx.day).days
                if days > 1:
                    clock = _("%(day)s · in %(days)s\u00a0days", day=ctx.date_label(day), days=days)
                elif days == 1:
                    clock = _("%(day)s · tomorrow", day=ctx.date_label(day))
                else:
                    clock = _("%(day)s · today", day=ctx.date_label(day))
                rows.append(ctx.row(
                    'warn', 'services', event.name,
                    sub=_("Quotation · %(organiser)s", organiser=event.partner_id.name),
                    clock=clock, impact=ctx.money(event.amount_untaxed),
                    why=_("Still a quotation, less than two weeks before"), open=ctx.record(event),
                    sort=days * 1440, ref=event.display_name))
        return rows[:30]

    @api.model
    def _tk_cr_services_leakage_rows(self, prop, ctx):
        """Package guests in house served beyond their allowance this stay."""
        _ = self.env._
        Redemption = self.env['tk.resort.redemption']
        stays = defaultdict(lambda: [0.0, []])
        for stay, outlet, amount in Redemption._read_group(
                [('property_id', '=', prop.id), ('over_allowance', '=', True),
                 ('reservation_id.state', '=', 'checked_in')], ['reservation_id', 'outlet_id'], ['amount:sum']):
            stays[stay][0] += amount
            if outlet:
                stays[stay][1].append(outlet.name)
        can_list = bool(stays) and ctx.can_open('tk_resort.tk_resort_redemption_action')
        rows = []
        for stay, (amount, outlets) in sorted(stays.items(), key=lambda item: -item[1][0])[:20]:
            package = stay.tk_package_ids[:1]
            rows.append(ctx.row(
                'note', 'packages', ' · '.join(filter(None, [stay.partner_id.name, package.name])),
                sub=', '.join(sorted(set(outlets))) or stay.unit_names or stay.name, clock=_("this stay"),
                impact=_("%(amount)s over", amount=ctx.money(amount)), why=_("Beyond the package allowance"),
                open=ctx.action('tk_resort.tk_resort_redemption_action',
                                domain=[('reservation_id', '=', stay.id), ('over_allowance', '=', True)],
                                name=_("Beyond the allowance: %(stay)s", stay=stay.name))
                if can_list else ctx.record(stay),
                sort=-amount, ref=stay.name))
        return rows

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_services(self, prop, ctx):
        _ = self.env._
        parts = self._tk_cr_services_parts(prop, ctx)
        payload = {'tiles': [], 'spa': False, 'activities': False, 'outlets': False, 'events': False,
                   'leakage': False}
        if parts['spa'] == 'on':
            payload['spa'] = self._tk_cr_services_spa_card(prop, ctx)
            payload['tiles'].append(self._tk_cr_services_spa_tile(prop, ctx))
        if parts['activities'] == 'on':
            payload['activities'] = self._tk_cr_services_activities_card(prop, ctx)
            payload['tiles'].append(self._tk_cr_services_activities_tile(prop, ctx))
        if parts['packages'] == 'on':
            payload['leakage'] = self._tk_cr_services_leakage_tile(prop, ctx)
        if parts['outlets'] == 'on':
            payload['outlets'] = self._tk_cr_services_outlets_card(prop, ctx)
            payload['tiles'].append(payload['outlets'].pop('tile'))
        if payload['leakage']:
            payload['tiles'].append(payload['leakage'])
        if parts['events'] == 'on':
            payload['events'] = self._tk_cr_services_events_card(prop, ctx)
        names = {'spa': _("Spa"), 'activities': _("Activities"), 'events': _("Events")}
        switched = [names[key] for key in ('spa', 'activities', 'events') if parts[key] == 'off']
        off = []
        if switched:
            off.append(_("Switched off in the Resort settings: %(parts)s. Their figures show here once they are on.",
                         parts=', '.join(switched)))
        if parts['outlets'] == 'off':
            off.append(_("No outlet is linked to this property: outlet spend shows here once a point of sale is "
                         "(Outlets, Resort Property)."))
        if parts['packages'] == 'off':
            off.append(_("No package of this property gives allowances at the outlets: leakage shows here once "
                         "one does."))
        payload['off'] = off
        payload['nothing'] = not any(value == 'on' for value in parts.values())
        return payload

    # ------------------------------------------------------------------ the spa

    @api.model
    def _tk_cr_services_weekdays(self, ctx):
        """The weekday names, Monday first, in the user's language."""
        monday = ctx.day - timedelta(days=ctx.day.weekday())
        return [ctx.date_label(monday + timedelta(days=offset), 'EEE') for offset in range(7)]

    @api.model
    def _tk_cr_services_spa_card(self, prop, ctx):
        _ = self.env._
        spa = self._tk_cr_services_spa(prop, ctx)
        if not spa['therapists']:
            return {'empty': _("No therapist gives the treatments of this property yet: the hours booked show here "
                               "once treatments have therapists.")}
        hours = spa['hours']
        past = [0.0] * 7
        for day, minutes in spa['booked'].items():
            if day < ctx.day:
                past[day.weekday()] += minutes
        by_weekday = [round(100.0 * past[wd] / (hours[wd] * 60 * PAST_WEEKS), 1) if hours[wd] else None
                      for wd in range(7)]
        ahead = [None] * 7
        for day in ctx.dates(ctx.day, AHEAD_DAYS):
            if hours[day.weekday()]:
                ahead[day.weekday()] = round(100.0 * spa['booked'].get(day, 0.0) / (hours[day.weekday()] * 60), 1)
        names = self._tk_cr_services_weekdays(ctx)
        limit = ctx.thresholds['spa_util']['warn']
        opens = self._tk_cr_services_spa_opens(prop, ctx)
        share = self._tk_cr_services_spa_share(prop, ctx)
        coming = [value for value in ahead if value is not None]
        coming_share = sum(spa['booked'].get(day, 0.0) for day in ctx.dates(ctx.day, AHEAD_DAYS)) / max(
            sum(hours[day.weekday()] for day in ctx.dates(ctx.day, AHEAD_DAYS)) * 60, 1)
        if share is not None:
            known = [(wd, value) for wd, value in enumerate(by_weekday) if value is not None]
            low = min(known, key=lambda item: item[1])
            high = max(known, key=lambda item: item[1])
            state = ctx.state('spa_util', low[1])
            if state == 'good':
                text = _("Every weekday sells at least **%(low)s** of therapist hours; **%(high_day)s** is the "
                         "busiest at %(high)s.", low=ctx.pct(low[1]), high_day=names[high[0]], high=ctx.pct(high[1]))
            else:
                text = _("**%(low_day)s** sells %(low)s of therapist hours, **%(high_day)s** %(high)s: move a shift, "
                         "or offer a %(low_day)s treatment with the room.", low_day=names[low[0]],
                         low=ctx.pct(low[1]), high_day=names[high[0]], high=ctx.pct(high[1]))
        elif coming:
            state = ctx.state('spa_util', 100.0 * coming_share)
            text = _("No treatment in the last four weeks yet; the next 7 days have **%(share)s** of therapist hours "
                     "booked.", share=ctx.pct(100.0 * coming_share))
        else:
            return {'empty': _("No therapist hours this week: the hours booked show here once therapists have "
                               "working hours in the spa's opening times.")}
        return {
            'empty': False, 'labels': names, 'past': by_weekday if share is not None else [None] * 7,
            'past_states': [ctx.state('spa_util', value) if value is not None else 'good' for value in by_weekday],
            'ahead': ahead, 'limit': limit, 'therapists': len(spa['therapists']), **opens,
            'question': _("Treatment time booked against %(count)s therapists' hours (4 weeks)",
                          count=len(spa['therapists'])),
            'insight': ctx.insight(state, text),
        }

    @api.model
    def _tk_cr_services_spa_tile(self, prop, ctx):
        _ = self.env._
        spa = self._tk_cr_services_spa(prop, ctx)
        share = self._tk_cr_services_spa_share(prop, ctx)
        tile = {'key': 'spa', 'label': _("Spa hours booked"), 'book': 'spa_util', 'series': [], 'open': False}
        if share is None:
            sub = _("Shows after the first treatments with a therapist.") if spa['therapists'] else \
                _("No therapist set up for this property yet.")
            return dict(tile, value='—', state='good', chip=False, sub=sub)
        hours = spa['hours']
        weekly = []
        for week in range(PAST_WEEKS):
            days = ctx.dates(spa['first'] + timedelta(days=7 * week), 7)
            available = sum(hours[day.weekday()] for day in days) * 60
            weekly.append(round(100.0 * sum(spa['booked'].get(day, 0.0) for day in days) / available, 1)
                          if available else None)
        state = ctx.state('spa_util', share)
        past = [booking for day, ids in spa['ids'].items() if day < ctx.day for booking in ids]
        return dict(tile, value=ctx.pct(share), state=state, series=weekly,
                    open=self._tk_cr_services_open(ctx, 'tk.resort.spa.booking', past,
                                                   _("Spa bookings, the last 4 weeks"), SPA_BOOKINGS),
                    chip=ctx.chip(state, self._tk_cr_services_word(state)),
                    sub=_("the last 4 weeks · %(count)s therapists", count=len(spa['therapists']))
                    if len(spa['therapists']) != 1 else _("the last 4 weeks · 1 therapist"))

    @api.model
    def _tk_cr_services_spa_opens(self, prop, ctx):
        """What a weekday of the spa chart opens, Monday first: 'opens_past' its bookings of the last 4 weeks (the
        bar), 'opens_ahead' those of its day in the next 7 days (the point), 'opens' both (the rest of its
        column). From the booking ids of the spa's grouped read."""
        _ = self.env._
        spa = self._tk_cr_services_spa(prop, ctx)
        past, ahead = [[] for _day in range(7)], [[] for _day in range(7)]
        for day, ids in spa['ids'].items():
            (past if day < ctx.day else ahead)[day.weekday()].extend(ids)
        monday = ctx.day - timedelta(days=ctx.day.weekday())
        weekdays = [ctx.date_label(monday + timedelta(days=offset), 'EEEE') for offset in range(7)]
        days = {day.weekday(): day for day in ctx.dates(ctx.day, AHEAD_DAYS)}
        model = 'tk.resort.spa.booking'
        return {
            'opens_past': [self._tk_cr_services_open(
                ctx, model, past[wd], _("Spa bookings on %(weekday)s, the last 4 weeks", weekday=weekdays[wd]),
                SPA_BOOKINGS) for wd in range(7)],
            'opens_ahead': [self._tk_cr_services_open(
                ctx, model, ahead[wd], _("Spa bookings on %(day)s", day=ctx.date_label(days[wd])), SPA_BOOKINGS)
                for wd in range(7)],
            'opens': [self._tk_cr_services_open(
                ctx, model, past[wd] + ahead[wd],
                _("Spa bookings on %(weekday)s, the last 4 weeks and the next 7 days", weekday=weekdays[wd]),
                SPA_BOOKINGS) for wd in range(7)],
        }

    # ------------------------------------------------------------------ activities

    @api.model
    def _tk_cr_services_activities_card(self, prop, ctx):
        _ = self.env._
        sessions = self._tk_cr_services_sessions(prop, ctx)
        if not sessions:
            return {'empty': _("No activity session today: sessions show here on their day.")}
        alerts = self.env['tk.resort.activity.session'].search(
            [('property_id', '=', prop.id), ('start', '>=', ctx.day_start), ('start', '<', ctx.day_end),
             ('state', '!=', 'cancelled'), ('weather_alert', '=', True)], order='start')
        alerted = set(alerts.activity_id.ids)
        seated = self._tk_cr_services_seated(prop, ctx)
        rows = []
        for activity, taken, capacity, count in sorted(sessions, key=lambda row: (-row[1], row[0].name)):
            fill = 100.0 * taken / capacity if capacity else 0.0
            rows.append({
                'name': activity.name, 'meta': _("%(taken)s/%(capacity)s seats", taken=taken, capacity=capacity),
                'chip': ctx.chip('warn', _("weather")) if activity.id in alerted else False,
                'bar': fill, 'state': ctx.state('act_fill', fill), 'tick': ctx.thresholds['act_fill']['warn'],
                'ariaLabel': _("%(activity)s: %(taken)s of %(capacity)s seats taken", activity=activity.name,
                               taken=taken, capacity=capacity),
                'open': self._tk_cr_services_open(
                    ctx, 'tk.resort.activity.booking', seated.get(activity, []),
                    _("%(activity)s today: the bookings", activity=activity.name), ACTIVITY_BOOKINGS),
            })
        fill = self._tk_cr_services_fill(prop, ctx)
        text = _("**%(fill)s** of today's seats are taken, against a limit of %(limit)s%%.", fill=ctx.pct(fill),
                 limit=ctx.thresholds['act_fill']['warn'])
        if alerts:
            first = alerts[0]
            text += ' ' + _("Weather: **%(activity)s**, %(summary)s.", activity=first.activity_id.name,
                            summary=first.weather_summary or _("alert at its start"))
        return {'empty': False, 'rows': rows[:8], 'insight': ctx.insight(ctx.state('act_fill', fill), text),
                'limit': ctx.thresholds['act_fill']['warn']}

    @api.model
    def _tk_cr_services_activities_tile(self, prop, ctx):
        _ = self.env._
        tile = {'key': 'activities', 'label': _("Seats filled"), 'book': 'act_fill', 'open': False}
        days = {day.date(): (taken, capacity) for day, taken, capacity in
                self.env['tk.resort.activity.session'].with_context(tz=prop.tz or 'UTC')._read_group(
                    [('property_id', '=', prop.id), ('state', '!=', 'cancelled'),
                     ('start', '>=', ctx.utc(ctx.day - timedelta(days=SPARK - 1))), ('start', '<', ctx.day_end)],
                    ['start:day'], ['seats_taken:sum', 'capacity:sum'])}
        series = [round(100.0 * days[day][0] / days[day][1], 1) if day in days and days[day][1] else None
                  for day in ctx.dates(ctx.day - timedelta(days=SPARK - 1), SPARK)]
        fill = self._tk_cr_services_fill(prop, ctx)
        if fill is None:
            return dict(tile, value='—', state='good', chip=False, series=series,
                        sub=_("No session today."))
        state = ctx.state('act_fill', fill)
        sessions = self._tk_cr_services_sessions(prop, ctx)
        seated = [booking for ids in self._tk_cr_services_seated(prop, ctx).values() for booking in ids]
        return dict(tile, value=ctx.pct(fill), state=state, series=series,
                    open=self._tk_cr_services_open(ctx, 'tk.resort.activity.booking', seated,
                                                   _("Activity bookings today"), ACTIVITY_BOOKINGS),
                    chip=ctx.chip(state, self._tk_cr_services_word(state)),
                    sub=_("1 activity today") if len(sessions) == 1
                    else _("%(count)s activities today", count=len(sessions)))

    # ------------------------------------------------------------------ outlets and packages

    @api.model
    def _tk_cr_services_outlets_card(self, prop, ctx):
        """Outlet spend per occupied night, month to date (today included), by outlet, against the same days of
        last month; the tile (its last 8 weeks)."""
        _ = self.env._
        Line = self.env['tk.resort.folio.line']
        base = [('property_id', '=', prop.id), ('source', '=', 'outlet'), ('is_corrected', '=', False)]
        days = (ctx.day - ctx.month_start).days + 1
        last_end = min(ctx.last_month_start + timedelta(days=days), ctx.month_start)
        month = base + [('date', '>=', ctx.month_start), ('date', '<=', ctx.day)]
        last_month = base + [('date', '>=', ctx.last_month_start), ('date', '<', last_end)]
        now = dict(Line._read_group(month, ['outlet_id'], ['price_subtotal:sum']))
        before = dict(Line._read_group(last_month, ['outlet_id'], ['price_subtotal:sum']))
        nights = sum(ctx.sold(ctx.dates(ctx.month_start, days)).values())
        nights_before = sum(ctx.sold(ctx.dates(ctx.last_month_start, (last_end - ctx.last_month_start).days)).values())
        # the last 8 weeks, for the tile
        start = ctx.day - timedelta(days=7 * 8 - 1)
        daily = dict(Line._read_group(base + [('date', '>=', start), ('date', '<=', ctx.day)], ['date:day'],
                                      ['price_subtotal:sum']))
        sold = ctx.sold(ctx.dates(start, 7 * 8))
        weeks = []
        for week in range(8):
            span = ctx.dates(start + timedelta(days=7 * week), 7)
            occupied = sum(sold[day] for day in span)
            weeks.append(round(sum(daily.get(day, 0.0) for day in span) / occupied, 2) if occupied else None)
        total = sum(now.values()) / nights if nights else None
        total_before = sum(before.values()) / nights_before if nights_before and sum(before.values()) else None
        tile = {'key': 'outlets', 'label': _("Outlet spend"), 'book': 'outlet_por', 'series': weeks,
                'sub': _("per occupied night, charged to rooms, month to date"),
                'open': ctx.folios_with(month, _("Folios charged by the outlets this month")) if total else False}
        if not total:
            tile.update(value='—', state='good', chip=False, sub=_("No outlet charge to a room this month yet."))
        elif total_before is None:
            tile.update(value=ctx.money(total, 2 if total < 100 else 0), state='good', chip=False,
                        sub=_("per occupied night, month to date; last month had none to compare"))
        else:
            change = 100.0 * (total / total_before - 1)
            state = ctx.state('revpar_var', change)
            tile.update(value=ctx.money(total, 2 if total < 100 else 0), state=state,
                        chip=ctx.chip(state, f"{'↗' if change >= 0 else '↘'} {ctx.signed(change, 1)}%"))
        if not now and not before:
            return {'tile': tile, 'empty': _("No outlet charge to a room this month or the same days of last month: "
                                             "the spend per occupied night shows once guests charge their room.")}
        outlets = sorted(set(now) | set(before), key=lambda outlet: -now.get(outlet, 0.0))
        bars = []
        for outlet in outlets:
            name = outlet.name if outlet else _("Other")
            where = [('outlet_id', '=', outlet.id)]
            bars.append({
                'name': name,
                'now': round(now.get(outlet, 0.0) / nights, 2) if nights else 0.0,
                'before': round(before.get(outlet, 0.0) / nights_before, 2) if nights_before else None,
                # a bar opens the folios its outlet charged: this month's, or last month's same days
                'open_now': ctx.folios_with(month + where, _("%(outlet)s: folios charged this month", outlet=name))
                if now.get(outlet) else False,
                'open_before': ctx.folios_with(last_month + where, _(
                    "%(outlet)s: folios charged the same days of last month", outlet=name))
                if before.get(outlet) else False,
            })
        compared = [bar for bar in bars if bar['before']]
        if compared:
            best = max(compared, key=lambda bar: bar['now'] / bar['before'])
            state = 'good' if best['now'] >= best['before'] else 'warn'
            text = _("**%(outlet)s** grew most: %(now)s per occupied night against %(before)s last month.",
                     outlet=best['name'], now=ctx.money(best['now'], 2), before=ctx.money(best['before'], 2))
        else:
            top = bars[0]
            state = 'note'
            text = _("**%(outlet)s** brings the most: %(now)s per occupied night; last month had no outlet charge to "
                     "compare.", outlet=top['name'], now=ctx.money(top['now'], 2))
        leakage = self._tk_cr_services_parts(prop, ctx)['packages'] == 'on' and \
            self._tk_cr_services_leakage(prop, ctx)
        if leakage:
            text += ' ' + _("Package leakage is **%(share)s** (%(amount)s beyond allowances, 30 days).",
                            share=ctx.pct(leakage[0], 1), amount=ctx.money(leakage[1]))
        return {'tile': tile, 'empty': False, 'bars': bars[:8], 'insight': ctx.insight(state, text),
                'has_before': bool(nights_before and sum(before.values()))}

    @api.model
    def _tk_cr_services_leakage_tile(self, prop, ctx):
        _ = self.env._
        tile = {'key': 'leakage', 'label': _("Package leakage"), 'book': 'leakage', 'open': False}
        days = defaultdict(lambda: [0.0, 0.0])
        for day, over, amount in self.env['tk.resort.redemption']._read_group(
                [('property_id', '=', prop.id), ('date', '>', ctx.day - timedelta(days=SPARK)),
                 ('date', '<=', ctx.day)], ['date:day', 'over_allowance'], ['amount:sum']):
            days[day][1] += amount
            if over:
                days[day][0] += amount
        series = [round(100.0 * days[day][0] / days[day][1], 1) if days.get(day) and days[day][1] else None
                  for day in ctx.dates(ctx.day - timedelta(days=SPARK - 1), SPARK)]
        leakage = self._tk_cr_services_leakage(prop, ctx)
        if not leakage:
            return dict(tile, value='—', state='good', chip=False, series=series,
                        sub=_("Shows once package guests are served at the outlets."))
        state = ctx.state('leakage', leakage[0])
        if leakage[1]:
            # what was served beyond the allowance, the share's numerator
            tile['open'] = ctx.where('tk.resort.redemption', self._tk_cr_services_leakage_domain(prop, ctx) + [
                ('over_allowance', '=', True)], _("Served beyond the allowance, the last 30 days"), xmlid=REDEMPTIONS)
        return dict(tile, value=ctx.pct(leakage[0], 1), state=state, series=series,
                    chip=ctx.chip(state, _("%(amount)s over", amount=ctx.money(leakage[1]))),
                    sub=_("beyond the allowances, last 30 days"))

    # ------------------------------------------------------------------ events

    @api.model
    def _tk_cr_services_events_card(self, prop, ctx):
        _ = self.env._
        Event = self.env['tk.resort.event']
        domain = [('property_id', '=', prop.id), ('state', 'in', ('quote', 'confirmed')),
                  ('start', '>=', ctx.day_start), ('start', '<', ctx.utc(ctx.day + timedelta(days=EVENT_DAYS)))]
        events = Event.search(domain, order='start')
        if not events:
            return {'empty': _("No event in the next 30 days: quotations and confirmed events show here.")}
        groups = events.group_id
        rooms = {group: quantity for group, quantity in self.env['tk.resort.group.block']._read_group(
            [('group_id', 'in', groups.ids)], ['group_id'], ['quantity:sum']) if quantity} if groups else {}
        states = dict(Event._fields['state']._description_selection(self.env))
        rows = []
        for event in events[:6]:
            start = ctx.local(event.start)
            parts = [ctx.date_label(start.date()), states.get(event.state)]
            units = rooms.get(event.group_id, 0) if event.group_id else 0
            if units:
                parts.append(_("1\u00a0room") if units == 1 else _("%(count)s\u00a0rooms", count=units))
            rows.append({'label': event.name, 'sub': ' · '.join(parts), 'value': ctx.money(event.amount_untaxed),
                         'open': ctx.record(event)})
        value = sum(events.mapped('amount_untaxed'))
        ahead = ctx.records(events, _("Events in the next 30 days"), xmlid=EVENTS)
        blocked = self.env['tk.resort.group'].union(*rooms)
        return {
            'empty': False, 'rows': rows, 'more': len(events) - len(rows), 'more_open': ahead,
            'minis': [
                {'value': ctx.number(len(events)), 'label': _("events"), 'open': ahead, 'number': len(events)},
                {'value': ctx.money(value), 'label': _("event value"), 'open': ahead if value else False},
                {'value': ctx.number(sum(rooms.values())), 'label': _("rooms in their blocks"),
                 'open': ctx.records(blocked, _("Groups of the events ahead, with their room blocks"), xmlid=GROUPS)
                 if blocked else False},
            ],
        }
