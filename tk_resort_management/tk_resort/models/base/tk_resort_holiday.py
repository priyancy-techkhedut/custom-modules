# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Public holidays, a demand signal for the forecast and the rate advisor. A property follows the holidays of its
own country and of the markets its guests come from. National holidays come from the `holidays` package (MIT) when
the server has it, else from the dataset shipped with the app (data/base/holidays.json.gz, built from the same
package by tools/build_holidays.py); they are loaded per country when first needed. Staff add their own dates
(local festivals, a regatta) and switch off what does not matter."""
import gzip
import json
import logging
from datetime import date

from odoo import api, fields, models
from odoo.tools.misc import file_open

_logger = logging.getLogger(__name__)

DATASET = 'tk_resort/data/base/holidays.json.gz'
_DATASET_CACHE = None

try:
    import holidays as holidays_lib
except ImportError:  # optional: the shipped dataset is used instead
    holidays_lib = None


class TkResortHoliday(models.Model):
    _name = 'tk.resort.holiday'
    _description = 'Holiday'
    _order = 'date, country_id, name'

    name = fields.Char(required=True, translate=True)
    date = fields.Date(required=True, index=True)
    country_id = fields.Many2one('res.country', string='Country', index=True, ondelete='cascade',
                                 help="Empty: an event of the property only.")
    property_id = fields.Many2one('tk.resort.property', string='Property', index=True, ondelete='cascade',
                                  help="Empty: for every property following this country.")
    source = fields.Selection([('dataset', 'Holiday Calendar'), ('manual', 'Added by You')], default='manual',
                              required=True, readonly=True)
    active = fields.Boolean(default=True, help="Switch off a holiday that does not bring guests.")

    def init(self):
        super().init()
        self.env.cr.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "%s_one_per_day_idx" ON "%s" ' % (self._table, self._table)
            + "(country_id, date, name) WHERE source = 'dataset'")

    @api.model
    def _tk_dataset(self):
        """{country code: [[iso date, name], …]} of the shipped file (read once per worker)."""
        global _DATASET_CACHE
        if _DATASET_CACHE is None:
            try:
                with file_open(DATASET, 'rb') as raw, gzip.open(raw, 'rt', encoding='utf-8') as text:
                    _DATASET_CACHE = json.load(text)
            except (OSError, ValueError):
                _logger.warning("The holiday dataset %s could not be read", DATASET)
                _DATASET_CACHE = {}
        return _DATASET_CACHE

    @api.model
    def _tk_national(self, code, years):
        """[(date, name)] of a country for these years: live from `holidays` if installed, else the dataset."""
        if holidays_lib is not None:
            try:
                try:
                    calendar = holidays_lib.country_holidays(code, years=list(years), language='en_US')
                except (NotImplementedError, KeyError, ValueError):
                    calendar = holidays_lib.country_holidays(code, years=list(years))
                return sorted(calendar.items())
            except NotImplementedError:
                pass
        return [(date.fromisoformat(day), name) for day, name in self._tk_dataset().get(code, [])
                if int(day[:4]) in years]

    @api.model
    def _tk_ensure(self, countries, years):
        """Load the national holidays of these countries and years once (never twice, never over a manual one)."""
        Holiday = self.sudo().with_context(active_test=False)
        for country in countries:
            if not country.code:
                continue
            existing = {(holiday.date, holiday.name) for holiday in Holiday.search([
                ('country_id', '=', country.id), ('source', '=', 'dataset'),
                ('date', '>=', date(min(years), 1, 1)), ('date', '<=', date(max(years), 12, 31))])}
            missing = [{'name': name, 'date': day, 'country_id': country.id, 'source': 'dataset'}
                       for day, name in self._tk_national(country.code, years) if (day, name) not in existing]
            if missing:
                Holiday.create(missing)

    @api.model
    def _tk_for_property(self, prop, date_from, date_to):
        """{date: [names]} that bring guests to this property between the dates (both included)."""
        countries = prop.tk_holiday_country_ids or prop.country_id
        self._tk_ensure(countries, range(date_from.year, date_to.year + 1))
        found = {}
        for holiday in self.sudo().search([
                ('date', '>=', date_from), ('date', '<=', date_to),
                '|', ('property_id', '=', prop.id),
                '&', ('property_id', '=', False), ('country_id', 'in', countries.ids)]):
            label = f"{holiday.name} ({holiday.country_id.code})" if holiday.country_id and len(countries) > 1 \
                else holiday.name
            found.setdefault(holiday.date, []).append(label)
        return found

    @api.model
    def _tk_cron_load(self):
        """Keep this year's and next year's holidays loaded for every property's countries."""
        this_year = fields.Date.context_today(self).year
        for prop in self.env['tk.resort.property'].sudo().search([]):
            self._tk_ensure(prop.tk_holiday_country_ids or prop.country_id, range(this_year, this_year + 2))
        return True


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_holiday_country_ids = fields.Many2many(
        'res.country', 'tk_resort_property_holiday_country_rel', 'property_id', 'country_id',
        string='Holidays That Bring Guests',
        help="Your country and the markets your guests come from: their holidays are demand signals for the "
             "forecast and the rate advisor. Empty: the property's country.")
