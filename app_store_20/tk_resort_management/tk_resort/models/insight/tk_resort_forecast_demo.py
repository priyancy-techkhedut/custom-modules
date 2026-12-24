# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import math
import random
from datetime import timedelta

from odoo import api, fields, models
from odoo.tools import SQL

from .tk_resort_forecast import LEADS


class TkResortKpiSnapshot(models.Model):
    _inherit = 'tk.resort.kpi.snapshot'

    @api.model
    def _tk_demo_history(self, prop, days=730, seed=7, peak_day=30):
        """Two years of plausible booking history for a property with no past (demo and tests): per unit type, a
        season peaking on day `peak_day` of the year, fuller Fridays and Saturdays, holidays of the property's
        markets, a slow growth and noise; for each night, how it filled up over the leads."""
        rng = random.Random(seed)
        today = prop.business_date
        capacity = self._tk_capacity(prop, [today])
        types = prop.unit_type_ids.filtered(lambda t: capacity.get((t.id, today)))
        holidays = self.env['tk.resort.holiday']._tk_for_property(prop, today - timedelta(days=days + 5), today)
        plans = self.env['tk.resort.rate.plan'].sudo().search([('property_id', '=', prop.id), ('plan_type', '=', 'base'),
                                                              ('tk_internal', '=', False)],
                                                             limit=1)
        columns = {name: [] for name in ('type', 'night', 'lead', 'captured', 'sold', 'revenue', 'capacity')}
        for index, unit_type in enumerate(types):
            cap = capacity[(unit_type.id, today)]
            level = 0.62 + 0.04 * (index % 3)
            price = plans.price_ids.filtered(lambda p: p.unit_type_id == unit_type)[:1].price if plans else 0.0
            price = price or 150.0 * (1 + index)
            for offset in range(days, 0, -1):
                night = today - timedelta(days=offset)
                season = 0.16 * math.cos(2 * math.pi * (night.timetuple().tm_yday - peak_day) / 365.25)
                weekday = 0.07 if night.weekday() in (4, 5) else -0.02
                holiday = 0.12 if night in holidays else 0.0
                growth = 0.04 * (days - offset) / days
                occupancy = min(max(level + season + weekday + holiday + growth + rng.gauss(0, 0.04), 0.05), 1.0)
                sold = int(round(occupancy * cap))
                adr = price * (1 + 0.8 * season + 0.5 * holiday) * rng.gauss(1, 0.02)
                for lead in LEADS:
                    booked = 1 / (1 + (lead / 35) ** 1.6)
                    units = sold if lead == 0 else min(sold, max(0, int(round(sold * booked * rng.gauss(1, 0.06)))))
                    columns['type'].append(unit_type.id)
                    columns['night'].append(night)
                    columns['lead'].append(lead)
                    columns['captured'].append(night - timedelta(days=lead))
                    columns['sold'].append(units)
                    columns['revenue'].append(round(units * adr, 2))
                    columns['capacity'].append(cap)
        self.env.flush_all()
        self.env.cr.execute(SQL(
            """INSERT INTO tk_resort_kpi_snapshot (property_id, company_id, unit_type_id, stay_date, lead, captured_on,
                                                 sold, revenue, capacity, create_uid, write_uid, create_date, write_date)
               SELECT %s, %s, t, n, l, c, s, r, cap, %s, %s, now() at time zone 'utc', now() at time zone 'utc'
                 FROM unnest(%s::int[], %s::date[], %s::int[], %s::date[], %s::int[], %s::float[], %s::int[])
                      AS v(t, n, l, c, s, r, cap)
               ON CONFLICT DO NOTHING""",
            prop.id, prop.company_id.id, self.env.uid, self.env.uid, columns['type'], columns['night'],
            columns['lead'], columns['captured'], columns['sold'], columns['revenue'], columns['capacity']))
        self.invalidate_model()
        return len(columns['type'])


class TkResortForecast(models.Model):
    _inherit = 'tk.resort.forecast'

    @api.model
    def _tk_demo_forecast(self):
        """Demo: two years of history for each resort, then the forecast of the year ahead and how good it was."""
        for xmlid in ('tk_resort.property_azl', 'tk_resort.property_crl'):
            prop = self.env.ref(xmlid, raise_if_not_found=False)
            if prop and prop.business_date:
                self.env['tk.resort.kpi.snapshot']._tk_demo_history(prop, seed=prop.id)
                self.env['tk.resort.kpi.snapshot']._tk_capture(prop)
                self._tk_refresh(prop)
                self._tk_accuracy(prop)
                self.env['tk.resort.rate.advice']._tk_advise(prop)
        return True
