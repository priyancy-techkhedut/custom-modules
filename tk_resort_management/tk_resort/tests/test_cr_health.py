# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's System health branch: the resort app's scheduled jobs (failing, late, the job runner
stopped), the channels' calendars and webhooks, the e-mails in exception, the data checks, the installation, who
sees the branch and what a manager without the administrator's rights may open; then the screen in a browser
(accessibility audits in light and dark)."""
from datetime import datetime, timedelta

import pytz

from odoo import fields
from odoo.tests import tagged

from .common import TkResortBookingCase
from .control_room_common import ControlRoomUiCase, console, open_spec


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomHealth(TkResortBookingCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.now = fields.Datetime.now()
        # the database's own jobs and e-mails are set aside: every job ran a minute ago and is due in an hour
        cls.crons = cls.env['ir.cron'].with_context(active_test=False).browse(
            cls.env['ir.model.data'].search([('model', '=', 'ir.cron'), ('module', '=like', 'tk_resort%')])
            .mapped('res_id'))
        cls.crons.write({'active': True, 'failure_count': 0, 'first_failure_date': False,
                         'lastcall': cls.now - timedelta(minutes=1), 'nextcall': cls.now + timedelta(minutes=10)})
        cls.env['mail.mail'].search([('state', '=', 'exception')]).unlink()
        cls.env['mail.notification'].search([('notification_type', '=', 'email')]).unlink()
        # every unit in a zone, every plan with a policy: the data checks start clean
        cls.env['tk.resort.unit'].search([('property_id', '=', cls.property.id)]).zone_id = cls.zone_beach
        cls.hb.cancel_policy_id = cls.policy
        cls.property.business_date = datetime.now(pytz.timezone(cls.property.tz)).date()
        cls.today = cls.property.business_date

    def branch(self, data):
        return next(b for b in data['branches'] if b['key'] == 'health')

    def signals(self, data):
        return {signal['key']: signal for signal in self.branch(data)['signals']}

    def test_all_well(self):
        data = console(self.env, 'health', self.property)
        signals = self.signals(data)
        self.assertEqual([(key, signal['value'], signal['state']) for key, signal in signals.items()], [
            ('cron_fail', 0.0, 'good'), ('feed_stale', None, 'none'), ('mail_fail', 0.0, 'good'),
            ('data_checks', 0.0, 'good')], "no calendar to read: no figure, out of the health")
        self.assertEqual(data['queue'], [])
        payload = data['payload']
        tiles = {tile['key']: tile for tile in payload['tiles']}
        self.assertEqual(tiles['jobs']['value'], f'{len(self.crons)}/{len(self.crons)}')
        self.assertEqual(tiles['feeds']['value'], '—')
        self.assertEqual(tiles['checks']['value'], '7/7')
        self.assertEqual(payload['jobs']['insight']['state'], 'good')
        self.assertTrue(payload['mails']['empty'])
        self.assertEqual(payload['sync']['insight']['state'], 'note')
        install = {row['label']: row['value'] for row in payload['install']['rows']}
        self.assertTrue(install['Resort app'].startswith('Resort app 19.0.'), "a plain name, not the module's")
        self.assertNotIn('tk_resort', ' '.join(install.values()))
        # clicks: every job ran, the jobs tile opens them all (the administrator's); nothing else to open yet
        self.assertEqual(tiles['jobs']['open']['ids'], sorted(self.crons.ids))
        self.assertEqual(tiles['jobs']['open']['context'], {'active_test': False})
        self.assertFalse(tiles['feeds']['open'] or tiles['mail']['open'], "no calendar, no e-mail: nothing behind")
        self.assertFalse(tiles['checks']['open'], "rules, not records: each count below opens its own")
        minis = {mini['label']: mini['open'] for mini in payload['install']['minis']}
        self.assertEqual(len(minis['automatic jobs']['ids']), len(self.crons), "as many as the figure says")
        self.assertFalse(minis['channel calendars'] or minis['e-mails in 7 days'])

    def test_jobs_failing_and_late(self):
        failing = self.env.ref('tk_resort.cron_tk_resort_channel_webhooks')
        failing.write({'failure_count': 3, 'first_failure_date': self.now - timedelta(hours=2)})
        late = self.env.ref('tk_resort.cron_tk_resort_ical_import')
        late.nextcall = self.now - timedelta(hours=3)
        on_time = self.env.ref('tk_resort.cron_tk_resort_forecast')   # daily: 10 minutes overdue is on time
        on_time.nextcall = self.now - timedelta(minutes=10)
        self.env.ref('tk_resort.cron_tk_resort_weather').active = False
        data = console(self.env, 'health', self.property)
        signal = self.signals(data)['cron_fail']
        self.assertEqual((signal['value'], signal['state'], signal['label']),
                         (2.0, 'bad', 'Jobs failing or late'))
        rows = {row['open'].get('res_id'): row for row in data['queue']}
        self.assertEqual((rows[failing.id]['sev'], rows[failing.id]['title'], rows[failing.id]['impact']),
                         ('bad', 'Channel webhooks', 'channels not told'))
        self.assertEqual(rows[failing.id]['why'], 'Scheduled job failed 3 times in a row')
        self.assertEqual((rows[late.id]['sev'], rows[late.id]['clock']), ('warn', 'due 3 h ago'))
        self.assertEqual(rows[late.id]['impact'], 'double booking risk')
        self.assertNotIn(on_time.id, rows)
        jobs = {row['id']: row for row in data['payload']['jobs']['rows']}
        self.assertEqual((jobs[failing.id]['state'], jobs[late.id]['state'], jobs[on_time.id]['state']),
                         ('bad', 'warn', 'good'))
        self.assertEqual(jobs[self.env.ref('tk_resort.cron_tk_resort_weather').id]['state'], 'off')
        self.assertEqual(data['payload']['jobs']['rows'][0]['id'], failing.id, "failing first")
        self.assertIn('every 15 min', jobs[late.id]['every'])
        # the jobs tile opens the jobs failing or late: as many as are wrong
        tile = next(tile for tile in data['payload']['tiles'] if tile['key'] == 'jobs')
        self.assertEqual(tile['value'], f'{len(self.crons) - 3}/{len(self.crons) - 1}', "the weather job is off")
        action = open_spec(self.env, tile['open'])
        self.assertEqual(action['res_model'], 'ir.cron')
        self.assertEqual(self.env['ir.cron'].search(action['domain']), failing | late)
        self.assertEqual(len(tile['open']['ids']), 2)
        # most jobs late: the job runner is stopped, one row says so
        self.crons.write({'nextcall': self.now - timedelta(days=2)})
        data = console(self.env, 'health', self.property)
        late_rows = [row for row in data['queue'] if row['why'] == 'The job runner may be stopped']
        self.assertEqual(len(late_rows), 1)
        self.assertEqual(late_rows[0]['clock'], 'due 2 days ago')
        self.assertEqual(data['payload']['jobs']['insight']['state'], 'bad')

    def test_calendars_and_webhooks(self):
        channel = self.env['tk.resort.channel'].create({'name': 'Vrbo', 'kind': 'ical'})
        Feed = self.env['tk.resort.ical.feed']
        url = 'https://example.com/cal.ics'
        fresh = Feed.create({'channel_id': channel.id, 'unit_id': self.room_1.id, 'import_url': url, 'interval': 30})
        late = Feed.create({'channel_id': channel.id, 'unit_id': self.room_2.id, 'import_url': url, 'interval': 30})
        broken = Feed.create({'channel_id': channel.id, 'unit_id': self.room_3.id, 'import_url': url, 'interval': 30})
        Feed.create({'channel_id': channel.id, 'unit_id': self.villa.id, 'interval': 30})   # nothing to read
        fresh.write({'last_import': self.now - timedelta(minutes=8), 'last_status': 'ok'})
        late.write({'last_import': self.now - timedelta(hours=6), 'last_status': 'ok'})
        broken.write({'last_import': self.now - timedelta(minutes=5), 'last_status': 'error',
                      'last_error': '404 Client Error: Not Found'})
        api = self.env['tk.resort.channel'].create({'name': 'Hub', 'kind': 'api',
                                                    'webhook_url': 'https://example.com/hook'})
        Event = self.env['tk.resort.channel.event']
        failed = Event.create({'channel_id': api.id, 'event': 'ari.changed', 'property_id': self.property.id,
                               'state': 'failed', 'attempts': 8, 'last_error': '502 Server Error: Bad Gateway'})
        Event.create({'channel_id': api.id, 'event': 'ari.changed', 'property_id': self.property.id,
                      'next_try': self.now - timedelta(minutes=5)})   # pending, not late yet
        data = console(self.env, 'health', self.property)
        signal = self.signals(data)['feed_stale']
        self.assertEqual((signal['value'], signal['state']), (2.0, 'warn'), "read late, and read with an error")
        rows = [row for row in data['queue'] if row['open'].get('res_model') == 'tk.resort.ical.feed']
        self.assertEqual({row['open']['res_id'] for row in rows}, {late.id, broken.id})
        late_row = next(row for row in rows if row['open']['res_id'] == late.id)
        self.assertEqual(late_row['title'], 'Vrbo calendar not read for 6 h', "no break inside “6 h”")
        self.assertEqual(late_row['impact'], 'double booking risk')
        broken_row = next(row for row in rows if row['open']['res_id'] == broken.id)
        self.assertEqual((broken_row['title'], broken_row['why']),
                         ('Vrbo calendar failing', '404 Client Error: Not Found'))
        hook = next(row for row in data['queue'] if row['title'] == 'Hub webhooks failing')
        self.assertEqual(hook['sev'], 'bad')
        action = open_spec(self.env, hook['open'])
        self.assertEqual(self.env['tk.resort.channel.event'].search(action['domain']), failed,
                         "the webhook waiting 5 minutes is not stuck")
        payload = data['payload']
        tiles = {tile['key']: tile for tile in payload['tiles']}
        self.assertEqual((tiles['feeds']['value'], tiles['feeds']['chip']['text']), ('1/3', '2 late'))
        action = open_spec(self.env, tiles['feeds']['open'])
        self.assertEqual(self.env[action['res_model']].search(action['domain']), late | broken,
                         "the calendars read late, as many as the chip says")
        minis = {mini['label']: mini['open'] for mini in payload['install']['minis']}
        self.assertEqual(set(minis['channel calendars']['ids']), set((fresh | late | broken).ids))
        sync = {row['name']: row for row in payload['sync']['rows']}
        self.assertEqual((sync['Vrbo']['state'], sync['Hub (webhooks)']['state']), ('warn', 'bad'))
        self.assertIn('3 calendars', sync['Vrbo']['sub'])
        self.assertEqual(payload['sync']['insight']['state'], 'warn')

    def test_emails(self):
        stay = self.book(start=1)
        Mail = self.env['mail.mail']
        Mail.create({'subject': 'Your stay', 'body_html': '<p>Hello</p>', 'email_to': 'ines@example.com',
                     'state': 'exception', 'failure_reason': 'SMTP\nConnection refused',
                     'model': 'tk.resort.reservation', 'res_id': stay.id})
        message = self.env['mail.message'].create({'model': 'tk.resort.reservation', 'res_id': stay.id,
                                                   'message_type': 'comment', 'body': 'Hello'})
        for index, status in enumerate(('sent', 'sent', 'sent', 'exception')):
            partner = self.env['res.partner'].create({'name': f'Reader {index}', 'email': f'reader{index}@example.com'})
            self.env['mail.notification'].create({'mail_message_id': message.id, 'res_partner_id': partner.id,
                                                  'notification_type': 'email', 'notification_status': status})
        data = console(self.env, 'health', self.property)
        signal = self.signals(data)['mail_fail']
        self.assertEqual((signal['value'], signal['state']), (1.0, 'warn'))
        row = next(row for row in data['queue'] if row['why'] == 'E-mails that could not be sent')
        self.assertEqual((row['title'], row['sev'], row['sub']),
                         ('1 e-mail not sent', 'warn', 'Last reason: Connection refused'))
        self.assertEqual(row['open']['xmlid'], 'mail.action_view_mail_mail', "the administrator opens the e-mails")
        tile = next(tile for tile in data['payload']['tiles'] if tile['key'] == 'mail')
        self.assertEqual((tile['value'], tile['chip']['text']), ('75.0%', '1 failed'))
        mails = data['payload']['mails']
        self.assertEqual((mails['sent'][-1], mails['failed'][-1]), (3, 1))
        self.assertEqual(mails['insight']['state'], 'warn')
        # a click on the tile, or on today's bar, opens today's e-mails, sent or failed (the administrator's)
        emails = message.notification_ids.filtered(lambda notification: notification.notification_type == 'email')
        self.assertEqual(len(emails), 4)
        for spec in (tile['open'], mails['opens'][-1]):
            action = open_spec(self.env, spec)
            self.assertEqual(action['res_model'], 'mail.notification')
            self.assertEqual(self.env['mail.notification'].search(action['domain']), emails)
        self.assertEqual(len(mails['opens']), len(mails['labels']))
        self.assertFalse(any(mails['opens'][:-1]), "no e-mail the days before: nothing to open")
        minis = {mini['label']: mini['open'] for mini in data['payload']['install']['minis']}
        action = open_spec(self.env, minis['e-mails in 7 days'])
        self.assertEqual(self.env['mail.notification'].search(action['domain']), emails)
        # a manager without the administrator's rights: the stays whose e-mails failed, no scheduled job to open
        self.env.ref('tk_resort.cron_tk_resort_expire_holds').failure_count = 2
        data = console(self.env(user=self.user_manager), 'health', self.property)
        row = next(row for row in data['queue'] if row['why'] == 'E-mails that could not be sent')
        action = open_spec(self.env, row['open'])
        self.assertEqual(self.env['tk.resort.reservation'].search(action['domain']), stay)
        self.assertFalse([row for row in data['queue'] if row['open'].get('res_model') == 'ir.cron'])
        self.assertEqual(self.signals(data)['cron_fail']['value'], 1.0, "the job still counts")
        self.assertFalse([job for job in data['payload']['jobs']['rows'] if job['open']])
        # the same rule for the figures: no job to open; the e-mails open the stays they were about
        tiles = {tile['key']: tile for tile in data['payload']['tiles']}
        self.assertFalse(tiles['jobs']['open'], "scheduled actions are the administrator's")
        self.assertEqual((tiles['mail']['open']['model'], tiles['mail']['open']['ids']),
                         ('tk.resort.reservation', stay.ids))
        self.assertEqual(data['payload']['mails']['opens'][-1]['ids'], stay.ids)
        action = open_spec(self.env(user=self.user_manager), tiles['mail']['open'])
        self.assertEqual((action['res_model'], action['res_id']), ('tk.resort.reservation', stay.id))
        minis = {mini['label']: mini['open'] for mini in data['payload']['install']['minis']}
        self.assertFalse(minis['automatic jobs'])
        self.assertEqual(minis['e-mails in 7 days']['ids'], stay.ids)
        self.assertEqual([action['label'] for action in data['actions']], ['Channel calendars'],
                         "scheduled actions, e-mails and settings are the administrator's")

    def test_data_checks(self):
        self.guest.email = False
        self.book(start=2, unit=self.room_1)
        self.property.business_date = self.today - timedelta(days=4)
        self.hb.cancel_policy_id = False
        self.villa.zone_id = False
        data = console(self.env, 'health', self.property)
        checks = {check['key']: check for check in data['payload']['checks']}
        self.assertEqual({key: check['count'] for key, check in checks.items()}, {
            'no_email': 1, 'no_unit': 0, 'overstay': 0, 'pos_open': 0, 'business_date': 4, 'no_policy': 1,
            'no_zone': 1})
        self.assertEqual(checks['business_date']['detail'], '4\u00a0days behind')
        signal = self.signals(data)['data_checks']
        self.assertEqual((signal['value'], signal['state']), (4.0, 'bad'))
        rows = {row['title']: row for row in data['queue']}
        self.assertEqual(rows['Business date behind']['sev'], 'bad')
        self.assertEqual(rows['Business date behind']['open']['xmlid'], 'tk_resort.tk_resort_night_audit_wizard_action')
        self.assertEqual(rows['Business date behind']['impact'], '4\u00a0days behind')
        action = open_spec(self.env, rows['Rate plans with no policy']['open'])
        self.assertEqual(self.env['tk.resort.rate.plan'].search(action['domain']), self.hb)
        action = open_spec(self.env, checks['no_zone']['open'])
        self.assertEqual(self.env['tk.resort.unit'].search(action['domain']), self.villa)

    def test_the_book_speaks_plain_words(self):
        """How the numbers are made names no model, field or module: plain words only."""
        book = [entry for entry in console(self.env, 'health', self.property, book=True)['book']
                if entry['branch'] == 'health']
        self.assertEqual({entry['key'] for entry in book}, {'crons', 'feeds', 'mail', 'checks', 'install'})
        for entry in book:
            for text in (entry['formula'], entry['source'], entry['opens']):
                self.assertTrue(text)
                self.assertNotRegex(text, r'`|\b[a-z]+\.[a-z]+\.[a-z.]+\b|\b[a-z]+_[a-z_]+\b|tk_resort|exception',
                                    f"{entry['key']}: {text}")

    def test_managers_only(self):
        def keys(user):
            return [b['key'] for b in console(self.env(user=user), prop=self.property)['branches']]
        self.assertIn('health', keys(self.user_manager))
        self.assertNotIn('health', keys(self.user_front_desk))
        self.assertNotIn('health', keys(self.user_housekeeping))
        self.assertEqual(console(self.env(user=self.user_front_desk), 'health', self.property)['branch'], 'overview')

    def test_the_frame_still_measures_the_resort(self):
        """The frame's health score and this branch's figures live side by side."""
        data = console(self.env, prop=self.property)
        self.assertIsNotNone(data['health']['score'])
        self.assertIn('health', [b['key'] for b in data['branches']])


@tagged('post_install', '-at_install', 'tk_resort')
class TestControlRoomHealthUi(ControlRoomUiCase):

    def test_health_accessibility(self):
        self.audit_console('health', 'light', ready="!!document.querySelector('.o_tk_cr .cr-health-jobs')")

    def test_health_dark_accessibility(self):
        self.audit_console('health', 'dark', ready="!!document.querySelector('.o_tk_cr .cr-health-jobs')")
