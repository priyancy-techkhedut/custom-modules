# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Revenue branch: the month's ADR, RevPAR and net ADR after commission, the pace of the next 30
nights against last year at the same lead, what each channel leaves us, how far ahead guests book and who cancels,
how good the forecast was and how many of the coming nights are priced and open; the rows needing attention (nights
far behind last year's pace, channel conflicts, nights coming with no price).

Its RevPAR and pace are the Overview's own (`_tk_cr_ov_revpar_tiles`, `_tk_cr_pace`, the pace worked out once per
call for the Overview's tile and this branch's signal), so the two screens always agree."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, fields, models

from odoo.addons.tk_resort.models.insight.tk_resort_control_room import LAST_YEAR, SOLD_STATES, STAYS
from odoo.addons.tk_resort.models.insight.tk_resort_forecast import ACCURACY_LEADS, _nearest_lead

AHEAD = 30              # pace: the next 30 nights, as the Overview's tile
COVER = 90              # rate coverage: the next 90 nights
SOON = 30               # a night with no price within this many nights is a row needing attention
CHANNEL_NIGHTS = 30     # channel mix: the last 30 nights
CANCEL_DAYS = 90        # cancellations: the bookings made in the last 90 days
SELLERS = 5             # channel mix: the biggest sellers shown
BEHIND = -10            # points behind last year's pace that flag a night
FULL = 95               # forecast occupancy above which the best rate holds
ERROR_SCALE = 20        # the forecast error bars run from 0 to 20 points
LEADS = ((0, 3), (4, 14), (15, 30), (31, 60), (61, None))
FORECASTS = 'tk_resort.tk_resort_forecast_action'      # the views a click on the forecast opens


class TkResortControlRoomRevenue(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'revenue', 'sequence': 20, 'icon': 'trend', 'label': self.env._("Revenue"),
            'sub': self.env._("Pace, channels, rates, forecast, cancellations"),
            'groups': 'tk_resort.group_tk_resort_revenue',
        }]

    @api.model
    def _tk_cr_actions_revenue(self):
        _ = self.env._
        return [
            {'label': _("Rates & Availability"), 'icon': 'chart', 'xmlid': 'tk_resort.tk_resort_rate_grid_action',
             'primary': True},
            {'label': _("Forecast"), 'icon': 'trend', 'xmlid': 'tk_resort.tk_resort_forecast_action'},
            {'label': _("Channels"), 'icon': 'calendar', 'xmlid': 'tk_resort.tk_resort_channel_action'},
            {'label': _("Rate plans"), 'icon': 'receipt', 'xmlid': 'tk_resort.tk_resort_rate_plan_action'},
        ]

    @api.model
    def _tk_cr_book_revenue(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('adr', _("ADR, month to date"),
                  _("room revenue / room nights posted, over the nights closed this month (the 1st to yesterday); "
                    "against the same nights of last month. Owner stays left out"),
                  _("Folio postings for accommodation, by the night they charge, their amount and how many; a "
                    "corrected posting and its correction left out · owner stays left out"),
                  'revpar_var', _("The folios of these postings")),
            entry('netadr', _("Net ADR and commission"),
                  _("(room revenue − commission) / room nights; commission: each stay's room postings × its "
                    "commission % (the travel agent's, else the channel's) / room revenue"),
                  _("Folio postings for accommodation, as for the ADR · each booking's commission %, from its "
                    "travel agent, else its channel"),
                  'commission', _("The folios of these postings")),
            entry('pace_ahead', _("Pace and occupancy ahead"),
                  _("each of the next 30 nights: units on the books now / units for sale, against the same weekday "
                    "a year before at the same number of days ahead (the nearest snapshot lead), and the forecast; "
                    "a night 10 points or more behind is flagged"),
                  _("Reserved nights now (confirmed, in house or checked out) · the nightly snapshots of a year "
                    "before: units sold and for sale, by night and days ahead · the forecast of the whole property"),
                  'pace', _("The stays of the night clicked")),
            entry('channels', _("What each channel leaves us"),
                  _("per seller (travel agent, else channel, else booking source), over the last 30 nights: room "
                    "nights / all room nights · ADR · ADR × (1 − commission %)"),
                  _("Reserved nights of the last 30 (confirmed, in house or checked out), their price without "
                    "services, owner stays left out · each booking's travel agent, channel, source and "
                    "commission %"),
                  'commission', _("The stays of the seller clicked")),
            entry('cancel', _("Cancellation by lead time"),
                  _("bookings made in the last 90 days (quotations left out), by days between booking and arrival: "
                    "cancelled / booked; no-shows / booked; cancellation fees / room value of the cancelled stays"),
                  _("Bookings: when they were made, their arrival, their state, their cancellation fee and room "
                    "value; owner stays left out"),
                  'cancel', _("The bookings of the lead time clicked; the row under the chart, the cancelled ones")),
            entry('forecast_err', _("Forecast error"),
                  _("mean of |units forecast − units sold| / units for sale over the last 28 nights, the forecast "
                    "made again 7, 14 and 30 days before each night with only what was known then (the backtest, "
                    "run every night)"),
                  _("The forecast made again for past nights, against the nightly snapshots of what was sold; "
                    "measured every night and kept on the property"),
                  'forecast_err', _("The forecast of the whole property, from tonight to that many days ahead")),
            entry('rate_cov', _("Nights priced and open"),
                  _("unit-type nights of the next 90 with a price on a plan for sale (a nightly rate, else the "
                    "plan's default price, within the plan's dates) and no stop-sell / unit-type nights"),
                  _("Nightly rates · the rate plans' default prices, dates and unit types · stop-sells for every "
                    "plan"),
                  'rate_cov', _("Rates & Availability, to fix the gap")),
        ]

    # ------------------------------------------------------------------ shared with the Overview

    @api.model
    def _tk_cr_pace(self, prop, ctx):
        """The Overview's pace of the next 30 nights, worked out once per call: its tile and this branch's
        signal read the same figures."""
        if 'revenue.pace' not in ctx.cache:
            ctx.cache['revenue.pace'] = super()._tk_cr_pace(prop, ctx)
        return ctx.cache['revenue.pace']

    @api.model
    def _tk_cr_revenue(self, prop, ctx):
        """The Revenue branch's figures."""
        payload = {
            'tiles': self._tk_cr_rv_tiles(prop, ctx),
            'pace': self._tk_cr_rv_pace_card(prop, ctx),
            'channels': self._tk_cr_rv_channels(prop, ctx),
            'cancel': self._tk_cr_rv_cancellations(prop, ctx),
            'trust': self._tk_cr_rv_trust(prop, ctx),
        }
        return payload

    # ------------------------------------------------------------------ the parts read on every call

    @api.model
    def _tk_cr_rv_room_domain(self, prop, date_from, date_to):
        """Room postings of the nights from `date_from` to before `date_to` (accommodation by the night it charges),
        a corrected posting left out with its correction: the room revenue of the Overview's RevPAR (its revenue
        domain, accommodation only), so a click on either opens the same folios."""
        return self._tk_cr_revenue_domain(prop, date_from, date_to) + [('source', '=', 'room')]

    @api.model
    def _tk_cr_rv_commission(self, prop, ctx):
        """(room revenue, commission) of the nights closed this month: each stay's room postings × its commission %
        (the travel agent's, else the channel's). None before the month's first night closes."""
        if 'revenue.commission' not in ctx.cache:
            result = None
            if ctx.month_nights and ctx.can_read('tk.resort.folio.line'):
                groups = self.env['tk.resort.folio.line']._read_group(
                    self._tk_cr_rv_room_domain(prop, ctx.month_start, ctx.day), ['reservation_id'],
                    ['price_subtotal:sum'])
                result = (sum(amount for _stay, amount in groups),
                          sum(amount * stay.commission_percent / 100.0 for stay, amount in groups))
            ctx.cache['revenue.commission'] = result
        return ctx.cache['revenue.commission']

    @api.model
    def _tk_cr_rv_pace_nights(self, prop, ctx):
        """The next 30 nights: [{'date', 'books', 'last_year', 'gap'}], occupancy on the books now and on the same
        weekday a year before as many days ahead (the nearest snapshot lead, as the Overview's pace), in %."""
        if 'revenue.pace_nights' not in ctx.cache:
            dates = ctx.dates(ctx.day, AHEAD)
            books = ctx.occupancy(dates)
            wanted = {day - timedelta(days=LAST_YEAR): (day, _nearest_lead((day - ctx.day).days)) for day in dates}
            groups = self.env['tk.resort.kpi.snapshot'].sudo()._read_group(
                [('property_id', '=', prop.id), ('stay_date', 'in', list(wanted)),
                 ('lead', 'in', list({lead for _day, lead in wanted.values()}))],
                ['stay_date:day', 'lead'], ['sold:sum', 'capacity:sum'])
            then = {}
            for stay_date, lead, sold, capacity in groups:
                night, want = wanted.get(stay_date, (None, None))
                if lead == want and capacity:
                    then[night] = 100.0 * sold / capacity
            nights = []
            for day in dates:
                gap = round(books[day]) - round(then[day]) if books[day] is not None and day in then else None
                nights.append({'date': day, 'books': books[day], 'last_year': then.get(day), 'gap': gap})
            ctx.cache['revenue.pace_nights'] = nights
        return ctx.cache['revenue.pace_nights']

    @api.model
    def _tk_cr_rv_coverage(self, prop, ctx):
        """The next 90 nights of each unit type with units: priced (a plan for sale has a price: its nightly rate,
        else its default price, within its dates) and open (no stop-sell). {'share' (%, or None), 'gaps':
        [{'type', 'kind' ('price' | 'stop'), 'start', 'end', 'nights'}]} by start date."""
        if 'revenue.coverage' in ctx.cache:
            return ctx.cache['revenue.coverage']
        dates = ctx.dates(ctx.day, COVER)
        end = ctx.day + timedelta(days=COVER)
        types = self.env['tk.resort.unit.type'].browse(
            [type_id for type_id, units in ctx.units_by_type.items() if units]).sorted(lambda t: (t.sequence, t.name))
        plans = self.env['tk.resort.rate.plan'].search([('property_id', '=', prop.id), ('tk_internal', '=', False)])
        bases = {plan.id: plan._tk_base_plan() for plan in plans}
        base_ids = list({base.id for base in bases.values()})
        defaults = {(price.rate_plan_id.id, price.unit_type_id.id): price.price
                    for price in self.env['tk.resort.rate.plan.price'].search_fetch(
                        [('rate_plan_id', 'in', base_ids)], ['rate_plan_id', 'unit_type_id', 'price'])}
        dated = {(plan.id, unit_type.id, day): price for plan, unit_type, day, price in
                 self.env['tk.resort.rate']._read_group(
                     [('rate_plan_id', 'in', base_ids), ('date', '>=', ctx.day), ('date', '<', end)],
                     ['rate_plan_id', 'unit_type_id', 'date:day'], ['price:max'])}
        stopped = defaultdict(set)  # unit type id (0: every type) -> nights stop-sold
        for row in self.env['tk.resort.restriction'].search_fetch(
                [('property_id', '=', prop.id), ('rate_plan_id', '=', False), ('stop_sell', '=', True),
                 ('date', '>=', ctx.day), ('date', '<', end)], ['unit_type_id', 'date']):
            stopped[row.unit_type_id.id or 0].add(row.date)
        covered = total = 0
        gaps = []
        for unit_type in types:
            sellers = [(bases[plan.id].id, plan.date_start, plan.date_end) for plan in plans
                       if not plan.unit_type_ids or unit_type in plan.unit_type_ids]
            run = None
            for day in dates:
                priced = any(
                    dated.get((base_id, unit_type.id, day), defaults.get((base_id, unit_type.id))) or 0.0
                    for base_id, start, stop in sellers if (not start or start <= day) and (not stop or day <= stop))
                kind = 'stop' if priced and (day in stopped[0] or day in stopped[unit_type.id]) else \
                    None if priced else 'price'
                total += 1
                covered += not kind
                if run and (run['kind'] != kind or run['end'] != day - timedelta(days=1)):
                    gaps.append(run)
                    run = None
                if kind and not run:
                    run = {'type': unit_type, 'kind': kind, 'start': day, 'end': day}
                elif kind:
                    run['end'] = day
            if run:
                gaps.append(run)
        for gap in gaps:
            gap['nights'] = (gap['end'] - gap['start']).days + 1
        gaps.sort(key=lambda gap: (gap['start'], gap['type'].sequence, gap['type'].name))
        ctx.cache['revenue.coverage'] = {'share': 100.0 * covered / total if total else None, 'gaps': gaps}
        return ctx.cache['revenue.coverage']

    @api.model
    def _tk_cr_rv_accuracy(self, prop, ctx):
        """{lead: error in points or None} of the forecast made 7, 14 and 30 days before, from the backtest the
        nightly forecast keeps on the property; and the business date it was measured on."""
        data = prop.tk_forecast_accuracy or {}
        errors = {}
        for lead in ACCURACY_LEADS:
            found = data.get(str(lead)) or {}
            errors[lead] = found.get('error') if found.get('nights') else None
        return errors, data.get('on')

    # ------------------------------------------------------------------ signals and rows

    @api.model
    def _tk_cr_signals_revenue(self, prop, ctx):
        _ = self.env._
        now, last_year, _first = self._tk_cr_pace(prop, ctx)
        gap = round(now) - round(last_year) if now is not None and last_year is not None else None
        money = self._tk_cr_rv_commission(prop, ctx)
        share = round(100.0 * money[1] / money[0], 1) if money and money[0] else None
        errors, _on = self._tk_cr_rv_accuracy(prop, ctx)
        error = round(errors[14], 1) if errors[14] is not None else None
        cover = self._tk_cr_rv_coverage(prop, ctx)['share']
        cover = round(cover, 1) if cover is not None else None
        return [
            ctx.signal('pace', _("Pace vs last year"), gap, ctx.points(gap) if gap is not None else '—'),
            ctx.signal('commission', _("Commission on room revenue"), share,
                       ctx.pct(share, 1) if share is not None else '—'),
            ctx.signal('forecast_err', _("Forecast error, 14 days"), error,
                       ctx.pct(error, 1) if error is not None else '—'),
            ctx.signal('rate_cov', _("Nights priced and open"), cover, ctx.pct(cover, 1) if cover is not None else '—'),
        ]

    @api.model
    def _tk_cr_queue_revenue(self, prop, ctx):
        _ = self.env._
        rows = []
        # nights far behind last year's pace, one row per run of nights
        run = []
        runs = []
        for night in self._tk_cr_rv_pace_nights(prop, ctx):
            if night['gap'] is not None and night['gap'] <= BEHIND:
                run.append(night)
                continue
            if run:
                runs.append(run)
            run = []
        if run:
            runs.append(run)
        forecast = ctx.can_open('tk_resort.tk_resort_forecast_action')
        for run in runs:
            start, end = run[0]['date'], run[-1]['date']
            worst = min(night['gap'] for night in run)
            books = sum(night['books'] for night in run) / len(run)
            then = sum(night['last_year'] for night in run) / len(run)
            span = self._tk_cr_rv_span(ctx, start, end)
            rows.append(ctx.row(
                'warn', 'channels', _("Pace behind on %(nights)s", nights=span),
                sub=_("On the books %(books)s, last year at this point %(then)s", books=ctx.pct(books),
                      then=ctx.pct(then)),
                clock=self._tk_cr_rv_when(ctx, start), impact=ctx.points(worst),
                why=_("10 points or more behind last year's pace at this lead"),
                open=ctx.action('tk_resort.tk_resort_forecast_action',
                                domain=[('property_id', '=', prop.id), ('unit_type_id', '=', False),
                                        ('date', '>=', str(start)), ('date', '<=', str(end))],
                                name=_("Forecast, %(nights)s", nights=span)) if forecast else False,
                sort=(start - ctx.day).days))
        # channel bookings that found the unit taken
        if ctx.can_read('tk.resort.channel.conflict'):
            for conflict in self.env['tk.resort.channel.conflict'].search(
                    [('property_id', '=', prop.id), ('state', '=', 'open')], order='date_from, id', limit=20):
                days = (conflict.date_from - ctx.day).days
                unit = conflict.unit_id or conflict.unit_type_id
                found = ctx.local(conflict.create_date)
                rows.append(ctx.row(
                    'bad' if days <= 7 else 'warn', 'channels',
                    ' · '.join(filter(None, [conflict.channel_id.name, unit.name,
                                             ctx.date_label(conflict.date_from)])),
                    sub=conflict.reason or conflict.summary or '',
                    clock=_("found %(day)s, %(time)s", day=ctx.date_label(found.date(), 'd MMM'),
                            time=found.strftime('%H:%M')),
                    impact=_("arrives %(when)s", when=self._tk_cr_rv_when(ctx, conflict.date_from)) if days >= 0
                    else _("arrival passed"),
                    why=_("Channel booking on a unit already taken, not resolved"),
                    open=ctx.record(conflict), sort=days))
        # nights coming soon with no price: they cannot be sold
        grid = ctx.can_open('tk_resort.tk_resort_rate_grid_action')
        for gap in self._tk_cr_rv_coverage(prop, ctx)['gaps']:
            days = (gap['start'] - ctx.day).days
            if gap['kind'] != 'price' or days >= SOON:
                continue
            rows.append(ctx.row(
                'bad' if days <= 7 else 'warn', 'channels',
                _("%(type)s · no price", type=gap['type'].name),
                sub=self._tk_cr_rv_span(ctx, gap['start'], gap['end']),
                clock=self._tk_cr_rv_when(ctx, gap['start']),
                impact=self._tk_cr_rv_nights(gap['nights']),
                why=_("No plan for sale has a price for these nights"),
                open=ctx.action('tk_resort.tk_resort_rate_grid_action',
                                context={'default_property_id': prop.id}) if grid else False,
                sort=days))
        return [row for row in rows if row['open']][:30]

    # ------------------------------------------------------------------ the screen

    @api.model
    def _tk_cr_rv_tiles(self, prop, ctx):
        """ADR, RevPAR (the Overview's), net ADR after commission, pace (the Overview's), each with its series."""
        _ = self.env._
        tiles = []
        if ctx.can_read('tk.resort.folio.line'):
            month = self._tk_cr_rv_month(prop, ctx)
            tiles.append(dict(month['adr'], key='adr', label=_("ADR · month"), book='adr'))
            revpar = dict(self._tk_cr_ov_revpar_tiles(prop, ctx)[0])
            # nothing to compare: no chip (the Overview's wide tile says so; its line under the figure tells)
            chip = revpar['chip'] if revpar['chip'] and revpar['chip']['state'] != 'note' else False
            tiles.append({'key': 'revpar', 'label': _("RevPAR · month"), 'book': 'revpar', 'value': revpar['value'],
                          'chip': chip, 'sub': revpar['sub'], 'series': month['revpar_series'],
                          'state': self._tk_cr_rv_chip_state(chip),
                          # the Overview's: the folios of the month's room postings (none posted: nothing to open)
                          'open': revpar.get('open', False) if revpar.get('number') else False})
            tiles.append(dict(month['net'], key='net', label=_("Net ADR · month"), book='netadr'))
        pace = self._tk_cr_ov_pace_tile(prop, ctx)
        books = [round(night['books'], 1) for night in self._tk_cr_rv_pace_nights(prop, ctx)
                 if night['books'] is not None]
        tiles.append({'key': 'pace', 'label': pace['label'], 'book': 'pace', 'value': pace['value'],
                      'chip': pace['chip'], 'sub': pace['sub'], 'state': self._tk_cr_rv_chip_state(pace['chip']),
                      'series': books,
                      # the Overview's: the stays on the books for the next 30 nights (none: nothing to open)
                      'open': pace.get('open', False) if any(books) else False})
        return tiles

    @api.model
    def _tk_cr_rv_chip_state(self, chip):
        return chip['state'] if chip and chip['state'] in ('good', 'warn', 'bad') else 'good'

    @api.model
    def _tk_cr_rv_month(self, prop, ctx):
        """The ADR and net ADR tiles, and the RevPAR series: night by night over the nights closed this month,
        owner stays left out of the nights. Both tiles open the folios of the room postings they add up."""
        _ = self.env._
        empty = {'value': '—', 'chip': False, 'series': [], 'state': 'good', 'open': False}
        if not ctx.month_nights:
            text = _("The month's first night closes with tonight's audit.")
            return {'adr': dict(empty, sub=text), 'net': dict(empty, sub=text), 'revpar_series': []}
        Line = self.env['tk.resort.folio.line']
        guests = [('reservation_id.tk_owner_contract_id', '=', False)]
        revenue, nights, commission = defaultdict(float), defaultdict(int), defaultdict(float)
        for night, stay, amount, count in Line._read_group(
                self._tk_cr_rv_room_domain(prop, ctx.month_start, ctx.day) + guests,
                ['night_date:day', 'reservation_id'], ['price_subtotal:sum', '__count']):
            revenue[night] += amount
            nights[night] += count
            commission[night] += amount * stay.commission_percent / 100.0
        dates = ctx.dates(ctx.month_start, ctx.month_nights)
        capacity = ctx.capacity(dates)
        revpar_series = [round(revenue[day] / capacity[day], 2) if capacity[day] else 0.0 for day in dates]
        sold = sum(nights.values())
        if not sold:
            text = _("No room night is posted this month yet.")
            return {'adr': dict(empty, sub=text), 'net': dict(empty, sub=text), 'revpar_series': revpar_series}
        rooms, paid = sum(revenue.values()), sum(commission.values())
        adr, net = rooms / sold, (rooms - paid) / sold
        before, before_nights = Line._read_group(
            self._tk_cr_rv_room_domain(prop, ctx.last_month_start, ctx.last_month_end) + guests, [],
            ['price_subtotal:sum', '__count'])[0]
        if before_nights and before:
            change = 100.0 * (adr / (before / before_nights) - 1)
            state = ctx.state('revpar_var', change)
            chip = ctx.chip(state, f"{'↗' if change >= 0 else '↘'} {ctx.signed(change, 1)}%")
            sub = _("average daily rate · %(last)s last month", last=ctx.money(before / before_nights))
        else:
            state, chip = 'good', False
            sub = _("average daily rate over %(nights)s room nights; none posted last month",
                    nights=ctx.number(sold))
        share = 100.0 * paid / rooms if rooms else 0.0
        share_state = ctx.state('commission', round(share, 1))
        posted = [day for day in dates if nights[day]]
        postings = ctx.folios_with(self._tk_cr_rv_room_domain(prop, ctx.month_start, ctx.day) + guests,
                                   _("Room revenue this month, guests' stays"))
        return {
            'adr': {'value': ctx.money(adr), 'number': round(adr, 2), 'chip': chip, 'sub': sub, 'state': state,
                    'series': [round(revenue[day] / nights[day], 2) for day in posted], 'open': postings},
            'net': {'value': ctx.money(net), 'number': round(net, 2), 'state': share_state,
                    'chip': ctx.chip(share_state, _("%(share)s to channels", share=ctx.pct(share, 1))),
                    'sub': _("%(amount)s per night to channels and agents", amount=ctx.money(adr - net)),
                    'series': [round((revenue[day] - commission[day]) / nights[day], 2) for day in posted],
                    'open': postings},
            'revpar_series': revpar_series,
        }

    @api.model
    def _tk_cr_rv_pace_card(self, prop, ctx):
        """The next 30 nights: on the books, last year at the same lead, the forecast; its one-line insight."""
        _ = self.env._
        nights = self._tk_cr_rv_pace_nights(prop, ctx)
        forecast = self._tk_cr_forecast(prop, [night['date'] for night in nights])
        if not any(night['books'] is not None for night in nights):
            return {'empty': _("No unit is for sale in the next 30 nights."), 'insight': False}

        def rounded(value):
            return round(value, 1) if value is not None else None
        now, last_year, first = self._tk_cr_pace(prop, ctx)
        sentences = []
        if last_year is not None:
            gap = round(now) - round(last_year)
            state = ctx.state('pace', gap)
            sentences.append(_("On the books **%(gap)s** against last year's pace.", gap=ctx.points(gap)))
        else:
            state = 'note'
            sentences.append(_("**%(books)s** on the books; last year's pace shows from %(date)s, a year after the "
                               "first nightly snapshot.", books=ctx.pct(now), date=ctx.date_label(first, 'd MMM y'))
                             if first else
                             _("**%(books)s** on the books; last year's pace shows a year after the first nightly "
                               "snapshot.", books=ctx.pct(now)))
        behind = [night for night in nights if night['gap'] is not None and night['gap'] <= BEHIND]
        if len(behind) > 3:
            sentences.append(_("**%(count)s of the 30 nights** are 10 points or more behind, the first on %(first)s: "
                               "open a promotion or ease the restrictions.", count=len(behind),
                               first=ctx.date_label(behind[0]['date'])))
        elif behind:
            days = ', '.join(ctx.date_label(night['date']) for night in behind)
            sentences.append(_("**%(nights)s** are 10 points or more behind: open a promotion or ease the "
                               "restrictions.", nights=days) if len(behind) > 1 else
                             _("**%(nights)s** is 10 points or more behind: open a promotion or ease the "
                               "restrictions.", nights=days))
        full = [night for night in nights if (forecast.get(night['date']) or 0) >= FULL]
        if full:
            sentences.append(_("1 night is forecast above 95%: hold the best available rate.") if len(full) == 1 else
                             _("%(count)s nights are forecast above 95%%: hold the best available rate.",
                               count=len(full)))
        opens = ctx.stays_by_night([night['date'] for night in nights],
                                   lambda day: _("Stays on %(night)s", night=ctx.date_label(day)))
        return {
            'empty': False,
            'labels': [str(night['date']) for night in nights],
            'opens': [opens[night['date']] for night in nights],
            'books': [rounded(night['books']) for night in nights],
            'last_year': [rounded(night['last_year']) for night in nights],
            'forecast': [rounded(forecast.get(night['date'])) for night in nights],
            'colors': ['amber' if (forecast.get(night['date']) or 0) >= FULL else
                       'coralSoft' if night['gap'] is not None and night['gap'] <= BEHIND else 'lilac'
                       for night in nights],
            'insight': ctx.insight(state, ' '.join(sentences)),
        }

    @api.model
    def _tk_cr_rv_channels(self, prop, ctx):
        """The last 30 nights by seller (the travel agent, else the channel, else the booking source): share of room
        nights, ADR paid, ADR kept after commission."""
        _ = self.env._
        start = ctx.day - timedelta(days=CHANNEL_NIGHTS)
        groups = self.env['tk.resort.reservation.night'].sudo()._read_group(
            [('property_id', '=', prop.id), ('date', '>=', start), ('date', '<', ctx.day),
             ('line_id.state', 'in', SOLD_STATES), ('reservation_id.tk_owner_contract_id', '=', False)],
            ['reservation_id'], ['amount:sum', 'services_amount:sum', '__count'])
        sellers = {}
        for stay, amount, services, count in groups:
            if stay.agent_id:
                key, name = f'agent-{stay.agent_id.id}', stay.agent_id.name
            elif stay.channel_id:
                key, name = f'channel-{stay.channel_id.id}', stay.channel_id.name
            else:
                key, name = f'source-{stay.source_id.id}', stay.source_id.name or _("No source")
            seller = sellers.setdefault(key, {'key': key, 'name': name, 'nights': 0, 'room': 0.0, 'commission': 0.0,
                                              'stays': []})
            seller['stays'].append(stay.id)
            room = (amount or 0.0) - (services or 0.0)
            seller['nights'] += count
            seller['room'] += room
            seller['commission'] += room * stay.commission_percent / 100.0
        total = sum(seller['nights'] for seller in sellers.values())
        if not total:
            return {'empty': _("No night was sold in the last 30: each channel's share shows here once guests stay."),
                    'rows': []}
        rows = sorted(sellers.values(), key=lambda s: (-s['nights'], s['name']))
        reservations = ctx.can_read('tk.resort.reservation')
        Reservation = self.env['tk.resort.reservation']
        for row in rows:
            row['share'] = 100.0 * row['nights'] / total
            row['adr'] = row['room'] / row['nights']
            row['kept'] = (row['room'] - row['commission']) / row['nights']
            row['percent'] = 100.0 * row['commission'] / row['room'] if row['room'] else 0.0
        low = min(row['kept'] for row in rows)
        high = max(row['adr'] for row in rows)
        pad = max((high - low) * 0.12, 1.0)
        low, high = max(low - pad, 0.0), high + pad

        def position(value):
            return round(100.0 * (value - low) / (high - low), 1) if high > low else 50.0
        direct = [row for row in rows if row['commission'] <= 0]
        paid = [row for row in rows if row['commission'] > 0]
        direct_share = sum(row['share'] for row in direct)
        if paid:
            worst = max(paid, key=lambda row: row['share'] * row['percent'])
            if direct:
                direct_kept = sum(row['kept'] * row['nights'] for row in direct) / sum(row['nights'] for row in direct)
                text = _("**%(name)s** brings %(share)s of the nights and keeps %(percent)s: **%(less)s less per "
                         "night** than direct. Direct is %(direct)s of the nights.", name=worst['name'],
                         share=ctx.pct(worst['share']), percent=ctx.pct(worst['percent'], 1),
                         less=ctx.money(direct_kept - worst['kept']), direct=ctx.pct(direct_share))
            else:
                text = _("**%(name)s** brings %(share)s of the nights and keeps %(percent)s; no night came without a "
                         "commission.", name=worst['name'], share=ctx.pct(worst['share']),
                         percent=ctx.pct(worst['percent'], 1))
            insight = ctx.insight(ctx.state('commission', round(worst['percent'], 1)), text)
        else:
            insight = ctx.insight('good', _("Every night of the last 30 came without a commission."))
        return {
            'empty': False, 'insight': insight,
            'rows': [{
                'key': row['key'], 'name': row['name'], 'paid': row['commission'] > 0,
                'meta': _("**%(kept)s** of %(adr)s · %(share)s", kept=ctx.money(row['kept']),
                          adr=ctx.money(row['adr']), share=ctx.pct(row['share'])) if row['commission'] > 0 else
                _("**%(kept)s** · %(share)s", kept=ctx.money(row['kept']), share=ctx.pct(row['share'])),
                'from': position(row['adr']), 'to': position(row['kept']),
                'label': _("%(name)s: ADR %(adr)s, kept %(kept)s, %(share)s of the nights", name=row['name'],
                           adr=ctx.money(row['adr']), kept=ctx.money(row['kept']), share=ctx.pct(row['share'])),
                'open': ctx.records(Reservation.browse(row['stays']),
                                    _("Stays of %(name)s, last 30 nights", name=row['name']), xmlid=STAYS)
                if reservations else False,
            } for row in rows[:SELLERS]],
            'more': max(len(rows) - SELLERS, 0),
            'more_open': ctx.records(Reservation.browse([stay for row in rows[SELLERS:] for stay in row['stays']]),
                                     _("Stays of the other sellers, last 30 nights"), xmlid=STAYS)
            if reservations and rows[SELLERS:] else False,
        }

    @api.model
    def _tk_cr_rv_cancellations(self, prop, ctx):
        """The bookings made in the last 90 days by days between booking and arrival: how many, the share cancelled;
        no-shows; the fees against the room value lost."""
        _ = self.env._
        since = ctx.utc(ctx.day - timedelta(days=CANCEL_DAYS))
        stays = self.env['tk.resort.reservation'].search_fetch(
            [('property_id', '=', prop.id), ('state', '!=', 'draft'), ('create_date', '>=', since),
             ('tk_owner_contract_id', '=', False)],
            ['create_date', 'date_from', 'state', 'cancel_fee', 'amount_room'])
        if not stays:
            return {'empty': _("Bookings made in the last 90 days show here, by how far ahead they were made."),
                    'insight': False}
        made, cancelled = [0] * len(LEADS), [0] * len(LEADS)
        booked = [[] for _lead in LEADS]
        for stay in stays:
            lead = max((stay.date_from - ctx.local(stay.create_date).date()).days, 0) if stay.date_from else 0
            index = next(i for i, (low, high) in enumerate(LEADS) if lead >= low and (high is None or lead <= high))
            made[index] += 1
            booked[index].append(stay.id)
            cancelled[index] += stay.state == 'cancelled'
        rates = [100.0 * cancelled[i] / made[i] if made[i] else None for i in range(len(LEADS))]
        labels = [_("%(low)s–%(high)s days", low=low, high=high) if high is not None else
                  _("%(low)s+ days", low=low - 1) for low, high in LEADS]
        lost = stays.filtered(lambda s: s.state == 'cancelled')
        rate = 100.0 * len(lost) / len(stays)
        no_show = 100.0 * len(stays.filtered(lambda s: s.state == 'no_show')) / len(stays)
        value = sum(lost.mapped('amount_room'))
        fee = 100.0 * sum(lost.mapped('cancel_fee')) / value if value else None
        known = [i for i in range(len(LEADS)) if rates[i] is not None]
        sentences = []
        high = max(known, key=lambda i: (rates[i], -i))
        low = min(known, key=lambda i: (rates[i], i))
        if rates[high] and high != low:
            if rates[low]:
                sentences.append(_("Bookings made **%(high)s** ahead cancel **%(times)s×** as often as those made "
                                   "%(low)s ahead.", high=labels[high], low=labels[low],
                                   times=ctx.number(rates[high] / rates[low], 1)))
            else:
                sentences.append(_("Bookings made **%(high)s** ahead cancel most (%(rate)s); none made %(low)s ahead "
                                   "did.", high=labels[high], low=labels[low], rate=ctx.pct(rates[high])))
        sentences.append(_("Overall %(rate)s cancelled, %(no_show)s no-shows.", rate=ctx.pct(rate, 1),
                           no_show=ctx.pct(no_show, 1)))
        if fee is not None:
            sentences.append(_("Fees recover %(fee)s of the room value lost.", fee=ctx.pct(fee)))
        open_cancelled = ctx.records(lost, _("Cancelled, booked in the last 90 days"), xmlid=STAYS) if lost else False
        return {
            'empty': False, 'labels': labels, 'made': made,
            'opens': [ctx.records(stays.browse(booked[i]), _("Booked %(lead)s ahead, last 90 days", lead=labels[i]),
                                  xmlid=STAYS) if booked[i] else False for i in range(len(LEADS))],
            'rates': [round(value, 1) if value is not None else None for value in rates],
            'limit': ctx.thresholds['cancel']['warn'],
            'insight': ctx.insight(ctx.state('cancel', round(rate, 1)), ' '.join(sentences)),
            'open': open_cancelled,
            'open_sub': _("%(count)s of the %(total)s bookings made in the last 90 days", count=len(lost),
                          total=len(stays)),
        }

    @api.model
    def _tk_cr_rv_trust(self, prop, ctx):
        """Can we trust the forecast and the rates? The backtest's error 7, 14 and 30 days ahead against its limit,
        the share of the next 90 nights priced and open, the gaps (no price, a stop-sell left)."""
        _ = self.env._
        errors, measured = self._tk_cr_rv_accuracy(prop, ctx)
        limit = ctx.thresholds['forecast_err']['warn']
        forecast = ctx.can_read('tk.resort.forecast')
        rows = []
        for lead in ACCURACY_LEADS:
            error = errors[lead]
            if error is None:
                continue
            state = ctx.state('forecast_err', round(error, 1))
            # the forecast this error speaks of: the whole property's, from tonight to that many days ahead
            ahead = ctx.where('tk.resort.forecast', [
                ('property_id', '=', prop.id), ('unit_type_id', '=', False), ('date', '>=', ctx.day),
                ('date', '<=', ctx.day + timedelta(days=lead))],
                _("Forecast, the next %(days)s days", days=lead), xmlid=FORECASTS) if forecast else False
            rows.append({'name': _("%(days)s days ahead", days=lead), 'meta': '',
                         'chip': ctx.chip(state, _("%(error)s error", error=ctx.pct(error, 1))),
                         'bar': round(100.0 * min(error, ERROR_SCALE) / ERROR_SCALE, 1), 'state': state,
                         'tick': round(100.0 * limit / ERROR_SCALE, 1), 'open': ahead,
                         'ariaLabel': _("Forecast made %(days)s days ahead: %(error)s error, limit %(limit)s",
                                        days=lead, error=ctx.pct(error, 1), limit=ctx.pct(limit))})
        cover = self._tk_cr_rv_coverage(prop, ctx)
        sentences = []
        states = ['note']
        if errors[14] is not None:
            states.append(ctx.state('forecast_err', round(errors[14], 1)))
            sentences.append(_("The forecast made 14 days ahead misses by **%(error)s** of the units on average over "
                               "the last 28 nights.", error=ctx.pct(errors[14], 1)))
        if cover['share'] is not None:
            states.append(ctx.state('rate_cov', round(cover['share'], 1)))
            sentences.append(_("**%(share)s** of the next 90 nights are priced and open.",
                               share=ctx.pct(cover['share'], 1)))
        rank = {'note': 0, 'good': 1, 'warn': 2, 'bad': 3}
        grid = ctx.action('tk_resort.tk_resort_rate_grid_action', context={'default_property_id': prop.id}) \
            if ctx.can_open('tk_resort.tk_resort_rate_grid_action') else False
        gaps = []
        for gap in cover['gaps'][:4]:
            nights = self._tk_cr_rv_nights(gap['nights'])
            dates = self._tk_cr_rv_span(ctx, gap['start'], gap['end'])
            gaps.append({
                'key': f"{gap['type'].id}-{gap['start']}", 'type': gap['type'].name, 'kind': gap['kind'],
                'text': _("**%(type)s** · no price on %(nights)s, %(dates)s", type=gap['type'].name, nights=nights,
                          dates=dates) if gap['kind'] == 'price' else
                _("**%(type)s** · stop-sell on %(nights)s, %(dates)s", type=gap['type'].name, nights=nights,
                  dates=dates),
                'fix': _("Fix %(type)s, %(dates)s", type=gap['type'].name, dates=dates),
                'open': grid,
            })
        return {
            'rows': rows, 'gaps': gaps, 'more': max(len(cover['gaps']) - 4, 0),
            'insight': ctx.insight(max(states, key=rank.get), ' '.join(sentences)) if sentences else False,
            'measured': _("Measured on %(date)s", date=ctx.date_label(fields.Date.to_date(measured), 'd MMM'))
            if measured else '',
            'empty_errors': False if rows else
            _("The error of the forecast made 7, 14 and 30 days ahead shows here after the next nightly forecast."),
        }

    # ------------------------------------------------------------------ words

    @api.model
    def _tk_cr_rv_nights(self, count):
        return self.env._("1 night") if count == 1 else self.env._("%(count)s nights", count=count)

    @api.model
    def _tk_cr_rv_when(self, ctx, day):
        days = (day - ctx.day).days
        if days <= 0:
            return self.env._("tonight")
        if days == 1:
            return self.env._("tomorrow")
        return self.env._("in %(days)s days", days=days)

    @api.model
    def _tk_cr_rv_span(self, ctx, start, end):
        """"Tue 27 Oct", "27–29 Oct" or "30 Oct – 2 Nov"."""
        if start == end:
            return ctx.date_label(start)
        if (start.year, start.month) == (end.year, end.month):
            return self.env._("%(first)s–%(last)s", first=ctx.date_label(start, 'd'), last=ctx.date_label(end, 'd MMM'))
        return self.env._("%(first)s – %(last)s", first=ctx.date_label(start, 'd MMM'),
                          last=ctx.date_label(end, 'd MMM'))
