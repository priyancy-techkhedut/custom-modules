# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Weather alerts on outdoor sessions, from MET Norway's Locationforecast (free, CC BY 4.0).

Their terms, kept here: the server fetches (never the browser), identifies itself in the User-Agent with the
resort's website and e-mail, rounds coordinates to 4 decimals, honours `Expires` and `If-Modified-Since`, and the
data is credited "Weather data from MET Norway (CC BY 4.0)". Off until a property switches it on."""
import json
import logging
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime, parsedate_to_datetime

import requests

from odoo import api, fields, models
from odoo.modules.module import get_manifest

_logger = logging.getLogger(__name__)

MET_URL = 'https://api.met.no/weatherapi/locationforecast/2.0/compact'
CREDIT = 'Weather data from MET Norway (CC BY 4.0)'


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_weather_enabled = fields.Boolean(
        string='Weather Alerts', help="Outdoor sessions of the next two days are checked against the forecast of "
                                      "MET Norway (free, needs the property's coordinates).")
    tk_weather_wind_limit = fields.Float(string='Wind Above', default=10.0, help="Metres per second.")
    tk_weather_rain_limit = fields.Float(string='Rain Above', default=2.0, help="Millimetres per hour.")
    tk_weather_data = fields.Text(readonly=True, copy=False, groups='base.group_system')
    tk_weather_expires = fields.Datetime(readonly=True, copy=False)
    tk_weather_last_modified = fields.Char(readonly=True, copy=False)


class TkResortWeather(models.AbstractModel):
    _name = 'tk.resort.weather'
    _description = 'Weather Service (MET Norway)'

    @api.model
    def _tk_user_agent(self, prop):
        version = get_manifest('tk_resort').get('version', '')
        company = prop.company_id
        contact = ' '.join(filter(None, [prop.website or company.website, prop.email or company.email]))
        return f"tk_resort/{version} {contact}".strip()

    @api.model
    def _tk_fetch(self, prop):
        """The forecast of the property: from the cache while it has not expired, else from MET Norway. A failure
        keeps the cache (and is logged)."""
        prop = prop.sudo()
        if not prop.tk_weather_enabled or not (prop.latitude or prop.longitude):
            return False
        now = fields.Datetime.now()
        if prop.tk_weather_data and prop.tk_weather_expires and prop.tk_weather_expires > now:
            return json.loads(prop.tk_weather_data)
        headers = {'User-Agent': self._tk_user_agent(prop)}
        if prop.tk_weather_data and prop.tk_weather_last_modified:
            headers['If-Modified-Since'] = prop.tk_weather_last_modified
        try:
            response = requests.get(MET_URL, params={'lat': round(prop.latitude, 4), 'lon': round(prop.longitude, 4)},
                                    headers=headers, timeout=15)
        except requests.RequestException as error:
            _logger.warning("Weather for %s not fetched: %s", prop.name, error)
            return json.loads(prop.tk_weather_data) if prop.tk_weather_data else False
        expires = self._tk_header_date(response.headers.get('Expires')) or now + timedelta(hours=1)
        if response.status_code == 304:
            prop.tk_weather_expires = expires
        elif response.status_code == 200:
            prop.write({'tk_weather_data': response.text, 'tk_weather_expires': expires,
                        'tk_weather_last_modified': response.headers.get('Last-Modified') or format_datetime(
                            datetime.now(timezone.utc), usegmt=True)})
        else:
            _logger.warning("Weather for %s: MET Norway answered %s", prop.name, response.status_code)
        return json.loads(prop.tk_weather_data) if prop.tk_weather_data else False

    @api.model
    def _tk_header_date(self, value):
        try:
            return parsedate_to_datetime(value).astimezone(timezone.utc).replace(tzinfo=None) if value else False
        except (TypeError, ValueError):
            return False

    @api.model
    def _tk_forecast_at(self, data, when):
        """{'wind', 'rain', 'symbol'} of the forecast step covering `when` (UTC, naive), or False."""
        best = None
        for step in (data or {}).get('properties', {}).get('timeseries', []):
            time = datetime.fromisoformat(step['time'].replace('Z', '+00:00')).replace(tzinfo=None)
            if time <= when:
                best = (time, step)
            else:
                if best is None:
                    best = (time, step)
                break
        if not best or abs((best[0] - when).total_seconds()) > 6 * 3600:
            return False
        details = best[1]['data']
        period = details.get('next_1_hours') or details.get('next_6_hours') or {}
        hours = 1 if 'next_1_hours' in details else 6
        return {
            'wind': details.get('instant', {}).get('details', {}).get('wind_speed', 0.0),
            'rain': (period.get('details', {}).get('precipitation_amount', 0.0)) / hours,
            'symbol': period.get('summary', {}).get('symbol_code', ''),
        }

    @api.model
    def _tk_check_sessions(self, prop):
        """Outdoor sessions of the next 48 hours: forecast and alert. A new alert is posted on the session and
        given to its activity's followers as a to-do."""
        data = self._tk_fetch(prop)
        if not data:
            return self.env['tk.resort.activity.session']
        now = fields.Datetime.now()
        sessions = self.env['tk.resort.activity.session'].sudo().search([
            ('property_id', '=', prop.id), ('state', '=', 'scheduled'), ('outdoor', '=', True),
            ('start', '>=', now - timedelta(hours=1)), ('start', '<=', now + timedelta(hours=48))])
        alerted = self.env['tk.resort.activity.session']
        for session in sessions:
            forecast = self._tk_forecast_at(data, session.start)
            if not forecast:
                continue
            reasons = []
            if forecast['wind'] > prop.tk_weather_wind_limit:
                reasons.append(self.env._("wind %(speed)s m/s", speed=round(forecast['wind'], 1)))
            if forecast['rain'] > prop.tk_weather_rain_limit:
                reasons.append(self.env._("rain %(rain)s mm/h", rain=round(forecast['rain'], 1)))
            if 'thunder' in forecast['symbol']:
                reasons.append(self.env._("thunder"))
            summary = ', '.join(reasons) or self.env._("%(speed)s m/s, %(rain)s mm/h",
                                                      speed=round(forecast['wind'], 1), rain=round(forecast['rain'], 1))
            was_alert = session.weather_alert
            session.write({'weather_summary': summary, 'weather_alert': bool(reasons)})
            if reasons and not was_alert:
                alerted |= session
                session.message_post(body=self.env._("Weather alert for %(session)s: %(reasons)s. %(credit)s",
                                                     session=session.name, reasons=summary, credit=CREDIT))
        return alerted

    @api.model
    def _tk_cron_weather(self):
        for prop in self.env['tk.resort.property'].sudo().search([('tk_weather_enabled', '=', True)]):
            self._tk_check_sessions(prop)
        return True
