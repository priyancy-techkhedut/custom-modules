# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Control Room's Finance branch: what guests in house owe, folios still open at or after departure, the
arrivals secured by deposits, the city ledger by age and the days it takes to collect, the spend beyond the room
by week, agents' commissions and cancellation fees.

The city ledger (folio invoices) needs the Invoicing rights (`account.group_account_invoice`, which the Front
Desk role implies unless an administrator took it away): without them its tile, card, signals and rows are left
out, and the rest of the branch still shows. Everything is read with the user's own rights."""
from collections import defaultdict
from datetime import timedelta

from odoo import api, fields, models
from odoo.tools import SQL

from odoo.addons.tk_resort.models.insight.tk_resort_control_room import FOLIOS, STAYS

LEDGER_GROUP = 'account.group_account_invoice'
LEDGER = 'tk_resort.tk_resort_city_ledger_action'          # the views a click on folio invoices opens
COMMISSIONS = 'tk_resort.tk_resort_commission_action'      # ... on the commissions to bill
OPEN_INVOICE = [('tk_folio_id', '!=', False), ('move_type', '=', 'out_invoice'), ('state', '=', 'posted'),
                ('payment_state', 'not in', ('paid', 'in_payment', 'reversed'))]
AGES = (30, 60, 90)          # days past due: 0–30, 31–60, 61–90, over 90
BILLED_DAYS = 90             # days to collect: open receivables against the billing of the last 90 days
SECURED_DAYS = 7             # arrivals secured: the next 7 days, from tomorrow
DEPOSIT_DAYS = 30            # rows: arrivals of the next 30 days with no deposit after free cancellation
FEE_DAYS = 90                # fees recovered and no-shows: the last 90 days
WEEKS = 8                    # spend beyond the room: 8 weeks of closed nights
ROWS = 30


class TkResortControlRoomFinance(models.AbstractModel):
    _inherit = 'tk.resort.control.room'

    @api.model
    def _tk_cr_branches(self):
        return super()._tk_cr_branches() + [{
            'key': 'finance', 'sequence': 50, 'icon': 'money', 'label': self.env._("Finance"),
            'sub': self.env._("Folios, deposits, city ledger, commissions"),
            'groups': 'tk_resort.group_tk_resort_front_desk',
        }]

    # ------------------------------------------------------------------ what each part reads (shared, per call)

    @api.model
    def _tk_cr_fin_ledger(self, prop, ctx):
        """The city ledger: open folio invoices (deposits left out) by age and debtor, with the invoices of each,
        and the billing of the last 90 days. None for a user without the Invoicing rights."""
        if 'finance.ledger' in ctx.cache:
            return ctx.cache['finance.ledger']
        result = None
        if ctx.has_groups(LEDGER_GROUP) and ctx.can_read('account.move'):
            Move = self.env['account.move']
            mine = [('tk_folio_id.property_id', '=', prop.id)]
            buckets = [0.0] * (len(AGES) + 1)
            bucket_ids = [[] for _bucket in buckets]
            debtors = defaultdict(lambda: {'amount': 0.0, 'oldest': 0, 'count': 0, 'ids': []})
            for partner, due, residual, count, ids in Move._read_group(
                    OPEN_INVOICE + mine, ['commercial_partner_id', 'invoice_date_due:day'],
                    ['amount_residual:sum', '__count', 'id:array_agg']):
                age = max((ctx.day - due).days, 0) if due else 0
                bucket = sum(1 for limit in AGES if age > limit)
                buckets[bucket] += residual or 0.0
                bucket_ids[bucket] += ids
                debtor = debtors[partner]
                debtor['amount'] += residual or 0.0
                debtor['oldest'] = max(debtor['oldest'], age)
                debtor['count'] += count
                debtor['ids'] += ids
            billed = 0.0
            for move_type, amount in Move._read_group(
                    [('tk_folio_id', '!=', False), ('move_type', 'in', ('out_invoice', 'out_refund')),
                     ('state', '=', 'posted'), ('invoice_date', '>', ctx.day - timedelta(days=BILLED_DAYS)),
                     ('invoice_date', '<=', ctx.day)] + mine, ['move_type'], ['amount_total:sum']):
                billed += (amount or 0.0) * (-1 if move_type == 'out_refund' else 1)
            total = sum(buckets)
            over60 = buckets[2] + buckets[3]
            result = {
                'buckets': buckets, 'total': total, 'over60': over60, 'billed': billed,
                # the invoices of each age, of the share over 60 days, of all that is open
                'bucket_ids': [sorted(ids) for ids in bucket_ids],
                'over60_ids': sorted(bucket_ids[2] + bucket_ids[3]),
                'ids': sorted(sum(bucket_ids, [])),
                # nothing open but invoices billed: 0; nothing billed for 90 days: no figure yet
                'share60': 100.0 * over60 / total if total else (0.0 if billed > 0 else None),
                'dso': total / (billed / BILLED_DAYS) if billed > 0 else None,
                'debtors': sorted(debtors.items(), key=lambda item: -item[1]['amount']),
                'domain': OPEN_INVOICE + mine,
            }
        ctx.cache['finance.ledger'] = result
        return result

    @api.model
    def _tk_cr_fin_arrivals(self, prop, ctx):
        """Confirmed arrivals of the next 30 days (from tomorrow), with the deposits paid on their folios: the 7
        days the card secures, and the stays with no deposit once free cancellation is over."""
        if 'finance.arrivals' in ctx.cache:
            return ctx.cache['finance.arrivals']
        stays = self.env['tk.resort.reservation'].search(
            [('property_id', '=', prop.id), ('state', '=', 'confirmed'), ('date_from', '>=', ctx.tomorrow),
             ('date_from', '<', ctx.tomorrow + timedelta(days=DEPOSIT_DAYS))], order='date_from, id')
        paid = {reservation.id: amount or 0.0 for reservation, amount in self.env['tk.resort.folio']._read_group(
            [('reservation_id', 'in', stays.ids)], ['reservation_id'], ['amount_deposit_paid:sum'])} if stays else {}
        week_end = ctx.tomorrow + timedelta(days=SECURED_DAYS)
        days = {day: [0.0, 0.0, 0] for day in ctx.dates(ctx.tomorrow, SECURED_DAYS)}
        unsecured = self.env['tk.resort.reservation']
        for stay in stays:
            deposit = paid.get(stay.id, 0.0)
            if stay.date_from < week_end:
                day = days[stay.date_from]
                day[0] += stay.amount_total
                day[1] += min(deposit, stay.amount_total)
                day[2] += 1
            if not ctx.currency.is_zero(deposit) or not stay.cancel_policy_id:
                continue
            free_until = stay.free_cancel_until
            if not free_until or free_until < ctx.day:
                unsecured |= stay
        asked = None
        week = stays.filtered(lambda stay: stay.date_from < week_end)
        if week and ctx.has_groups(LEDGER_GROUP) and ctx.can_read('account.move'):
            # (amount, count, the deposit invoices)
            asked = self.env['account.move']._read_group(
                [('tk_folio_id.reservation_id', 'in', week.ids), ('tk_is_deposit', '=', True), ('state', '=', 'posted'),
                 ('move_type', '=', 'out_invoice'), ('payment_state', 'not in', ('paid', 'in_payment', 'reversed'))],
                [], ['amount_residual:sum', '__count', 'id:array_agg'])[0]
        value = sum(day[0] for day in days.values())
        secured = sum(day[1] for day in days.values())
        result = {
            'days': days, 'value': value, 'secured': secured, 'stays': len(week), 'week': week,
            'day_stays': {day: week.filtered(lambda stay, day=day: stay.date_from == day) for day in days},
            'deposited': week.filtered(lambda stay: not ctx.currency.is_zero(paid.get(stay.id, 0.0))),
            'cover': 100.0 * secured / value if value else None,
            'unsecured': unsecured, 'unsecured_week': unsecured.filtered(lambda stay: stay.date_from < week_end),
            'paid': paid, 'asked': asked,
        }
        ctx.cache['finance.arrivals'] = result
        return result

    @api.model
    def _tk_cr_fin_balances(self, prop, ctx):
        """Balances of the folios of stays in house (and of today's departures), and of folios still open after
        the guest left, the payer not on direct billing."""
        if 'finance.balances' in ctx.cache:
            return ctx.cache['finance.balances']
        Folio = self.env['tk.resort.folio']
        in_house = self.env['tk.resort.reservation'].search(
            [('property_id', '=', prop.id), ('state', '=', 'checked_in')], order='date_to, id')
        folios = Folio.search_fetch([('reservation_id', 'in', in_house.ids)], ['reservation_id', 'balance']) \
            if in_house else Folio
        owed = defaultdict(float)
        for folio in folios:
            owed[folio.reservation_id.id] += folio.balance
        leaving = in_house.filtered(lambda stay: stay.date_to <= ctx.day)
        # the stay is over (left, cancelled with a fee, no-show) and the folio is not paid
        gone = [('property_id', '=', prop.id), ('balance', '>', 0),
                ('reservation_id.state', 'in', ('checked_out', 'cancelled', 'no_show')),
                ('partner_id.commercial_partner_id.tk_city_ledger', '=', False)]
        gone_total, gone_count, gone_ids = Folio._read_group(gone, [], ['balance:sum', '__count', 'id:array_agg'])[0]
        result = {
            'in_house': in_house, 'owed': owed, 'total': sum(owed.values()),
            'owing': folios.filtered(lambda folio: folio.balance > 0),   # the folios the figure adds up
            'leaving': leaving, 'leaving_total': sum(owed.get(stay.id, 0.0) for stay in leaving),
            'gone_domain': gone, 'gone_total': gone_total or 0.0, 'gone_count': gone_count,
            'gone': Folio.browse(sorted(gone_ids or [])),
        }
        ctx.cache['finance.balances'] = result
        return result

    # ------------------------------------------------------------------ signals and rows

    @api.model
    def _tk_cr_signals_finance(self, prop, ctx):
        _ = self.env._
        ledger = self._tk_cr_fin_ledger(prop, ctx)
        arrivals = self._tk_cr_fin_arrivals(prop, ctx)
        signals = []
        if ledger is not None:
            share = ledger['share60']
            signals.append(ctx.signal('ledger60', _("City ledger over 60 days"), share,
                                      ctx.pct(share) if share is not None else '—'))
        cover = arrivals['cover']
        signals.append(ctx.signal('deposit', _("Arrivals secured, 7 days"), cover,
                                  ctx.pct(cover) if cover is not None else '—'))
        if ledger is not None:
            dso = ledger['dso']
            signals.append(ctx.signal('dso', _("Days to collect"), round(dso, 1) if dso is not None else None,
                                      self._tk_cr_fin_days(dso) if dso is not None else '—'))
        return signals

    @api.model
    def _tk_cr_fin_days(self, days):
        days = round(days or 0)
        return self.env._("1 day") if days == 1 else self.env._("%(days)s days", days=days)

    @api.model
    def _tk_cr_queue_finance(self, prop, ctx):
        _ = self.env._
        rows = []
        limits = ctx.thresholds['balance_out']
        balances = self._tk_cr_fin_balances(prop, ctx)
        check_out = ctx.time_label(prop.check_out_time)
        # leaving today (or past their departure, still in house) with much still to pay
        for stay in balances['leaving']:
            amount = balances['owed'].get(stay.id, 0.0)
            if amount < limits['warn']:
                continue
            late = stay.date_to < ctx.day
            rows.append(ctx.row(
                'warn', 'money',
                _("%(guest)s leaves today", guest=stay.partner_id.name) if not late else
                _("%(guest)s is past departure", guest=stay.partner_id.name),
                sub=' · '.join(part for part in (stay.name, stay.unit_names) if part),
                clock=_("check-out %(time)s", time=check_out) if not late else
                _("was due %(date)s", date=ctx.date_label(stay.date_to)),
                impact=_("%(amount)s owed", amount=ctx.money(amount)),
                why=_("Balance over %(limit)s at departure", limit=ctx.money(limits['warn'])),
                open=ctx.record(stay), sort=-amount))
        # the city ledger past 60 days
        ledger = self._tk_cr_fin_ledger(prop, ctx)
        overdue_folios = set()
        if ledger and ledger['over60']:
            for move in self.env['account.move'].search(
                    ledger['domain'] + [('invoice_date_due', '<', ctx.day - timedelta(days=AGES[1]))],
                    order='invoice_date_due, id', limit=ROWS):
                age = (ctx.day - move.invoice_date_due).days
                overdue_folios.add(move.tk_folio_id.id)
                direct = move.commercial_partner_id.tk_city_ledger
                rows.append(ctx.row(
                    'bad', 'money', move.commercial_partner_id.name,
                    sub=_("%(invoice)s, direct billing", invoice=move.name) if direct else
                    _("%(invoice)s, folio invoice", invoice=move.name),
                    clock=_("%(days)s\u00a0days overdue", days=age),
                    impact=ctx.money(move.amount_residual),
                    why=_("City ledger over 90 days") if age > AGES[2] else _("City ledger 61–90 days"),
                    open=ctx.record(move), sort=-move.amount_residual))
        # gone, and the folio still open (not on direct billing)
        if balances['gone_count']:
            for folio in self.env['tk.resort.folio'].search(balances['gone_domain'], order='balance desc', limit=ROWS):
                if folio.id in overdue_folios:
                    continue   # its invoice is already a row of the city ledger, past 60 days
                stay = folio.reservation_id
                state = ctx.state('balance_out', folio.balance)
                if stay.state == 'checked_out':
                    sub, clock = _("%(folio)s · %(stay)s, checked out", folio=folio.name, stay=stay.name), \
                        _("left %(date)s", date=ctx.date_label(stay.date_to, 'd MMM'))
                elif stay.state == 'no_show':
                    sub, clock = _("%(folio)s · %(stay)s, no-show", folio=folio.name, stay=stay.name), \
                        _("due %(date)s", date=ctx.date_label(stay.date_from, 'd MMM'))
                else:
                    when = ctx.local(stay.cancelled_on).date() if stay.cancelled_on else stay.date_from
                    sub, clock = _("%(folio)s · %(stay)s, cancelled", folio=folio.name, stay=stay.name), \
                        _("cancelled %(date)s", date=ctx.date_label(when, 'd MMM'))
                rows.append(ctx.row(
                    {'good': 'note'}.get(state, state), 'money', folio.partner_id.name, sub=sub, clock=clock,
                    impact=_("%(amount)s owed", amount=ctx.money(folio.balance)),
                    why=_("Guest gone, folio not paid, no direct billing"),
                    open=ctx.record(folio), sort=-folio.balance))
        # arriving soon, no deposit, and free cancellation is over
        arrivals = self._tk_cr_fin_arrivals(prop, ctx)
        for stay in arrivals['unsecured'][:ROWS]:
            free_until = stay.free_cancel_until
            clock = _("non-refundable since %(date)s", date=ctx.date_label(
                free_until + timedelta(days=1), 'd MMM')) if free_until else _("non-refundable rate")
            rows.append(ctx.row(
                'warn', 'money', stay.partner_id.name,
                sub=' · '.join(part for part in (
                    _("arrives %(date)s", date=ctx.date_label(stay.date_from)), stay.name, stay.unit_names) if part),
                clock=clock, impact=ctx.money(stay.amount_total),
                why=_("No deposit inside the non-refundable window"),
                open=ctx.record(stay), sort=(stay.date_from - ctx.day).days))
        return rows

    # ------------------------------------------------------------------ the figures

    @api.model
    def _tk_cr_finance(self, prop, ctx):
        ledger = self._tk_cr_fin_ledger(prop, ctx)
        return {
            'tiles': self._tk_cr_fin_tiles(prop, ctx, ledger),
            'spend': self._tk_cr_fin_spend(prop, ctx) if ctx.can_read('tk.resort.folio.line') else False,
            'ledger': self._tk_cr_fin_ledger_card(prop, ctx, ledger) if ledger is not None else False,
            'deposit': self._tk_cr_fin_deposit_card(prop, ctx),
            'fees': self._tk_cr_fin_fees(prop, ctx),
        }

    @api.model
    def _tk_cr_fin_tiles(self, prop, ctx, ledger):
        _ = self.env._
        word = {'good': _("on track"), 'warn': _("watch"), 'bad': _("act now")}
        balances = self._tk_cr_fin_balances(prop, ctx)
        arrivals = self._tk_cr_fin_arrivals(prop, ctx)
        stays = len(balances['in_house'])
        if not stays:
            sub = _("No stay in house: their folios show here.")
        elif balances['leaving']:
            sub = _("%(amount)s of it owed by today's departures", amount=ctx.money(balances['leaving_total']))
        else:
            sub = _("%(amount)s per stay on average", amount=ctx.money(balances['total'] / stays))
        owing = balances['owing']


        tiles = [{
            'key': 'inhouse', 'book': 'inhouse_bal', 'label': _("Owed by guests in house"),
            'value': ctx.money(balances['total']) if stays else '—', 'state': 'good', 'sub': sub,
            'chip': ctx.chip('note', _("1 stay") if stays == 1 else _("%(count)s stays", count=stays))
            if stays else False,
            'series': [],   # no history of balances is kept: no line
            'open': ctx.records(owing, _("Owed by guests in house"), xmlid=FOLIOS) if owing else False,
        }]
        if ledger is not None:
            share = ledger['share60']
            state = ctx.state('ledger60', share) if share is not None else 'good'
            tiles.append({
                'key': 'ledger60', 'book': 'ledger', 'label': _("City ledger over 60 days"),
                'value': ctx.pct(share) if share is not None else '—', 'state': state,
                'chip': ctx.chip(state, ctx.money(ledger['over60'])) if ledger['total'] else False,
                'sub': _("of %(amount)s overdue over 60 days", amount=ctx.money(ledger['over60']))
                        if ledger['over60'] else _("Nothing overdue over 60 days."),
                'series': [],
                'open': self._tk_cr_fin_invoices(ctx, ledger['over60_ids'], _("City ledger over 60 days")),
            })
        cover = arrivals['cover']
        state = ctx.state('deposit', cover) if cover is not None else 'good'
        count = len(arrivals['unsecured_week'])
        tiles.append({
            'key': 'deposit', 'book': 'deposit', 'label': _("Arrivals secured · 7 days"),
            'value': ctx.pct(cover) if cover is not None else '—', 'state': state,
            'chip': ctx.chip(state, word[state]) if cover is not None else False,
            'sub': (_("1 stay with no deposit after free cancellation") if count == 1 else
                    _("%(count)s stays with no deposit after free cancellation", count=count))
            if cover is not None else _("No confirmed arrival in the next 7 days."),
            'series': [round(100.0 * day[1] / day[0], 1) for day in arrivals['days'].values() if day[0]],
            'open': ctx.records(arrivals['week'], _("Arrivals of the next 7 days"), xmlid=STAYS)
            if cover is not None else False,
        })
        if ledger is not None:
            dso = ledger['dso']
            state = ctx.state('dso', dso) if dso is not None else 'good'
            tiles.append({
                'key': 'dso', 'book': 'dso', 'label': _("Days to collect"),
                'value': ctx.number(dso) if dso is not None else '—', 'state': state,
                'chip': ctx.chip(state, word[state]) if dso is not None else False,
                'sub': _("open folio invoices against daily billing") if dso is not None else
                _("No folio invoiced in the last 90 days."),
                'series': [],
                'open': self._tk_cr_fin_invoices(ctx, ledger['ids'], _("Folio invoices still to be paid"))
                if dso is not None else False,
            })
        else:
            # without the city ledger: what guests who left still owe, and the commissions to bill
            gone = balances['gone_total']
            state = ctx.state('balance_out', gone) if balances['gone_count'] else 'good'
            tiles.append({
                'key': 'gone', 'book': 'inhouse_bal', 'label': _("Owed after departure"),
                'value': ctx.money(gone), 'state': state,
                'chip': ctx.chip(state, _("1 folio") if balances['gone_count'] == 1 else
                                 _("%(count)s folios", count=balances['gone_count']))
                if balances['gone_count'] else False,
                'sub': _("folios still open after check-out, no direct billing"), 'series': [],
                'open': ctx.records(balances['gone'], _("Owed after departure"), xmlid=FOLIOS)
                if balances['gone'] else False,
            })
            commission = self._tk_cr_fin_commissions(prop, ctx)
            tiles.append({
                'key': 'commission', 'book': 'fees', 'label': _("Commission to bill"),
                'value': ctx.money(commission['due']), 'state': 'good',
                'chip': ctx.chip('note', commission['agents_text']) if commission['agents'] else False,
                'sub': _("agents' commission, their guests have left"), 'series': [],
                'open': commission['open'],
            })
        return tiles

    @api.model
    def _tk_cr_fin_invoices(self, ctx, ids, name):
        """Open exactly these folio invoices (in the city ledger's views), or nothing when there are none."""
        return ctx.records(self.env['account.move'].browse(ids), name, xmlid=LEDGER) if ids else False

    @api.model
    def _tk_cr_fin_ledger_card(self, prop, ctx, ledger):
        _ = self.env._
        if not ledger['total']:
            return {'empty': _("Nothing is owed on the city ledger: folio invoices still to be paid show here, by "
                               "age."), 'open': self._tk_cr_fin_ledger_open(ctx, ledger)}
        names = [_("0–30 days"), _("31–60 days"), _("61–90 days"), _("Over 90 days")]
        colors = ['lilac', 'amber', 'coralSoft', 'coral']
        total = ledger['total']
        top_partner, top = ledger['debtors'][0]
        share = ledger['share60']
        text = _("**%(share)s** of %(total)s is older than 60 days; **%(debtor)s** owes %(part)s of it all.",
                 share=ctx.pct(share), total=ctx.money(total), debtor=top_partner.name,
                 part=ctx.pct(100.0 * top['amount'] / total))
        if ledger['dso'] is not None:
            text += ' ' + _("%(days)s to collect.", days=self._tk_cr_fin_days(ledger['dso']))
        biggest = ledger['debtors'][0][1]['amount'] or 1.0
        debtors = []
        for partner, debtor in ledger['debtors'][:4]:
            debtors.append({
                'name': partner.name,
                'meta': _("%(amount)s · oldest %(days)s", amount=ctx.money(debtor['amount']),
                          days=self._tk_cr_fin_days(debtor['oldest'])),
                'bar': round(100.0 * debtor['amount'] / biggest, 1),
                'color': 'coralSoft' if debtor['oldest'] > AGES[1] else 'lilac',
                'ariaLabel': _("%(name)s owes %(amount)s", name=partner.name, amount=ctx.money(debtor['amount'])),
                'open': self._tk_cr_fin_invoices(ctx, sorted(debtor['ids']), partner.name),
            })
        return {
            'empty': False,
            'insight': ctx.insight(ctx.state('ledger60', share), text),
            'parts': [{'label': name, 'value': round(amount, 2), 'color': color, 'text': ctx.money(amount),
                       'open': self._tk_cr_fin_invoices(ctx, ids, _("City ledger, %(age)s", age=name))}
                      for name, color, amount, ids in zip(names, colors, ledger['buckets'], ledger['bucket_ids'])],
            'aria': ', '.join(f"{name} {ctx.money(amount)}" for name, amount in zip(names, ledger['buckets'])),
            'debtors': debtors,
            'open': self._tk_cr_fin_ledger_open(ctx, ledger),
        }

    @api.model
    def _tk_cr_fin_ledger_open(self, ctx, ledger):
        return ctx.action(LEDGER, domain=ledger['domain'])

    @api.model
    def _tk_cr_fin_deposit_card(self, prop, ctx):
        _ = self.env._
        arrivals = self._tk_cr_fin_arrivals(prop, ctx)
        cover = arrivals['cover']
        if cover is None:
            return {'empty': _("No confirmed arrival in the next 7 days: what their deposits secure shows here.")}
        state = ctx.state('deposit', cover)
        unsecured = arrivals['unsecured_week']
        week = arrivals['week']
        rows = [
            {'label': _("Stay value"), 'value': ctx.money(arrivals['value']),
             'open': ctx.records(week, _("Arrivals of the next 7 days"), xmlid=STAYS)},
            {'label': _("Deposits paid"), 'value': ctx.money(arrivals['secured']),
             'open': ctx.records(arrivals['deposited'], _("Arrivals of the next 7 days with a deposit paid"),
                                 xmlid=STAYS) if arrivals['deposited'] else False},
        ]
        asked = arrivals['asked']
        if asked is not None and asked[1]:
            rows.append({'label': _("Deposits asked, not paid yet"),
                         'value': _("%(count)s · %(amount)s", count=asked[1], amount=ctx.money(asked[0])),
                         'open': self._tk_cr_fin_invoices(ctx, sorted(asked[2] or []),
                                                          _("Deposits asked, not paid yet"))})
        rows.append({'label': _("No deposit, past free cancellation"), 'bad': bool(unsecured),
                     'value': _("%(count)s · %(amount)s", count=len(unsecured),
                                amount=ctx.money(sum(unsecured.mapped('amount_total')))),
                     'open': ctx.records(unsecured, _("Arrivals with no deposit after free cancellation"),
                                         xmlid=STAYS) if unsecured else False})
        days = []
        for day, (value, secured, count) in arrivals['days'].items():
            share = 100.0 * secured / value if value else None
            stays = arrivals['day_stays'][day]
            days.append({
                'date': str(day), 'label': ctx.date_label(day, 'EEEEE'),
                'value': round(share, 1) if share is not None else None,
                'state': ctx.state('deposit', share) if share is not None else 'none',
                'aria': _("%(day)s: %(share)s secured", day=ctx.date_label(day), share=ctx.pct(share))
                if share is not None else _("%(day)s: no arrival", day=ctx.date_label(day)),
                'open': ctx.records(stays, _("Arrivals of %(day)s", day=ctx.date_label(day)), xmlid=STAYS)
                if stays else False,
            })
        stays = unsecured or week
        return {
            'empty': False, 'value': round(cover, 1), 'text': ctx.pct(cover), 'state': state,
            'word': {'good': _("on track"), 'warn': _("watch"), 'bad': _("act now")}[state],
            'rows': rows, 'days': days,   # each day says what it shows (aria) and opens its arrivals
            'ring': ctx.records(week, _("Arrivals of the next 7 days"), xmlid=STAYS),
            'ring_label': _("Arrivals secured, the next 7 days"),
            'open': ctx.action('tk_resort.tk_resort_reservation_action', domain=[('id', 'in', stays.ids)],
                               name=_("Arrivals with no deposit after free cancellation") if unsecured else
                               _("Arrivals of the next 7 days")),
            'open_label': _("Open the stays with no deposit") if unsecured else
            _("Open the arrivals of the next 7 days"),
        }

    @api.model
    def _tk_cr_fin_commissions(self, prop, ctx):
        if 'finance.commissions' not in ctx.cache:
            _ = self.env._
            due = pending = 0.0
            agents = set()
            stays = []
            for state, agent, amount, ids in self.env['tk.resort.reservation']._read_group(
                    [('property_id', '=', prop.id), ('commission_state', 'in', ('due', 'pending'))],
                    ['commission_state', 'agent_id'], ['commission_amount:sum', 'id:array_agg']):
                if state == 'due':
                    due += amount or 0.0
                    agents.add(agent.id)
                    stays += ids
                else:
                    pending += amount or 0.0
            count = len(agents)
            # the stays whose commission is to bill, in the commissions' own list when this user has it
            to_bill = self.env['tk.resort.reservation'].browse(sorted(stays))
            ctx.cache['finance.commissions'] = {
                'due': due, 'pending': pending, 'agents': count,
                'agents_text': _("1 agent") if count == 1 else _("%(count)s agents", count=count),
                'stays': to_bill,
                'open': ctx.records(to_bill, _("Commissions to bill"),
                                    xmlid=COMMISSIONS if ctx.can_open(COMMISSIONS) else STAYS) if stays else False,
            }
        return ctx.cache['finance.commissions']

    @api.model
    def _tk_cr_fin_fees(self, prop, ctx):
        """Commission to bill; fees recovered on what cancellations and no-shows cost (90 days, against the 90
        days before); no-shows of the arrivals due."""
        _ = self.env._
        Reservation = self.env['tk.resort.reservation']
        commission = self._tk_cr_fin_commissions(prop, ctx)
        start = ctx.now - timedelta(days=FEE_DAYS)
        before = ctx.now - timedelta(days=2 * FEE_DAYS)
        lost = {}   # recent (the last 90 days) or not: [fees, room revenue, stays, their ids]
        for recent, (date_from, date_to) in ((True, (start, ctx.now + timedelta(seconds=1))), (False, (before, start))):
            fee, room, count, ids = Reservation._read_group(
                [('property_id', '=', prop.id), ('state', 'in', ('cancelled', 'no_show')),
                 ('cancelled_on', '>=', date_from), ('cancelled_on', '<', date_to)],
                [], ['cancel_fee:sum', 'amount_room:sum', '__count', 'id:array_agg'])[0]
            lost[recent] = [fee or 0.0, room or 0.0, count, sorted(ids or [])]
        arrivals = {state: (count, ids) for state, count, ids in Reservation._read_group(
            [('property_id', '=', prop.id), ('date_from', '>=', ctx.day - timedelta(days=FEE_DAYS)),
             ('date_from', '<', ctx.day), ('state', 'in', ('checked_in', 'checked_out', 'no_show'))],
            ['state'], ['__count', 'id:array_agg'])}
        due_arrivals = sum(count for count, _ids in arrivals.values())
        minis = [{'value': ctx.money(commission['due']),
                  'label': _("agent commission to bill (1 agent)") if commission['agents'] == 1 else
                  _("agent commission to bill (%(count)s agents)", count=commission['agents']),
                  'open': commission['open']}]
        recovered = 100.0 * lost[True][0] / lost[True][1] if lost[True][1] else None
        cancelled = Reservation.browse(lost[True][3])
        if recovered is not None:
            minis.append({'value': ctx.pct(recovered), 'label': _("of lost room revenue recovered by fees"),
                          'open': ctx.records(cancelled, _("Cancellations and no-shows, 90 days"), xmlid=STAYS)})
        if due_arrivals:
            no_shows = Reservation.browse(sorted(arrivals.get('no_show', (0, []))[1]))
            minis.append({'value': ctx.pct(100.0 * len(no_shows) / due_arrivals, 1),
                          'label': _("no-shows (90 days)"),
                          'open': ctx.records(no_shows, _("No-shows, 90 days"), xmlid=STAYS) if no_shows else False})
        if recovered is None:
            insight = ctx.insight('note', _("No stay was cancelled or missed in the last 90 days: what fees bring "
                                            "back shows here then."))
        elif lost[False][1]:
            then = 100.0 * lost[False][0] / lost[False][1]
            insight = ctx.insight(
                'good' if round(recovered) >= round(then) else 'warn',
                _("Cancellation and no-show fees bring back **%(now)s** of the room revenue lost, against %(then)s "
                  "the 90 days before.", now=ctx.pct(recovered), then=ctx.pct(then)))
        else:
            insight = ctx.insight('note', _("Cancellation and no-show fees bring back **%(now)s** of the room revenue "
                                            "lost in the last 90 days; the 90 days before had none to compare.",
                                            now=ctx.pct(recovered)))
        links = []
        if ctx.can_open(COMMISSIONS):
            links.append({
                'label': _("Commissions to bill"), 'icon': 'receipt',
                'sub': _("%(amount)s more before departure", amount=ctx.money(commission['pending']))
                if commission['pending'] else _("billed once the guests have left"),
                'value': ctx.money(commission['due']),
                'open': commission['open'] or ctx.action(
                    COMMISSIONS, domain=[('property_id', '=', prop.id), ('commission_state', '=', 'due')],
                    name=_("Commissions to bill")),
            })
        if lost[True][2]:
            links.append({
                'label': _("Cancellations and no-shows"), 'icon': 'calendar',
                'sub': _("the last 90 days"),
                'value': ctx.money(lost[True][0]),
                'open': ctx.records(cancelled, _("Cancellations and no-shows, 90 days"), xmlid=STAYS),
            })
        return {'minis': minis, 'insight': insight, 'links': links}

    @api.model
    def _tk_cr_fin_spend(self, prop, ctx):
        """Outlets, spa, activities, extras and fees on the folios per room night sold, by week of closed nights,
        against the mean of the 7 weeks before."""
        _ = self.env._
        start = ctx.day - timedelta(days=7 * WEEKS)
        weeks = [start + timedelta(days=7 * index) for index in range(WEEKS)]
        streams = {'outlet': [0.0] * WEEKS, 'spa': [0.0] * WEEKS, 'activity': [0.0] * WEEKS,
                   'extra': [0.0] * WEEKS}
        week_of = lambda day: (day - start).days // 7    # noqa: E731
        for day, source, amount in self.env['tk.resort.folio.line']._read_group(
                [('property_id', '=', prop.id), ('source', 'in', ('outlet', 'extra', 'fee')),
                 ('is_corrected', '=', False), ('date', '>=', start), ('date', '<', ctx.day)],
                ['date:day', 'source'], ['price_subtotal:sum']):
            streams['outlet' if source == 'outlet' else 'extra'][week_of(day)] += amount or 0.0
        if any(streams['extra']):
            # spa treatments and activities are extras their bookings posted
            self.env.flush_all()
            self.env.cr.execute(SQL(
                """SELECT line.date, coalesce(sum(line.price_subtotal) FILTER (WHERE spa.id IS NOT NULL), 0),
                          coalesce(sum(line.price_subtotal) FILTER (WHERE act.id IS NOT NULL), 0)
                     FROM tk_resort_folio_line line
                LEFT JOIN tk_resort_spa_booking spa ON spa.folio_line_id = line.id
                LEFT JOIN tk_resort_activity_booking act ON act.folio_line_id = line.id
                    WHERE line.property_id = %s AND line.source = 'extra' AND NOT coalesce(line.is_corrected, false)
                      AND line.date >= %s AND line.date < %s AND (spa.id IS NOT NULL OR act.id IS NOT NULL)
                 GROUP BY line.date""", prop.id, start, ctx.day))
            for day, spa, activity in self.env.cr.fetchall():
                index = week_of(day)
                streams['spa'][index] += spa
                streams['activity'][index] += activity
                streams['extra'][index] -= spa + activity
        sold = ctx.sold(ctx.dates(start, 7 * WEEKS))
        nights = [0] * WEEKS
        for day, count in sold.items():
            nights[week_of(day)] += count
        per_night = {key: [round(values[i] / nights[i], 2) if nights[i] else None for i in range(WEEKS)]
                     for key, values in streams.items()}
        totals = [sum(streams[key][i] for key in streams) / nights[i] if nights[i] else None for i in range(WEEKS)]
        # a week of the chart opens the folios of its postings beyond the room (none posted: nothing to open)
        beyond = [('property_id', '=', prop.id), ('source', 'in', ('outlet', 'extra', 'fee')),
                  ('is_corrected', '=', False)]
        opens = [ctx.folios_with(
            beyond + [('date', '>=', fields.Date.to_string(week)),
                      ('date', '<', fields.Date.to_string(week + timedelta(days=7)))],
            _("Spend beyond the room, the week of %(day)s", day=ctx.date_label(week, 'd MMM')))
            if any(streams[key][index] for key in streams) else False for index, week in enumerate(weeks)]
        result = {'labels': [str(week) for week in weeks], 'series': per_night, 'opens': opens,
                  'totals': [round(total, 2) if total is not None else None for total in totals]}
        if not any(sum(streams[key][i] for key in streams) for i in range(WEEKS)):
            return dict(result, empty=_("No spend beyond the room was posted in the last 8 weeks: outlets, spa, "
                                        "activities and extras show here by week."), insight=False, mean=None)
        before = [total for total in totals[:-1] if total is not None]
        last = totals[-1]
        if not before or last is None:
            return dict(result, empty=_("Spend per occupied night shows here once two weeks of nights are sold "
                                        "and closed."), insight=False, mean=None)
        mean = sum(before) / len(before)
        result['mean'] = round(mean, 2)
        change = 100.0 * (last / mean - 1) if mean else 0.0
        labels = {'outlet': _("Outlets"), 'spa': _("Spa"), 'activity': _("Activities"), 'extra': _("Extras and fees")}
        moves = []
        for key, values in per_night.items():
            then = [value for value in values[:-1] if value is not None]
            base = sum(then) / len(then) if then else 0.0
            if base and values[-1] is not None:
                moves.append((abs(values[-1] / base - 1), key, 100.0 * (values[-1] / base - 1)))
        text = _("Last week **%(value)s** per occupied night, %(change)s%% on the mean of the 7 weeks before.",
                 value=ctx.money(last), change=ctx.signed(change))
        if moves:
            _size, key, move = max(moves)
            text += ' ' + _("Biggest move: **%(stream)s %(change)s%%**.", stream=labels[key], change=ctx.signed(move))
        result.update(empty=False, insight=ctx.insight(ctx.state('revpar_var', change), text),
                      last=ctx.money(last))
        return result

    # ------------------------------------------------------------------ how it is made, the head's buttons

    @api.model
    def _tk_cr_book_finance(self):
        _ = self.env._
        entry = self._tk_cr_book_entry
        return [
            entry('inhouse_bal', _("Balances owed"),
                  _("still to pay on the folios of stays in house (and of today's departures); folios still open "
                    "after check-out whose payer is not on direct billing"),
                  _("Folios: what is still to pay (charges − deposits paid − invoices paid) · the stay's state and "
                    "departure date · whether the payer is on direct billing"), 'balance_out',
                  _("The folios still to pay: of the stays in house, or after departure; a row: its stay or folio")),
            entry('ledger', _("City ledger aging"),
                  _("what is still to pay on folio invoices, by days past due (not yet due counts in 0–30); the "
                    "share over 60 days; the biggest debtors. Shown with the Invoicing rights"),
                  _("Folio invoices: posted customer invoices not paid yet, the amount still due, the due date and "
                    "the customer"), 'ledger60',
                  _("The invoices of the share over 60 days, of the age or of the debtor clicked")),
            entry('deposit', _("Arrivals secured"),
                  _("deposits paid / stay value, confirmed arrivals of the next 7 days (from tomorrow); stays with "
                    "no deposit once free cancellation is over (30 days ahead)"),
                  _("Folios: the deposits paid · reservations: their value, arrival date and cancellation policy "
                    "(free cancellation until) · deposit invoices not paid yet (asked)"), 'deposit',
                  _("The arrivals counted (of the 7 days, or of the day clicked); a line of the card: its stays or "
                    "deposit invoices")),
            entry('dso', _("Days to collect"),
                  _("what is still to pay on folio invoices / (folio invoicing of the last 90 days / 90)"),
                  _("Folio invoices: the amount still due; their totals by invoice date, invoices minus credit "
                    "notes; deposit invoices left out"), 'dso', _("The folio invoices still to be paid")),
            entry('por', _("Spend beyond the room"),
                  _("outlet, extra and fee postings / room nights sold, by week of closed nights (8 weeks), against "
                    "the mean of the 7 weeks before"),
                  _("Folio postings: their amount by kind and day, corrected postings left out · the postings spa "
                    "and activity bookings made · reserved nights (the nights sold)"), None,
                  _("The folios of the week clicked")),
            entry('fees', _("Commissions and fees"),
                  _("agents' commission once their guests have left (to bill); cancellation and no-show fees / "
                    "room revenue of the stays cancelled or missed (90 days), against the 90 days before; "
                    "no-shows / arrivals due (90 days)"),
                  _("Reservations: the agent's commission and whether it is to bill, the cancellation fee, the "
                    "room amount, when and how the stay was cancelled, the arrival date"), None,
                  _("The commissions to bill; the stays cancelled or missed in 90 days; the no-shows")),
        ]

    @api.model
    def _tk_cr_actions_finance(self):
        _ = self.env._
        return [
            {'label': _("Folios"), 'icon': 'receipt', 'xmlid': 'tk_resort.tk_resort_folio_action', 'primary': True},
            {'label': _("City ledger"), 'icon': 'money', 'xmlid': 'tk_resort.tk_resort_city_ledger_action'},
            {'label': _("Run the night audit"), 'icon': 'moon',
             'xmlid': 'tk_resort.tk_resort_night_audit_wizard_action'},
            {'label': _("Owner statements"), 'icon': 'receipt',
             'xmlid': 'tk_resort.tk_resort_owner_statement_action'},
        ]
