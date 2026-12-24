# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Front desk: the arrivals and departures of the business date, whether each arriving guest
finds a ready room at the time they are expected (projected with the day's cleaning pace), online check-in, the
guest requests against their promised time by team, and what guests ask for.

Signals: rooms ready when due, requests late (the slowest team), online check-in done. Rows: arrivals whose room
will not be ready in time or has no unit yet, requests past (or about to pass) their promise.

Every figure opens the records it is made of: the tiles, each hour of the arrivals chart, each team and each kind of
request."""
import math
from datetime import timedelta

from odoo import api, models
from odoo.tools import SQL

from odoo.addons.tk_resort.models.insight.tk_resort_control_room import FOLIOS, STAYS

NBSP = '\N{NO-BREAK SPACE}'
REQUESTS = 'tk_resort.tk_resort_guest_request_action'
FIRST_HOUR, LAST_HOUR = 8, 20       # the arrivals chart covers at least 08:00 to 20:00
SOON_HOURS = 3                      # an arrival due within this many hours whose room will not be ready: act now
MARGIN_HOURS = 0.5                  # ready less than this before the guest is due: watch
REQUEST_SOON_MINUTES = 15           # an open request due within this many minutes: watch
ONLINE_DAYS = 30
ASKS_DAYS = 30
CLEAN_KINDS = ('departure', 'stayover', 'arrival', 'deep')
ROW_LIMIT = 30


def _hours(delta):
    return delta.total_seconds() / 3600.0


class TkResortControlRoomFrontDesk(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'front_desk', 'sequence': 10, 'icon': 'desk', 'label': self.env._("Front desk"),
            'sub': self.env._("Arrivals, departures, rooms ready, guest requests"),
            'groups': 'tk_resort.group_tk_resort_front_desk,tk_resort.group_tk_resort_booking',
        }]

    # ------------------------------------------------------------------ the head's buttons and the book

    @api.model
    def _tk_cr_actions_front_desk(self):
        _ = self.env._
        return [
            {'label': _("New booking"), 'icon': 'plus', 'xmlid': 'tk_resort.tk_resort_booking_wizard_action',
             'primary': True},
            {'label': _("Tape chart"), 'icon': 'calendar', 'xmlid': 'tk_resort.tk_resort_tape_chart_action'},
            {'label': _("Arrivals"), 'icon': 'door', 'xmlid': 'tk_resort.tk_resort_arrivals_action'},
            {'label': _("Departures"), 'icon': 'users', 'xmlid': 'tk_resort.tk_resort_departures_action'},
            {'label': _("In house"), 'icon': 'bed', 'xmlid': 'tk_resort.tk_resort_in_house_action'},
        ]

    @api.model
    def _tk_cr_book_front_desk(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('ready', _("Rooms ready when due"),
                  _("arrival units ready by the time their guest is expected / arrival units with a unit (in house "
                    "already counts as ready); a unit not ready is projected with today's cleaning pace (rooms "
                    "cleaned per hour today, else over the last 14 days), the arrivals' rooms first; the chart: "
                    "arrivals by the hour they are expected, against the rooms ready by then"),
                  _("Today's arrivals: their units and when each guest is expected (the time given on the booking, "
                    "else the property's check-in time), when they checked in · Units: their housekeeping status and "
                    "when it last changed · Housekeeping tasks: when each clean started and finished"),
                  'ready', _("The tile: today's arrivals it counts, their room ready or not. An hour of the chart: "
                             "the arrivals expected in that hour")),
            entry('online', _("Online check-in done"),
                  _("arrivals of the last 30 days whose guest signed the registration card online before coming / "
                    "arrivals of the last 30 days"),
                  _("Bookings arriving in the last 30 days (confirmed, in house or checked out) · their registration "
                    "cards: complete, and where the guest signed"),
                  'online', _("The registration cards signed online of these arrivals")),
            entry('departures_owed', _("Owed by today's departures"),
                  _("balance of the folios of the stays due to leave today (or before) and still in house"),
                  _("Folios: what is left to pay · stays in house due to leave today or before"),
                  'balance_out', _("The folios of these stays")),
            entry('sla', _("Requests past their promise"),
                  _("requests done after, or still open past, their promised time / requests due in the last 7 "
                    "days, by team; median time from asked to done; the promise: the mean answer time of the kinds "
                    "of request"),
                  _("Guest requests: their team, promised time, when they were asked and done, and their status "
                    "(cancelled left out) · kinds of request: the time they allow"),
                  'sla', _("The late requests of the team (the tile: of the slowest team)")),
            entry('asks', _("What guests ask for"),
                  _("requests by kind over the last 30 days / all requests; the tick: the same share over the 30 "
                    "days before"),
                  _("Guest requests: their kind and when they were asked (cancelled left out)"),
                  None, _("The requests of that kind, the last 30 days")),
        ]

    # ------------------------------------------------------------------ helpers

    @api.model
    def _tk_cr_fd_span(self, minutes):
        """"42 min", "3 h 40", "2 d 4 h": a duration in the console's short words (numbers kept with their
        unit)."""
        _ = self.env._
        days, rest = divmod(max(int(round(minutes)), 0), 1440)
        hours, minutes = divmod(rest, 60)
        if days:
            text = _("%(days)s d %(hours)s h", days=days, hours=hours) if hours else _("%(days)s d", days=days)
        elif hours:
            text = _("%(hours)s h %(minutes)s", hours=hours, minutes=str(minutes).zfill(2)) if minutes \
                else _("%(hours)s h", hours=hours)
        else:
            text = _("%(minutes)s min", minutes=minutes)
        return text.replace(' ', NBSP)

    @api.model
    def _tk_cr_fd_nights(self, nights):
        text = self.env._("1 night") if nights == 1 else self.env._("%(count)s nights", count=nights)
        return text.replace(' ', NBSP)

    @api.model
    def _tk_cr_fd_chip(self, ctx, state):
        """The chip of a tile: its state in words (on track, watch, act now); none without data."""
        words = {'good': self.env._("on track"), 'warn': self.env._("watch"), 'bad': self.env._("act now")}
        return ctx.chip(state, words[state]) if state in words else False

    # ------------------------------------------------------------------ arrivals and their rooms

    @api.model
    def _tk_cr_fd_pace(self, prop, ctx):
        """Rooms made ready per hour: today's (two cleans finished at least), else the last 14 days' (finished
        cleans / the hours between the first start and the last finish of each day). None: nothing to go by."""
        Task = self.env['tk.resort.hk.task'].sudo()
        base = [('property_id', '=', prop.id), ('kind', 'in', CLEAN_KINDS), ('state', 'in', ('done', 'inspected')),
                ('started_at', '!=', False), ('finished_at', '!=', False)]
        days = Task._read_group(base + [('date', '>=', ctx.day - timedelta(days=14)), ('date', '<=', ctx.day)],
                                ['date:day'], ['__count', 'started_at:min', 'finished_at:max'])
        today = next((row for row in days if row[0] == ctx.day), None)
        if today and today[1] >= 2:
            # the business day still running: up to now; over (the audit not run yet): up to its last clean
            hours = _hours((ctx.now if ctx.now < ctx.day_end else today[3]) - today[2])
            if hours >= 0.5:
                return today[1] / hours
        done = hours = 0.0
        for day, count, first, last in days:
            if day != ctx.day and first and last and last > first:
                done += count
                hours += _hours(last - first)
        return done / hours if hours >= 0.5 else None

    @api.model
    def _tk_cr_fd_arrivals(self, prop, ctx):
        """Today's arrival units, each with when its guest is due and when its room is (or will be) ready, in hours
        from the start of the business day; shared by the payload, the signal and the rows."""
        if 'fd.arrivals' in ctx.cache:
            return ctx.cache['fd.arrivals']
        Line = self.env['tk.resort.reservation.line']
        lines = Line.search([('property_id', '=', prop.id), ('date_from', '=', ctx.day),
                             ('state', 'in', ('confirmed', 'checked_in'))])
        now_h = _hours(ctx.now - ctx.day_start)
        units = lines.unit_id
        tasks = {}
        if units:
            for task in self.env['tk.resort.hk.task'].sudo().search_fetch(
                    [('unit_id', 'in', units.ids), ('date', '=', ctx.day), ('kind', 'in', CLEAN_KINDS)],
                    ['unit_id', 'state']):
                tasks[task.unit_id.id] = task.state
        items = []
        for line in lines:
            stay = line.reservation_id
            due_h = ctx.arrival_hour(stay)
            item = {'line': line, 'stay': stay, 'unit': line.unit_id, 'due': due_h, 'ready_at': None,
                    'task': tasks.get(line.unit_id.id)}
            if line.state == 'checked_in':
                item['status'] = 'in'
                arrived = _hours(stay.checked_in_at - ctx.day_start) if stay.checked_in_at else due_h
                item['ready_at'] = max(min(arrived, due_h), 0.0)
            elif not line.unit_id:
                item['status'] = 'assign'
            elif line.unit_id.hk_ready:
                item['status'] = 'ready'
                since = line.unit_id.hk_state_changed_on
                item['ready_at'] = max(_hours(since - ctx.day_start), 0.0) if since else 0.0
            else:
                item['status'] = 'dirty'
            items.append(item)
        pace = None
        waiting = sorted((item for item in items if item['status'] == 'dirty'),
                         key=lambda item: (item['due'], item['line'].id))
        if waiting:
            pace = self._tk_cr_fd_pace(prop, ctx)
            if pace:
                start = max(now_h, 0.0)
                for rank, item in enumerate(waiting, 1):
                    item['ready_at'] = start + rank / pace
        measured = [item for item in items if item['status'] != 'assign']
        for item in items:
            item['in_time'] = item['ready_at'] is not None and item['ready_at'] <= item['due']
        on_time = len([item for item in measured if item['in_time']])
        result = {
            'items': items, 'measured': measured, 'now': now_h, 'pace': pace,
            'stays': len(lines.reservation_id), 'assign': len(items) - len(measured),
            'share': 100.0 * on_time / len(measured) if measured else None,
        }
        ctx.cache['fd.arrivals'] = result
        return result

    @api.model
    def _tk_cr_fd_ready_chart(self, prop, ctx):
        """Arrivals by expected hour against rooms ready, cumulated: what happened up to now, projected after."""
        if 'fd.chart' not in ctx.cache:
            ctx.cache['fd.chart'] = self._tk_cr_fd_make_ready_chart(prop, ctx, self._tk_cr_fd_arrivals(prop, ctx))
        return ctx.cache['fd.chart']

    @api.model
    def _tk_cr_fd_make_ready_chart(self, prop, ctx, arrivals):
        _ = self.env._
        measured = arrivals['measured']
        first = min([FIRST_HOUR] + [math.floor(item['due']) for item in measured])
        last = max([LAST_HOUR] + [min(math.floor(item['due']), 23) for item in measured])
        hours = list(range(max(first, 0), last + 1))
        now_h = arrivals['now']
        now_index = math.floor(now_h) - hours[0] if hours[0] <= now_h < hours[-1] + 1 else None
        per_hour, due, ready, opens = [], [], [], []
        Reservation = self.env['tk.resort.reservation']
        for index, hour in enumerate(hours):
            lower = -math.inf if index == 0 else hour
            upper = math.inf if index == len(hours) - 1 else hour + 1
            arriving = [item for item in measured if lower <= item['due'] < upper]
            per_hour.append(len(arriving))
            due.append(len([item for item in measured if item['due'] < upper]))
            ready.append(len([item for item in measured if item['ready_at'] is not None and item['ready_at'] < upper]))
            # the hour's arrivals: their stays (a stay of two units due at the same time, once)
            stays = Reservation.browse(dict.fromkeys(item['stay'].id for item in arriving))
            opens.append(ctx.records(stays, _("Arrivals due %(start)s to %(end)s", start=ctx.time_label(hour),
                                              end=ctx.time_label(hour + 1)), xmlid=STAYS) if stays else False)
        if now_h >= hours[-1] + 1:
            actual, projected = ready, [None] * len(hours)
        elif now_h < hours[0]:
            actual, projected = [None] * len(hours), ready
        else:
            actual = [value if index <= now_index else None for index, value in enumerate(ready)]
            projected = [value if index >= now_index else None for index, value in enumerate(ready)]
        # the worst hour from now on: most guests due without a ready room
        ahead = range(now_index if now_index is not None else (0 if now_h < hours[0] else len(hours) - 1), len(hours))
        worst = max(ahead, key=lambda index: (due[index] - ready[index], -index))
        short = due[worst] - ready[worst]
        when = ctx.time_label(hours[worst])
        future = now_index is None and now_h < hours[0] or now_index is not None and worst > now_index
        if short <= 0:
            insight = ctx.insight('good', _("Every arrival has a ready room before its time today."))
        else:
            values = {'hour': when, 'due': due[worst], 'ready': ready[worst]}
            if future:
                text = _("At **%(hour)s** %(due)s guests are due and %(ready)s rooms will be ready: **1 room short**. "
                         "Move a housekeeper to the arrivals' rooms or offer early guests the lounge.", **values) \
                    if short == 1 else \
                    _("At **%(hour)s** %(due)s guests are due and %(ready)s rooms will be ready: **%(short)s rooms "
                      "short**. Move a housekeeper to the arrivals' rooms or offer early guests the lounge.",
                      short=short, **values)
            else:
                text = _("By **%(hour)s** %(due)s guests are due and %(ready)s rooms are ready: **1 room short**. "
                         "Send a housekeeper to the arrivals' rooms first.", **values) if short == 1 else \
                    _("By **%(hour)s** %(due)s guests are due and %(ready)s rooms are ready: **%(short)s rooms "
                      "short**. Send a housekeeper to the arrivals' rooms first.", short=short, **values)
            if arrivals['pace'] is None and any(item['status'] == 'dirty' for item in measured):
                text += ' ' + _("No clean has been timed yet: rooms not ready are not projected.")
            insight = ctx.insight('bad' if short >= 3 else 'warn', text)
        return {
            'labels': [ctx.time_label(hour) for hour in hours], 'now': now_index, 'opens': opens,
            'arrivals': per_hour, 'due': due, 'actual': actual, 'projected': projected, 'ready': ready,
            'insight': insight,
        }

    # ------------------------------------------------------------------ online check-in

    @api.model
    def _tk_cr_fd_online_window(self, prop, ctx):
        """The bookings the online check-in figure counts: arriving in the last 30 days, confirmed or later."""
        return [('property_id', '=', prop.id), ('state', 'in', ('confirmed', 'checked_in', 'checked_out')),
                ('date_from', '>=', ctx.day - timedelta(days=ONLINE_DAYS - 1)), ('date_from', '<=', ctx.day)]

    @api.model
    def _tk_cr_fd_online(self, prop, ctx):
        """(share of the last 30 days' arrivals registered online first or None, online, kiosk, arrivals, weekly
        shares of the last 8 weeks)."""
        if 'fd.online' in ctx.cache:
            return ctx.cache['fd.online']
        Reservation = self.env['tk.resort.reservation']
        arrived = [('property_id', '=', prop.id), ('state', 'in', ('confirmed', 'checked_in', 'checked_out'))]
        weeks_start = ctx.day - timedelta(days=55)

        def signed(how):
            return [('registration_ids', 'any', [('is_complete', '=', True), ('signed_via', '=', how)])]
        window = self._tk_cr_fd_online_window(prop, ctx)
        total = Reservation.search_count(window)
        online = Reservation.search_count(window + signed('online'))
        kiosk = Reservation.search_count(window + signed('kiosk'))
        series = []
        weekly = arrived + [('date_from', '>=', weeks_start), ('date_from', '<=', ctx.day)]
        everyone = dict(Reservation._read_group(weekly, ['date_from:week'], ['__count']))
        first = dict(Reservation._read_group(weekly + signed('online'), ['date_from:week'], ['__count']))
        for week in sorted(everyone):
            series.append(round(100.0 * first.get(week, 0) / everyone[week], 1) if everyone[week] else None)
        result = (100.0 * online / total if total else None, online, kiosk, total, series)
        ctx.cache['fd.online'] = result
        return result

    # ------------------------------------------------------------------ requests against their promise

    @api.model
    def _tk_cr_fd_requests(self, prop, ctx):
        """By team, the requests due in the last 7 days: [{team, label, due, late, late_ids, share, median,
        promise}], the slowest first; and {team: [late share by day, 14 days]}."""
        if 'fd.requests' in ctx.cache:
            return ctx.cache['fd.requests']
        if not ctx.can_read('tk.resort.guest.request'):
            ctx.cache['fd.requests'] = ([], {})
            return ctx.cache['fd.requests']
        Request = self.env['tk.resort.guest.request']
        Request.flush_model(['property_id', 'type_id', 'team', 'state', 'deadline', 'done_at'])
        self.env['tk.resort.request.type'].flush_model(['response_minutes'])
        end = min(ctx.now, ctx.day_end)
        late = SQL("(request.state IN ('new', 'in_progress') OR request.done_at > request.deadline)")
        rows = self.env.execute_query(SQL(
            """SELECT request.team, count(*), count(*) FILTER (WHERE %(late)s),
                      percentile_cont(0.5) WITHIN GROUP (
                          ORDER BY (extract(epoch FROM request.done_at - request.create_date) / 60)::float)
                          FILTER (WHERE request.state = 'done' AND request.done_at IS NOT NULL),
                      avg(coalesce(nullif(kind.response_minutes, 0), 30))::float,
                      array_agg(request.id ORDER BY request.deadline, request.id) FILTER (WHERE %(late)s)
                 FROM tk_resort_guest_request request
                 JOIN tk_resort_request_type kind ON kind.id = request.type_id
                WHERE request.property_id = %(prop)s AND request.state != 'cancelled'
                  AND request.deadline >= %(start)s AND request.deadline < %(end)s
                GROUP BY request.team""",
            late=late, prop=prop.id, start=ctx.day_end - timedelta(days=7), end=end))
        labels = dict(Request._fields['team']._description_selection(self.env))
        teams = []
        for team, due, count, median, promise, late_ids in rows:
            teams.append({'team': team, 'label': labels.get(team, team), 'due': due, 'late': count,
                          'late_ids': late_ids or [], 'share': 100.0 * count / due, 'median': median,
                          'promise': promise})
        teams.sort(key=lambda row: (-row['share'], -row['late'], row['label']))
        rows = self.env.execute_query(SQL(
            """SELECT request.team, (request.deadline AT TIME ZONE 'UTC' AT TIME ZONE %(tz)s)::date, count(*),
                      count(*) FILTER (WHERE %(late)s)
                 FROM tk_resort_guest_request request
                WHERE request.property_id = %(prop)s AND request.state != 'cancelled'
                  AND request.deadline >= %(start)s AND request.deadline < %(end)s
                GROUP BY 1, 2""",
            tz=ctx.tz.zone, late=late, prop=prop.id, start=ctx.day_end - timedelta(days=14), end=end))
        days = ctx.dates(ctx.day - timedelta(days=13), 14)
        found = {(team, day): 100.0 * count / due for team, day, due, count in rows}
        daily = {row['team']: [round(found[(row['team'], day)], 1) if (row['team'], day) in found else None
                               for day in days] for row in teams}
        ctx.cache['fd.requests'] = (teams, daily)
        return ctx.cache['fd.requests']

    @api.model
    def _tk_cr_fd_late_open(self, ctx, team):
        """What a team's figure opens: its late requests of the week (False when none is late)."""
        if not team['late_ids']:
            return False
        return ctx.records(self.env['tk.resort.guest.request'].browse(team['late_ids']),
                           self.env._("Late requests of the week: %(team)s", team=team['label']), xmlid=REQUESTS)

    # ------------------------------------------------------------------ signals

    @api.model
    def _tk_cr_signals_front_desk(self, prop, ctx):
        _ = self.env._
        arrivals = self._tk_cr_fd_arrivals(prop, ctx)
        share = arrivals['share']
        signals = [ctx.signal('ready', _("Rooms ready when due"), round(share, 1) if share is not None else None,
                              ctx.pct(share) if share is not None else '—')]
        teams, _daily = self._tk_cr_fd_requests(prop, ctx)
        if teams:
            worst = teams[0]
            signals.append(ctx.signal('sla', _("Requests late, %(team)s", team=worst['label']),
                                      round(worst['share'], 1), ctx.pct(worst['share'])))
        else:
            signals.append(ctx.signal('sla', _("Requests answered late"), None, '—'))
        online = self._tk_cr_fd_online(prop, ctx)[0]
        signals.append(ctx.signal('online', _("Online check-in done"), round(online, 1) if online is not None else None,
                                  ctx.pct(online) if online is not None else '—'))
        return signals

    # ------------------------------------------------------------------ rows needing attention

    @api.model
    def _tk_cr_queue_front_desk(self, prop, ctx):
        return (self._tk_cr_fd_arrival_rows(prop, ctx) + self._tk_cr_fd_request_rows(prop, ctx))[:ROW_LIMIT]

    @api.model
    def _tk_cr_fd_clock(self, ctx, due_h, now_h):
        """"arrives 14:00 · in 3 h 40", or "due 14:00 · 1 h 20 ago"."""
        _ = self.env._
        when = ctx.time_label(due_h)
        left = (due_h - now_h) * 60
        if left >= 0:
            return _("arrives %(time)s · in %(left)s", time=when, left=self._tk_cr_fd_span(left))
        return _("due %(time)s · %(late)s ago", time=when, late=self._tk_cr_fd_span(-left))

    @api.model
    def _tk_cr_fd_arrival_issue(self, ctx, item, now_h):
        """(sev, why) of an arrival unit that will not be ready in time (or barely), or None."""
        _ = self.env._
        due_h, unit = item['due'], item['unit']
        soon = due_h - now_h <= SOON_HOURS
        if item['status'] == 'assign':
            return 'warn' if soon else 'note', _("No unit assigned yet")
        if item['status'] != 'dirty':
            return None
        ready_at = item['ready_at']
        if ready_at is not None and ready_at <= due_h - MARGIN_HOURS:
            return None
        if ready_at is not None and ready_at <= due_h:
            return 'warn', _("Ready projected %(time)s, little margin", time=ctx.time_label(ready_at))
        sev = 'bad' if soon else 'warn'
        if item['task'] == 'in_progress':
            return sev, _("Cleaning in progress, ready projected %(time)s", time=ctx.time_label(ready_at)) \
                if ready_at is not None else _("Cleaning in progress")
        if item['task'] == 'done' or unit.hk_state == 'clean':
            return sev, _("Cleaned, waiting for inspection")
        if ready_at is not None:
            return sev, _("Unit dirty, cleaning not started: ready projected %(time)s", time=ctx.time_label(ready_at))
        return sev, _("Unit dirty, cleaning not started")

    @api.model
    def _tk_cr_fd_arrival_rows(self, prop, ctx):
        """One row per arriving stay whose rooms will not be ready when the guest is due, or still to assign."""
        _ = self.env._
        arrivals = self._tk_cr_fd_arrivals(prop, ctx)
        now_h = arrivals['now']
        order = {'bad': 0, 'warn': 1, 'note': 2}
        issues = {}
        for item in arrivals['items']:
            issue = self._tk_cr_fd_arrival_issue(ctx, item, now_h)
            if issue:
                issues.setdefault(item['stay'], []).append((issue[0], issue[1], item))
        rows = []
        for stay, found in issues.items():
            found.sort(key=lambda entry: order[entry[0]])
            sev, why = found[0][0], found[0][1]
            late = [entry[2]['unit'].name for entry in found if entry[2]['status'] == 'dirty']
            assign = len([entry for entry in found if entry[2]['status'] == 'assign'])
            parts = [_("%(units)s not ready", units=', '.join(late))] if late else []
            if assign:
                parts.append(_("1\N{NO-BREAK SPACE}unit to assign") if assign == 1 else
                             _("%(count)s\N{NO-BREAK SPACE}units to assign", count=assign))
            guest = stay.partner_id
            vip = guest.tk_vip_level_id
            due_h = found[0][2]['due']
            rows.append(ctx.row(
                sev, 'arrivals', f"{guest.name} · {vip.name}" if vip else guest.name, sub=' · '.join(parts),
                clock=self._tk_cr_fd_clock(ctx, due_h, now_h),
                impact=f"{self._tk_cr_fd_nights(stay.nights)} · {ctx.money(stay.amount_total)}",
                why=why, open=ctx.record(stay), sort=round((due_h - now_h) * 60, 1), ref=stay.name,
                topic='arrival_ready'))
        return rows

    @api.model
    def _tk_cr_fd_request_rows(self, prop, ctx):
        """Open requests past their promised time (act now) or due within 15 minutes (watch)."""
        _ = self.env._
        if not ctx.can_read('tk.resort.guest.request'):
            return []
        Request = self.env['tk.resort.guest.request']
        requests = Request.search([('property_id', '=', prop.id), ('state', 'in', ('new', 'in_progress')),
                                   ('deadline', '<', ctx.now + timedelta(minutes=REQUEST_SOON_MINUTES))],
                                  order='deadline, id', limit=ROW_LIMIT)
        teams = dict(Request._fields['team']._description_selection(self.env))
        rows = []
        for request in requests:
            left = (request.deadline - ctx.now).total_seconds() / 60
            asked = ctx.local(request.create_date)
            where = request.unit_id.name or request.reservation_id.name
            clock = _("late by %(time)s", time=self._tk_cr_fd_span(-left)) if left < 0 else \
                _("due in %(time)s", time=self._tk_cr_fd_span(left))
            asked_at = asked.strftime('%H:%M') if asked.date() == ctx.local_now.date() else \
                f"{ctx.date_label(asked.date(), 'd MMM')} {asked.strftime('%H:%M')}"
            rows.append(ctx.row(
                'bad' if left < 0 else 'warn', 'guests', f"{request.type_id.name} · {where}",
                sub=_("Asked %(time)s by %(guest)s", time=asked_at, guest=request.partner_id.name),
                clock=clock, impact=request.vip_level_id.name or '',
                why=_("%(team)s promise %(time)s", team=teams.get(request.team, request.team),
                      time=self._tk_cr_fd_span(request.type_id.response_minutes or 30)),
                open=ctx.record(request), sort=round(left, 1), ref=request.name))
        return rows

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_front_desk(self, prop, ctx):
        return {
            'tiles': self._tk_cr_fd_tiles(prop, ctx),
            'ready': self._tk_cr_fd_ready(prop, ctx),
            'sla': self._tk_cr_fd_sla(prop, ctx),
            'asks': self._tk_cr_fd_asks(prop, ctx),
        }

    @api.model
    def _tk_cr_fd_tiles(self, prop, ctx):
        _ = self.env._
        arrivals = self._tk_cr_fd_arrivals(prop, ctx)
        tiles = []
        # rooms ready when due: opens the arrivals it counts (a unit given), their room ready or not
        share = arrivals['share']
        tile = {'key': 'ready', 'label': _("Rooms ready when due"), 'book': 'ready', 'chip': False, 'open': False}
        if not arrivals['items']:
            tile.update(value='—', state='none', series=[], sub=_("No arrivals today."))
        else:
            if arrivals['measured']:
                stays = self.env['tk.resort.reservation'].browse(
                    dict.fromkeys(item['stay'].id for item in arrivals['measured']))
                tile['open'] = ctx.records(stays, _("Arrivals today and their rooms"), xmlid=STAYS)
            if not arrivals['assign']:
                sub = _("%(count)s arrivals today · every unit assigned", count=arrivals['stays'])
            elif arrivals['assign'] == 1:
                sub = _("%(count)s arrivals today · 1 unit still to assign", count=arrivals['stays'])
            else:
                sub = _("%(count)s arrivals today · %(assign)s units still to assign", count=arrivals['stays'],
                        assign=arrivals['assign'])
            state = ctx.state('ready', share) if share is not None else 'none'
            tile.update(value=ctx.pct(share) if share is not None else '—', sub=sub, state=state,
                        chip=self._tk_cr_fd_chip(ctx, state),
                        series=self._tk_cr_fd_ready_chart(prop, ctx)['ready'] if arrivals['measured'] else [])
        tiles.append(tile)
        # online check-in
        online, signed_online, kiosk, total, series = self._tk_cr_fd_online(prop, ctx)
        tile = {'key': 'online', 'label': _("Online check-in done"), 'book': 'online', 'series': series,
                'chip': False, 'open': False}
        if online is None:
            tile.update(value='—', state='none', sub=_("Arrivals of the last 30 days show here."))
        else:
            state = ctx.state('online', online)
            tile.update(value=ctx.pct(online), state=state, chip=self._tk_cr_fd_chip(ctx, state),
                        sub=_("%(online)s online, %(kiosk)s at the kiosk, of %(total)s arrivals in 30 days",
                              online=signed_online, kiosk=kiosk, total=total))
            if signed_online and ctx.can_read('tk.resort.registration'):
                cards = self.env['tk.resort.registration'].search([
                    ('is_complete', '=', True), ('signed_via', '=', 'online'),
                    ('reservation_id', 'any', self._tk_cr_fd_online_window(prop, ctx))])
                tile['open'] = ctx.records(cards, _("Registration cards signed online, the last 30 days")) \
                    if cards else False
        tiles.append(tile)
        # owed by today's departures
        tiles.append(self._tk_cr_fd_owed_tile(prop, ctx))
        # requests answered late
        teams, daily = self._tk_cr_fd_requests(prop, ctx)
        tile = {'key': 'sla', 'label': _("Requests answered late"), 'book': 'sla', 'chip': False, 'open': False}
        if not teams:
            tile.update(value='—', state='none', series=[],
                        sub=_("Requests due in the last 7 days show here, each team against its promise."))
        else:
            worst = teams[0]
            tile.update(value=ctx.pct(worst['share']), state=ctx.state('sla', worst['share']),
                        chip=ctx.chip(ctx.state('sla', worst['share']), worst['label']),
                        series=daily.get(worst['team'], []), open=self._tk_cr_fd_late_open(ctx, worst),
                        sub=_("the slowest team this week, against its promise"))
        tiles.append(tile)
        return tiles

    @api.model
    def _tk_cr_fd_owed_tile(self, prop, ctx):
        """What the stays due to leave today (or before) and still in house owe: the balance of their folios,
        which the tile opens."""
        _ = self.env._
        tile = {'key': 'departures_owed', 'label': _("Owed by today's departures"), 'book': 'departures_owed',
                'series': [], 'chip': False, 'open': False}
        Reservation = self.env['tk.resort.reservation']
        leaving = Reservation.search_fetch([('property_id', '=', prop.id), ('state', '=', 'checked_in'),
                                            ('date_to', '<=', ctx.day)], ['id'])
        gone = Reservation.search_count([('property_id', '=', prop.id), ('state', '=', 'checked_out'),
                                         ('date_to', '=', ctx.day)])
        if not leaving and not gone:
            return dict(tile, value='—', state='none', sub=_("No departures today."))
        sub = _("%(left)s of %(total)s still to check out", left=len(leaving), total=len(leaving) + gone)
        if not ctx.can_read('tk.resort.folio'):
            return dict(tile, value='—', state='none', sub=sub)
        folios = self.env['tk.resort.folio'].search_fetch([('reservation_id', 'in', leaving.ids)], ['balance']) \
            if leaving else self.env['tk.resort.folio']
        owed = sum(folios.mapped('balance'))
        state = ctx.state('balance_out', owed)
        return dict(tile, value=ctx.money(owed), state=state, chip=self._tk_cr_fd_chip(ctx, state), sub=sub,
                    number=owed,
                    open=ctx.records(folios, _("Folios of today's departures"), xmlid=FOLIOS) if folios else False)

    @api.model
    def _tk_cr_fd_ready(self, prop, ctx):
        arrivals = self._tk_cr_fd_arrivals(prop, ctx)
        if not arrivals['measured']:
            empty = self.env._("Every arrival of today is still to get a unit: assign them to see when their rooms "
                               "are ready.") if arrivals['items'] else \
                self.env._("No arrivals today: on a day guests are due, each shows here against its room.")
            return {'empty': empty}
        return dict(self._tk_cr_fd_ready_chart(prop, ctx), empty=False)

    @api.model
    def _tk_cr_fd_sla(self, prop, ctx):
        _ = self.env._
        teams, _daily = self._tk_cr_fd_requests(prop, ctx)
        if not teams:
            return {'empty': _("No request fell due in the last 7 days: each team shows here against its promise "
                               "once guests ask.")}
        scale = max(30.0, math.ceil(max(row['share'] for row in teams) / 10.0) * 10.0)
        warn = ctx.thresholds['sla']['warn']
        rows = []
        for row in teams:
            state = ctx.state('sla', row['share'])
            meta = _("median %(median)s · promise %(promise)s", median=self._tk_cr_fd_span(row['median']),
                     promise=self._tk_cr_fd_span(row['promise'])) if row['median'] is not None else \
                _("none done yet · promise %(promise)s", promise=self._tk_cr_fd_span(row['promise']))
            rows.append({
                'name': row['label'], 'meta': meta,
                'chip': ctx.chip(state, _("%(share)s late", share=ctx.pct(row['share']))),
                'bar': round(100.0 * row['share'] / scale, 1), 'state': state, 'tick': round(100.0 * warn / scale, 1),
                'ariaLabel': _("%(team)s: %(late)s of %(due)s requests late", team=row['label'], late=row['late'],
                               due=row['due']),
                'open': self._tk_cr_fd_late_open(ctx, row),
            })
        worst = teams[0]
        if not worst['late']:
            insight = ctx.insight('good', _("Every request of the last 7 days was answered within its promise."))
        elif worst['median'] is not None:
            insight = ctx.insight(ctx.state('sla', worst['share']), _(
                "**%(team)s** answered %(share)s of requests late this week (median %(median)s against a %(promise)s "
                "promise).", team=worst['label'], share=ctx.pct(worst['share']),
                median=self._tk_cr_fd_span(worst['median']), promise=self._tk_cr_fd_span(worst['promise'])))
        else:
            insight = ctx.insight(ctx.state('sla', worst['share']), _(
                "**%(team)s** has %(late)s of %(due)s requests of this week past their promise, none done yet.",
                team=worst['label'], late=worst['late'], due=worst['due']))
        return {'empty': False, 'rows': rows, 'insight': insight}

    @api.model
    def _tk_cr_fd_asks(self, prop, ctx):
        _ = self.env._
        if not ctx.can_read('tk.resort.guest.request'):
            return {'empty': _("Guest requests are not shown to your role.")}
        Request = self.env['tk.resort.guest.request']
        base = [('property_id', '=', prop.id), ('state', '!=', 'cancelled')]
        start = ctx.day_end - timedelta(days=ASKS_DAYS)
        now = Request._read_group(base + [('create_date', '>=', start), ('create_date', '<', ctx.day_end)],
                                  ['type_id'], ['__count', 'id:array_agg'])
        if not now:
            return {'empty': _("What guests ask for shows here after their first requests.")}
        before = dict(Request._read_group(
            base + [('create_date', '>=', start - timedelta(days=ASKS_DAYS)), ('create_date', '<', start)],
            ['type_id'], ['__count']))
        total, total_before = sum(row[1] for row in now), sum(before.values())
        now.sort(key=lambda row: (-row[1], row[0].sequence, row[0].id))
        top_share = 100.0 * now[0][1] / total
        rows = []
        for request_type, count, request_ids in now[:5]:
            share = 100.0 * count / total
            share_before = 100.0 * before.get(request_type, 0) / total_before if total_before else None
            label = _("%(kind)s: %(share)s of requests, %(before)s the 30 days before", kind=request_type.name,
                      share=ctx.pct(share), before=ctx.pct(share_before)) if share_before is not None else \
                _("%(kind)s: %(share)s of requests", kind=request_type.name, share=ctx.pct(share))
            rows.append({
                'name': request_type.name, 'meta': ctx.pct(share), 'strong': True,
                'bar': round(100.0 * share / top_share, 1),
                'color': 'lilac', 'ariaLabel': label,
                'tick': min(round(100.0 * share_before / top_share, 1), 100.0) if share_before is not None else None,
                'open': ctx.records(Request.browse(sorted(request_ids)),
                                    _("Requests of the last 30 days: %(kind)s", kind=request_type.name),
                                    xmlid=REQUESTS),
            })
        first = now[0][0]
        first_before = 100.0 * before.get(first, 0) / total_before if total_before else None
        text = _("**%(kind)s** is %(share)s of all requests (%(before)s the 30 days before): put it in the rooms "
                 "before guests ask.", kind=first.name, share=ctx.pct(top_share), before=ctx.pct(first_before)) \
            if first_before is not None else \
            _("**%(kind)s** is %(share)s of all requests: put it in the rooms before guests ask.", kind=first.name,
              share=ctx.pct(top_share))
        return {'empty': False, 'rows': rows, 'total': total, 'insight': ctx.insight('note', text),
                'baseline': bool(total_before)}
