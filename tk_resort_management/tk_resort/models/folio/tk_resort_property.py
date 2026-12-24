# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, timedelta

import pytz

from odoo import api, fields, models


class TkResortProperty(models.Model):
    _inherit = 'tk.resort.property'

    tk_auto_no_show = fields.Boolean(
        string='No-show at Night Audit', default=True,
        help="Arrivals not checked in when the night audit closes their day become no-shows; the policy's no-show "
             "fee is posted.")
    tk_night_audit_auto = fields.Boolean(string='Automatic Night Audit',
                                         help="Run the night audit by itself every night at the set hour.")
    tk_night_audit_hour = fields.Float(string='Night Audit At', default=3.0,
                                       help="Local time of the property. 03:00 closes the day before.")
    tk_night_audit_ids = fields.One2many('tk.resort.night.audit', 'property_id', string='Night Audits')

    def action_night_audit(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Night Audit"),
            'res_model': 'tk.resort.night.audit.wizard', 'view_mode': 'form', 'target': 'new',
            'context': {'default_property_id': self.id},
        }

    def _tk_local_now(self):
        self.ensure_one()
        return datetime.now(pytz.utc).astimezone(pytz.timezone(self.tz or 'UTC'))

    def _tk_now(self):
        """The resort's present moment (UTC, naive) for what guests may still book: the clock; on a business date
        behind the calendar by more than the night before the audit (a demo, a test, days not closed), that date at
        the local time of day, so the stay's programme shows."""
        self.ensure_one()
        local = self._tk_local_now()
        if self.business_date >= local.date() - timedelta(days=1):
            return fields.Datetime.now()
        moment = local.tzinfo.normalize(local.tzinfo.localize(datetime.combine(self.business_date, local.time())))
        return moment.astimezone(pytz.utc).replace(tzinfo=None)

    @api.model
    def _tk_cron_night_audit(self):
        """Automatic night audits: properties whose local clock passed the hour of a day not closed yet."""
        done = 0
        for prop in self.search([('tk_night_audit_auto', '=', True)]):
            now = prop._tk_local_now()
            hour = now.hour + now.minute / 60.0
            if prop.business_date >= now.date() or hour < prop.tk_night_audit_hour:
                continue
            try:
                with self.env.cr.savepoint():
                    self.env['tk.resort.night.audit']._tk_run(prop, automatic=True)
                done += 1
            except Exception as error:  # noqa: BLE001 - reported on the property, retried next run
                prop.message_post(body=self.env._("The automatic night audit could not close %(date)s: %(error)s",
                                                  date=prop.business_date, error=error))
        return done
