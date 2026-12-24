# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Overview: the property right now (photo card), four tiles (occupancy tonight, RevPAR and
TRevPAR month to date, pace of the next 30 nights), tonight's gauge, 60 nights of occupancy, the month's revenue
by source, the guest to welcome, everyday actions and who is on shift. The health card and "Needs attention" are
the frame's (gathered from the branches).

Written as a branch file is: `_tk_cr_<key>` for the figures, `_tk_cr_book_<key>` for how they are made,
`_tk_cr_actions_<key>` for the buttons. The Overview is not in the branch list (it is always there)."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, models
from odoo.tools import SQL

from odoo.addons.tk_resort.models.insight.tk_resort_control_room import STAYS
from odoo.addons.tk_resort.models.insight.tk_resort_forecast import _nearest_lead

PAST = 30
AHEAD = 30
SOLD_STATES = ('confirmed', 'checked_in', 'checked_out')


class TkResortControlRoomOverview(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    # ------------------------------------------------------------------ the head's buttons and the book

    @api.model
    def _tk_cr_actions_overview(self):
        _ = self.env._
        return [
            {'label': _("New booking"), 'icon': 'plus', 'xmlid': 'tk_resort.tk_resort_booking_wizard_action',
             'primary': True},
            {'label': _("Tape chart"), 'icon': 'calendar', 'xmlid': 'tk_resort.tk_resort_tape_chart_action'},
            {'label': _("Run the night audit"), 'icon': 'moon',
             'xmlid': 'tk_resort.tk_resort_night_audit_wizard_action'},
            {'label': _("Resort map"), 'icon': 'map', 'xmlid': 'tk_resort.tk_resort_resort_map_action'},
        ]

    @api.model
    def _tk_cr_book_overview(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('health', _("Resort health"),
                  _("mean of every branch signal you see: on track 100, watch 60, act now 20"),
                  _("the signals of each branch, each against the map of limits"), 'health', _("The branch")),
            entry('occupancy', _("Occupancy tonight"),
                  _("units sold tonight / units for sale tonight; last year: the same weekday 364 days before"),
                  _("Reserved nights on the business date (confirmed, in house or checked out) · the property's "
                    "units, a villa's keys left out, less those out of order · last year: the nightly snapshot of "
                    "that night"),
                  'occupancy', _("The stays of the night")),
            entry('revpar', _("RevPAR, month to date"),
                  _("room revenue / units for sale, over the nights closed this month (the 1st to yesterday); "
                    "against the same nights of last month"),
                  _("Folio postings for accommodation, by the night they charge; a corrected posting and its "
                    "correction left out · units for sale each night, as above"),
                  'revpar_var', _("The folios of these postings")),
            entry('trevpar', _("TRevPAR and revenue by source"),
                  _("all folio revenue but the tourist tax / units for sale, over the nights closed this month; "
                    "spa and activities are the extras their bookings posted"),
                  _("Folio postings by kind: accommodation and packages by the night they charge, outlets, extras "
                    "and fees by the day they were posted · the extras posted by spa and activity bookings"),
                  'revpar_var', _("The folios of these postings")),
            entry('pace', _("Pace, the next 30 nights"),
                  _("units on the books now / units for sale, against what was on the books for the same weekdays "
                    "a year before, as many days ahead (the nearest snapshot lead)"),
                  _("Reserved nights now · the nightly snapshots of a year before, taken 0, 1, 2, 3, 5, 7, 10, 14, "
                    "21, 30… days ahead"),
                  'pace', _("The stays of the next 30 nights")),
            entry('nights', _("Occupancy, 30 nights back and 30 ahead"),
                  _("past nights: sold / for sale as it happened; ahead: on the books now and the forecast; last "
                    "year: the same weekday 364 days before"),
                  _("The nightly snapshots (past nights; else the reserved nights) · the forecast of the whole "
                    "property · reserved nights on the books"),
                  'occupancy', _("The stays of the night clicked")),
            entry('tonight', _("Tonight"),
                  _("units sold / for sale by unit type; ADR: room revenue booked tonight / units sold; picked up: "
                    "sold now − sold at yesterday's snapshot"),
                  _("Reserved nights tonight, their price without services · the forecast · yesterday's nightly "
                    "snapshot"),
                  'occupancy', _("The stays of the night, or of the unit type clicked")),
            entry('mix', _("Where this month's money comes from"),
                  _("folio revenue by source over the nights closed this month; the share beyond the room against "
                    "the same nights of last month"),
                  _("Folio postings by kind (accommodation and packages by the night they charge, the rest by the "
                    "day they were posted), the tourist tax left out, a corrected posting and its correction left "
                    "out"),
                  None, _("The folios of the kind clicked")),
            entry('queue', _("Needs attention"),
                  _("a row only when a rule of a branch fires: late, at risk or wrong; act now, watch, good to know"),
                  _("Each rule reads the records it watches; the row opens the record"), None,
                  _("The record of the row")),
            entry('spotlight', _("Spotlight"),
                  _("today's arrivals not in yet: a VIP first, then a returning guest, then the biggest stay"),
                  _("Today's reservations, their state and value · the guest's VIP level and earlier stays · the "
                    "unit type's picture"),
                  None, _("The reservation")),
            entry('shift', _("On shift today"),
                  _("who has work today and how much: rooms to clean, treatments, open repairs"),
                  _("Housekeeping tasks of the business date and who does them · spa bookings and their therapist · "
                    "open repair requests and who handles them"),
                  None, _("Their list")),
        ]

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_overview(self, prop, ctx):
        return {
            'photo': self._tk_cr_ov_photo(prop, ctx),
            'tiles': self._tk_cr_ov_tiles(prop, ctx),
            'tonight': self._tk_cr_ov_tonight(prop, ctx),
            'nights': self._tk_cr_ov_nights(prop, ctx),
            'mix': self._tk_cr_ov_mix(prop, ctx) if ctx.can_read('tk.resort.folio.line') else False,
            'spotlight': self._tk_cr_ov_spotlight(prop, ctx),
            'quick': self._tk_cr_ov_quick(prop, ctx),
            'shift': self._tk_cr_ov_shift(prop, ctx),
        }

    @api.model
    def _tk_cr_ov_photo(self, prop, ctx):
        _ = self.env._
        Reservation = self.env['tk.resort.reservation']
        base = [('property_id', '=', prop.id)]
        arrivals = dict(Reservation._read_group(
            base + [('date_from', '=', ctx.day), ('state', 'in', ('confirmed', 'checked_in'))], ['state'], ['__count']))
        departures = dict(Reservation._read_group(
            base + [('date_to', '=', ctx.day), ('state', 'in', ('checked_in',))], ['state'], ['__count']))
        adults, children = Reservation._read_group(base + [('state', '=', 'checked_in')], [],
                                                   ['adults:sum', 'children:sum'])[0]
        arriving = sum(arrivals.values())
        leaving = sum(departures.values())
        stays = Reservation.search(base + [('state', 'in', ('confirmed', 'checked_in', 'checked_out')), '|', '|',
                                           ('date_from', '=', ctx.day), ('date_to', '=', ctx.day),
                                           ('state', '=', 'checked_in')])
        coming = stays.filtered(lambda stay: stay.date_from == ctx.day and stay.state in ('confirmed', 'checked_in'))
        going = stays.filtered(lambda stay: stay.date_to == ctx.day and stay.state in ('checked_in',))
        here = stays.filtered(lambda stay: stay.state == 'checked_in')
        return {
            'stats': [
                {'value': ctx.number(arriving),
                 'label': _("arrivals · %(done)s in", done=arrivals.get('checked_in', 0)),
                 'open': ctx.records(coming, _("Arrivals today"), xmlid=STAYS)},
                {'value': ctx.number(leaving),
                 'label': _("departures · %(left)s to go", left=departures.get('checked_in', 0)),
                 'open': ctx.records(going, _("Departures today"), xmlid=STAYS)},
                {'value': ctx.number((adults or 0) + (children or 0)), 'label': _("guests in house"),
                 'open': ctx.records(here, _("Stays in house"), xmlid=STAYS)},
            ],
            'sellable': _("%(sellable)s of %(units)s units for sale", sellable=ctx.sellable, units=ctx.units_total),
        }

    # ------------------------------------------------------------------ the four tiles

    @api.model
    def _tk_cr_ov_tiles(self, prop, ctx):
        tiles = [self._tk_cr_ov_occupancy_tile(prop, ctx)]
        if ctx.can_read('tk.resort.folio.line'):
            tiles += self._tk_cr_ov_revpar_tiles(prop, ctx)
        tiles.append(self._tk_cr_ov_pace_tile(prop, ctx))
        return tiles

    @api.model
    def _tk_cr_forecast(self, prop, dates):
        """{date: forecast occupancy % of the whole property} where a forecast exists."""
        rows = self.env['tk.resort.forecast'].search_fetch(
            [('property_id', '=', prop.id), ('unit_type_id', '=', False), ('date', 'in', list(dates))],
            ['date', 'occupancy'])
        return {row.date: row.occupancy for row in rows}

    @api.model
    def _tk_cr_ov_occupancy_tile(self, prop, ctx):
        _ = self.env._
        tile = {'key': 'occupancy', 'tone': 'lav', 'icon': 'bed', 'label': _("Occupancy tonight")}
        occupancy = ctx.occupancy([ctx.day])[ctx.day]
        if occupancy is None:
            return dict(tile, value='—', sub=_("No unit is for sale tonight."), chip=False)
        sold = ctx.sold([ctx.day])[ctx.day]
        forecast = self._tk_cr_forecast(prop, [ctx.day]).get(ctx.day)
        last_year = ctx.last_year([ctx.day])[ctx.day]
        sub = _("%(sold)s of %(sellable)s units · forecast %(forecast)s", sold=sold, sellable=ctx.sellable,
                forecast=ctx.pct(forecast)) if forecast is not None else \
            _("%(sold)s of %(sellable)s units sold", sold=sold, sellable=ctx.sellable)
        if last_year is None:
            chip = ctx.chip('note', _("no last year yet"))
        else:
            diff = round(occupancy) - round(last_year)
            chip = ctx.chip('good' if diff >= 0 else 'warn', _("%(points)s vs last year", points=ctx.points(diff)))
        return dict(tile, value=ctx.pct(occupancy), sub=sub, chip=chip, number=round(occupancy, 1),
                    open=ctx.stays_on([ctx.day], _("Stays tonight")))

    @api.model
    def _tk_cr_revenue_domain(self, prop, date_from, date_to):
        """The folio postings counted as the revenue of the days from `date_from` to before `date_to` (see
        `_tk_cr_revenue_by_source`)."""
        return [('property_id', '=', prop.id), ('source', '!=', 'tourist_tax'), ('is_corrected', '=', False),
                '|', ('source', '!=', 'adjustment'), ('corrected_id', '=', False),
                '|', '&', ('source', 'in', ('room', 'package')),
                '&', ('night_date', '>=', date_from), ('night_date', '<', date_to),
                '&', ('source', 'not in', ('room', 'package')),
                '&', ('date', '>=', date_from), ('date', '<', date_to)]

    @api.model
    def _tk_cr_revenue_by_source(self, prop, date_from, date_to):
        """{source: revenue} of the folio postings of the days from `date_from` to before `date_to`: accommodation
        and package by the night they charge, the rest by the business date they were posted. The tourist tax is
        left out, a corrected posting and its correction both left out. Plus 'spa' and 'activity': the extras
        their bookings posted."""
        if date_from >= date_to:
            return {}
        domain = self._tk_cr_revenue_domain(prop, date_from, date_to)
        revenue = {source: amount for source, amount in self.env['tk.resort.folio.line']._read_group(
            domain, ['source'], ['price_subtotal:sum'])}
        if revenue.get('extra'):
            for key, table in (('spa', 'tk_resort_spa_booking'), ('activity', 'tk_resort_activity_booking')):
                self.env.flush_all()
                self.env.cr.execute(SQL(
                    """SELECT coalesce(sum(line.price_subtotal), 0) FROM tk_resort_folio_line line
                        WHERE line.property_id = %s AND line.date >= %s AND line.date < %s
                          AND line.source = 'extra' AND NOT coalesce(line.is_corrected, false)
                          AND line.id IN (SELECT folio_line_id FROM %s WHERE folio_line_id IS NOT NULL)""",
                    prop.id, date_from, date_to, SQL.identifier(table)))
                revenue[key] = self.env.cr.fetchone()[0] or 0.0
                revenue['extra'] -= revenue[key]
        return revenue

    @api.model
    def _tk_cr_booking_postings(self, prop, date_from, date_to):
        """{'spa': [posting ids], 'activity': [posting ids]}: the extras spa and activity bookings posted from
        `date_from` to before `date_to` (as `_tk_cr_revenue_by_source` counts them)."""
        found = {}
        for key, model in (('spa', 'tk.resort.spa.booking'), ('activity', 'tk.resort.activity.booking')):
            lines = self.env[model].sudo().search_fetch([
                ('folio_line_id.property_id', '=', prop.id), ('folio_line_id.source', '=', 'extra'),
                ('folio_line_id.is_corrected', '=', False), ('folio_line_id.date', '>=', date_from),
                ('folio_line_id.date', '<', date_to)], ['folio_line_id']).folio_line_id
            found[key] = lines.ids
        return found

    @api.model
    def _tk_cr_ov_revpar_tiles(self, prop, ctx):
        _ = self.env._
        revpar = {'key': 'revpar', 'tone': 'peri', 'icon': 'chart', 'label': _("RevPAR · month")}
        trevpar = {'key': 'trevpar', 'tone': 'mint', 'icon': 'money', 'label': _("TRevPAR · month")}
        if not ctx.month_nights:
            empty = _("The month's first night closes with tonight's audit.")
            return [dict(revpar, value='—', sub=empty, chip=False), dict(trevpar, value='—', sub=empty, chip=False)]
        now = self._tk_cr_revenue_by_source(prop, ctx.month_start, ctx.day)
        before = self._tk_cr_revenue_by_source(prop, ctx.last_month_start, ctx.last_month_end)
        nights = sum(ctx.capacity(ctx.dates(ctx.month_start, ctx.month_nights)).values())
        nights_before = sum(ctx.capacity(ctx.dates(
            ctx.last_month_start, (ctx.last_month_end - ctx.last_month_start).days)).values())
        rooms, total = now.get('room', 0.0), sum(now.values())
        rooms_before, total_before = before.get('room', 0.0), sum(before.values())
        value = rooms / nights if nights else 0.0
        value_t = total / nights if nights else 0.0
        before_value = rooms_before / nights_before if nights_before and rooms_before else None
        before_t = total_before / nights_before if nights_before and total_before else None

        def chip(current, previous):
            if previous is None:
                return ctx.chip('note', _("no postings last month"))
            change = 100.0 * (current / previous - 1) if previous else 0.0
            arrow = '↗' if change >= 0 else '↘'
            return ctx.chip(ctx.state('revpar_var', change), f"{arrow} {ctx.signed(change, 1)}%")

        if before_value is not None:
            sub = _("room revenue per unit for sale · %(last)s last month", last=ctx.money(before_value))
        else:
            sub = _("room revenue per unit for sale, %(nights)s nights closed", nights=ctx.month_nights)
        month = self._tk_cr_revenue_domain(prop, ctx.month_start, ctx.day)
        revpar.update(value=ctx.money(value), chip=chip(value, before_value), number=value, sub=sub,
                      open=ctx.folios_with(month + [('source', '=', 'room')], _("Room revenue this month")) if rooms
                      else False)
        trevpar.update(open=ctx.folios_with(month, _("Revenue this month")) if total else False)
        trevpar.update(
            value=ctx.money(value_t), chip=chip(value_t, before_t), number=value_t,
            sub=_("%(rooms)s rooms + %(beyond)s beyond the room", rooms=ctx.money(value),
                  beyond=ctx.money(value_t - value)))
        return [revpar, trevpar]

    @api.model
    def _tk_cr_pace(self, prop, ctx):
        """(on the books now %, last year at the same lead % or None, first date last year's pace exists or None)
        for the next 30 nights."""
        dates = ctx.dates(ctx.day, AHEAD)
        capacity = sum(ctx.capacity(dates).values())
        sold = sum(ctx.sold(dates).values())
        now = 100.0 * sold / capacity if capacity else None
        Snapshot = self.env['tk.resort.kpi.snapshot'].sudo()
        wanted = {day - timedelta(days=364): _nearest_lead((day - ctx.day).days) for day in dates}
        groups = Snapshot._read_group(
            [('property_id', '=', prop.id), ('stay_date', 'in', list(wanted)),
             ('lead', 'in', list(set(wanted.values())))],
            ['stay_date:day', 'lead'], ['sold:sum', 'capacity:sum'])
        then_sold = then_capacity = matched = 0
        for stay_date, lead, sold_then, capacity_then in groups:
            if wanted.get(stay_date) == lead:
                then_sold += sold_then
                then_capacity += capacity_then
                matched += 1
        last_year = 100.0 * then_sold / then_capacity if then_capacity and matched >= AHEAD // 2 else None
        first = False
        if last_year is None:
            oldest = Snapshot.search_fetch([('property_id', '=', prop.id)], ['captured_on'], order='captured_on',
                                           limit=1)
            first = oldest.captured_on + timedelta(days=364) if oldest else False
        return now, last_year, first

    @api.model
    def _tk_cr_ov_pace_tile(self, prop, ctx):
        _ = self.env._
        tile = {'key': 'pace', 'tone': 'peach', 'icon': 'trend', 'label': _("Pace · next 30 nights")}
        now, last_year, first = self._tk_cr_pace(prop, ctx)
        if now is None:
            return dict(tile, value='—', sub=_("No unit is for sale in the next 30 nights."), chip=False)
        tile['open'] = ctx.stays_on(ctx.dates(ctx.day, AHEAD), _("On the books, the next 30 nights"))
        if last_year is None:
            sub = _("on the books · last year's pace from %(date)s, a year after the first snapshot",
                    date=ctx.date_label(first, 'd MMM y')) if first else \
                _("on the books · last year's pace starts a year after the first nightly snapshot")
            return dict(tile, value=ctx.pct(now), sub=sub, chip=ctx.chip('note', _("no last year yet")),
                        number=round(now, 1))
        gap = round(now) - round(last_year)
        return dict(tile, value=ctx.pct(now), number=round(now, 1),
                    sub=_("on the books · last year at this point %(then)s", then=ctx.pct(last_year)),
                    chip=ctx.chip(ctx.state('pace', gap), ('↗ ' if gap >= 0 else '↘ ') + ctx.points(gap)))

    # ------------------------------------------------------------------ tonight

    @api.model
    def _tk_cr_ov_tonight(self, prop, ctx):
        _ = self.env._
        day = ctx.day
        occupancy = ctx.occupancy([day])[day]
        sold = ctx.sold([day])[day]
        Night = self.env['tk.resort.reservation.night'].sudo()
        tonight = [('property_id', '=', prop.id), ('date', '=', day), ('line_id.state', 'in', SOLD_STATES)]
        by_type, stays_by_type = {}, {}
        # Odoo 18 cannot group by a related path (line_id.unit_type_id): group by the line, add up per type
        for line, count, stay_ids in Night._read_group(
                tonight, ['line_id'], ['__count', 'reservation_id:array_agg']):
            type_id = line.unit_type_id.id
            by_type[type_id] = by_type.get(type_id, 0) + count
            stays_by_type.setdefault(type_id, set()).update(stay_ids)
        down = defaultdict(int)
        for unit_type, count in self.env['tk.resort.unit.block'].sudo()._read_group(
                [('property_id', '=', prop.id), ('kind', '=', 'out_of_order'), ('state', '!=', 'cancelled'),
                 ('unit_id.parent_id', '=', False), ('date_from', '<=', day), ('date_to', '>', day)],
                ['unit_type_id'], ['__count']):
            down[unit_type.id] = count
        types = []
        for unit_type in prop.unit_type_ids.sorted(lambda t: (-ctx.units_by_type.get(t.id, 0), t.sequence, t.name)):
            units = ctx.units_by_type.get(unit_type.id, 0)
            if not units:
                continue
            stays = sorted(stays_by_type.get(unit_type.id, ()))
            types.append({'id': unit_type.id, 'name': unit_type.name, 'sold': by_type.get(unit_type.id, 0),
                          'sellable': max(units - down[unit_type.id], 0), 'ooo': down[unit_type.id],
                          'open': {'model': 'tk.resort.reservation', 'ids': stays, 'xmlid': STAYS,
                                   'name': _("%(type)s tonight", type=unit_type.name)} if stays else False})
        amount, services = Night._read_group(tonight, [], ['amount:sum', 'services_amount:sum'])[0]
        minis = []
        stays_tonight = ctx.stays_on([day], _("Stays tonight"))
        if sold:
            minis.append({'value': ctx.money(((amount or 0.0) - (services or 0.0)) / sold), 'label': _("ADR tonight"),
                          'open': stays_tonight})
        before = self.env['tk.resort.kpi.snapshot'].sudo()._read_group(
            [('property_id', '=', prop.id), ('stay_date', '=', day), ('lead', '=', 1)], [], ['sold:sum', '__count'])
        sold_before, found = before[0] if before else (0, 0)
        if found:
            minis.append({'value': ctx.signed(sold - (sold_before or 0)), 'label': _("picked up since yesterday"),
                          'open': ctx.stays_on([day], _("Booked for tonight since yesterday"), domain=[
                              ('reservation_id.create_date', '>=', ctx.utc(day - timedelta(days=1)))])})
        tomorrow = ctx.occupancy([ctx.tomorrow])[ctx.tomorrow]
        if tomorrow is not None:
            minis.append({'value': ctx.pct(tomorrow), 'label': _("on the books tomorrow"),
                          'open': ctx.stays_on([ctx.tomorrow], _("Stays tomorrow night"))})
        forecast = self._tk_cr_forecast(prop, [day]).get(day)
        last_year = ctx.last_year([day])[day]
        result = {
            'value': round(occupancy, 1) if occupancy is not None else None,
            'text': ctx.pct(occupancy) if occupancy is not None else '—',
            'sold': sold, 'sellable': ctx.sellable,
            'caption': _("%(sold)s of %(sellable)s units sold", sold=sold, sellable=ctx.sellable),
            'forecast': round(forecast, 1) if forecast is not None else None,
            'forecast_text': _("Forecast %(value)s", value=ctx.pct(forecast)) if forecast is not None else '',
            'last_year': round(last_year, 1) if last_year is not None else None,
            'last_year_text': _("Last year %(value)s", value=ctx.pct(last_year)) if last_year is not None else '',
            'state': ctx.state('occupancy', occupancy) if occupancy is not None else 'none',
            'types': types, 'minis': minis, 'ooo': sum(down.values()), 'open': stays_tonight,
        }
        return result

    # ------------------------------------------------------------------ 60 nights

    @api.model
    def _tk_cr_ov_nights(self, prop, ctx):
        _ = self.env._
        past = ctx.dates(ctx.day - timedelta(days=PAST), PAST)
        ahead = ctx.dates(ctx.day, AHEAD)
        history = ctx.history(past)
        books = ctx.occupancy(ahead)
        forecast = self._tk_cr_forecast(prop, ahead)
        last_year = ctx.last_year(past + ahead)

        def rounded(value):
            return round(value, 1) if value is not None else None

        opens = ctx.stays_by_night(past + ahead, lambda day: _("Stays on %(night)s", night=ctx.date_label(day)))
        series = {
            'labels': [str(day) for day in past + ahead],
            'opens': [opens[day] for day in past + ahead],
            'today': PAST,
            'actual': [rounded(history[day]) for day in past] + [None] * AHEAD,
            'books': [None] * PAST + [rounded(books[day]) for day in ahead],
            'forecast': [None] * PAST + [rounded(forecast.get(day)) for day in ahead],
            'last_year': [rounded(last_year[day]) for day in past + ahead],
        }
        known = [day for day in past if history[day] is not None]
        if not known and not any(books[day] for day in ahead):
            return dict(series, empty=_("Occupancy shows here once nights are sold."), insight=False)
        sentences = []
        state = 'note'
        if known:
            mean = sum(history[day] for day in known) / len(known)
            compared = [day for day in known if last_year[day] is not None]
            if compared:
                mean_then = sum(last_year[day] for day in compared) / len(compared)
                mean_now = sum(history[day] for day in compared) / len(compared)
                gap = round(mean_now) - round(mean_then)
                state = 'good' if gap >= 0 else 'warn'
                sentences.append(_("The last 30 nights ran at **%(mean)s**, %(gap)s on last year.",
                                   mean=ctx.pct(mean), gap=ctx.points(gap)))
            else:
                sentences.append(_("The last 30 nights ran at **%(mean)s**; last year's line appears once a year "
                                   "of nights is recorded.", mean=ctx.pct(mean)))
        coming = [forecast[day] for day in ahead if day in forecast]
        if len(coming) >= AHEAD // 2:
            sentences.append(_("The next 30 are forecast at **%(mean)s**.", mean=ctx.pct(sum(coming) / len(coming))))
        else:
            on_books = [books[day] for day in ahead if books[day] is not None]
            if on_books:
                sentences.append(_("The next 30 have **%(mean)s** on the books; the forecast runs every night.",
                                   mean=ctx.pct(sum(on_books) / len(on_books))))
        return dict(series, empty=False, insight=ctx.insight(state, ' '.join(sentences)))

    # ------------------------------------------------------------------ the month's money

    @api.model
    def _tk_cr_ov_mix(self, prop, ctx):
        _ = self.env._
        if not ctx.month_nights:
            return {'empty': _("The month's first night closes with tonight's audit: its money shows here then."),
                    'parts': []}
        now = self._tk_cr_revenue_by_source(prop, ctx.month_start, ctx.day)
        parts = [
            ('room', _("Rooms"), 'violet', now.get('room', 0.0)),
            ('package', _("Board and packages"), 'mint', now.get('package', 0.0)),
            ('outlet', _("Outlets"), 'peri', now.get('outlet', 0.0)),
            ('spa', _("Spa"), 'pink', now.get('spa', 0.0)),
            ('activity', _("Activities"), 'amber', now.get('activity', 0.0)),
            ('extra', _("Extras and fees"), 'ly',
             now.get('extra', 0.0) + now.get('fee', 0.0) + now.get('adjustment', 0.0)),
        ]
        total = sum(part[3] for part in parts)
        if total <= 0:
            return {'empty': _("No money posted on the folios this month yet."), 'parts': []}
        beyond = total - now.get('room', 0.0)
        share = 100.0 * beyond / total
        before = self._tk_cr_revenue_by_source(prop, ctx.last_month_start, ctx.last_month_end)
        total_before = sum(before.values())
        if total_before > 0:
            share_before = 100.0 * (total_before - before.get('room', 0.0)) / total_before
            text = _("**%(share)s** of the month's money comes from beyond the room, against %(before)s over the "
                     "same nights of last month.", share=ctx.pct(share), before=ctx.pct(share_before))
            state = 'good' if round(share) >= round(share_before) else 'warn'
        else:
            text = _("**%(share)s** of the month's money comes from beyond the room; last month has no postings "
                     "to compare.", share=ctx.pct(share))
            state = 'note'
        month = self._tk_cr_revenue_domain(prop, ctx.month_start, ctx.day)
        extras = self._tk_cr_booking_postings(prop, ctx.month_start, ctx.day)
        where = {
            'room': [('source', '=', 'room')], 'package': [('source', '=', 'package')],
            'outlet': [('source', '=', 'outlet')], 'spa': [('id', 'in', extras['spa'])],
            'activity': [('id', 'in', extras['activity'])],
            'extra': [('source', 'in', ('extra', 'fee', 'adjustment')),
                      ('id', 'not in', extras['spa'] + extras['activity'])],
        }
        return {
            'empty': False, 'total': total, 'total_text': ctx.money(total),
            'parts': [{'key': key, 'label': label, 'color': color, 'value': round(value, 2),
                       'text': ctx.money(value), 'share': round(100.0 * value / total, 1),
                       'share_text': ctx.pct(100.0 * value / total),
                       'open': ctx.folios_with(month + where[key], _("%(kind)s this month", kind=label))}
                      for key, label, color, value in parts if value > 0],
            'insight': ctx.insight(state, text),
        }

    # ------------------------------------------------------------------ the guest to welcome

    @api.model
    def _tk_cr_ov_spotlight(self, prop, ctx):
        _ = self.env._
        Reservation = self.env['tk.resort.reservation']
        arrivals = Reservation.search([('property_id', '=', prop.id), ('date_from', '=', ctx.day),
                                       ('state', '=', 'confirmed')], limit=80)
        if not arrivals:
            done = Reservation.search_count([('property_id', '=', prop.id), ('date_from', '=', ctx.day),
                                             ('state', '=', 'checked_in')])
            return {'empty': _("Every guest due today is in.") if done else _("No arrivals today.")}
        partners = arrivals.partner_id
        returning = dict(Reservation._read_group(
            [('partner_id', 'in', partners.ids), ('state', '=', 'checked_out'), ('date_to', '<=', ctx.day)],
            ['partner_id'], ['__count']))

        def rank(stay):
            vip = stay.partner_id.tk_vip_level_id
            return (0 if vip else 1, -vip.sequence if vip else 0,  # the highest level first
                    0 if returning.get(stay.partner_id) else 1, -stay.amount_total, ctx.arrival_hour(stay))
        stay = arrivals.sorted(rank)[0]
        guest = stay.partner_id
        vip = guest.tk_vip_level_id
        visits = returning.get(guest, 0)
        reason = vip.name if vip else _("Returning guest, stay %(count)s", count=visits + 1) if visits else \
            _("The biggest stay arriving today")
        unit_type = stay.line_ids[:1].unit_type_id
        has_photo = unit_type and bool(unit_type.with_context(bin_size=True).image_128)
        details = [reason, stay.unit_names or unit_type.name or '', ctx.time_label(ctx.arrival_hour(stay)),
                   _("%(count)s nights", count=stay.nights) if stay.nights != 1 else _("1 night")]
        return {
            'empty': False,
            'title': _("%(guest)s arrives", guest=guest.name),
            'sub': ' · '.join(part for part in details if part),
            'initials': ''.join(part[0] for part in (guest.name or '?').split()[:2]).upper(),
            'vip': bool(vip),
            'photo': f'/web/image/tk.resort.unit.type/{unit_type.id}/image_1024' if has_photo else False,
            'open': ctx.record(stay),
            'more': len(arrivals) - 1,
        }

    # ------------------------------------------------------------------ do it now, on shift

    @api.model
    def _tk_cr_ov_quick(self, prop, ctx):
        _ = self.env._
        actions = [
            (_("New booking"), 'plus', 'tk_resort.tk_resort_booking_wizard_action'),
            (_("Tape chart"), 'calendar', 'tk_resort.tk_resort_tape_chart_action'),
            (_("Run the night audit"), 'moon', 'tk_resort.tk_resort_night_audit_wizard_action'),
            (_("Rates & Availability"), 'chart', 'tk_resort.tk_resort_rate_grid_action'),
            (_("Housekeeping board"), 'broom', 'tk_resort.tk_resort_hk_board_server_action'),
            (_("Resort map"), 'map', 'tk_resort.tk_resort_resort_map_action'),
        ]
        return [{'label': label, 'icon': icon, 'open': ctx.action(xmlid, context={'default_property_id': prop.id})}
                for label, icon, xmlid in actions if ctx.can_open(xmlid)]

    @api.model
    def _tk_cr_ov_shift(self, prop, ctx):
        _ = self.env._
        people = []
        if ctx.can_read('tk.resort.hk.task'):
            loads = defaultdict(lambda: [0, 0])
            for user, state, count in self.env['tk.resort.hk.task']._read_group(
                    [('property_id', '=', prop.id), ('date', '=', ctx.day), ('user_id', '!=', False)],
                    ['user_id', 'state'], ['__count']):
                loads[user][0] += count
                if state in ('done', 'inspected'):
                    loads[user][1] += count
            for user, (total, done) in loads.items():
                people.append({
                    'name': user.name, 'role': _("Housekeeping"), 'tone': 'lav', 'weight': total - done,
                    'load': _("%(done)s of %(total)s rooms", done=done, total=total),
                    'open': ctx.action('tk_resort.tk_resort_hk_task_action',
                                       domain=[('user_id', '=', user.id), ('date', '=', str(ctx.day))],
                                       name=_("Rooms of %(name)s", name=user.name))})
        if ctx.can_read('tk.resort.spa.booking'):
            therapists = self.env['tk.resort.spa.booking']._read_group(
                [('property_id', '=', prop.id), ('state', 'in', ('confirmed', 'done')),
                 ('start', '>=', ctx.day_start), ('start', '<', ctx.day_end)], ['therapist_id'], ['__count'])
            names = {employee.id: employee.name for employee in self.env['hr.employee.public'].browse(
                [therapist.id for therapist, _count in therapists]).exists()}
            for therapist, count in therapists:
                people.append({
                    'name': names.get(therapist.id, ''), 'role': _("Spa therapist"), 'tone': 'mint', 'weight': count,
                    'load': _("%(count)s treatments", count=count),
                    'open': ctx.action('tk_resort.tk_resort_spa_booking_action',
                                       domain=[('therapist_id', '=', therapist.id),
                                               ('start', '>=', str(ctx.day_start)), ('start', '<', str(ctx.day_end))],
                                       name=_("Treatments of %(name)s", name=names.get(therapist.id, '')))})
        if ctx.can_read('maintenance.request'):
            for user, count in self.env['maintenance.request']._read_group(
                    [('tk_property_id', '=', prop.id), ('stage_id.done', '=', False), ('user_id', '!=', False)],
                    ['user_id'], ['__count']):
                people.append({
                    'name': user.name, 'role': _("Maintenance"), 'tone': 'peach', 'weight': count,
                    'load': _("%(count)s repairs", count=count),
                    'open': ctx.action('tk_resort.tk_resort_maintenance_action',
                                       domain=[('user_id', '=', user.id), ('stage_id.done', '=', False),
                                               ('tk_property_id', '=', prop.id)],
                                       name=_("Repairs of %(name)s", name=user.name))})
        people.sort(key=lambda person: (-person['weight'], person['name']))
        for person in people:
            person['initials'] = ''.join(part[0] for part in (person['name'] or '?').split()[:2]).upper()
        rounds = 'tk_resort.tk_resort_hk_rounds_wizard_action'
        return {
            'people': people[:6], 'more': max(len(people) - 6, 0),
            'empty': _("Nobody has work given to them today: rooms, treatments and repairs assigned to someone "
                       "show here.") if not people else False,
            'rounds': ctx.action(rounds, context={'default_property_id': prop.id}) if ctx.can_open(rounds) else False,
        }