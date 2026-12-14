# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room: the master console of a property, live through the bus.

A left menu of branches (front desk, revenue, rooms, services, finance, guests, owners, system health), each with
its signals (a figure against one map of limits), its "needs attention" rows, its figures and its actions; an
Overview that gathers them; and "How numbers are made", the book of every figure.

The screen reads one route, /tk_resort/control_room/data (controllers/insight/control_room.py), which builds
the console from this model's parts. This file is the frame. Each branch lives in its own file,
`models/insight/control_room/<branch>.py`, and adds methods to this model by `_inherit` (a branch not there yet is
simply not shown):

- `_tk_cr_branches()`: its entry in the menu (super() + one dict, see below);
- `_tk_cr_<branch>(prop, ctx)`: its figures, the payload its screen draws;
- `_tk_cr_signals_<branch>(prop, ctx)`: its signals [ctx.signal(...)], for its badge and the resort's health;
- `_tk_cr_queue_<branch>(prop, ctx)`: its rows needing attention [ctx.row(...)];
- `_tk_cr_book_<branch>()`: how its figures are made [ctx-free dicts, see `_tk_cr_book_entry`];
- `_tk_cr_actions_<branch>()`: the buttons of its head [{'label', 'icon', 'xmlid', 'primary', 'context'}].

`ctx` (ConsoleContext) carries what every branch needs, worked out once per call: the business date, the
property's day in UTC, the sellable units, the month, and helpers. Every figure a user can click carries an `open`:
`ctx.records(records, name)` (exactly the records behind it), `ctx.where(model, domain, name)`, `ctx.record(rec)`
or `ctx.action(xmlid, domain)`. The contract for branch authors is in
CR_CONTRACT.md (kept with the project notes)."""
import logging
from collections import defaultdict
from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models
from odoo.modules import module as odoo_module
from odoo.tools.misc import format_date, formatLang

_logger = logging.getLogger(__name__)

CHANNEL = 'tk_resort/control_room'
SCORE = {'good': 100, 'warn': 60, 'bad': 20}
SEVERITIES = ('bad', 'warn', 'note')
SOLD_STATES = ('confirmed', 'checked_in', 'checked_out')
LAST_YEAR = 364          # days back to the same weekday a year before
STAYS = 'tk_resort.tk_resort_reservation_action'     # the views a click on stays opens
FOLIOS = 'tk_resort.tk_resort_folio_action'


class ConsoleContext:
    """What every branch needs for one call of the console. Built once by `tk_console`; branches read it and may
    memoise their own queries in `cache` (shared by the payload, the signals and the queue of one call).

    Attributes: env, console (the model), prop, currency, tz, day (the business date), tomorrow, now (UTC, naive),
    local_now (aware, the property's time), day_start / day_end (the property's day in UTC, naive),
    month_start, month_nights (nights closed this month: month_start .. day - 1), last_month_start,
    last_month_end (exclusive, the same number of nights), units_total (units of the property, a multi-key
    villa's keys left out), sellable (units for sale tonight: out of order left out), out_of_order,
    thresholds, kinds, branches (keys of the branches this user sees), cache."""

    def __init__(self, console, prop):
        self.env = console.env
        self.console = console
        self.prop = prop
        self.currency = prop.currency_id
        self.tz = pytz.timezone(prop.tz or 'UTC')
        self.day = prop.business_date
        self.tomorrow = self.day + timedelta(days=1)
        self.now = fields.Datetime.now()
        self.local_now = pytz.utc.localize(self.now).astimezone(self.tz)
        self.day_start = self.utc(self.day)
        self.day_end = self.utc(self.tomorrow)
        self.month_start = self.day.replace(day=1)
        self.month_nights = (self.day - self.month_start).days
        self.last_month_start = (self.month_start - timedelta(days=1)).replace(day=1)
        self.last_month_end = min(self.last_month_start + timedelta(days=self.month_nights), self.month_start)
        self.thresholds = console._tk_cr_thresholds()
        self.kinds = console._tk_cr_kinds()
        self.branches = []
        self.cache = {}
        self._can_open = {}
        self._capacity = {}
        self._sold = {}
        units = self.env['tk.resort.unit'].sudo()._read_group(
            [('property_id', '=', prop.id), ('parent_id', '=', False)], ['unit_type_id'], ['__count'])
        self.units_by_type = {unit_type.id: count for unit_type, count in units}
        self.units_total = sum(self.units_by_type.values())
        self.sellable = self.capacity([self.day])[self.day]
        self.out_of_order = self.units_total - self.sellable

    # ------------------------------------------------------------------ time

    def utc(self, day, hour=0.0):
        """The property's local `day` at `hour` (a float, 14.5 = 14:30), in UTC, naive: for datetime fields."""
        minutes = round((hour or 0.0) * 60)
        local = datetime.combine(day, time.min) + timedelta(minutes=minutes)
        return self.tz.localize(local).astimezone(pytz.utc).replace(tzinfo=None)

    def local(self, value):
        """A UTC datetime (naive) in the property's time (aware)."""
        return pytz.utc.localize(value).astimezone(self.tz) if value else value

    def arrival_hour(self, stay):
        """When a stay is expected (a float hour, 14.5 = 14:30): its expected arrival ("14:30"), else the
        property's check-in time."""
        if stay.tk_expected_arrival:
            hour, minute = stay.tk_expected_arrival.split(':')
            return int(hour) + int(minute) / 60.0
        return self.prop.check_in_time

    def dates(self, start, count):
        return [start + timedelta(days=offset) for offset in range(count)]

    # ------------------------------------------------------------------ units: for sale, sold, occupancy

    def capacity(self, dates):
        """{date: units for sale}: the property's units (a villa's keys left out, as the forecast counts them)
        minus those out of order that night. Out of service still counts as for sale."""
        missing = [day for day in dates if day not in self._capacity]
        if missing:
            down = defaultdict(int)
            blocks = self.env['tk.resort.unit.block'].sudo().search_fetch([
                ('property_id', '=', self.prop.id), ('kind', '=', 'out_of_order'), ('state', '!=', 'cancelled'),
                ('unit_id.parent_id', '=', False), ('date_from', '<=', max(missing)), ('date_to', '>', min(missing))],
                ['date_from', 'date_to'])
            for block in blocks:
                for day in missing:
                    if block.date_from <= day < block.date_to:
                        down[day] += 1
            for day in missing:
                self._capacity[day] = max(self.units_total - down[day], 0)
        return {day: self._capacity[day] for day in dates}

    def sold(self, dates):
        """{date: units sold that night} from the reserved nights (confirmed, in house or checked out)."""
        missing = [day for day in dates if day not in self._sold]
        if missing:
            groups = self.env['tk.resort.reservation.night'].sudo()._read_group([
                ('property_id', '=', self.prop.id), ('date', 'in', missing),
                ('line_id.state', 'in', SOLD_STATES)], ['date:day'], ['__count'])
            found = {day: count for day, count in groups}
            for day in missing:
                self._sold[day] = found.get(day, 0)
        return {day: self._sold[day] for day in dates}

    def occupancy(self, dates):
        """{date: occupancy % (a float), or None when nothing is for sale}."""
        capacity, sold = self.capacity(dates), self.sold(dates)
        return {day: (100.0 * sold[day] / capacity[day] if capacity[day] else None) for day in dates}

    def history(self, dates):
        """{date: occupancy % that night as it happened, or None}: the nightly snapshot at lead 0 (what was sold
        that night, counted at the time), else the reserved nights against today's units for sale."""
        groups = self.env['tk.resort.kpi.snapshot'].sudo()._read_group([
            ('property_id', '=', self.prop.id), ('stay_date', 'in', list(dates)), ('lead', '=', 0)],
            ['stay_date:day'], ['sold:sum', 'capacity:sum'])
        found = {day: (100.0 * sold / capacity if capacity else None) for day, sold, capacity in groups}
        rest = [day for day in dates if day not in found]
        if rest:
            sold = self.sold(rest)
            capacity = self.capacity(rest)
            for day in rest:
                found[day] = 100.0 * sold[day] / capacity[day] if sold[day] and capacity[day] else None
        return {day: found.get(day) for day in dates}

    def last_year(self, dates):
        """{date: occupancy % of the same weekday a year before (364 days), or None}."""
        back = {day: day - timedelta(days=LAST_YEAR) for day in dates}
        history = self.history(list(back.values()))
        return {day: history[back[day]] for day in dates}

    # ------------------------------------------------------------------ words and numbers

    def money(self, amount, digits=0):
        return formatLang(self.env, amount or 0.0, currency_obj=self.currency,
                          rounding_unit='units' if not digits else 'decimals')

    def pct(self, value, digits=0):
        return self.env._("%(value)s%%", value=formatLang(self.env, value or 0.0, digits=digits))

    def number(self, value, digits=0):
        return formatLang(self.env, value or 0.0, digits=digits)

    def signed(self, value, digits=0):
        """+5 or −5 (a real minus sign)."""
        text = formatLang(self.env, abs(value or 0.0), digits=digits)
        return f"+{text}" if (value or 0) >= 0 else f"−{text}"

    def points(self, value):
        return self.env._("%(points)s pts", points=self.signed(round(value or 0)))

    def date_label(self, day, pattern='EEE d MMM'):
        return format_date(self.env, day, date_format=pattern) if day else ''

    def time_label(self, hour):
        minutes = round((hour or 0.0) * 60)
        return f'{minutes // 60 % 24:02d}:{minutes % 60:02d}'

    # ------------------------------------------------------------------ access and links

    def can_read(self, model):
        return self.env[model].has_access('read')

    def has_groups(self, groups):
        return self.env.user.has_groups(groups)

    def can_open(self, xmlid):
        """The action exists and this user may run it (its groups, its model, the menus leading to it)."""
        if xmlid not in self._can_open:
            self._can_open[xmlid] = self.console._tk_cr_can_open(xmlid)
        return self._can_open[xmlid]

    def record(self, record):
        """Open a record (its form)."""
        return {'res_model': record._name, 'res_id': record.id} if record else False

    def records(self, records, name, xmlid=None):
        """Open exactly `records`, the records behind a figure (their list; the form when there is one): a count
        figure reads len(records). `xmlid`: an action of that model whose views to use. No records: False, a
        figure with nothing behind it is not clickable."""
        if not records:
            return False
        spec = {'model': records._name, 'ids': records.ids, 'name': name}
        if xmlid:
            spec['xmlid'] = xmlid
        return spec

    def where(self, model, domain, name, xmlid=None):
        """Open the records of `model` matching `domain`: the records behind a figure when they are too many to
        list one by one (a month of folio lines)."""
        spec = {'model': model, 'domain': domain, 'name': name}
        if xmlid:
            spec['xmlid'] = xmlid
        return spec

    def stays_on(self, dates, name, domain=None):
        """Open the stays sold on `dates` (one night or several; confirmed, in house or checked out): the records
        behind an occupancy figure (False when none). `domain`: more conditions on the nights, e.g. a unit type
        [('line_id.unit_type_id', '=', type_id)]."""
        nights = self.env['tk.resort.reservation.night'].sudo().search_fetch(
            [('property_id', '=', self.prop.id), ('date', 'in', list(dates)), ('line_id.state', 'in', SOLD_STATES)]
            + list(domain or []), ['reservation_id'])
        return self.records(nights.reservation_id.with_env(self.env), name, xmlid=STAYS)

    def stays_by_night(self, dates, name):
        """{date: the open of the stays sold that night, or False when none}, in one query: the points of a chart
        of nights. `name(date)`: the title of the window a click opens."""
        found = dict(self.env['tk.resort.reservation.night'].sudo()._read_group(
            [('property_id', '=', self.prop.id), ('date', 'in', list(dates)), ('line_id.state', 'in', SOLD_STATES)],
            ['date:day'], ['reservation_id:array_agg']))   # Odoo 18: no array_agg_distinct, deduplicated below
        return {day: {'model': 'tk.resort.reservation', 'ids': sorted(set(found[day])), 'name': name(day), 'xmlid': STAYS}
                if found.get(day) else False for day in dates}

    def folios_with(self, line_domain, name):
        """Open the folios holding the postings of `line_domain`: the records behind a money figure (a posting
        shows on its folio)."""
        return self.where('tk.resort.folio', [('line_ids', 'any', list(line_domain))], name, xmlid=FOLIOS)

    def action(self, xmlid, domain=None, context=None, name=None):
        """Open an existing action, with a domain (a list of the records meant) and a context if given."""
        spec = {'xmlid': xmlid}
        if domain is not None:
            spec['domain'] = domain
        if context:
            spec['context'] = context
        if name:
            spec['name'] = name
        return spec

    # ------------------------------------------------------------------ the parts a branch returns

    def state(self, key, value):
        return self.console._tk_cr_state(key, value, self.thresholds)

    def signal(self, key, label, value, text):
        """One signal: a figure against its limits in the thresholds map (`key`). `value` None: no data yet,
        left out of the health."""
        return {'key': key, 'label': label, 'value': value, 'text': text,
                'state': self.state(key, value) if value is not None else 'none'}

    def row(self, sev, kind, title, sub='', clock='', impact='', why='', open=False, sort=0.0, ref='', topic=''):
        """One row needing attention. `sev`: bad (act now), warn (watch), note (good to know); `kind`: a key of
        `kinds` (its icon); `open`: ctx.record(...) or ctx.action(...); `sort`: smaller comes first. `topic` with
        `ref`: the same issue raised by two branches (a guest's room not ready, for the front desk and for
        housekeeping) shows once in the Overview, the most urgent; each branch keeps its own."""
        return {'sev': sev, 'kind': kind, 'kind_label': self.kinds.get(kind, kind), 'title': title, 'sub': sub,
                'clock': clock, 'impact': impact, 'why': why, 'open': open, 'sort': sort, 'ref': ref,
                'topic': topic}

    def insight(self, state, text):
        """The one line under a chart's title: `state` good, warn, bad or note; **bold** parts allowed."""
        return {'state': state, 'text': text}

    def chip(self, state, text):
        return {'state': state, 'text': text}


class TkResortControlRoom(models.AbstractModel):
    _name = 'tk.resort.control.room'
    _description = 'Control Room'

    # ------------------------------------------------------------------ registry

    @api.model
    def _tk_cr_branches(self):
        """The branches of the menu. A branch file adds its own entry:

            return super()._tk_cr_branches() + [{'key': 'revenue', 'sequence': 20, 'icon': 'trend',
                'label': self.env._("Revenue"), 'sub': self.env._("Pace, channels, rates, forecast, cancellations"),
                'groups': 'tk_resort.group_tk_resort_revenue'}]

        `groups`: who sees it (any of these groups); a method `_tk_cr_visible_<key>(prop, ctx)` may say more (a
        feature switched off)."""
        return []

    @api.model
    def _tk_cr_thresholds(self):
        """One map of limits for every signal, chip and line of the console: {key: {'warn', 'bad', 'dir', 'src'}}.
        `dir` lower: low is bad (state bad at or below `bad`); higher: high is bad. A branch may add its own keys
        (super() then update)."""
        _ = self.env._
        return {
            'health': {'warn': 80, 'bad': 60, 'dir': 'lower', 'src': _("health score out of 100")},
            'occupancy': {'warn': 75, 'bad': 60, 'dir': 'lower', 'src': _("assumption: break-even near 60%")},
            'pace': {'warn': -3, 'bad': -8, 'dir': 'lower', 'src': _("points vs last year at the same lead")},
            'revpar_var': {'warn': -3, 'bad': -8, 'dir': 'lower', 'src': _("% vs last month")},
            'commission': {'warn': 12, 'bad': 16, 'dir': 'higher', 'src': _("commission % of room revenue")},
            'forecast_err': {'warn': 8, 'bad': 12, 'dir': 'higher', 'src': _("% error of the 14-day forecast")},
            'rate_cov': {'warn': 98, 'bad': 95, 'dir': 'lower', 'src': _("% of the next 90 nights priced and open")},
            'cancel': {'warn': 12, 'bad': 20, 'dir': 'higher', 'src': _("% of bookings cancelled (90 days)")},
            'ready': {'warn': 85, 'bad': 70, 'dir': 'lower', 'src': _("% of arrivals with a ready room when due")},
            'online': {'warn': 35, 'bad': 20, 'dir': 'lower', 'src': _("% of arrivals registered online first")},
            'sla': {'warn': 10, 'bad': 20, 'dir': 'higher', 'src': _("% of requests past their promised time")},
            'insp_fail': {'warn': 8, 'bad': 15, 'dir': 'higher', 'src': _("% of inspections failed")},
            'clean_over': {'warn': 10, 'bad': 25, 'dir': 'higher', 'src': _("% over the cleaning standard")},
            'ooo': {'warn': 1, 'bad': 3, 'dir': 'higher', 'src': _("units out of order")},
            'spa_util': {'warn': 55, 'bad': 40, 'dir': 'lower', 'src': _("% of therapist hours booked")},
            'act_fill': {'warn': 60, 'bad': 40, 'dir': 'lower', 'src': _("% of activity seats filled")},
            'leakage': {'warn': 5, 'bad': 10, 'dir': 'higher', 'src': _("% of package value beyond allowance")},
            'ledger60': {'warn': 20, 'bad': 35, 'dir': 'higher', 'src': _("% of open invoices over 60 days")},
            'deposit': {'warn': 50, 'bad': 30, 'dir': 'lower', 'src': _("% of next-7-day stay value secured")},
            'dso': {'warn': 45, 'bad': 60, 'dir': 'higher', 'src': _("days to collect")},
            'balance_out': {'warn': 500, 'bad': 1000, 'dir': 'higher',
                            'src': _("owed at departure, no card on file (in the company currency)")},
            'rating': {'warn': 4.5, 'bad': 4.2, 'dir': 'lower', 'src': _("review target 4.5 / 5")},
            'reply': {'warn': 80, 'bad': 60, 'dir': 'lower', 'src': _("% of reviews answered within 48 h")},
            'low_share': {'warn': 5, 'bad': 10, 'dir': 'higher', 'src': _("% of reviews at 1–2 / 5")},
            'owner_gap': {'warn': -10, 'bad': -20, 'dir': 'lower', 'src': _("weakest owner unit vs resort, points")},
            'cron_fail': {'warn': 1, 'bad': 2, 'dir': 'higher', 'src': _("scheduled jobs failing")},
            'feed_stale': {'warn': 1, 'bad': 3, 'dir': 'higher',
                           'src': _("calendars not read in twice their interval")},
            'mail_fail': {'warn': 1, 'bad': 10, 'dir': 'higher', 'src': _("guest e-mails failed today")},
            'data_checks': {'warn': 1, 'bad': 4, 'dir': 'higher', 'src': _("data checks finding something")},
        }

    @api.model
    def _tk_cr_state(self, key, value, thresholds=None):
        """good, warn or bad: `value` against its limits (good when the key has none)."""
        limits = (thresholds or self._tk_cr_thresholds()).get(key)
        if not limits or value is None:
            return 'good'
        if limits['dir'] == 'lower':
            return 'bad' if value <= limits['bad'] else 'warn' if value <= limits['warn'] else 'good'
        return 'bad' if value >= limits['bad'] else 'warn' if value >= limits['warn'] else 'good'

    @api.model
    def _tk_cr_kinds(self):
        """The kinds of rows needing attention (each has its icon and tint on the screen)."""
        _ = self.env._
        return {'arrivals': _("Arrivals"), 'guests': _("Guests"), 'money': _("Money"), 'rooms': _("Rooms"),
                'channels': _("Channels"), 'packages': _("Packages"), 'services': _("Services"),
                'owners': _("Owners"), 'system': _("System")}

    @api.model
    def _tk_cr_ctx(self, prop):
        return ConsoleContext(self, prop)

    def _tk_cr_call(self, prefix, key, prop=None, ctx=None, default=None):
        """Call `_tk_cr_<prefix><key>` if a branch defines it. A branch that fails is logged and left out, so the
        console still opens (tests let it fail)."""
        method = getattr(self, f'_tk_cr_{prefix}{key}', None)
        if method is None:
            return default
        args = (prop, ctx) if prop is not None else ()
        if odoo_module.current_test:
            return method(*args)
        try:
            with self.env.cr.savepoint(flush=False):
                return method(*args)
        except Exception:
            _logger.exception("Control Room: %s of branch %s failed", prefix or 'payload', key)
            return default

    @api.model
    def _tk_cr_visible_branches(self, prop, ctx):
        branches = []
        for branch in sorted(self._tk_cr_branches(), key=lambda b: (b.get('sequence', 50), b['key'])):
            if branch.get('groups') and not self.env.user.has_groups(branch['groups']):
                continue
            if self._tk_cr_call('visible_', branch['key'], prop, ctx, default=True) is False:
                continue
            branches.append(dict(branch))
        return branches

    @api.model
    def _tk_cr_can_open(self, xmlid):
        """The action exists and this user may run it: its groups, its model's access (create for a wizard),
        and, when menus lead to it, one of them shown to this user (a housekeeper's hidden Front Desk counts)."""
        action = self.env.ref(xmlid, raise_if_not_found=False)
        if not action or not action._name.startswith('ir.actions.'):
            return False
        action = action.sudo()
        groups = action.groups_id if 'groups_id' in action._fields else self.env['res.groups']
        if groups and not groups & self.env.user.groups_id:
            return False
        model = action.res_model if action._name == 'ir.actions.act_window' else \
            action.model_name if action._name == 'ir.actions.server' else False
        if model and model in self.env:
            Model = self.env[model]
            if not Model.has_access('create' if Model._transient else 'read'):
                return False
        Menu = self.env['ir.ui.menu']
        menus = Menu.sudo().search([('action', '=', f'{action._name},{action.id}')])
        if not menus:
            return True
        hidden = {str(menu_id) for menu_id in Menu._load_menus_blacklist()}
        visible = menus.with_env(self.env)._filter_visible_menus()
        return any(not hidden & set(menu.sudo().parent_path.split('/')) for menu in visible)

    @api.model
    def _tk_cr_actions(self, key, ctx):
        actions = self._tk_cr_call('actions_', key, default=[]) or []
        return [action for action in actions if ctx.can_open(action['xmlid'])]

    # ------------------------------------------------------------------ the console's parts

    @api.model
    def _tk_cr_sort_rows(self, rows):
        order = {sev: index for index, sev in enumerate(SEVERITIES)}
        return sorted(rows, key=lambda row: (order.get(row['sev'], 3), row.get('sort') or 0.0, row['title']))

    @api.model
    def _tk_cr_one_per_issue(self, rows, branch_order):
        """Sorted rows, each issue once: of the rows of one `topic` and `ref` (one issue seen by several branches),
        the most urgent stays; at equal urgency, the row of the branch first in the menu (`branch_order`)."""
        order = {sev: index for index, sev in enumerate(SEVERITIES)}
        place = {key: index for index, key in enumerate(branch_order)}
        best = {}
        for index, row in enumerate(rows):
            if row.get('topic') and row.get('ref'):
                rank = (order.get(row['sev'], 3), place.get(row.get('branch'), len(place)), index)
                key = (row['topic'], row['ref'])
                if key not in best or rank < best[key][0]:
                    best[key] = (rank, index)
        keep = {index for _rank, index in best.values()}
        return [row for index, row in enumerate(rows)
                if not (row.get('topic') and row.get('ref')) or index in keep]

    @api.model
    def _tk_cr_health_score(self, branches):
        """The resort's health: the mean of every signal of the branches shown (on track 100, watch 60, act now
        20), and the branches to look at, the worst first, each with its worst signal."""
        signals = [signal for branch in branches for signal in branch['signals'] if signal['state'] != 'none']
        if not signals:
            return {'score': None, 'state': 'none', 'watch': [], 'calm': 0, 'measured': 0}
        score = round(sum(SCORE[signal['state']] for signal in signals) / len(signals))
        rank = {'bad': 0, 'warn': 1}
        watch = sorted((branch for branch in branches if branch['state'] in rank),
                       key=lambda b: (rank[b['state']], -b['badge'], b.get('sequence', 50)))
        measured = [branch for branch in branches if branch['state'] != 'none']
        return {
            'score': score, 'state': self._tk_cr_state('health', score),
            'watch': [{'key': branch['key'], 'label': branch['label'], 'state': branch['state'],
                       'signal': next(s for s in branch['signals'] if s['state'] == branch['state'])}
                      for branch in watch],
            'calm': len(measured) - len(watch), 'measured': len(measured),
        }

    @api.model
    def _tk_cr_user(self):
        user = self.env.user
        role = self.env._("Manager") if user.has_group('tk_resort.group_tk_resort_manager') else \
            self.env._("Revenue") if user.has_group('tk_resort.group_tk_resort_revenue') else \
            self.env._("Front desk") if user.has_group('tk_resort.group_tk_resort_front_desk') else \
            self.env._("Resort team")
        initials = ''.join(part[0] for part in (user.name or '?').split()[:2]).upper()
        return {'id': user.id, 'name': user.name, 'initials': initials, 'role': role}

    @api.model
    def _tk_cr_header(self, prop, ctx):
        """The property as the head and the photo card show it."""
        has_photo = bool(prop.with_context(bin_size=True).image_128)
        audit = self.env._("night audit at %(hour)s", hour=ctx.time_label(prop.tk_night_audit_hour)) \
            if prop.tk_night_audit_auto else self.env._("night audit by hand")
        return {
            'id': prop.id, 'name': prop.name, 'short': prop.name, 'code': prop.code,
            'business_date': fields.Date.to_string(ctx.day),
            'business_date_label': ctx.date_label(ctx.day, 'EEEE d MMMM'),
            'currency': {'id': ctx.currency.id, 'symbol': ctx.currency.symbol, 'position': ctx.currency.position,
                         'digits': ctx.currency.decimal_places},
            'photo': f'/web/image/tk.resort.property/{prop.id}/image_1024?unique={int(prop.write_date.timestamp())}'
                     if has_photo else False,
            'weather': self._tk_cr_weather(prop, ctx),
            'audit': audit,
            'check_in': ctx.time_label(prop.check_in_time),
            'sellable': ctx.sellable, 'units': ctx.units_total, 'out_of_order': ctx.out_of_order,
            'tz': prop.tz,
        }

    @api.model
    def _tk_cr_weather(self, prop, ctx):
        """The weather now, from the forecast the activities already fetch (MET Norway): read from its cache,
        never fetched here. False when the property has none."""
        cached = prop.sudo()
        if not cached.tk_weather_enabled or not cached.tk_weather_data:
            return False
        try:
            import json
            series = json.loads(cached.tk_weather_data).get('properties', {}).get('timeseries', [])
        except ValueError:
            return False
        best = None
        for step in series:
            when = datetime.fromisoformat(step['time'].replace('Z', '+00:00')).replace(tzinfo=None)
            if best is None or abs((when - ctx.now).total_seconds()) < abs((best[0] - ctx.now).total_seconds()):
                best = (when, step)
        if not best or abs((best[0] - ctx.now).total_seconds()) > 3 * 3600:
            return False
        data = best[1].get('data', {})
        details = data.get('instant', {}).get('details', {})
        period = data.get('next_1_hours') or data.get('next_6_hours') or {}
        symbol = (period.get('summary', {}).get('symbol_code') or '').split('_')[0]
        words = self._tk_cr_weather_words()
        temperature = details.get('air_temperature')
        wind = details.get('wind_speed')
        parts = []
        if temperature is not None:
            parts.append(f"{round(temperature)}°")
        if symbol in words:
            parts.append(words[symbol])
        if wind is not None:
            parts.append(self.env._("wind %(speed)s km/h", speed=round(wind * 3.6)))
        return {'text': ' · '.join(parts), 'symbol': symbol, 'credit': self.env._("Weather: MET Norway (CC BY 4.0)")}

    @api.model
    def _tk_cr_weather_words(self):
        _ = self.env._
        return {
            'clearsky': _("clear sky"), 'fair': _("fair"), 'partlycloudy': _("partly cloudy"), 'cloudy': _("cloudy"),
            'fog': _("fog"), 'lightrain': _("light rain"), 'rain': _("rain"), 'heavyrain': _("heavy rain"),
            'lightrainshowers': _("light showers"), 'rainshowers': _("showers"), 'heavyrainshowers': _("heavy showers"),
            'rainandthunder': _("rain and thunder"), 'rainshowersandthunder': _("showers and thunder"),
            'lightsnow': _("light snow"), 'snow': _("snow"), 'heavysnow': _("heavy snow"),
            'snowshowers': _("snow showers"), 'sleet': _("sleet"), 'sleetshowers': _("sleet showers"),
        }

    # ------------------------------------------------------------------ how numbers are made

    @api.model
    def _tk_cr_book_entry(self, key, name, formula, source, threshold=None, opens=''):
        """One line of the book, in plain words: `source` says which records and what of them a figure reads (no
        model or field names: users read it); `opens` what a click on the figure opens."""
        return {'key': key, 'name': name, 'formula': formula, 'source': source, 'threshold': threshold,
                'opens': opens}

    @api.model
    def _tk_cr_book(self, branches):
        book = []
        tiers = [('overview', self.env._("Overview"))] + [(b['key'], b['label']) for b in branches]
        for key, label in tiers:
            for entry in self._tk_cr_call('book_', key, default=[]) or []:
                book.append(dict(entry, tier=label, branch=key))
        return book

    # ------------------------------------------------------------------ live

    @api.model
    def _tk_notify(self):
        """Something changed that the console shows: it reloads (debounced on the screen)."""
        self.env['bus.bus']._sendone(self.env.ref('tk_resort.group_tk_resort_user'), CHANNEL, {})


class IrUiMenu(models.Model):
    _inherit = 'ir.ui.menu'

    @api.model
    def load_menus(self, debug):
        """The Resort app opens on the Control Room for its managers; everyone else keeps their first screen (the
        Tape Chart, or Housekeeping for a housekeeper). The menus are cached per user: the cached dict is never
        changed, the app's entry is copied."""
        menus = super().load_menus(debug)
        root = self.env.ref('tk_resort.tk_resort_menu_root', raise_if_not_found=False)
        action = self.env.ref('tk_resort.tk_resort_control_room_action', raise_if_not_found=False)
        if root and action and root.id in menus and self.env.user.has_group('tk_resort.group_tk_resort_manager'):
            menus = dict(menus)
            menus[root.id] = dict(menus[root.id], action_id=action.id, action_model=action._name,
                                  action_path=action.sudo().path or False)
        return menus


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    def write(self, vals):
        res = super().write(vals)
        if 'state' in vals:
            self.env['tk.resort.control.room']._tk_notify()
        return res


class TkResortGuestRequest(models.Model):
    _inherit = 'tk.resort.guest.request'

    @api.model_create_multi
    def create(self, vals_list):
        requests = super().create(vals_list)
        self.env['tk.resort.control.room']._tk_notify()
        return requests

    def write(self, vals):
        res = super().write(vals)
        if 'state' in vals:
            self.env['tk.resort.control.room']._tk_notify()
        return res