# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Owners branch: the units that belong to owners against the resort this month, the nights the
owners stayed against what their contracts allow, how the rental revenue of pool and revenue-share units is shared,
and the owners' share on the last statements. Shown when the Owners feature is on and the property has a contract
that runs (or ran). Every figure opens the records behind it: the stays it counts, the statements it adds up, the
folios of the postings a share of the rental pool is made of."""
from collections import defaultdict
from datetime import date

from odoo import api, models

from odoo.addons.tk_resort.models.insight.tk_resort_control_room import SOLD_STATES, STAYS

RUNNING = ('active', 'ended')
STATEMENT_DAYS = 7      # last month's statements still in draft after the 7th: a row needing attention
SPARK_MONTHS = 6        # the owners' share tile: the payouts of the last 6 statement months
STATEMENTS = 'tk_resort.tk_resort_owner_statement_action'   # the views a click on statements opens


class TkResortControlRoomOwners(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'owners', 'sequence': 70, 'icon': 'key', 'label': self.env._("Owners"),
            'sub': self.env._("Owner units, nights, rental pool"),
            'groups': 'tk_resort.group_tk_resort_front_desk,tk_resort.group_tk_resort_manager',
        }]

    @api.model
    def _tk_cr_visible_owners(self, prop, ctx):
        """Only with the Owners feature on and a contract of this property that runs or ran."""
        return ctx.has_groups('tk_resort.group_tk_resort_feature_owners') and bool(
            self.env['tk.resort.owner.contract'].search_count(
                [('property_id', '=', prop.id), ('state', 'in', RUNNING)], limit=1))

    @api.model
    def _tk_cr_actions_owners(self):
        _ = self.env._
        return [
            {'label': _("Owner contracts"), 'icon': 'key', 'xmlid': 'tk_resort.tk_resort_owner_contract_action',
             'primary': True},
            {'label': _("Statements"), 'icon': 'receipt', 'xmlid': 'tk_resort.tk_resort_owner_statement_action'},
            {'label': _("Expenses"), 'icon': 'money', 'xmlid': 'tk_resort.tk_resort_owner_expense_action'},
            {'label': _("Rental pools"), 'icon': 'users', 'xmlid': 'tk_resort.tk_resort_rental_pool_action'},
        ]

    @api.model
    def _tk_cr_book_owners(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('owners', _("Owner units against the resort"),
                  _("each owner unit over the nights closed this month: nights sold to guests / nights for sale "
                    "(the contract running, not an owner stay, not out of order); against the resort's units sold / "
                    "units for sale; the weakest unit's gap in points"),
                  _("Owner contracts: their units, state and dates · reserved nights (confirmed, in house or "
                    "checked out), an owner's own stay apart · units out of order"),
                  'owner_gap', _("A unit and the weakest unit: that unit's guest stays this month (its contract when "
                                 "it sold none); the resort's line: the stays of the month")),
            entry('owner_nights', _("Owner nights against the contract"),
                  _("nights owners stayed in their units this calendar year / nights their contracts allow (contracts "
                    "with a limit)"),
                  _("Reserved nights of owners' own stays, cancelled ones and no-shows left out · the nights each "
                    "contract allows"),
                  None, _("The owner stays counted")),
            entry('rental_pool', _("The rental pool this month"),
                  _("room revenue of the guests' nights in pool and revenue-share units this month: commissions "
                    "(each stay's commission %), the owners' share ((revenue − commission when it comes off first) × "
                    "the pool's or the contract's owner %), the resort's share (the rest); fixed rents left out"),
                  _("Reserved nights of guests in owner units, their price without services · each booking's "
                    "commission % · the rental pool's owner share and whether commission comes off first · each "
                    "contract's scheme and owner share"),
                  None, _("The rental revenue tile: the guest stays in owner units this month; a share of the pool: "
                          "the folios of its room postings")),
            entry('owner_statements', _("Owners' share to pay"),
                  _("what the statements of the last closed month pay the owners (income − commissions − the "
                    "resort's share − expenses), statements not cancelled"),
                  _("Owner statements: what they pay the owner, their period and state"), None,
                  _("The statements counted")),
        ]

    # ------------------------------------------------------------------ the figures, worked out once per call

    @api.model
    def _tk_cr_ow_data(self, prop, ctx):
        """The owner units over the nights closed this month: occupancy, guest revenue and commission per unit, the
        resort's occupancy over the same nights, the revenue by night. Shared by the signal, the rows and the
        screen. {'empty': text or False, 'contracts', 'units': [{'unit', 'contract', 'occupancy', 'gap', 'sale',
        'revenue', 'commission', 'stays' (the guest stays counted), 'commissioned' (those with a commission),
        'keys' (the unit and its keys)}], 'resort', 'by_day': {date: revenue}, 'dates'}."""
        if 'owners.data' in ctx.cache:
            return ctx.cache['owners.data']
        _ = self.env._
        contracts = self.env['tk.resort.owner.contract'].search(
            [('property_id', '=', prop.id), ('state', 'in', RUNNING)], order='date_start, id')
        data = {'empty': False, 'contracts': contracts, 'units': [], 'resort': None, 'by_day': {}}
        if not ctx.month_nights:
            data['empty'] = _("The month's first night closes with tonight's audit: the owner units show here then.")
            ctx.cache['owners.data'] = data
            return data
        dates = ctx.dates(ctx.month_start, ctx.month_nights)
        running = defaultdict(set)      # unit id -> nights its contract ran
        holder = {}                     # unit id -> the contract running last this month
        for contract in contracts:
            days = {day for day in dates if contract._tk_active_on(day)}
            for unit in contract.unit_ids if days else []:
                running[unit.id] |= days
                holder[unit.id] = contract
        units = self.env['tk.resort.unit'].browse(list(holder))
        if not units:
            data['empty'] = _("No owner contract ran this month: the owner units show here once one does.")
            ctx.cache['owners.data'] = data
            return data
        everything = units | units.child_ids
        top = {unit.id: (unit.parent_id or unit).id for unit in everything}
        guest, owner = defaultdict(set), defaultdict(set)
        revenue, commission, by_day = defaultdict(float), defaultdict(float), defaultdict(float)
        stays, commissioned = defaultdict(set), defaultdict(set)   # unit id -> guest stays counted, with commission
        for line, day, stay, amount, services in self.env['tk.resort.reservation.night'].sudo()._read_group(
                [('property_id', '=', prop.id), ('date', 'in', dates), ('line_id.state', 'in', SOLD_STATES),
                 ('line_id.unit_id', 'in', everything.ids)],
                ['line_id', 'date:day', 'reservation_id'], ['amount:sum', 'services_amount:sum']):
            # Odoo 18 cannot group by a related path (line_id.unit_id): the unit comes from the line
            unit_id = top[line.unit_id.id]
            if day not in running[unit_id]:
                continue
            if stay.tk_owner_contract_id:
                owner[unit_id].add(day)
                continue
            room = (amount or 0.0) - (services or 0.0)
            guest[unit_id].add(day)
            stays[unit_id].add(stay.id)
            if stay.commission_percent:
                commissioned[unit_id].add(stay.id)
            revenue[unit_id] += room
            commission[unit_id] += room * stay.commission_percent / 100.0
            by_day[day] += room
        down = defaultdict(set)
        for block in self.env['tk.resort.unit.block'].sudo().search_fetch(
                [('unit_id', 'in', units.ids), ('kind', '=', 'out_of_order'), ('state', '!=', 'cancelled'),
                 ('date_from', '<=', dates[-1]), ('date_to', '>', dates[0])], ['unit_id', 'date_from', 'date_to']):
            down[block.unit_id.id] |= {day for day in dates if block.date_from <= day < block.date_to}
        capacity, sold = ctx.capacity(dates), ctx.sold(dates)
        total = sum(capacity.values())
        resort = 100.0 * sum(sold.values()) / total if total else None
        for unit in units.sorted(lambda u: (u.sequence, u.name)):
            sale = running[unit.id] - owner[unit.id] - down[unit.id]
            occupancy = 100.0 * len(guest[unit.id] & sale) / len(sale) if sale else None
            data['units'].append({
                'unit': unit, 'contract': holder[unit.id], 'occupancy': occupancy, 'sale': len(sale),
                'gap': round(occupancy) - round(resort) if occupancy is not None and resort is not None else None,
                'revenue': revenue[unit.id], 'commission': commission[unit.id],
                'stays': sorted(stays[unit.id]), 'commissioned': sorted(commissioned[unit.id]),
                'keys': (unit | unit.child_ids).ids,
            })
        data.update(resort=resort, by_day={day: by_day[day] for day in dates}, dates=dates)
        ctx.cache['owners.data'] = data
        return data

    @api.model
    def _tk_cr_ow_unit_open(self, ctx, row):
        """What a unit's figure opens (its row, the weakest unit's tile): the guest stays behind its occupancy this
        month; a unit that sold no night has none, so its contract, the record its row names (unit · owner)."""
        if row['stays'] and ctx.can_read('tk.resort.reservation'):
            return ctx.records(self.env['tk.resort.reservation'].browse(row['stays']),
                               self.env._("%(unit)s, guest stays this month", unit=row['unit'].name), xmlid=STAYS)
        if ctx.can_open('tk_resort.tk_resort_owner_contract_action'):
            return ctx.record(row['contract'])
        return False

    @api.model
    def _tk_cr_ow_weakest(self, data):
        measured = [row for row in data['units'] if row['gap'] is not None]
        return min(measured, key=lambda row: (row['gap'], row['unit'].name)) if measured else None

    # ------------------------------------------------------------------ signals and rows

    @api.model
    def _tk_cr_signals_owners(self, prop, ctx):
        weakest = self._tk_cr_ow_weakest(self._tk_cr_ow_data(prop, ctx))
        gap = weakest['gap'] if weakest else None
        return [ctx.signal('owner_gap', self.env._("Weakest owner unit vs resort"), gap,
                           ctx.points(gap) if gap is not None else '—')]

    @api.model
    def _tk_cr_queue_owners(self, prop, ctx):
        _ = self.env._
        data = self._tk_cr_ow_data(prop, ctx)
        rows = []
        limit = ctx.thresholds['owner_gap']['warn']
        for row in data['units']:
            if row['gap'] is None or row['gap'] > limit:
                continue
            contract = row['contract']
            rows.append(ctx.row(
                ctx.state('owner_gap', row['gap']), 'owners',
                _("%(unit)s · %(owner)s", unit=row['unit'].name, owner=contract.owner_id.name),
                sub=_("%(unit)s this month, the resort %(resort)s", unit=ctx.pct(row['occupancy']),
                      resort=ctx.pct(data['resort'])),
                clock=_("%(nights)s for sale this month", nights=self._tk_cr_ow_nights(row['sale'])),
                impact=ctx.points(row['gap']),
                why=_("Far below the resort: check it is offered as fairly as the resort's own units"),
                open=ctx.record(contract), sort=row['gap']))
        if ctx.can_read('tk.resort.owner.statement') and ctx.day.day > STATEMENT_DAYS \
                and ctx.can_open('tk_resort.tk_resort_owner_statement_action'):
            drafts = self.env['tk.resort.owner.statement'].search(
                [('property_id', '=', prop.id), ('state', '=', 'draft'), ('date_to', '<', ctx.month_start)],
                order='date_from')
            if drafts:
                first = drafts[0].date_to
                rows.append(ctx.row(
                    'warn', 'owners',
                    _("1 owner statement still in draft") if len(drafts) == 1 else
                    _("%(count)s owner statements still in draft", count=len(drafts)),
                    sub=', '.join(sorted(set(drafts.contract_id.owner_id.mapped('name')))),
                    clock=_("period ended %(date)s", date=ctx.date_label(first, 'd MMM')),
                    impact=_("%(amount)s to the owners", amount=ctx.money(sum(drafts.mapped('payout')))),
                    why=_("Not sent to the owners a week into the month"),
                    open=ctx.action('tk_resort.tk_resort_owner_statement_action', domain=[('id', 'in', drafts.ids)],
                                    name=_("Owner statements in draft")),
                    sort=-(ctx.day - first).days))
        return rows[:30]

    # ------------------------------------------------------------------ the screen

    @api.model
    def _tk_cr_owners(self, prop, ctx):
        data = self._tk_cr_ow_data(prop, ctx)
        if data['empty']:
            return {'empty': data['empty']}
        return {
            'empty': False,
            'tiles': self._tk_cr_ow_tiles(prop, ctx, data),
            'units': self._tk_cr_ow_units(prop, ctx, data),
            'pool': self._tk_cr_ow_pool(prop, ctx, data),
        }

    @api.model
    def _tk_cr_ow_tiles(self, prop, ctx, data):
        _ = self.env._
        tiles = []
        rental = sum(row['revenue'] for row in data['units'])
        count = len(data['units'])
        rented = {stay for row in data['units'] for stay in row['stays']}
        tiles.append({
            'key': 'rental', 'label': _("Rental revenue · month"), 'book': 'rental_pool', 'value': ctx.money(rental),
            'chip': ctx.chip('note', _("1 unit") if count == 1 else _("%(count)s units", count=count)),
            'sub': _("room revenue of owner units rented to guests"), 'state': 'good',
            'series': [round(value, 2) for value in data['by_day'].values()],
            # the guest stays whose nights it adds up
            'open': ctx.records(self.env['tk.resort.reservation'].browse(sorted(rented)),
                                _("Guest stays in owner units this month"), xmlid=STAYS)
            if rented and ctx.can_read('tk.resort.reservation') else False,
        })
        if ctx.can_read('tk.resort.owner.statement'):
            tiles.append(self._tk_cr_ow_statement_tile(prop, ctx))
        tiles.append(self._tk_cr_ow_nights_tile(prop, ctx, data))
        weakest = self._tk_cr_ow_weakest(data)
        if weakest:
            state = ctx.state('owner_gap', weakest['gap'])
            words = {'good': _("on track"), 'warn': _("watch"), 'bad': _("act now")}
            tiles.append({
                'key': 'weakest', 'label': _("Weakest owner unit"), 'book': 'owners',
                'value': ctx.points(weakest['gap']),
                'chip': ctx.chip(state, words[state]), 'state': state,
                'sub': _("%(unit)s: occupancy against the resort's", unit=weakest['unit'].name),
                'series': [round(row['occupancy'], 1) for row in data['units'] if row['occupancy'] is not None],
                'open': self._tk_cr_ow_unit_open(ctx, weakest),
            })
        else:
            tiles.append({'key': 'weakest', 'label': _("Weakest owner unit"), 'book': 'owners', 'value': '—',
                          'chip': False, 'state': 'good', 'series': [], 'open': False,
                          'sub': _("No owner unit was for sale this month.")})
        return tiles

    @api.model
    def _tk_cr_ow_statement_tile(self, prop, ctx):
        """What the statements of the last closed month pay the owners; its series: the months before."""
        _ = self.env._
        tile = {'key': 'statements', 'label': _("Owners' share to pay"), 'book': 'owner_statements', 'state': 'good'}
        Statement = self.env['tk.resort.owner.statement']
        months = Statement._read_group(
            [('property_id', '=', prop.id), ('state', '!=', 'cancel'), ('date_to', '<', ctx.month_start)],
            ['date_from:month'], ['payout:sum', '__count', 'id:array_agg'], order='date_from:month desc',
            limit=SPARK_MONTHS)
        if not months:
            return dict(tile, value='—', chip=False, series=[], open=False,
                        sub=_("Statements come on the 1st of each month, for the month before."))
        month, payout, count, ids = months[0]
        label = ctx.date_label(month, 'MMMM y')
        return dict(tile, value=ctx.money(payout),
                    chip=ctx.chip('note', _("1 statement") if count == 1 else
                                  _("%(count)s statements", count=count)),
                    sub=_("on the statements of %(month)s", month=label),
                    series=[round(amount, 2) for _month, amount, _count, _ids in reversed(months)],
                    open=ctx.records(Statement.browse(sorted(ids)), _("Owner statements of %(month)s", month=label),
                                     xmlid=STATEMENTS))

    @api.model
    def _tk_cr_ow_nights_tile(self, prop, ctx, data):
        """Nights the owners stayed this year against what their contracts allow; its series: month by month."""
        _ = self.env._
        tile = {'key': 'nights', 'label': _("Owner nights used"), 'book': 'owner_nights', 'state': 'good'}
        year = ctx.day.year
        contracts = data['contracts']
        groups = self.env['tk.resort.reservation.night'].sudo()._read_group(
            [('reservation_id.tk_owner_contract_id', 'in', contracts.ids), ('date', '>=', date(year, 1, 1)),
             ('date', '<=', date(year, 12, 31)), ('line_id.state', 'not in', ('cancelled', 'no_show'))],
            ['reservation_id', 'date:month'], ['__count'])   # Odoo 18: no grouping by a related path
        used, by_month, stays = defaultdict(int), defaultdict(int), defaultdict(set)
        for stay, month, count in groups:
            contract = stay.tk_owner_contract_id
            used[contract.id] += count
            by_month[month.month] += count
            stays[contract.id].add(stay.id)
        series = [by_month[month] for month in range(1, 13)]
        limited = contracts.filtered('owner_nights')
        allowed = sum(limited.mapped('owner_nights'))

        def owner_stays(counted):
            """The owner stays holding the nights counted (none: nothing to open)."""
            ids = sorted({stay for contract in counted for stay in stays[contract.id]})
            if not ids or not ctx.can_read('tk.resort.reservation'):
                return False
            return ctx.records(self.env['tk.resort.reservation'].browse(ids),
                               _("Owner stays in %(year)s", year=year), xmlid=STAYS)
        if not allowed:
            return dict(tile, value=ctx.number(sum(used.values())), chip=ctx.chip('note', _("no limit")),
                        series=series, sub=_("nights owners stay in %(year)s; their contracts set no limit",
                                             year=year), open=owner_stays(contracts))
        taken = sum(used[contract.id] for contract in limited)
        share = 100.0 * taken / allowed
        return dict(tile, value=f"{ctx.number(taken)}/{ctx.number(allowed)}", series=series,
                    chip=ctx.chip('note', ctx.pct(share)), open=owner_stays(limited),
                    sub=_("nights owners stay in %(year)s (stayed or booked), of their allowance", year=year))

    @api.model
    def _tk_cr_ow_units(self, prop, ctx, data):
        """Each owner unit's occupancy this month against the resort's (the tick). A row opens the unit's guest
        stays this month (the records behind its occupancy), or its contract when it sold no night."""
        _ = self.env._
        resort = data['resort']
        weakest = self._tk_cr_ow_weakest(data)
        if weakest is None or resort is None:
            insight = ctx.insight('note', _("No owner unit was for sale this month: they show here once their "
                                            "contracts run."))
        elif weakest['gap'] < 0:
            insight = ctx.insight(ctx.state('owner_gap', weakest['gap']), _(
                "The weakest owner unit, %(unit)s, runs **%(points)s points below** the resort: check it is offered as "
                "fairly as the resort's own units.", unit=weakest['unit'].name, points=ctx.number(-weakest['gap'])))
        else:
            insight = ctx.insight('good', _("Every owner unit runs at or above the resort's **%(resort)s** this month.",
                                            resort=ctx.pct(resort)))
        rows = []
        ordered = sorted(data['units'], key=lambda row: (row['occupancy'] is None, -(row['occupancy'] or 0),
                                                         row['unit'].name))
        for row in ordered:
            name = _("%(unit)s · %(owner)s", unit=row['unit'].name, owner=row['contract'].owner_id.name)
            if row['occupancy'] is None:
                rows.append({'key': row['unit'].id, 'name': name, 'meta': _("not for sale this month"), 'chip': False,
                             'bar': 0, 'state': 'good', 'tick': round(resort, 1) if resort is not None else None,
                             'label': _("%(name)s: not for sale this month", name=name),
                             'open': self._tk_cr_ow_unit_open(ctx, row)})
                continue
            state = ctx.state('owner_gap', row['gap']) if row['gap'] is not None else 'good'
            rows.append({
                'key': row['unit'].id, 'name': name, 'meta': ctx.pct(row['occupancy']),
                'chip': ctx.chip(state, ctx.points(row['gap'])) if row['gap'] is not None else False,
                'bar': round(row['occupancy'], 1), 'state': state,
                'tick': round(resort, 1) if resort is not None else None,
                'label': _("%(name)s: %(occupancy)s this month, the resort %(resort)s", name=name,
                           occupancy=ctx.pct(row['occupancy']), resort=ctx.pct(resort)),
                'open': self._tk_cr_ow_unit_open(ctx, row),
            })
        # the resort's occupancy: the stays sold over the same nights
        sold = resort is not None and any(ctx.sold(data['dates']).values())
        return {'rows': rows, 'insight': insight,
                'resort_text': _("The resort: %(resort)s", resort=ctx.pct(resort)) if resort is not None else '',
                'resort_open': ctx.stays_on(data['dates'], _("Stays this month")) if sold else False}

    @api.model
    def _tk_cr_ow_pool(self, prop, ctx, data):
        """The guests' room revenue of pool and revenue-share units this month: the owners' share, the resort's,
        the commissions (each contract's or pool's rules)."""
        _ = self.env._
        owners = resort = paid = 0.0
        shared = 0
        behind = {'owners': ([], []), 'resort': ([], []), 'commission': ([], [])}   # share -> (stays, unit keys)
        for row in data['units']:
            contract = row['contract']
            if contract.scheme not in ('pool', 'share'):
                continue
            shared += 1
            rules = contract.pool_id if contract.scheme == 'pool' else contract
            part = (row['revenue'] - (row['commission'] if rules.deduct_commission else 0.0)) * \
                rules.owner_percent / 100.0
            owners += part
            paid += row['commission']
            kept = max(row['revenue'] - row['commission'] - part, 0.0)
            resort += kept
            for key, amount, stays in (('owners', part, row['stays']), ('resort', kept, row['stays']),
                                       ('commission', row['commission'], row['commissioned'])):
                if amount > 0 and stays:
                    behind[key][0].extend(stays)
                    behind[key][1].extend(row['keys'])
        total = owners + resort + paid
        pools = ctx.action('tk_resort.tk_resort_rental_pool_action', domain=[('property_id', '=', prop.id)],
                           name=_("Rental pools")) if ctx.can_open('tk_resort.tk_resort_rental_pool_action') else False
        if not shared:
            return {'empty': _("Units on a fixed rent keep no share of the rental revenue: the split shows here for "
                               "rental pools and revenue shares."), 'parts': [], 'open': pools}
        if total <= 0:
            return {'empty': _("No guest stayed in a pool or revenue-share unit this month yet."), 'parts': [],
                    'open': pools}
        # the theme's accent, then blue and amber: apart in every colour theme (Forest's accent is green)
        parts = [('owners', _("Owners"), 'violet', owners), ('resort', _("Resort"), 'peri', resort),
                 ('commission', _("Commissions"), 'amber', paid)]
        month = self._tk_cr_revenue_domain(prop, ctx.month_start, ctx.day)
        postings = ctx.can_read('tk.resort.folio.line')

        def folios(key, label):
            """The folios of the room postings this month of the guest stays a share is made of, on those units."""
            stays, keys = behind[key]
            if not stays or not postings:
                return False
            return ctx.folios_with(month + [('source', '=', 'room'), ('reservation_id', 'in', sorted(set(stays))),
                                            ('reservation_line_id.unit_id', 'in', sorted(set(keys)))],
                                   _("Rental pool this month: %(share)s", share=label))
        return {
            'empty': False, 'total': total, 'total_text': ctx.money(total), 'open': pools,
            'parts': [{'key': key, 'label': label, 'color': color, 'value': round(value, 2), 'text': ctx.money(value),
                       'open': folios(key, label)}
                      for key, label, color, value in parts if value > 0],
            'insight': ctx.insight('note', _(
                "Owners get **%(owners)s** (%(share)s) of the month's rental revenue; the resort keeps %(resort)s "
                "after %(paid)s of commissions.", owners=ctx.money(owners), share=ctx.pct(100.0 * owners / total),
                resort=ctx.money(resort), paid=ctx.money(paid)) if paid else _(
                "Owners get **%(owners)s** (%(share)s) of the month's rental revenue; the resort keeps %(resort)s, "
                "no commission paid.", owners=ctx.money(owners), share=ctx.pct(100.0 * owners / total),
                resort=ctx.money(resort))),
        }

    @api.model
    def _tk_cr_ow_nights(self, count):
        return self.env._("1 night") if count == 1 else self.env._("%(count)s nights", count=count)