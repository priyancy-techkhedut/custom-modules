# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Occupancy and revenue forecast, built in: no service, no key.

Every day the books are photographed: for each unit type, the units and room revenue on the books for the nights
at fixed lead times (0, 1, 2, … 365 days ahead); lead 0 is what really happened. The forecast of a night is what
is on the books now plus the pick-up comparable nights had from this lead to the night (same weekday, a year or
two before), blended with the seasonal baseline (what those nights finally sold) as the night is further away.
Public holidays (the property's and its guests' countries) move it: a comparable night that was a holiday counts
as a normal one for a normal night, and the other way round, by how much fuller holidays were than the same
weekdays around them. Revenue: the forecast units at the price
of the nights booked so far, blended with the comparable nights' price.

A backtest forecasts past nights from an earlier date with only what was known then, and measures the error."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, fields, models
from odoo.tools import SQL

LEADS = (0, 1, 2, 3, 5, 7, 10, 14, 21, 30, 45, 60, 90, 120, 180, 270, 365)
COMPARABLE = (364, 371, 357, 728, 735, 721)    # same weekday, one and two years before (±1 week)
RECENT_WEEKS = 8                                # when there is no year of history: the last weeks, same weekday
STATES = ('confirmed', 'checked_in', 'checked_out')
ACCURACY_LEADS = (7, 14, 30)                    # the backtest kept every night: forecasts made 7, 14, 30 days before
ACCURACY_NIGHTS = 28                            # … of the last 28 nights (each weekday four times)


def _nearest_lead(lead):
    return min(LEADS, key=lambda bucket: (abs(bucket - lead), bucket))


class TkResortKpiSnapshot(models.Model):
    """What was on the books for a night, a number of days before it (lead 0: what happened)."""
    _name = 'tk.resort.kpi.snapshot'
    _description = 'Booking Snapshot'
    _order = 'stay_date desc, lead'

    property_id = fields.Many2one('tk.resort.property', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='property_id.company_id', store=True)
    unit_type_id = fields.Many2one('tk.resort.unit.type', required=True, index=True, ondelete='cascade')
    stay_date = fields.Date(string='Night', required=True, index=True)
    lead = fields.Integer(string='Days Before', required=True)
    captured_on = fields.Date(required=True)
    sold = fields.Integer(string='Units on the Books')
    revenue = fields.Float(string='Room Revenue', digits=(16, 2))
    capacity = fields.Integer(string='Units for Sale')

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_one_idx" ON "%s" ' % (self._table, self._table)
            + '(unit_type_id, stay_date, lead)')

    @api.model
    def _tk_books(self, prop, dates):
        """{(unit type id, date): (units, room revenue)} on the books now for these nights."""
        if not dates:
            return {}
        self.env.flush_all()
        self.env.cr.execute(SQL(
            """SELECT line.unit_type_id, night.date, count(DISTINCT line.id),
                      coalesce(sum(night.amount - coalesce(night.services_amount, 0)), 0)
                 FROM tk_resort_reservation_night night
                 JOIN tk_resort_reservation_line line ON line.id = night.line_id
                WHERE line.property_id = %s AND night.date = ANY(%s) AND line.state = ANY(%s)
                GROUP BY line.unit_type_id, night.date""", prop.id, list(dates), list(STATES)))
        return {(type_id, day): (units, revenue) for type_id, day, units, revenue in self.env.cr.fetchall()}

    @api.model
    def _tk_capacity(self, prop, dates):
        """{(unit type id, date): units for sale} (active units, out-of-order blocks taken off)."""
        units = self.env['tk.resort.unit'].sudo().search([('property_id', '=', prop.id), ('parent_id', '=', False)])
        per_type = defaultdict(int)
        for unit in units:
            per_type[unit.unit_type_id.id] += 1
        blocks = self.env['tk.resort.unit.block'].sudo().search([
            ('property_id', '=', prop.id), ('state', '=', 'active'), ('kind', '=', 'out_of_order'),
            ('date_from', '<=', max(dates)), ('date_to', '>', min(dates))]) if dates else []
        result = {}
        for day in dates:
            down = defaultdict(int)
            for block in blocks:
                if block.date_from <= day < block.date_to and not block.unit_id.parent_id:
                    down[block.unit_type_id.id] += 1
            for type_id, count in per_type.items():
                result[(type_id, day)] = max(count - down[type_id], 0)
        return result

    @api.model
    def _tk_capture(self, prop, day=None):
        """Photograph the books of this property today, for every lead (one row per type, night and lead)."""
        day = day or prop.business_date
        dates = {day + timedelta(days=lead): lead for lead in LEADS}
        books = self._tk_books(prop, dates)
        capacity = self._tk_capacity(prop, list(dates))
        types = prop.unit_type_ids.filtered(lambda t: any(key[0] == t.id for key in capacity))
        existing = {(row.unit_type_id.id, row.stay_date, row.lead): row for row in self.sudo().search(
            [('property_id', '=', prop.id), ('stay_date', 'in', list(dates)), ('lead', 'in', list(LEADS))])}
        values = []
        for night, lead in dates.items():
            for unit_type in types:
                units, revenue = books.get((unit_type.id, night), (0, 0.0))
                row = {'sold': units, 'revenue': revenue, 'capacity': capacity.get((unit_type.id, night), 0),
                       'captured_on': day}
                found = existing.get((unit_type.id, night, lead))
                if found:
                    found.write(row)
                else:
                    values.append(dict(row, property_id=prop.id, unit_type_id=unit_type.id, stay_date=night,
                                       lead=lead))
        self.sudo().create(values)
        return True

    @api.model
    def _tk_cron_capture(self):
        for prop in self.env['tk.resort.property'].sudo().search([]):
            if prop.business_date:
                self._tk_capture(prop)
        return True


class TkResortForecast(models.Model):
    """The forecast of a night, per unit type (and for the whole property: no unit type)."""
    _name = 'tk.resort.forecast'
    _description = 'Forecast'
    _order = 'date, unit_type_id'

    property_id = fields.Many2one('tk.resort.property', required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='property_id.company_id', store=True)
    currency_id = fields.Many2one(related='property_id.currency_id')
    unit_type_id = fields.Many2one('tk.resort.unit.type', index=True, ondelete='cascade',
                                   help="Empty: the whole property.")
    date = fields.Date(string='Night', required=True, index=True)
    lead = fields.Integer(string='Days Ahead')
    capacity = fields.Integer(string='Units for Sale', aggregator='sum')
    on_books = fields.Integer(string='On the Books', aggregator='sum')
    forecast = fields.Integer(string='Forecast Units', aggregator='sum')
    occupancy = fields.Float(string='Forecast Occupancy (%)', digits=(16, 1), aggregator='avg')
    otb_occupancy = fields.Float(string='Occupancy on the Books (%)', digits=(16, 1), aggregator='avg')
    adr = fields.Monetary(string='Forecast ADR', currency_field='currency_id', aggregator='avg')
    revenue = fields.Monetary(string='Forecast Room Revenue', currency_field='currency_id', aggregator='sum')
    holiday = fields.Char()
    confidence = fields.Selection([('low', 'Low'), ('medium', 'Medium'), ('high', 'High')])
    computed_on = fields.Date()

    # ------------------------------------------------------------------ the engine

    @api.model
    def _tk_history(self, prop, until, types):
        """Snapshots of the property before `until` (two years and a bit): {(type, date, lead): (sold, rev, cap)}."""
        rows = self.env['tk.resort.kpi.snapshot'].sudo().search_read(
            [('property_id', '=', prop.id), ('unit_type_id', 'in', types.ids),
             ('stay_date', '>=', until - timedelta(days=750)), ('stay_date', '<', until + timedelta(days=366)),
             ('captured_on', '<=', until)],
            ['unit_type_id', 'stay_date', 'lead', 'sold', 'revenue', 'capacity'])
        return {(row['unit_type_id'][0], row['stay_date'], row['lead']): (row['sold'], row['revenue'], row['capacity'])
                for row in rows}

    @api.model
    def _tk_holiday_ratio(self, history, type_id, holidays, as_of):
        """How much fuller holiday nights were than the same weekdays around them (1.0 without enough history)."""
        ratios = []
        for day in holidays:
            if day >= as_of:
                continue
            actual = history.get((type_id, day, 0))
            around = [history.get((type_id, day + timedelta(days=offset), 0)) for offset in (-14, -7, 7, 14)
                      if day + timedelta(days=offset) < as_of]
            around = [row for row in around if row and row[2]]
            if actual and actual[2] and around:
                base = sum(row[0] / row[2] for row in around) / len(around)
                if base > 0.05:
                    ratios.append((actual[0] / actual[2]) / base)
        return max(0.8, min(1.6, sum(ratios) / len(ratios))) if len(ratios) >= 2 else 1.0

    @api.model
    def _tk_compute(self, prop, as_of, dates, books=None, capacity=None, history=None):
        """[{unit_type_id, date, lead, capacity, on_books, forecast, otb_revenue, revenue, adr, holiday,
        confidence}] for these future nights, seen from `as_of`. `books` and `capacity` default to now."""
        types = prop.unit_type_ids
        Snapshot = self.env['tk.resort.kpi.snapshot']
        books = books if books is not None else Snapshot._tk_books(prop, dates)
        capacity = capacity if capacity is not None else Snapshot._tk_capacity(prop, dates)
        history = history if history is not None else self._tk_history(prop, as_of, types)
        holiday_days = self.env['tk.resort.holiday']._tk_for_property(
            prop, as_of - timedelta(days=740), max(dates)) if dates else {}
        ratio = {t.id: self._tk_holiday_ratio(history, t.id, holiday_days, as_of) for t in types}
        rows = []
        for unit_type in types:
            for day in dates:
                cap = capacity.get((unit_type.id, day), 0)
                if not cap:
                    continue
                lead = (day - as_of).days
                otb, otb_revenue = books.get((unit_type.id, day), (0, 0.0))
                bucket = _nearest_lead(lead)
                finals, pickups, prices = [], [], []
                comparables = [day - timedelta(days=offset) for offset in COMPARABLE]
                comparables = [past for past in comparables if past < as_of]
                if not any((unit_type.id, past, 0) in history for past in comparables):
                    # no year of history yet: the same weekday in the last weeks before as_of
                    start = day - timedelta(days=7 * (max(lead, 0) // 7 + 1))
                    comparables = [start - timedelta(days=7 * week) for week in range(RECENT_WEEKS)]
                is_holiday = day in holiday_days
                for past in comparables:
                    actual = history.get((unit_type.id, past, 0))
                    if not actual or not actual[2]:
                        continue
                    # a holiday night compared with a normal one (or the other way round): what it would have sold
                    factor = 1.0
                    if (past in holiday_days) != is_holiday:
                        factor = ratio[unit_type.id] if is_holiday else 1 / ratio[unit_type.id]
                    final = min(actual[0] * factor, actual[2])
                    finals.append(final / actual[2])
                    if actual[0]:
                        prices.append((actual[1], actual[0]))
                    early = history.get((unit_type.id, past, bucket))
                    if early is not None:
                        pickups.append(max(final - early[0], 0) / actual[2])
                baseline = sum(finals) / len(finals) * cap if finals else None
                pickup = otb + sum(pickups) / len(pickups) * cap if pickups else None
                if pickup is not None and baseline is not None:
                    weight = max(0.3, min(1.0, 1 - (lead - 7) / 360 * 0.7))
                    value = weight * pickup + (1 - weight) * baseline
                else:
                    value = pickup if pickup is not None else baseline if baseline is not None else otb
                units = int(round(min(max(value, otb), cap)))
                history_price = sum(rev for rev, _sold in prices) / sum(sold for _rev, sold in prices) if prices else 0.0
                otb_price = otb_revenue / otb if otb else 0.0
                adr = (otb * otb_price + (units - otb) * (history_price or otb_price)) / units if units else 0.0
                samples = len(finals) + len(pickups)
                rows.append({
                    'unit_type_id': unit_type.id, 'date': day, 'lead': lead, 'capacity': cap, 'on_books': otb,
                    'forecast': units, 'otb_revenue': otb_revenue, 'adr': round(adr, 2), 'revenue': round(units * adr, 2),
                    'holiday': ', '.join(holiday_days.get(day, [])),
                    'confidence': 'high' if samples >= 6 else 'medium' if samples >= 3 else 'low',
                })
        return rows

    @api.model
    def _tk_refresh(self, prop, days=365):
        """Forecast the next `days` nights of the property, per unit type and in total, and store them."""
        today = prop.business_date
        dates = [today + timedelta(days=offset) for offset in range(days)]
        rows = self._tk_compute(prop, today, dates)
        self.sudo().search([('property_id', '=', prop.id)]).unlink()
        totals = defaultdict(lambda: defaultdict(float))
        values = []
        for row in rows:
            values.append(self._tk_values(prop, row, today))
            total = totals[row['date']]
            for key in ('capacity', 'on_books', 'forecast', 'revenue'):
                total[key] += row[key]
            total['holiday'] = row['holiday']
            total['lead'] = row['lead']
            total['samples'] = total.get('samples', 0) + (row['confidence'] != 'low')
        for day, total in totals.items():
            units = int(total['forecast'])
            values.append(self._tk_values(prop, {
                'unit_type_id': False, 'date': day, 'lead': int(total['lead']), 'capacity': int(total['capacity']),
                'on_books': int(total['on_books']), 'forecast': units, 'revenue': total['revenue'],
                'adr': total['revenue'] / units if units else 0.0, 'holiday': total['holiday'],
                'confidence': 'high' if total['samples'] >= len(prop.unit_type_ids) else 'medium' if total['samples'] else 'low',
            }, today))
        self.sudo().create(values)
        return True

    @api.model
    def _tk_values(self, prop, row, today):
        cap = row['capacity'] or 0
        return {
            'property_id': prop.id, 'unit_type_id': row['unit_type_id'], 'date': row['date'], 'lead': row['lead'],
            'capacity': cap, 'on_books': row['on_books'], 'forecast': row['forecast'],
            'occupancy': round(100.0 * row['forecast'] / cap, 1) if cap else 0.0,
            'otb_occupancy': round(100.0 * row['on_books'] / cap, 1) if cap else 0.0,
            'adr': prop.currency_id.round(row['adr']), 'revenue': prop.currency_id.round(row['revenue']),
            'holiday': row['holiday'] or False, 'confidence': row['confidence'], 'computed_on': today,
        }

    @api.model
    def _tk_nightly(self, prop):
        """Photograph the books, forecast the year ahead, measure how good it was, then what follows from the
        forecast (hook)."""
        self.env['tk.resort.kpi.snapshot']._tk_capture(prop)
        self._tk_refresh(prop)
        self._tk_accuracy(prop)

    @api.model
    def _tk_cron_refresh(self):
        for prop in self.env['tk.resort.property'].sudo().search([]):
            if prop.business_date and prop.unit_type_ids:
                self._tk_nightly(prop)
        return True

    def action_refresh(self):
        for prop in self.env['tk.resort.property'].search([]):
            if prop.business_date and prop.unit_type_ids:
                self._tk_nightly(prop)
        return {'type': 'ir.actions.client', 'tag': 'soft_reload'}

    # ------------------------------------------------------------------ how good it is

    @api.model
    def _tk_backtest(self, prop, date_from, date_to, lead=30, history=None):
        """Forecast the nights from `date_from` to `date_to` as seen `lead` days before each one, with only the
        snapshots known then, against what happened: {'nights', 'error', 'bias'} in points of occupancy (whole
        property). The engine only reads nights before the date it forecasts from, and the books of the night at
        that lead, so the history needs no filtering (`history`: the snapshots up to `date_to`, read once by a
        caller that backtests several leads)."""
        types = prop.unit_type_ids
        if history is None:
            history = self._tk_history(prop, date_to + timedelta(days=1), types)
        bucket = _nearest_lead(lead)
        errors, biases = [], []
        day = date_from
        while day <= date_to:
            as_of = day - timedelta(days=lead)
            books = {(type_id, day): history[(type_id, day, bucket)][:2] for type_id in types.ids
                     if (type_id, day, bucket) in history}
            capacity = {(type_id, day): history[(type_id, day, 0)][2] for type_id in types.ids
                        if (type_id, day, 0) in history}
            rows = self._tk_compute(prop, as_of, [day], books=books, capacity=capacity, history=history)
            actual = sum(history[(type_id, day, 0)][0] for type_id in types.ids if (type_id, day, 0) in history)
            total = sum(capacity.values())
            if rows and total:
                predicted = sum(row['forecast'] for row in rows)
                errors.append(abs(predicted - actual) / total)
                biases.append((predicted - actual) / total)
            day += timedelta(days=1)
        return {'nights': len(errors),
                'error': round(100.0 * sum(errors) / len(errors), 2) if errors else 0.0,
                'bias': round(100.0 * sum(biases) / len(biases), 2) if biases else 0.0}

    @api.model
    def _tk_accuracy(self, prop):
        """The backtest of the last 28 nights as forecast 7, 14 and 30 days before (the history read once), kept
        on the property for the Control Room, which reads it on every call: {'7': {'nights', 'error', 'bias'},
        '14': …, '30': …, 'on': the business date it was measured on}."""
        day = prop.business_date
        if not day or not prop.unit_type_ids:
            return False
        date_from, date_to = day - timedelta(days=ACCURACY_NIGHTS), day - timedelta(days=1)
        history = self._tk_history(prop, day, prop.unit_type_ids)
        result = {str(lead): self._tk_backtest(prop, date_from, date_to, lead=lead, history=history)
                  for lead in ACCURACY_LEADS}
        prop.sudo().tk_forecast_accuracy = dict(result, on=fields.Date.to_string(day))
        return result


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_forecast_accuracy = fields.Json(
        string='Forecast Accuracy', readonly=True, copy=False,
        help="How far the forecast missed over the last 28 nights, made 7, 14 and 30 days before (measured every "
             "night): {'7': {'nights', 'error', 'bias'}, …, 'on': date}, in points of occupancy.")
