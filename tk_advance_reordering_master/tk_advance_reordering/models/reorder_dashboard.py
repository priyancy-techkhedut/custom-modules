# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Dashboard (approved demo docs/design/p6_dashboard.html): every figure, and for each one the exact list it opens,
so the count on the screen is always the count of the list."""
from collections import defaultdict
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date, formatLang

from .reorder_levels import METHOD_LABELS, ORIGIN
from .reorder_theme import PALETTES, _tokens

PERIOD_DAYS = {'week': 7, 'month': 30, 'quarter': 91, 'year': 365}


class ResCompanyDashboard(models.Model):
    _inherit = 'res.company'

    tk_reorder_dash_preset = fields.Selection(
        [('app', "Same as the app")] + [(key, label) for key, (label, _light, _dark) in PALETTES.items()],
        string="Dashboard Colours", default='app', required=True)


class ResConfigSettingsDashboard(models.TransientModel):
    _inherit = 'res.config.settings'

    tk_reorder_dash_preset = fields.Selection(related='company_id.tk_reorder_dash_preset', readonly=False)


class ResUsersSettingsDashboard(models.Model):
    _inherit = 'res.users.settings'

    # empty: the dashboard follows Odoo's own light or dark mode until the user presses its Light / Dark button
    tk_reorder_dash_mode = fields.Selection([('light', "Light"), ('dark', "Dark")], string="Reordering Dashboard Mode")


class TkReorderProfileDashboard(models.Model):
    _inherit = 'tk.reorder.profile'

    @api.model
    def set_dashboard_mode(self, mode):
        if mode in ('light', 'dark'):
            self.env['res.users.settings']._find_or_create_for_user(self.env.user).tk_reorder_dash_mode = mode
        return True

    @api.model
    def get_dashboard(self, period='month', warehouse_id=False):
        """All sections at once (one call when the screen opens or a filter changes)."""
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can open the dashboard."))
        company = self.env.company
        currency = company.currency_id
        # whole amounts, as on the approved demo (the currency format always adds cents)
        money = lambda value: (f"{currency.symbol}\u00a0{value:,.0f}" if currency.position == 'before'
                               else f"{value:,.0f}\u00a0{currency.symbol}")
        today = fields.Date.context_today(self)
        days = PERIOD_DAYS.get(period, 30)
        since = today - timedelta(days=days)
        base = [('company_id', '=', company.id)] + ([('warehouse_id', '=', int(warehouse_id))] if warehouse_id else [])
        P = self.with_context(active_test=False)
        profiles = P.search(base)
        cost = lambda p: p._tk_class_price()

        def act(name, domain, model='tk.reorder.profile', views='list,form'):
            return {'name': name, 'model': model, 'domain': domain, 'views': views,
                    # vendors open the app's Vendors list (promised, real, on time), not the plain contact list
                    'list_view': vendor_list if model == 'res.partner' else False}
        vendor_list = self.env.ref('tk_advance_reordering.tk_reorder_vendor_view_list').id

        # ---- buying
        planner = self.get_planner(warehouse_id)      # money, vendors and lines of the chosen warehouse
        lines = [l for v in planner['vendors'] for l in v['lines']]
        fits = [l['id'] for l in lines if l['fits']]
        waits = [l['id'] for l in lines if not l['fits']]
        below = [v for v in planner['vendors'] if v['id'] and v['minimum'] and not v['reached']]
        soon = profiles.filtered('runs_out_first').sorted('urgency')
        over = profiles.filtered('too_much')
        stopped = profiles.filtered(lambda p: p.reason == 'no_sale')
        moves = profiles.filtered(lambda p: p.move_qty > 0)
        stock_value = sum(p.on_hand * cost(p) for p in profiles if p.on_hand > 0) or 1.0
        over_money = sum(over.mapped('excess_value'))

        # ---- missed sales in the period: real demand the empty shelves could not serve, at sale price
        # one sum in the database: a big company has 100,000 month rows (the lines are already the user's own)
        self.env['tk.reorder.demand.month'].flush_model()
        self.env.cr.execute("""
            SELECT COALESCE(SUM(GREATEST(0, m.clean_qty - (m.sold_qty - m.returned_qty)) * t.list_price), 0),
                   COALESCE(SUM((m.sold_qty - m.returned_qty) * t.list_price), 0),
                   ARRAY_AGG(DISTINCT m.profile_id) FILTER (WHERE m.stockout_days > 0)
              FROM tk_reorder_demand_month m
              JOIN product_product pp ON pp.id = m.product_id
              JOIN product_template t ON t.id = pp.product_tmpl_id
             WHERE m.profile_id = ANY(%s) AND m.month >= %s""", [profiles.ids, since.replace(day=1)])
        missed, sold_value, missed_ids = self.env.cr.fetchone()
        sold_value, missed_ids = sold_value or 1.0, missed_ids or []

        # ---- guesses
        class_a = profiles.filtered(lambda p: p.abc_class == 'A' and p.method not in (False, 'new', 'like'))
        close_a = round(sum(class_a.mapped('accuracy')) / len(class_a)) if class_a else 0
        vendors = profiles.vendor_id.filtered('tk_receipts')
        receipts = sum(vendors.mapped('tk_receipts')) or 1
        on_time = round(sum(v.tk_on_time_pct * v.tk_receipts for v in vendors) / receipts) if vendors else 0
        worst = min(vendors, key=lambda v: v.tk_on_time_pct, default=None)
        waiting = self.env['tk.reorder.change'].search([('state', '=', 'waiting'), ('profile_id', 'in', profiles.ids)],
                                                       order='create_date')
        oldest = (fields.Datetime.now() - waiting[0].create_date).days if waiting else 0
        changes = self.env['tk.reorder.change'].search([('profile_id', 'in', profiles.ids),
                                                        ('create_date', '>=', fields.Datetime.to_datetime(since))])
        snaps = self.env['tk.reorder.snapshot'].search([('profile_id', 'in', profiles.ids), ('done', '=', True)])
        scored = snaps.filtered('has_ai')
        ai_better = scored.filtered(lambda s: s.ai_accuracy > s.accuracy)

        # ---- coming
        events = self.env['tk.reorder.event'].search([('company_id', '=', company.id), ('date_to', '>=', today),
                                                      ('date_from', '<=', today + timedelta(days=90))])
        if warehouse_id:
            events = events.filtered(lambda e: not e.warehouse_id or e.warehouse_id.id == int(warehouse_id))
        ending = profiles.filtered('last_buy')
        borrowing = profiles.filtered(lambda p: p.method == 'like')

        tone = lambda bad, warn=False: 'bad' if bad else ('warn' if warn else 'ok')
        word = {'bad': _("act today"), 'warn': _("watch"), 'ok': _("good")}
        kpi = lambda key, label, value, sub, state, action, hero=False, pct=None: {
            'key': key, 'label': label, 'value': value, 'sub': sub, 'tone': state, 'word': word.get(state, ''),
            'action': action, 'hero': hero, 'pct': pct}

        order_kpi = kpi('order', _("To order this week"), money(planner['used']),
                        _("of the %(budget)s weekly budget · %(left)s left", budget=money(planner['budget']),
                          left=money(max(0.0, planner['budget'] - planner['used'])))
                        if planner['budget'] else _("no weekly budget set"), '',
                        act(_("Order now"), [('id', 'in', fits)]), hero=True,
                        pct=min(100, planner['used'] / planner['budget'] * 100) if planner['budget'] else 0)
        missed_pct = missed / sold_value * 100
        over_pct = over_money / stock_value * 100
        overview = [
            order_kpi,
            kpi('soon', _("Runs out before delivery"), len(soon),
                _("class A: %s", len(soon.filtered(lambda p: p.abc_class == 'A'))),
                tone(any(p.abc_class == 'A' for p in soon), bool(soon)),
                act(_("Runs out before delivery"), base + [('runs_out_first', '=', True)])),
            kpi('missed', _("Missed sales"), money(missed), _("%s %% of sales", round(missed_pct, 1)),
                tone(missed_pct > 5, missed_pct > 2), act(_("Had an empty shelf"), [('id', 'in', missed_ids)])),
            kpi('over', _("Money in too much stock"), money(over_money), _("%s %% of stock value", round(over_pct)),
                tone(False, over_pct > 10), act(_("Too much stock"), base + [('too_much', '=', True)])),
            # nothing measured yet (new database): a dash and no status word, not "0 % · watch"
            kpi('close', _("Guesses for class A"), f"{close_a} %" if class_a else "—",
                _("closeness on 3 test months") if class_a else _("not measured yet"),
                tone(False, close_a < 70) if class_a else '', act(_("Class A"), [('id', 'in', class_a.ids)])),
            kpi('ontime', _("Vendors on time"), f"{on_time} %" if vendors else "—",
                _("%(vendor)s late %(late)s of %(n)s", vendor=worst.name, late=worst.tk_late, n=worst.tk_receipts)
                if worst else _("no receipts measured yet"),
                tone(on_time < 60, on_time < 85) if vendors else '',
                act(_("Vendors"), [('id', 'in', vendors.ids)], model='res.partner', views='list,form')),
            kpi('review', _("Waiting for review"), len(waiting), (_("waiting since today") if not oldest else _("oldest 1 day") if oldest == 1 else _("oldest %s days", oldest)) if waiting else _("nothing waits"),
                tone(False, oldest > 7), act(_("Review Changes"), [('id', 'in', waiting.ids)], model='tk.reorder.change',
                                              views='list')),
        ]
        buy = [
            dict(order_kpi, label=_("Inside this week's budget"), sub=_("%(n)s lines · %(v)s vendors", n=len(fits),
                                                                         v=len([v for v in planner['vendors']
                                                                                if any(l['fits'] for l in v['lines'])]))),
            kpi('waits', _("Waits for next week"), len(waits), _("least urgent lines"), '',
                act(_("Waits for next week"), [('id', 'in', waits)])),
            kpi('min', _("Vendors below their minimum"), len(below),
                _("%(v)s %(gap)s to go", v=below[0]['name'], gap=below[0]['short_text']) if below else _("every minimum reached"),
                tone(False, bool(below)), act(_("Below their minimum"), [('id', 'in', [v['id'] for v in below])],
                                              model='res.partner', views='list,form')),
            kpi('move', _("Could move instead of buying"), money(sum(moves.sudo().mapped('move_value'))),
                _("%s products", len(moves)), '', act(_("Move before buying"), [('id', 'in', moves.ids)])),
        ]
        turns = sum(profiles.sudo().mapped('year_value')) / stock_value
        shelf = [
            dict(overview[3], hero=True, pct=min(100, over_pct), sub=_("stock sales will not use up in time, at cost")),
            kpi('dead', _("No sale for months"), money(sum(p.on_hand * cost(p) for p in stopped if p.on_hand > 0)),
                _("%s products", len(stopped)), tone(False, bool(stopped)), act(_("No sale"), [('id', 'in', stopped.ids)])),
            kpi('turns', _("Stock turns, 12 months"), f"{turns:.1f}×", _("sales at cost ÷ stock now"), '',
                act(_("Demand"), base)),
        ]
        guess = [
            # nothing measured yet: the same dash and words as the overview tile, never "0 %"
            dict(overview[4], hero=True, pct=close_a,
                 sub=_("how close the guess came on 3 months it did not see") if class_a else _("not measured yet")),
            kpi('ai', _("AI closer than the app"), f"{round(len(ai_better) / len(scored) * 100)} %" if scored else "—",
                _("of %s scored months", len(scored)) if scored else _("no month scored yet"), '',
                act(_("AI vs the App"), [('id', 'in', scored.ids)], model='tk.reorder.snapshot', views='list')),
            kpi('changes', _("Changes in the period"), len(changes),
                _("%(auto)s applied on their own · %(ok)s approved", auto=len(changes.filtered(lambda c: c.auto and c.state == 'applied')),
                  ok=len(changes.filtered(lambda c: not c.auto and c.state == 'applied'))), '',
                act(_("Changes"), [('id', 'in', changes.ids)], model='tk.reorder.change', views='list')),
        ]
        extra = sum(events.mapped('extra_qty'))
        coming = [
            kpi('planned', _("Planned demand, next 90 days"), _("%s units", round(extra)),
                _("%(c)s big orders or contracts · %(p)s promotions and others",
                  c=len(events.filtered(lambda e: e.kind == 'order')), p=len(events.filtered(lambda e: e.kind != 'order'))),
                '', act(_("Planned Demand"), [('id', 'in', events.ids)], model='tk.reorder.event', views='list,form'),
                hero=True, pct=min(100, len(events) * 20)),
            kpi('stopping', _("Being stopped"), len(ending), _("%s units left to sell", round(sum(ending.mapped('on_hand')))),
                '', act(_("Being Stopped"), [('id', 'in', ending.ids)])),
            kpi('like', _("New, borrowing a guess"), len(borrowing),
                _("%(p)s sells like %(l)s", p=borrowing[0].product_id.name, l=borrowing[0].product_id.tk_sells_like_id.name)
                if borrowing else _("none"), '', act(_("Sells like"), [('id', 'in', borrowing.ids)])),
        ]

        # ---- charts and tables
        vendor_cards = [v for v in planner['vendors'] if v['id']][:6]
        split = defaultdict(float)
        split_ids = defaultdict(list)
        for p in profiles.filtered(lambda p: p.on_hand > 0):
            part = 'nosale' if p.reason == 'no_sale' else 'over' if p.too_much else 'low' if p.need_order else 'fine'
            split[part] += p.on_hand * cost(p)
            split_ids[part].append(p.id)
        promised = vendors.sorted(lambda v: -(v.tk_real_days - v.tk_promised_days))[:6]
        weeks = []
        for back in range(4, -1, -1):
            start = today - timedelta(days=today.weekday() + 7 * back)
            orders = self.env['purchase.order'].search([
                ('company_id', '=', company.id), ('origin', 'ilike', ORIGIN), ('state', '!=', 'cancel'),
                ('create_date', '>=', fields.Datetime.to_datetime(start)),
                ('create_date', '<', fields.Datetime.to_datetime(start + timedelta(days=7)))])
            weeks.append({'label': _("W%s", start.isocalendar()[1]), 'value': round(sum(orders.mapped('amount_untaxed'))),
                          'action': act(_("Requests for quotation"), [('id', 'in', orders.ids)], model='purchase.order')})
        cats = defaultdict(lambda: {'fine': 0.0, 'over': 0.0, 'nosale': 0.0, 'ids': []})
        for p in profiles.filtered(lambda p: p.on_hand > 0):
            part = 'nosale' if p.reason == 'no_sale' else 'over' if p.too_much else 'fine'
            row = cats[p.categ_id.name or _("Other")]
            row[part] += p.on_hand * cost(p)
            row['ids'].append(p.id)
        by_class = []
        for letter in 'ABC':
            group = profiles.filtered(lambda p: p.abc_class == letter and p.on_hand > 0)
            weight = sum(p.on_hand * cost(p) for p in group) or 1.0
            by_class.append({'label': _("Class %s", letter),
                             'value': round(sum(min(p.days_left, 365) * p.on_hand * cost(p) for p in group) / weight),
                             'action': act(_("Class %s", letter), [('id', 'in', group.ids)])})
        ways = defaultdict(list)
        for p in profiles.filtered(lambda p: p.method not in (False, 'new', 'like')):
            ways[p.method].append(p)
        labels = dict(METHOD_LABELS)
        ai_months = defaultdict(lambda: [[], []])
        for s in scored:
            ai_months[s.month][0].append(s.accuracy)
            ai_months[s.month][1].append(s.ai_accuracy)
        self.env.cr.execute("SELECT month, SUM(stockout_days) FROM tk_reorder_demand_month "
                            "WHERE profile_id = ANY(%s) AND month >= %s GROUP BY month",
                            [profiles.ids, (today - relativedelta(months=11)).replace(day=1)])
        empty = defaultdict(int, self.env.cr.fetchall())
        future = defaultdict(float)
        for p in profiles:
            for m, q in (p.forecast or []):
                future[m[:7]] += q
        planned_month = defaultdict(float)
        for e in events.filtered('extra_qty'):
            for i in range(6):
                month = today.replace(day=1) + relativedelta(months=i)
                inside, _length = e._month_share(month)
                planned_month[month.strftime('%Y-%m')] += e.extra_qty * inside / e._days()
        coming_months = sorted(future)[:6]

        return {
            'currency': currency.name, 'today': format_date(self.env, today),
            'warehouses': [{'id': w.id, 'name': w.name} for w in self.env['stock.warehouse'].search([('company_id', '=', company.id)])],
            'theme': self._dashboard_theme(company),
            'mode': self.env['res.users.settings']._find_or_create_for_user(self.env.user).tk_reorder_dash_mode or '',
            'counts': {'buy': len(fits), 'shelf': len(over | stopped)},
            'sections': {
                'overview': {'tiles': overview,
                             'vendors': [{'label': v['name'], 'value': round(v['total']), 'minimum': round(v['minimum']),
                                          'action': act(v['name'], [('id', 'in', [l['id'] for l in v['lines']])])}
                                         for v in vendor_cards],
                             'split': [{'key': k, 'label': lbl, 'value': round(split[k]),
                                        'action': act(lbl, [('id', 'in', split_ids[k])])}
                                       for k, lbl in (('fine', _("Fine")), ('low', _("Low")), ('over', _("Too much")),
                                                      ('nosale', _("No sale")))],
                             'soon': [{'id': p.id, 'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                                       'lasts': p.days_left, 'lead': p.lead_days, 'vendor': p.vendor_id.name or '',
                                       'value': money(p.sudo().suggested_value)} for p in soon[:8]]},
                'buy': {'tiles': buy,
                        'days': [{'label': v.name, 'promised': round(v.tk_promised_days, 1), 'real': round(v.tk_real_days, 1),
                                  'action': act(v.name, [('id', '=', v.id)], model='res.partner', views='list,form')}
                                 for v in promised],
                        'weeks': weeks, 'budget': round(planner['budget'])},
                'shelf': {'tiles': shelf,
                          'cats': [{'label': name, 'fine': round(r['fine']), 'over': round(r['over']), 'nosale': round(r['nosale']),
                                    'action': act(name, [('id', 'in', r['ids'])])}
                                   for name, r in sorted(cats.items(), key=lambda i: -(i[1]['fine'] + i[1]['over'] + i[1]['nosale']))[:6]],
                          'classes': by_class,
                          'dead': [{'id': p.id, 'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                                    'on_hand': round(p.on_hand), 'last': format_date(self.env, p.last_sale) if p.last_sale else _("Never"),
                                    'money': money(p.on_hand * cost(p)), 'why': p.why or ''}
                                   for p in stopped.sorted(lambda p: -p.on_hand * cost(p))[:8]]},
                'guess': {'tiles': guess,
                          'ways': [{'label': labels[k], 'value': round(sum(x.accuracy for x in v) / len(v)),
                                    'action': act(labels[k], [('id', 'in', [x.id for x in v])])}
                                   for k, v in sorted(ways.items(), key=lambda i: -len(i[1]))],
                          'ai': [{'label': format_date(self.env, m, date_format='MMM'),
                                  'app': round(sum(v[0]) / len(v[0])), 'ai': round(sum(v[1]) / len(v[1]))}
                                 for m, v in sorted(ai_months.items())][-6:],
                          'empty': [{'label': format_date(self.env, m, date_format='MMM'), 'value': n,
                                     'action': act(_("Months with an empty shelf"),
                                                   [('profile_id', 'in', profiles.ids), ('month', '=', m), ('stockout_days', '>', 0)],
                                                   model='tk.reorder.demand.month', views='list')}
                                    for m, n in sorted(empty.items())]},
                'coming': {'tiles': coming,
                           'months': [{'label': format_date(self.env, fields.Date.to_date(m + '-01'), date_format='MMM'),
                                       'usual': round(max(0.0, future[m] - planned_month[m])),
                                       'planned': round(planned_month[m])} for m in coming_months],
                           'events': [{'id': e.id, 'name': e.name, 'product': e.product_id.display_name,
                                       'warehouse': e.warehouse_id.name or _("All warehouses"),
                                       'start': format_date(self.env, e.date_from), 'end': format_date(self.env, e.date_to),
                                       'effect': (_("+%s %% sales", round(e.uplift_pct)) if e.uplift_pct else '') +
                                                 (_(" +%s units", round(e.extra_qty)) if e.extra_qty else '')} for e in events]},
            },
        }

    @api.model
    def _dashboard_theme(self, company):
        """The dashboard's colours: its own palette (Settings), or the app's."""
        preset = company.tk_reorder_dash_preset
        if preset in PALETTES:
            _label, light, dark = PALETTES[preset]
            return {'light': _tokens(light), 'dark': _tokens(dark)}
        theme = company._tk_reorder_theme()
        return {'light': theme['light'], 'dark': theme['dark']}
