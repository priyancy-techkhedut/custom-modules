# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's System health branch (managers): the resort app's scheduled jobs (failing, late), the
channels' calendars and webhooks, the e-mails that could not be sent, data checks (rules that should find
nothing) and the installation.

The system models (`ir.cron`, `mail.mail`, `mail.notification`, `ir.module.module`, `ir.attachment`, `res.users`)
are read with sudo(): the branch is shown to resort managers only (its groups). A row opens what the user may
open (a scheduled action or an e-mail needs the administrator's rights; else the reservation concerned)."""
from collections import defaultdict
from datetime import datetime, timedelta

import pytz
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.tools import SQL

CRONS = 'base.ir_cron_act'                       # the views a click on jobs, calendars, e-mails opens
FEEDS = 'tk_resort.tk_resort_ical_feed_action'
MAILS = 'mail.action_view_mail_mail'
EMAILS = 'mail.mail_notification_action'
STAYS = 'tk_resort.tk_resort_reservation_action'
SENT_STATES = ('sent', 'exception', 'bounce')   # e-mails to recipients: sent, or failed
GRACE_MIN = timedelta(minutes=15)       # a job is late once its next run is overdue by its interval,
GRACE_MAX = timedelta(days=1)           # 15 minutes at least, a day at most
WEBHOOK_STUCK = timedelta(minutes=30)   # a webhook waiting this long: the sending job is not running
MAIL_DAYS = 7
ROWS = 30
CRON_INTERVALS = {'minutes': 'minutes', 'hours': 'hours', 'days': 'days', 'weeks': 'weeks', 'months': 'months'}


class TkResortControlRoomHealth(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'health', 'sequence': 80, 'icon': 'pulse', 'label': self.env._("System health"),
            'sub': self.env._("Scheduled jobs, channel sync, e-mails, data checks"),
            'groups': 'tk_resort.group_tk_resort_manager',
        }]

    # ------------------------------------------------------------------ words

    @api.model
    def _tk_cr_hl_ago(self, delta):
        """A duration in short words, a no-break space before the unit: "8 min", "6 h", "3 days"."""
        _ = self.env._
        minutes = max(int(delta.total_seconds() // 60), 0)
        if minutes < 60:
            return _("%(count)s min", count=minutes)
        if minutes < 48 * 60:
            return _("%(count)s h", count=minutes // 60)
        days = minutes // (24 * 60)
        return _("%(count)s days", count=days)

    @api.model
    def _tk_cr_hl_when(self, ctx, value):
        """A UTC datetime as the property reads it: "14:05" today, "yesterday 23:00", "1 Oct 03:00"."""
        if not value:
            return '—'
        local = ctx.local(value)
        today = ctx.local_now.date()
        hour = local.strftime('%H:%M')
        if local.date() == today:
            return hour
        if local.date() == today - timedelta(days=1):
            return self.env._("yesterday %(time)s", time=hour)
        if local.date() == today + timedelta(days=1):
            return self.env._("tomorrow %(time)s", time=hour)
        return self.env._("%(date)s %(time)s", date=ctx.date_label(local.date(), 'd MMM'), time=hour)

    @api.model
    def _tk_cr_hl_every(self, number, unit):
        _ = self.env._
        if unit == 'minutes':
            return _("every %(count)s min", count=number)
        if number == 1:
            return {'hours': _("hourly"), 'days': _("daily"), 'weeks': _("weekly"),
                    'months': _("monthly")}.get(unit, '')
        return {'hours': _("every %(count)s h", count=number), 'days': _("every %(count)s days", count=number),
                'weeks': _("every %(count)s weeks", count=number),
                'months': _("every %(count)s months", count=number)}.get(unit, '')

    # ------------------------------------------------------------------ what each part reads (shared, per call)

    @api.model
    def _tk_cr_hl_jobs(self, ctx):
        """The resort app's scheduled jobs: each with its state (good, warn late, bad failing, off)."""
        if 'health.jobs' in ctx.cache:
            return ctx.cache['health.jobs']
        _ = self.env._
        xmlids = {data.res_id: data.name for data in self.env['ir.model.data'].sudo().search_fetch(
            [('model', '=', 'ir.cron'), ('module', '=like', 'tk_resort%')], ['res_id', 'name'])}
        crons = self.env['ir.cron'].sudo().with_context(active_test=False).search_fetch(
            [('id', 'in', list(xmlids))],
            ['name', 'active', 'interval_number', 'interval_type', 'lastcall', 'nextcall', 'failure_count',
             'first_failure_date'], order='priority, id')
        can_open = self._tk_cr_hl_can(ctx, CRONS, 'ir.cron')
        names = self._tk_cr_hl_names()
        jobs = []
        for cron in crons:
            step = relativedelta(**{CRON_INTERVALS.get(cron.interval_type, 'days'): cron.interval_number})
            grace = min(max(ctx.now + step - ctx.now, GRACE_MIN), GRACE_MAX)
            overdue = ctx.now - cron.nextcall if cron.nextcall else timedelta(0)
            name, stake = names.get(xmlids[cron.id], (cron.name or '', ''))
            if ': ' in name:   # "Resort: Expire Holds": the app's name is the branch's
                name = name.split(': ', 1)[1]
            if not cron.active:
                state, note = 'off', _("switched off")
            elif cron.failure_count:
                state = 'bad'
                note = _("%(count)s failures in a row since %(when)s", count=cron.failure_count,
                         when=self._tk_cr_hl_when(ctx, cron.first_failure_date))
            elif overdue > grace:
                state, note = 'warn', _("late: due %(ago)s ago", ago=self._tk_cr_hl_ago(overdue))
            else:
                state, note = 'good', ''
            jobs.append({
                'id': cron.id, 'xmlid': xmlids[cron.id], 'name': name, 'state': state, 'note': note,
                'every': self._tk_cr_hl_every(cron.interval_number, cron.interval_type),
                'last': self._tk_cr_hl_when(ctx, cron.lastcall), 'next': self._tk_cr_hl_when(ctx, cron.nextcall),
                'overdue': overdue, 'first_failure': cron.first_failure_date, 'failures': cron.failure_count,
                'lastcall': cron.lastcall, 'stake': stake,
                'open': ctx.record(cron) if can_open else False,
            })
        ctx.cache['health.jobs'] = jobs
        return jobs

    @api.model
    def _tk_cr_hl_feeds(self, prop, ctx):
        """The calendars the property reads from channels (an import address set), each fresh or not."""
        if 'health.feeds' in ctx.cache:
            return ctx.cache['health.feeds']
        feeds = self.env['tk.resort.ical.feed'].sudo().search_fetch(
            [('property_id', '=', prop.id), ('import_url', '!=', False), ('channel_id.active', '=', True)],
            ['name', 'channel_id', 'unit_id', 'interval', 'last_import', 'last_status', 'last_error', 'create_date'],
            order='channel_id, unit_id')
        result = []
        for feed in feeds:
            window = 2 * timedelta(minutes=max(feed.interval, 15))
            since = feed.last_import or feed.create_date
            late = ctx.now - since > window
            result.append({'feed': feed, 'late': late, 'error': feed.last_status == 'error',
                           'stale': late or feed.last_status == 'error', 'since': since})
        ctx.cache['health.feeds'] = result
        return result

    @api.model
    def _tk_cr_hl_webhooks(self, prop, ctx):
        """Webhooks of channel managers for the property: failed (given up), and stuck (waiting too long)."""
        if 'health.webhooks' in ctx.cache:
            return ctx.cache['health.webhooks']
        Event = self.env['tk.resort.channel.event'].sudo()
        stuck_before = ctx.now - WEBHOOK_STUCK
        events = Event.search_fetch(
            [('property_id', '=', prop.id), '|', ('state', '=', 'failed'),
             '&', ('state', '=', 'pending'), ('next_try', '<', stuck_before)],
            ['channel_id', 'state', 'last_error', 'create_date', 'attempts'], order='id desc', limit=500)
        channels = defaultdict(lambda: {'failed': 0, 'stuck': 0, 'error': '', 'since': None, 'ids': []})
        for event in events:
            entry = channels[event.channel_id]
            entry['failed' if event.state == 'failed' else 'stuck'] += 1
            entry['error'] = entry['error'] or event.last_error or ''
            entry['since'] = min(entry['since'] or event.create_date, event.create_date)
            entry['ids'].append(event.id)
        sent = {channel: last for channel, last in Event._read_group(
            [('property_id', '=', prop.id), ('state', '=', 'sent')], ['channel_id'], ['write_date:max'])}
        ctx.cache['health.webhooks'] = {'channels': channels, 'sent': sent}
        return ctx.cache['health.webhooks']

    @api.model
    def _tk_cr_hl_mails(self, ctx):
        """E-mails in exception (never sent): today's and all; the reason of the last one."""
        if 'health.mails' in ctx.cache:
            return ctx.cache['health.mails']
        Mail = self.env['mail.mail'].sudo()
        today = ctx.utc(ctx.local_now.date())
        failed = {model or '': (count, first, last) for model, count, first, last in Mail._read_group(
            [('state', '=', 'exception')], ['model'], ['__count', 'create_date:min', 'create_date:max'])}
        failed_today = Mail.search_count([('state', '=', 'exception'), ('create_date', '>=', today)]) if failed else 0
        last = Mail.search_fetch([('state', '=', 'exception')], ['failure_reason'], order='id desc', limit=1) \
            if failed else Mail
        ctx.cache['health.mails'] = {
            'by_model': failed, 'total': sum(count for count, _first, _last in failed.values()),
            'today': failed_today, 'reason': (last.failure_reason or '').strip().splitlines()[-1:] if last else [],
            'first': min((first for _count, first, _last in failed.values()), default=None),
            'last': max((last_at for _count, _first, last_at in failed.values()), default=None),
        }
        return ctx.cache['health.mails']

    @api.model
    def _tk_cr_hl_checks(self, prop, ctx):
        """Rules that should find nothing: [{key, label, count, detail, hint, sev, open}] (one search each). The
        counts are aggregates (sudo); the list opens with the user's rights, when the user may open it."""
        if 'health.checks' in ctx.cache:
            return ctx.cache['health.checks']
        _ = self.env._
        Reservation = self.env['tk.resort.reservation'].sudo()
        on_prop = [('property_id', '=', prop.id)]
        day, now = fields.Date.to_string(ctx.day), fields.Datetime.to_string(ctx.now - timedelta(hours=24))
        checks = []

        def add(key, label, count, sev, hint, xmlid, domain=None, context=None, detail=None, when='', title=''):
            checks.append({
                'key': key, 'label': label, 'count': count, 'sev': sev if count else 'good', 'hint': hint,
                'when': when, 'title': title or label,
                'detail': detail or _("%(count)s found", count=count),
                'open': ctx.action(xmlid, domain=domain, context=context, name=label) if ctx.can_open(xmlid) else False,
            })

        domain = on_prop + [('state', '=', 'confirmed'), ('date_from', '>=', day),
                            ('date_from', '<', fields.Date.to_string(ctx.day + timedelta(days=7))),
                            ('partner_id.email', '=', False)]
        add('no_email', _("Guests arriving in 7 days with no e-mail"), Reservation.search_count(domain), 'warn',
            _("Confirmations and check-in links need one"), 'tk_resort.tk_resort_reservation_action', domain,
            when=_("next 7\u00a0days"), title=_("Arrivals with no e-mail"))
        domain = on_prop + [('state', '=', 'confirmed'), ('date_from', '>=', day),
                            ('date_from', '<=', fields.Date.to_string(ctx.day + timedelta(days=3))),
                            ('line_ids', 'any', [('unit_id', '=', False)])]
        add('no_unit', _("Confirmed stays with no unit, arriving in 3 days"), Reservation.search_count(domain),
            'warn', _("Assign a unit before they arrive"), 'tk_resort.tk_resort_reservation_action', domain,
            when=_("next 3\u00a0days"), title=_("Arrivals with no unit"))
        domain = on_prop + [('state', '=', 'checked_in'), ('date_to', '<', day)]
        add('overstay', _("Stays in house past their departure date"), Reservation.search_count(domain), 'warn',
            _("Check them out or extend the stay"), 'tk_resort.tk_resort_reservation_action', domain,
            when=_("in house"), title=_("Stays past departure"))
        domain = [('state', '=', 'opened'), ('start_at', '<', now), ('config_id.tk_property_id', '=', prop.id)]
        add('pos_open', _("Point of sale sessions open over 24 h"),
            self.env['pos.session'].sudo().search_count(domain), 'bad', _("Close them: their room charges wait"),
            'point_of_sale.action_pos_session', domain, when=_("since yesterday"),
            title=_("Outlet sessions left open"))
        behind = (ctx.local_now.date() - ctx.day).days
        behind = behind if behind > 1 else 0   # before tonight's audit the business date is yesterday
        add('business_date', _("Business date behind the calendar"), behind, 'bad', _("Run the night audit"),
            'tk_resort.tk_resort_night_audit_wizard_action', context={'default_property_id': prop.id},
            detail=_("%(count)s\u00a0days behind", count=behind),
            when=_("since %(date)s", date=ctx.date_label(ctx.day, 'd MMM')), title=_("Business date behind"))
        domain = on_prop + [('cancel_policy_id', '=', False), ('tk_internal', '=', False)]
        add('no_policy', _("Rate plans without a cancellation policy"),
            self.env['tk.resort.rate.plan'].sudo().search_count(domain), 'warn',
            _("Their bookings carry no cancellation fee"), 'tk_resort.tk_resort_rate_plan_action', domain,
            when=_("set-up"), title=_("Rate plans with no policy"))
        domain = on_prop + [('zone_id', '=', False), ('parent_id', '=', False)]   # a villa's keys go with it
        add('no_zone', _("Units without a housekeeping zone"), self.env['tk.resort.unit'].sudo().search_count(domain),
            'warn', _("Housekeeping plans its rounds by zone"), 'tk_resort.tk_resort_unit_action', domain,
            when=_("set-up"), title=_("Units with no zone"))
        ctx.cache['health.checks'] = checks
        return checks

    # ------------------------------------------------------------------ signals and rows

    @api.model
    def _tk_cr_signals_health(self, prop, ctx):
        _ = self.env._
        jobs = [job for job in self._tk_cr_hl_jobs(ctx) if job['state'] != 'off']
        wrong = len([job for job in jobs if job['state'] in ('warn', 'bad')])
        feeds = self._tk_cr_hl_feeds(prop, ctx)
        stale = len([feed for feed in feeds if feed['stale']])
        mails = self._tk_cr_hl_mails(ctx)
        checks = self._tk_cr_hl_checks(prop, ctx)
        finding = len([check for check in checks if check['count']])
        return [
            ctx.signal('cron_fail', _("Jobs failing or late"), float(wrong) if jobs else None,
                       ctx.number(wrong) if jobs else '—'),
            ctx.signal('feed_stale', _("Calendars read late"), float(stale) if feeds else None,
                       ctx.number(stale) if feeds else '—'),
            ctx.signal('mail_fail', _("E-mails failed today"), float(mails['today']), ctx.number(mails['today'])),
            ctx.signal('data_checks', _("Data checks finding something"), float(finding), ctx.number(finding)),
        ]

    @api.model
    def _tk_cr_queue_health(self, prop, ctx):
        _ = self.env._
        rows = []
        jobs = self._tk_cr_hl_jobs(ctx)
        # failing jobs, one row each
        for job in jobs:
            if job['state'] == 'bad' and job['open']:
                rows.append(ctx.row(
                    'bad', 'system', job['name'], sub=job['note'],
                    clock=_("since %(when)s", when=self._tk_cr_hl_when(ctx, job['first_failure'])),
                    impact=self._tk_cr_hl_stake(job), why=_("Scheduled job failed %(count)s times in a row",
                                                            count=job['failures']),
                    open=job['open'], sort=-job['failures']))
        late = [job for job in jobs if job['state'] == 'warn' and job['open']]
        if len(late) > 2:
            # most jobs late: the job runner itself is stopped
            oldest = max(late, key=lambda job: job['overdue'])
            rows.append(ctx.row(
                'bad', 'system', _("%(count)s scheduled jobs late", count=len(late)),
                sub=_("the last of them ran %(when)s", when=self._tk_cr_hl_when(
                    ctx, max((job['lastcall'] for job in late if job['lastcall']), default=None))),
                clock=_("due %(ago)s ago", ago=self._tk_cr_hl_ago(oldest['overdue'])),
                impact=_("nothing runs by itself"), why=_("The job runner may be stopped"),
                open=ctx.action('base.ir_cron_act', domain=[('id', 'in', [job['id'] for job in late])],
                                name=_("Scheduled jobs late")) if late[0]['open'] else False,
                sort=-len(late)))
        else:
            for job in late:
                rows.append(ctx.row(
                    'warn', 'system', job['name'], sub=job['every'],
                    clock=_("due %(ago)s ago", ago=self._tk_cr_hl_ago(job['overdue'])),
                    impact=self._tk_cr_hl_stake(job), why=_("Scheduled job late against its interval"),
                    open=job['open'], sort=-job['overdue'].total_seconds()))
        # calendars read late or failing
        for entry in self._tk_cr_hl_feeds(prop, ctx):
            if not entry['stale']:
                continue
            feed = entry['feed']
            if entry['error']:
                title = _("%(channel)s calendar failing", channel=feed.channel_id.name)
                why = (feed.last_error or '').strip().splitlines()[0][:120] if feed.last_error else \
                    _("The calendar answers an error")
            else:
                title = _("%(channel)s calendar not read for %(ago)s", channel=feed.channel_id.name,
                          ago=self._tk_cr_hl_ago(ctx.now - entry['since']))
                why = _("Calendar read late")
            rows.append(ctx.row(
                'warn', 'system', title, sub=_("Feed of %(unit)s", unit=feed.unit_id.name),
                clock=_("since %(when)s", when=self._tk_cr_hl_when(ctx, entry['since'])),
                impact=_("double booking risk"), why=why, open=ctx.record(feed),
                sort=entry['since'].timestamp()))
        # webhooks given up or stuck
        webhooks = self._tk_cr_hl_webhooks(prop, ctx)
        for channel, entry in webhooks['channels'].items():
            failed = entry['failed']
            rows.append(ctx.row(
                'bad' if failed else 'warn', 'system',
                _("%(channel)s webhooks failing", channel=channel.name) if failed else
                _("%(channel)s webhooks waiting", channel=channel.name),
                sub=(entry['error'].strip().splitlines()[0][:120] if entry['error'] else
                     _("%(count)s changes not sent", count=failed + entry['stuck'])),
                clock=_("since %(when)s", when=self._tk_cr_hl_when(ctx, entry['since'])),
                impact=_("the channel may sell what is gone"),
                why=_("%(count)s webhooks failed, tries used up", count=failed) if failed else
                _("Not sent for over 30 min"),
                open=ctx.action('tk_resort.tk_resort_channel_event_action', domain=[('id', 'in', entry['ids'])],
                                name=_("Webhooks of %(channel)s", channel=channel.name)),
                sort=-(failed + entry['stuck'])))
        # e-mails in exception
        mails = self._tk_cr_hl_mails(ctx)
        if mails['total']:
            open_spec = False
            if self._tk_cr_hl_can(ctx, 'mail.action_view_mail_mail', 'mail.mail'):
                open_spec = ctx.action('mail.action_view_mail_mail', domain=[('state', '=', 'exception')],
                                       name=_("E-mails not sent"))
            elif 'tk.resort.reservation' in mails['by_model']:
                stays = self.env['mail.mail'].sudo().search_fetch(
                    [('state', '=', 'exception'), ('model', '=', 'tk.resort.reservation')], ['res_id'], limit=200)
                open_spec = ctx.action('tk_resort.tk_resort_reservation_action',
                                       domain=[('id', 'in', list(set(stays.mapped('res_id'))))],
                                       name=_("Stays whose e-mails were not sent"))
            if open_spec:
                today = mails['today']
                rows.append(ctx.row(
                    ctx.state('mail_fail', today) if today else 'note', 'system',
                    _("1 e-mail not sent") if mails['total'] == 1 else
                    _("%(count)s e-mails not sent", count=mails['total']),
                    sub=_("Last reason: %(reason)s", reason=mails['reason'][0][:120]) if mails['reason'] else '',
                    clock=_("last %(when)s", when=self._tk_cr_hl_when(ctx, mails['last'])),
                    impact=_("%(count)s today", count=today) if today else _("guests not told"),
                    why=_("E-mails that could not be sent"), open=open_spec, sort=-today))
        # data checks finding something
        for check in self._tk_cr_hl_checks(prop, ctx):
            if check['count'] and check['open']:
                rows.append(ctx.row(
                    check['sev'], 'system', check['title'], sub=check['hint'], clock=check['when'],
                    impact=check['detail'],
                    why=_("Data check: this should find nothing"), open=check['open'], sort=-check['count']))
        return rows[:ROWS]

    @api.model
    def _tk_cr_hl_names(self):
        """{external id: (short name, what is at stake when it does not run)} of the resort's jobs."""
        _ = self.env._
        return {
            'cron_tk_resort_night_audit': (_("Night audit (automatic)"), _("the business date stands still")),
            'cron_tk_resort_forecast': (_("Pace snapshot and forecast"), _("pace and forecast stand still")),
            'cron_tk_resort_ical_import': (_("Channel calendars"), _("double booking risk")),
            'cron_tk_resort_channel_webhooks': (_("Channel webhooks"), _("channels not told")),
            'cron_tk_resort_weather': (_("Weather alerts"), _("no weather alerts")),
            'cron_tk_resort_expire_holds': (_("Expire held bookings"), _("held units stay blocked")),
            'cron_tk_resort_release_blocks': (_("Release group blocks"), _("group blocks stay held")),
            'cron_tk_resort_finish_blocks': (_("Units back in service"), _("units stay blocked")),
            'cron_tk_resort_upsell_expire': (_("Upgrade offers expiry"), ''),
            'cron_tk_resort_online_checkin': (_("Online check-in invitations"), _("guests not invited")),
            'cron_tk_resort_owner_statements': (_("Owner statements"), _("owner statements wait")),
            'cron_tk_resort_purge_id_photos': (_("Purge ID photos (privacy)"), _("ID photos kept too long")),
            'cron_tk_resort_lost_found': (_("Lost and found clean-up"), ''),
            'cron_tk_resort_holidays': (_("Public holidays"), ''),
        }

    @api.model
    def _tk_cr_hl_stake(self, job):
        return job['stake']

    @api.model
    def _tk_cr_hl_can(self, ctx, xmlid, model):
        """The user may open `xmlid`: as the frame says, or, for a technical action whose menu shows in debug
        mode only, with the rights on its model (an administrator)."""
        if ctx.can_open(xmlid):
            return True
        return self.env[model].has_access('read') and bool(self.env.ref(xmlid, raise_if_not_found=False))

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_health(self, prop, ctx):
        jobs = self._tk_cr_hl_jobs(ctx)
        return {
            'tiles': self._tk_cr_hl_tiles(prop, ctx),
            'jobs': self._tk_cr_hl_jobs_card(ctx, jobs),
            'sync': self._tk_cr_hl_sync_card(prop, ctx),
            'mails': self._tk_cr_hl_mail_chart(ctx),
            'checks': self._tk_cr_hl_checks(prop, ctx),
            'install': self._tk_cr_hl_install(prop, ctx, jobs),
        }

    @api.model
    def _tk_cr_hl_mail_admin(self, ctx):
        """The user opens the e-mails themselves (an administrator); another manager opens the stays they were
        about (the rule of the rows)."""
        return self._tk_cr_hl_can(ctx, MAILS, 'mail.mail')

    @api.model
    def _tk_cr_hl_mail_days(self, ctx):
        """E-mails to recipients of the last 7 days (the property's days): {day: [sent, failed]}. For a manager
        who does not open the e-mails themselves, the messages of each day too (cache 'health.mail_messages')."""
        if 'health.mail_days' in ctx.cache:
            return ctx.cache['health.mail_days']
        days = ctx.dates(ctx.local_now.date() - timedelta(days=MAIL_DAYS - 1), MAIL_DAYS)
        counts = {day: [0, 0] for day in days}
        messages = {day: set() for day in days}
        admin = self._tk_cr_hl_mail_admin(ctx)
        Notification = self.env['mail.notification'].sudo().with_context(tz=ctx.tz.zone)
        # Odoo 18 cannot group by a related path (mail_message_id.date:day): group by the message, day in Python
        for message, status, count in Notification._read_group(
                [('notification_type', '=', 'email'), ('notification_status', 'in', SENT_STATES),
                 ('mail_message_id.date', '>=', ctx.utc(days[0]))],
                ['mail_message_id', 'notification_status'], ['__count']):
            if not message.date:
                continue
            day = pytz.utc.localize(message.date).astimezone(ctx.tz).date()
            if day in counts:
                counts[day][0 if status == 'sent' else 1] += count
                if not admin:
                    messages[day].add(message.id)
        ctx.cache['health.mail_days'] = counts
        ctx.cache['health.mail_messages'] = messages
        return counts

    @api.model
    def _tk_cr_hl_mail_opens(self, ctx):
        """What a click on the e-mails opens: ({day: open or False}, the open of the 7 days). An administrator
        opens the e-mails themselves (one per recipient, sent or failed, by the day of their message); another
        manager the stays they were about (none: not clickable)."""
        if 'health.mail_opens' in ctx.cache:
            return ctx.cache['health.mail_opens']
        _ = self.env._
        counts = self._tk_cr_hl_mail_days(ctx)
        days = list(counts)
        sent = {day for day in days if sum(counts[day])}
        if self._tk_cr_hl_mail_admin(ctx):
            def emails(first, last, name):
                return ctx.where('mail.notification', [
                    ('notification_type', '=', 'email'), ('notification_status', 'in', SENT_STATES),
                    ('mail_message_id.date', '>=', fields.Datetime.to_string(ctx.utc(first))),
                    ('mail_message_id.date', '<', fields.Datetime.to_string(ctx.utc(last + timedelta(days=1))))],
                    name, xmlid=EMAILS)
            opens = {day: emails(day, day, _("E-mails of %(day)s", day=ctx.date_label(day))) if day in sent else False
                     for day in days}
            week = emails(days[0], days[-1], _("E-mails, the last 7 days")) if sent else False
        else:
            messages = ctx.cache['health.mail_messages']
            found = set().union(*messages.values())
            about = {message.id: message.res_id for message in self.env['mail.message'].sudo().search_fetch(
                [('id', 'in', list(found)), ('model', '=', 'tk.resort.reservation')], ['res_id'])} if found else {}
            Stay = self.env['tk.resort.reservation']

            def stays(ids, name):
                stay_ids = sorted({about[message] for message in ids if message in about})
                return ctx.records(Stay.browse(stay_ids), name, xmlid=STAYS) if stay_ids else False
            opens = {day: stays(messages[day], _("Stays e-mailed on %(day)s", day=ctx.date_label(day)))
                     for day in days}
            week = stays(found, _("Stays e-mailed in the last 7 days"))
        ctx.cache['health.mail_opens'] = (opens, week)
        return opens, week

    @api.model
    def _tk_cr_hl_tiles(self, prop, ctx):
        _ = self.env._
        jobs = [job for job in self._tk_cr_hl_jobs(ctx) if job['state'] != 'off']
        wrong = [job for job in jobs if job['state'] in ('bad', 'warn')]
        failing = len([job for job in jobs if job['state'] == 'bad'])
        late = len(wrong) - failing
        state = ctx.state('cron_fail', failing + late)
        tiles = [{
            'key': 'jobs', 'book': 'crons', 'label': _("Scheduled jobs healthy"),
            'value': f"{len(jobs) - failing - late}/{len(jobs)}" if jobs else '—', 'state': state,
            'chip': ctx.chip(state, _("%(count)s failing", count=failing) if failing else
                             _("%(count)s late", count=late) if late else _("all ran")) if jobs else False,
            'sub': _("automatic jobs of the resort app"), 'series': [],
            # the jobs failing or late (every job when none is); scheduled actions are the administrator's
            'open': self._tk_cr_hl_jobs_open(ctx, wrong, _("Scheduled jobs failing or late")) if wrong else
            self._tk_cr_hl_jobs_open(ctx, jobs, _("Scheduled jobs of the resort app")),
        }]
        feeds = self._tk_cr_hl_feeds(prop, ctx)
        stale = len([feed for feed in feeds if feed['stale']])
        state = ctx.state('feed_stale', stale)
        tiles.append({
            'key': 'feeds', 'book': 'feeds', 'label': _("Channel calendars fresh"),
            'value': f"{len(feeds) - stale}/{len(feeds)}" if feeds else '—', 'state': state,
            'chip': ctx.chip(state, _("%(count)s late", count=stale) if stale else _("all fresh")) if feeds else False,
            'sub': _("read within twice their interval") if feeds else
            _("No channel calendar to read: calendars with an import address show here."),
            'series': [],
            # the calendars read late (every calendar when none is)
            'open': self._tk_cr_hl_feeds_open(ctx, [feed for feed in feeds if feed['stale']],
                                              _("Channel calendars read late")) if stale else
            self._tk_cr_hl_feeds_open(ctx, feeds, _("Channel calendars")),
        })
        mails = self._tk_cr_hl_mails(ctx)
        days = self._tk_cr_hl_mail_days(ctx)
        sent, failed = days[ctx.local_now.date()]
        state = ctx.state('mail_fail', mails['today'])
        tiles.append({
            'key': 'mail', 'book': 'mail', 'label': _("E-mails delivered today"),
            'value': ctx.pct(100.0 * sent / (sent + failed), 1) if sent + failed else '—', 'state': state,
            'chip': ctx.chip(state, _("%(count)s failed", count=mails['today'])),
            'sub': (_("1 e-mail sent") if sent == 1 else _("%(count)s e-mails sent", count=sent)) if sent + failed
            else _("No e-mail went out today."),
            'series': [values[0] for values in days.values()] if any(values[0] for values in days.values()) else [],
            'open': self._tk_cr_hl_mail_opens(ctx)[0][ctx.local_now.date()],   # today's, sent or failed
        })
        checks = self._tk_cr_hl_checks(prop, ctx)
        finding = len([check for check in checks if check['count']])
        state = ctx.state('data_checks', finding)
        tiles.append({
            'key': 'checks', 'book': 'checks', 'label': _("Data checks passing"),
            'value': f"{len(checks) - finding}/{len(checks)}", 'state': state,
            'chip': ctx.chip(state, _("%(count)s to fix", count=finding) if finding else _("clean")),
            'sub': _("rules that should find nothing"), 'series': [],
            # it counts rules, whose records are of several kinds (stays, outlet sessions, rate plans, units):
            # each count of the card below opens its own
            'open': False,
        })
        return tiles

    @api.model
    def _tk_cr_hl_jobs_open(self, ctx, jobs, name):
        """Open these scheduled jobs: only for who may open scheduled actions (an administrator), as the rows."""
        if not jobs or not self._tk_cr_hl_can(ctx, CRONS, 'ir.cron'):
            return False
        spec = ctx.records(self.env['ir.cron'].browse([job['id'] for job in jobs]), name, xmlid=CRONS)
        return dict(spec, context={'active_test': False})   # a job switched off is listed too

    @api.model
    def _tk_cr_hl_feeds_open(self, ctx, feeds, name):
        if not feeds or not ctx.can_read('tk.resort.ical.feed'):
            return False
        return ctx.records(self.env['tk.resort.ical.feed'].browse([entry['feed'].id for entry in feeds]), name,
                           xmlid=FEEDS)

    @api.model
    def _tk_cr_hl_jobs_card(self, ctx, jobs):
        _ = self.env._
        active = [job for job in jobs if job['state'] != 'off']
        failing = [job for job in active if job['state'] == 'bad']
        late = [job for job in active if job['state'] == 'warn']
        if not jobs:
            insight = ctx.insight('note', _("No scheduled job of the resort app is installed."))
        elif failing:
            insight = ctx.insight('bad', _("**%(count)s failing**: %(jobs)s.", count=len(failing), jobs='; '.join(
                f"{job['name']} ({job['note']})" for job in failing[:3])))
        elif len(late) > 2:
            oldest = max(late, key=lambda job: job['overdue'])
            insight = ctx.insight('bad', _("**%(count)s jobs late**, the oldest due %(ago)s ago: the job runner of "
                                           "the server may be stopped.", count=len(late),
                                           ago=self._tk_cr_hl_ago(oldest['overdue'])))
        elif late:
            insight = ctx.insight('warn', _("**%(count)s late**: %(jobs)s.", count=len(late), jobs='; '.join(
                f"{job['name']} ({job['note']})" for job in late)))
        else:
            insight = ctx.insight('good', _("Every job ran on time."))
        order = {'bad': 0, 'warn': 1, 'good': 2, 'off': 3}
        return {
            'question': _("The resort's %(count)s automatic jobs: last run, next run, failures in a row",
                          count=len(jobs)),
            'insight': insight,
            'rows': [{
                'id': job['id'], 'name': job['name'], 'state': job['state'], 'note': job['note'],
                'every': job['every'], 'last': job['last'], 'next': job['next'], 'open': job['open'],
                'aria': _("Open the scheduled job %(name)s", name=job['name']),
            } for job in sorted(jobs, key=lambda job: (order[job['state']], job['name']))],
        }

    @api.model
    def _tk_cr_hl_sync_card(self, prop, ctx):
        _ = self.env._
        feeds = self._tk_cr_hl_feeds(prop, ctx)
        webhooks = self._tk_cr_hl_webhooks(prop, ctx)
        rows = []
        by_channel = defaultdict(list)
        for entry in feeds:
            by_channel[entry['feed'].channel_id].append(entry)
        for channel, entries in by_channel.items():
            stale = [entry for entry in entries if entry['stale']]
            last = max((entry['feed'].last_import for entry in entries if entry['feed'].last_import), default=None)
            parts = [_("1 calendar") if len(entries) == 1 else _("%(count)s calendars", count=len(entries)),
                     _("read %(ago)s ago", ago=self._tk_cr_hl_ago(ctx.now - last)) if last else _("never read")]
            error = next((entry for entry in stale if entry['error'] and entry['feed'].last_error), None)
            if error:
                parts.append(_("%(unit)s: %(error)s", unit=error['feed'].unit_id.name,
                               error=error['feed'].last_error.strip().splitlines()[0][:80]))
            elif stale:
                parts.append(_("%(count)s read late", count=len(stale)))
            rows.append({
                'key': f'ical-{channel.id}', 'icon': 'calendar', 'name': channel.name, 'sub': ' · '.join(parts),
                'state': 'warn' if stale else 'good',
                'open': ctx.action('tk_resort.tk_resort_ical_feed_action',
                                   domain=[('channel_id', '=', channel.id), ('property_id', '=', prop.id)],
                                   name=_("Calendars of %(channel)s", channel=channel.name)),
            })
        for channel in self.env['tk.resort.channel'].sudo().search_fetch(
                [('kind', '=', 'api'), ('webhook_url', '!=', False)], ['name']):
            entry = webhooks['channels'].get(channel)
            last = webhooks['sent'].get(channel)
            if entry:
                text = _("%(count)s failed, tries used up", count=entry['failed']) if entry['failed'] else \
                    _("%(count)s waiting over 30 min", count=entry['stuck'])
            elif last:
                text = _("last sent %(ago)s ago", ago=self._tk_cr_hl_ago(ctx.now - last))
            else:
                text = _("nothing to send yet")
            rows.append({
                'key': f'api-{channel.id}', 'icon': 'globe',
                'state': 'bad' if entry and entry['failed'] else 'warn' if entry else 'good',
                'name': _("%(channel)s (webhooks)", channel=channel.name), 'sub': text,
                'open': ctx.action('tk_resort.tk_resort_channel_event_action',
                                   domain=[('channel_id', '=', channel.id), ('property_id', '=', prop.id)],
                                   name=_("Webhooks of %(channel)s", channel=channel.name)),
            })
        stale = [entry for entry in feeds if entry['stale']]
        if not rows:
            insight = ctx.insight('note', _("No channel is connected by calendar or webhook yet: each shows here "
                                            "with when it was last read."))
        elif stale:
            first = stale[0]
            if first['error'] and first['feed'].last_error:
                reason = first['feed'].last_error.strip().splitlines()[0][:80]
            else:
                reason = _("%(feed)s not read for %(ago)s", feed=first['feed'].name,
                           ago=self._tk_cr_hl_ago(ctx.now - first['since']))
            count = _("1 calendar") if len(stale) == 1 else _("%(count)s calendars", count=len(stale))
            insight = ctx.insight(ctx.state('feed_stale', len(stale)),
                                  _("**%(count)s** read late: %(reason)s. Bookings made there may not block our "
                                    "units.", count=count, reason=reason))
        elif any(row['state'] != 'good' for row in rows):
            insight = ctx.insight('warn', _("A channel manager is not told what changed: it may sell what is gone."))
        else:
            insight = ctx.insight('good', _("Every calendar was read on time, every webhook sent."))
        return {'rows': rows, 'insight': insight}

    @api.model
    def _tk_cr_hl_mail_chart(self, ctx):
        _ = self.env._
        days = self._tk_cr_hl_mail_days(ctx)
        sent = [values[0] for values in days.values()]
        failed = [values[1] for values in days.values()]
        total = sum(sent) + sum(failed)
        labels = [str(day) for day in days]
        if not total:
            return {'empty': _("No e-mail went out in the last 7 days: what is sent and what fails shows here."),
                    'labels': labels}
        opens = self._tk_cr_hl_mail_opens(ctx)[0]
        mean = total / len(days)
        if sum(failed):
            worst = max(days, key=lambda day: days[day][1])
            text = _("**%(share)s** of %(total)s e-mails failed in 7 days, most on %(day)s.",
                     share=ctx.pct(100.0 * sum(failed) / total, 1), total=total, day=ctx.date_label(worst))
            state = ctx.state('mail_fail', failed[-1]) if failed[-1] else 'warn'
        else:
            text = _("All **%(total)s** e-mails of the last 7 days went out, %(mean)s a day on average.",
                     total=total, mean=ctx.number(mean, 1))
            state = 'good'
        return {'empty': False, 'labels': labels, 'sent': sent, 'failed': failed, 'mean': round(mean, 1),
                'insight': ctx.insight(state, text),
                'opens': [opens[day] for day in days]}   # a day: its e-mails, sent or failed

    @api.model
    def _tk_cr_hl_install(self, prop, ctx, jobs):
        _ = self.env._
        Module = self.env['ir.module.module'].sudo()
        modules = {module.name: module for module in Module.search_fetch(
            [('name', 'in', ('tk_resort', 'tk_resort_enterprise'))], ['name', 'state', 'latest_version'])}
        app = modules.get('tk_resort')
        addon = modules.get('tk_resort_enterprise')
        Users = self.env['res.users'].sudo()

        def members(xmlid):
            group = self.env.ref(xmlid, raise_if_not_found=False)
            return set(Users.search([('groups_id', 'in', group.id)]).ids) if group else set()
        admins = members('base.group_system')
        managers = members('tk_resort.group_tk_resort_manager')
        desk = members('tk_resort.group_tk_resort_front_desk') - managers
        housekeeping = members('tk_resort.group_tk_resort_housekeeping') - managers - desk
        portal = members('tk_resort.group_tk_resort_hk_portal')
        self.env.cr.execute(SQL("SELECT coalesce(sum(file_size), 0) FROM ir_attachment WHERE type = 'binary'"))
        size = self.env.cr.fetchone()[0] or 0
        files = _("%(size)s GB", size=ctx.number(size / 1024 ** 3, 1)) if size >= 1024 ** 3 else \
            _("%(size)s MB", size=ctx.number(size / 1024 ** 2, 1))
        feeds = self._tk_cr_hl_feeds(prop, ctx)
        days = self._tk_cr_hl_mail_days(ctx)
        installed = addon and addon.state == 'installed'
        return {
            # what the installation is: no records behind these lines to open
            'rows': [
                {'label': _("Resort app"),
                 'value': _("Resort app %(version)s", version=app.latest_version) if app else '—'},
                {'label': _("Enterprise add-on"),
                 'value': _("Enterprise add-on %(version)s", version=addon.latest_version) if installed else
                 _("not installed")},
                {'label': _("Odoo modules installed"),
                 'value': ctx.number(Module.search_count([('state', '=', 'installed')]))},
                {'label': _("Users"),
                 'value': _("administrators\u00a0%(admins)s · managers\u00a0%(managers)s · "
                            "front\u00a0desk\u00a0%(desk)s · housekeeping\u00a0%(housekeeping)s · "
                            "portal\u00a0%(portal)s", admins=len(admins),
                            managers=len(managers), desk=len(desk), housekeeping=len(housekeeping),
                            portal=len(portal))},
                {'label': _("Files stored"), 'value': files},
            ],
            # the figures under it count records the cards above open: they open them too
            'minis': [
                {'value': ctx.number(len(jobs)), 'label': _("automatic jobs"),
                 'open': self._tk_cr_hl_jobs_open(ctx, jobs, _("Scheduled jobs of the resort app"))},
                {'value': ctx.number(len(feeds)), 'label': _("channel calendars"),
                 'open': self._tk_cr_hl_feeds_open(ctx, feeds, _("Channel calendars"))},
                {'value': ctx.number(sum(sum(values) for values in days.values())), 'label': _("e-mails in 7 days"),
                 'open': self._tk_cr_hl_mail_opens(ctx)[1]},
            ],
        }

    # ------------------------------------------------------------------ how it is made, the head's buttons

    @api.model
    def _tk_cr_book_health(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('crons', _("Scheduled jobs"),
                  _("jobs of the resort app failing (failures in a row) or late (the next run overdue by more than "
                    "its interval: 15 minutes at least, a day at most); jobs switched off are listed, not counted"),
                  _("The resort app's scheduled jobs: their failures in a row and since when, their last and next "
                    "run, how often they run"), 'cron_fail',
                  _("For administrators: the jobs failing or late (every job when none is); a row: its job")),
            entry('feeds', _("Channel sync"),
                  _("calendars with an import address not read within twice their interval, or whose last read "
                    "failed; webhooks given up, or waiting over 30 minutes"),
                  _("Channel calendars: when each was last read, how often, its last answer and error · channel "
                    "managers' webhooks: their state, next try and error"), 'feed_stale',
                  _("The calendars read late (every calendar when none is); a channel: its calendars or webhooks")),
            entry('mail', _("E-mails"),
                  _("failed today: e-mails not sent, made today; delivered: e-mails to recipients sent / (sent + "
                    "failed), today and by day over 7 days, against the 7-day mean"),
                  _("E-mails not sent: when they were made and why they failed · e-mails to each recipient: sent, "
                    "failed or bounced, by the day of their message"), 'mail_fail',
                  _("For administrators: the e-mails of today or of the day clicked, sent or failed; for other "
                    "managers: the stays they were about")),
            entry('checks', _("Data checks"),
                  _("rules that should find nothing, one search each: guests arriving in 7 days with no e-mail, "
                    "confirmed stays with no unit arriving in 3 days, stays in house past departure, point of sale "
                    "sessions open over 24 h, business date behind the calendar, rate plans with no cancellation "
                    "policy, units with no zone"),
                  _("Reservations: their state, dates, units and the guest's e-mail · outlet sessions: when they "
                    "opened · the property's business date · rate plans: their cancellation policy · units: their "
                    "housekeeping zone"), 'data_checks',
                  _("Each count and its Fix: the records the rule finds (the night audit for the business date)")),
            entry('install', _("The installation"),
                  _("versions of the resort app and its add-on, modules installed, users by role (each counted "
                    "once, in their highest role), files stored"),
                  _("Installed modules and their versions · users and their roles · the size of the files stored"),
                  None, _("Nothing: these lines describe the installation; its jobs, calendars and e-mails open "
                          "as above")),
        ]

    @api.model
    def _tk_cr_actions_health(self):
        _ = self.env._
        return [
            {'label': _("Scheduled actions"), 'icon': 'pulse', 'xmlid': 'base.ir_cron_act', 'primary': True},
            {'label': _("Channel calendars"), 'icon': 'calendar', 'xmlid': 'tk_resort.tk_resort_ical_feed_action'},
            {'label': _("Technical: e-mails"), 'icon': 'receipt', 'xmlid': 'mail.action_view_mail_mail'},
            {'label': _("Resort configuration"), 'icon': 'grid',
             'xmlid': 'tk_resort.tk_resort_config_settings_action'},
        ]