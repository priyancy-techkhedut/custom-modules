# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""From the cleaned history to advice: the way of guessing, ABC class, order levels, what to do and why."""
from dateutil.relativedelta import relativedelta

from datetime import timedelta

from odoo import _, api, fields, models
from odoo.tools import float_round
from odoo.tools.misc import format_date
from odoo.exceptions import UserError

from . import forecast_engine as fe

METHOD_LABELS = [
    ('new', "Too new to test"), ('steady', "Steady average"), ('recent', "Recent months count more"),
    ('trend', "Rising or falling"), ('seasonal', "Seasonal"), ('slow', "Slow seller"),
    ('like', "Sells like another product"),
]
REASONS = [
    ('no_sale', "No sale for months"), ('too_much', "Too much stock"), ('season', "Season starts"),
    ('empty_shelf', "Empty shelf last year"), ('faster', "Selling faster"), ('slower', "Selling slower"),
    ('new', "New product"), ('under', "Under order level"), ('move', "Spare stock nearby"),
    ('event', "Planned demand"), ('last_buy', "Being stopped"), ('ok', "Fine"),
]


# the source written on the app's orders and transfers: the product name, never translated, so they can be found
ORIGIN = "Advance Reordering"

class TkReorderProfileLevels(models.Model):
    _inherit = 'tk.reorder.profile'

    method = fields.Selection(METHOD_LABELS, "Way of Guessing", readonly=True,
                              help="Picked by testing every way on the last 3 months and keeping the closest one.")
    method_locked = fields.Selection(METHOD_LABELS[1:], "Always Guess By",
                                     help="Leave empty to let the app pick the closest way every night.")
    accuracy = fields.Float("Closest Guess (%)", readonly=True, aggregator='avg', digits=(16, 0),
                            help="How close this way of guessing came on the last 3 months, which it did not see.")
    tested = fields.Json("Ways Tested", readonly=True)
    forecast = fields.Json("Next Months", readonly=True)
    next_month_qty = fields.Float("Next Month", digits='Product Unit', readonly=True)
    steadiness = fields.Float("Ups and Downs", readonly=True,
                              help="How much the months differ from each other, compared with the average month.")
    abc_class = fields.Selection([('A', "A"), ('B', "B"), ('C', "C")], "Class", readonly=True, index=True,
                                 help="A: the few products that make most of the money sold. C: the many small ones.")
    xyz_class = fields.Selection([('X', "Steady"), ('Y', "Changes"), ('Z', "Jumps a lot")], "Demand Pattern",
                                 readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    year_value = fields.Monetary("Sold in 12 Months (Cost)", readonly=True,
                                 groups='tk_advance_reordering.group_tk_reorder_planner')
    lead_days = fields.Integer("Delivery Days", readonly=True,
                               help="From the reordering rule, or the vendor's delivery time.")
    daily_noise = fields.Float("Usual Daily Ups and Downs", digits='Product Unit', readonly=True)
    service_level = fields.Float("Days Covered (%)", readonly=True, digits=(16, 0))
    forecast_stock = fields.Float("Stock Counting Orders", digits='Product Unit', readonly=True,
                                  help="On hand, plus what is on its way, minus what customers already ordered.")
    days_left = fields.Integer("Stock Lasts (Days)", readonly=True,
                               help="Days the stock lasts at the expected sales, counting what is on its way and what "
                                    "customers already ordered.")
    days_on_hand = fields.Integer("On the Shelves Lasts (Days)", readonly=True,
                                  help="Days the stock physically in the warehouse lasts at the expected sales, "
                                       "without counting what is only expected to arrive.")
    buffer_qty = fields.Float("Buffer", digits='Product Unit', readonly=True)
    suggested_min = fields.Float("Order When Stock Falls To", digits='Product Unit', readonly=True)
    suggested_max = fields.Float("Fill Up To", digits='Product Unit', readonly=True)
    current_min = fields.Float("Odoo Orders At", digits='Product Unit', compute='_compute_current_levels')
    current_max = fields.Float("Odoo Fills Up To", digits='Product Unit', compute='_compute_current_levels')
    suggested_qty = fields.Float("Order Now", digits='Product Unit', readonly=True)
    vendor_id = fields.Many2one('res.partner', "Vendor", readonly=True)
    suggested_value = fields.Monetary("Order Value", readonly=True,
                                      groups='tk_advance_reordering.group_tk_reorder_planner')
    need_order = fields.Boolean("Order Now?", readonly=True, index=True)
    runs_out_first = fields.Boolean("Runs Out Before Delivery", readonly=True, index=True)
    no_sale_stop = fields.Boolean("No Sale For Long", readonly=True,
                                  help="No sale for the number of days set in the settings: stop buying it.")
    too_much = fields.Boolean("Too Much Stock", compute='_compute_too_much', store=True, index=True,
                              help="Stock on the shelves lasts longer than the days set in the settings, or the "
                                   "product has not sold for long. It follows the setting at once.")
    excess_value = fields.Monetary("Money in Extra Stock", compute='_compute_excess_value', store=True,
                                   groups='tk_advance_reordering.group_tk_reorder_planner')
    reason = fields.Selection(REASONS, "Why", readonly=True)
    why = fields.Char("In Plain Words", readonly=True)
    planning_mode = fields.Selection([('odoo', "Odoo's own levels"), ('try', "Compare only"), ('forecast', "The forecast")],
                                     "Rule Follows", compute='_compute_orderpoint_id')
    change_ids = fields.One2many('tk.reorder.change', 'profile_id', "Changes")
    waiting_review = fields.Boolean("Waiting for Review", compute='_compute_waiting_review', store=True, index=True)
    snapshot_ids = fields.One2many('tk.reorder.snapshot', 'profile_id', "Guesses Kept")

    @api.depends('on_hand', 'days_on_hand', 'no_sale_stop', 'last_sale', 'company_id.tk_reorder_too_much_days')
    def _compute_too_much(self):
        for profile in self:
            days = profile.company_id.sudo().tk_reorder_too_much_days
            # a product never sold has no "days its stock lasts": it is too much only once it counts as not selling
            profile.too_much = profile.on_hand > 0 and (
                profile.no_sale_stop or (bool(profile.last_sale) and profile.days_on_hand > days))

    @api.depends('too_much', 'on_hand', 'forecast', 'no_sale_stop', 'company_id.tk_reorder_too_much_days',
                 'product_id.standard_price', 'product_id.list_price')
    def _compute_excess_value(self):
        """Money in the stock above what the settings call enough: the units that sales will not use up within
        "Too Much Stock After" days (all of the stock when the product has not sold for long), at cost."""
        for profile in self:
            if not profile.too_much:
                profile.excess_value = 0.0
                continue
            days = profile.company_id.sudo().tk_reorder_too_much_days
            keep = 0.0 if profile.no_sale_stop else fe.demand_between(profile._rate(), 0, days)
            profile.excess_value = max(0.0, profile.on_hand - keep) * profile.sudo()._tk_class_price()

    def _compute_current_levels(self):
        for profile in self:
            rule = profile.orderpoint_id
            profile.current_min, profile.current_max = (rule.product_min_qty, rule.product_max_qty) if rule else (0, 0)

    @api.depends('change_ids.state')
    def _compute_waiting_review(self):
        for profile in self:
            profile.waiting_review = any(c.state == 'waiting' for c in profile.change_ids)

    # ------------------------------------------------------------------ planning

    def _tk_plan(self, company, results):
        """`results`: {profile id: demand engine result}. Writes the advice of these profiles."""
        today = fields.Date.context_today(self)
        for profile in self:
            all_months = results[profile.id]['months']
            # a young product has no finished month yet: its running month counts
            months = [r for r in all_months if r['month'] < today.replace(day=1)] or all_months
            profile.year_value = sum(r['clean'] for r in months[-12:]) * profile._tk_class_price()
        self._tk_classify(company)
        stock = self._tk_forecast_stock()
        lead_stats = self._tk_lead_stats(company)
        # products that sell like another one go last, so they borrow that product's fresh guess
        borrowers = self.filtered(lambda p: p.product_id.tk_sells_like_id)
        upcoming = self.env['tk.reorder.event'].search([('company_id', '=', company.id),
                                                        ('date_to', '>=', today)]).grouped('product_id')
        # what Odoo's own rules ask to order, for rules that do not follow the forecast (read once, in one batch)
        odoo_rules = self.orderpoint_id.filtered(lambda r: r.tk_mode != 'forecast')
        odoo_qty = {rule.id: rule.qty_to_order for rule in odoo_rules}
        for profile in (self - borrowers) + borrowers:
            profile._tk_plan_one(company, results[profile.id], stock.get(profile.id, 0.0), today, lead_stats,
                                 upcoming, odoo_qty)
        self._tk_balance(company)
        self.filtered(lambda p: p.planning_mode == 'forecast')._tk_propose(auto=True)
        self.env['tk.reorder.snapshot']._tk_keep(self, results)

    def _tk_class_price(self):
        """Money per unit for the ABC class: the cost, else the vendor's price, else the sales price, else 1 (the
        classes then follow the units). With no cost set, every product had 0 money and fell into class C."""
        self.ensure_one()
        seller = self._tk_vendor()
        product = self.product_id
        return product.standard_price or self._tk_seller_price(seller) or product.list_price or 1.0

    def _tk_classify(self, company):
        """ABC on the money sold over 12 months, across every product and warehouse of the company."""
        self.flush_model(['year_value', 'company_id'])
        self.env.cr.execute("SELECT id, year_value FROM tk_reorder_profile WHERE company_id = %s "
                            "ORDER BY year_value DESC NULLS LAST, id", [company.id])
        rows = self.env.cr.fetchall()
        total = sum(value or 0.0 for _id, value in rows)
        running, classes = 0.0, {}
        for profile_id, value in rows:
            share_before = running / total * 100 if total else 100
            running += value or 0.0
            classes.setdefault('C' if not value or share_before >= company.tk_reorder_class_b
                               else 'B' if share_before >= company.tk_reorder_class_a else 'A', []).append(profile_id)
        for letter, ids in classes.items():
            self.browse(ids).write({'abc_class': letter})

    def _tk_forecast_stock(self):
        """{profile id: on hand + coming in - going out}, one read per warehouse. Requests for quotation not yet
        confirmed count as coming in too (as on Odoo's own rules), so a line ordered today does not come back."""
        result = {}
        for warehouse, profiles in self.grouped('warehouse_id').items():
            products = profiles.product_id.with_context(warehouse_id=warehouse.id)
            free = {p.id: p.virtual_available for p in products}
            _by_place, in_rfq = profiles.product_id._get_quantity_in_progress(warehouse_ids=warehouse.ids)
            for profile in profiles:
                pid = profile.product_id.id
                result[profile.id] = free.get(pid, 0.0) + in_rfq.get((pid, warehouse.id), 0.0)
        return result

    def _tk_vendor(self):
        """The product's first vendor, on its normal price line: Odoo lists a vendor's price breaks (biggest
        quantity first) before it, and a break must stay a tip, not a forced minimum."""
        sellers = self.product_id.seller_ids.filtered(lambda s: not s.company_id or s.company_id == self.company_id)
        if not sellers:
            return sellers
        vendor = sellers[0].partner_id
        return sellers.filtered(lambda s: s.partner_id == vendor).sorted(lambda s: (s.min_qty, s.id))[:1]

    def _tk_plan_one(self, company, result, stock, today, lead_stats=({}, {}), upcoming=None, odoo_qty=None):
        totals = result['totals']
        # a product on sale for fewer days than "Spread first sales over" has no month to learn from yet: its
        # spread daily rate is used (a 15-day month would turn the first days into every day's sales again)
        young = totals['days'] < company.tk_reorder_spread_days
        full = [] if young else [r for r in result['months']
                                 if r['month'] < today.replace(day=1) and r['days'] >= 15]
        values = [r['clean'] * month_days(r['month']) / r['days'] for r in full]
        months = [r['month'] for r in full]
        chosen = fe.choose(values, months)
        if self.method_locked and len(values) >= fe.MIN_MONTHS:
            chosen['method'], chosen['accuracy'] = self.method_locked, chosen['tested'].get(self.method_locked)
            future = fe.forecast(self.method_locked, values, months, 6)
            chosen['months'] = [(m, q) for (m, _q), q in zip(chosen['months'], future)]
        if not chosen['months']:
            chosen['months'] = [(today.replace(day=1) + relativedelta(months=h), self.clean_daily * 30)
                                for h in range(6)]
        chosen = self._tk_sells_like(chosen, today)
        # levels use each planned day exactly; the months (charts, kept guesses) show the planned demand too
        mine = self._tk_my_events(today, upcoming)
        rate = self._tk_event_rate(fe.per_day(chosen['months'], today), today, mine)
        chosen['months'], events = self._tk_with_events(chosen['months'], today, mine)
        seller = self._tk_vendor()
        lead, lead_std, lead_source, promised = self._tk_lead(company, seller, lead_stats)
        # never sold: counted from its first day in stock, so a product received today is new, not "never sold"
        first = totals['first_day'] or today
        no_sale_days = (today - (totals['last_sale'] or first)).days
        never_sold = not totals['last_sale']
        stopped = no_sale_days >= company.tk_reorder_dead_days
        service = {'A': company.tk_reorder_service_a, 'B': company.tk_reorder_service_b}.get(
            self.abc_class, company.tk_reorder_service_c)
        low, high, buffer = (0.0, 0.0, 0.0) if stopped else fe.levels(
            rate, lead, company.tk_reorder_cover_days, totals['daily_noise'], service, lead_std)
        rule = self.orderpoint_id
        no_sale_yet = never_sold and not stopped and not any(q for _m, q in chosen['months'])
        if no_sale_yet and rule:
            # nothing to learn from yet: the rule's own levels stand until the product sells
            low, high, buffer = rule.product_min_qty, rule.product_max_qty, 0.0
        ending = self.product_id.tk_last_buy
        if ending:
            low = high = buffer = 0.0
        uom = self.product_id.uom_id
        lasts = fe.days_left(rate, stock)
        on_hand_days = fe.days_left(rate, self.on_hand)   # the shelves only: what is coming does not count
        need = high > 0 and stock <= low
        qty = self._tk_round_order(seller, float_round(high - stock, precision_rounding=uom.rounding, rounding_method='UP')) if need else 0.0
        end = self.product_id.tk_end_date
        if ending and end and end > today:
            final = fe.demand_between(rate, 0, (end - today).days) - stock   # one last order to reach the end date
            need = final >= 1
            qty = self._tk_round_order(seller, float_round(final, precision_rounding=uom.rounding, rounding_method='UP')) if need else 0.0
        asked = (odoo_qty or {}).get(rule.id, 0.0)
        odoo_asks = not need and not ending and not stopped and asked > 0
        if odoo_asks:
            # the rule follows Odoo's own levels and Odoo shows Order on it: the planner lists it too
            need, qty = True, asked
        # customers ordered more than the stock and what is coming (e.g. a new product's first big order, which
        # does not count as daily demand yet): order exactly what is missing, once
        short = not need and not ending and stock < -0.5
        if short:
            need = True
            qty = self._tk_round_order(seller, float_round(-stock, precision_rounding=uom.rounding, rounding_method='UP'))
        price = self._tk_seller_price(seller) if seller else self.product_id.standard_price
        too_much = self.on_hand > 0 and (stopped or (not never_sold and on_hand_days > company.tk_reorder_too_much_days))
        steady = fe.steadiness(values)
        reason, why = self._tk_reason(chosen, values, full, need, too_much, stopped, no_sale_days, on_hand_days,
                                      never_sold)
        if no_sale_yet and reason in ('new', 'under', 'ok'):
            reason, why = 'new', (_("No sale yet: the reordering rule's levels are kept until it sells.") if rule
                                  else _("No sale yet: nothing to order until it sells."))
        if short:
            reason, why = 'under', _("Customers ordered %(qty)s %(unit)s more than the stock and what is coming.",
                                     qty=round(-stock), unit=uom.name)
        if odoo_asks:
            reason, why = 'under', _("Odoo's reordering rule asks for %(qty)s %(unit)s (order at %(min)s, fill up "
                                     "to %(max)s).", qty=round(qty), unit=uom.name,
                                     min=round(rule.product_min_qty), max=round(rule.product_max_qty))
        if ending:
            reason, why = 'last_buy', (
                _("Last order: %(qty)s covers the sales until %(date)s.", qty=round(qty), date=format_date(self.env, end))
                if need else _("Being stopped: sell the %(qty)s %(unit)s left.", qty=round(self.on_hand),
                                unit=uom.name))
        else:
            soon = [e for e in events if e.date_from <= today + timedelta(days=lead + company.tk_reorder_cover_days)]
            if soon and reason in ('ok', 'under', 'new'):
                first = min(soon, key=lambda e: e.date_from)
                reason, why = 'event', _("Planned: %(name)s from %(date)s.", name=first.name,
                                         date=format_date(self.env, first.date_from))
        self.write({
            'method': chosen['method'], 'accuracy': (chosen['accuracy'] or 0.0) * 100,
            'tested': {k: round(v * 100) for k, v in chosen['tested'].items()},
            'forecast': [(m.isoformat(), round(q, 2)) for m, q in chosen['months']],
            'next_month_qty': chosen['months'][0][1],
            'steadiness': steady or 0.0,
            'xyz_class': 'Z' if steady is None or steady > 1.0 else 'Y' if steady > 0.5 else 'X',
            'lead_days': lead, 'lead_std': lead_std, 'lead_source': lead_source, 'promised_days': promised,
            'urgency': lasts - lead, 'price_tip': self._tk_price_tip(seller, qty),
            'daily_noise': totals['daily_noise'], 'service_level': service,
            'forecast_stock': stock, 'days_left': lasts, 'days_on_hand': on_hand_days, 'buffer_qty': buffer,
            'suggested_min': low, 'suggested_max': high, 'suggested_qty': qty,
            'vendor_id': seller.partner_id.id, 'suggested_value': qty * price,
            'need_order': need, 'runs_out_first': high > 0 and lasts < lead,
            'no_sale_stop': stopped, 'reason': reason, 'why': why,
        })
        # the flag and its money follow the settings and the stock: worked out again from what was just written
        self.env.add_to_compute(self._fields['too_much'], self)
        self.env.add_to_compute(self._fields['excess_value'], self)

    def _tk_reason(self, chosen, values, full, need, too_much, stopped, no_sale_days, lasts, never_sold=False):
        """The one reason shown on the line, with its numbers, in plain words."""
        unit = self.product_id.uom_id.name
        if stopped and self.on_hand > 0:
            if never_sold:
                return 'no_sale', _("Never sold. %(qty)s %(unit)s on the shelf: stop buying.",
                                    qty=round(self.on_hand), unit=unit)
            return 'no_sale', _("No sale in %(months)s months. %(qty)s %(unit)s on the shelf: stop buying.",
                                months=max(1, no_sale_days // 30), qty=round(self.on_hand), unit=unit)
        if too_much:
            return 'too_much', _("Stock lasts about %(days)s days at the expected sales.", days=lasts)
        if chosen['method'] == 'new':
            return 'new', _("Too new to test a way of guessing: plain average of %(n)s months.", n=len(values))
        recent = sum(values[-3:]) / 3 if values else 0.0
        coming = [q for _m, q in chosen['months'][:3]]
        if chosen['method'] == 'seasonal' and recent and max(coming) > 1.5 * recent:
            return 'season', _("Coming months sell %(times)s× the last months.",
                               times=round(max(coming) / recent, 1))
        empty = sum(r['stockout_days'] for r in full[-12:])
        if need and empty > 10:
            return 'empty_shelf', _("Shelf was empty %(days)s days last year. Those days count as real demand.",
                                    days=empty)
        if chosen['method'] == 'trend' and recent:
            change = (coming[0] - recent) / recent * 100
            if change > 10:
                return 'faster', _("Selling faster: up %(pct)s%% on the last 3 months.", pct=round(change))
            if change < -10:
                return 'slower', _("Selling slower: down %(pct)s%% on the last 3 months.", pct=round(-change))
        if need:
            return 'under', _("Stock is at or under the level to order.")
        return 'ok', False

    # ------------------------------------------------------------------ actions

    def _tk_propose(self, auto=False):
        """Turn the suggested levels into a change: small ones (or a manager's) apply now, big ones wait."""
        if not self.env.su and not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can change order levels."))
        Change = self.env['tk.reorder.change'].sudo()  # sudo: planners only read changes; the rules are applied here
        manager = self.env.user.has_group('tk_advance_reordering.group_tk_reorder_manager') and not auto
        for profile in self:
            rule = profile.orderpoint_id
            old_min, old_max = (rule.product_min_qty, rule.product_max_qty) if rule else (0.0, 0.0)
            # the app's own waiting proposal; an AI one waiting next to it is the manager's to decide
            pending = profile.change_ids.sudo().filtered(lambda c: c.state == 'waiting' and c.source != 'ai')
            if not changed_level(old_min, profile.suggested_min) and not changed_level(old_max, profile.suggested_max):
                pending.unlink()     # the rule already has these levels: nothing left to decide
                continue
            vals = {'profile_id': profile.id, 'old_min': old_min, 'old_max': old_max,
                    'new_min': profile.suggested_min, 'new_max': profile.suggested_max, 'auto': auto,
                    'note': profile.why or _("%(method)s guess, %(pct)s%% close. Delivery takes %(days)s days.",
                                             method=dict(METHOD_LABELS).get(profile.method, ''),
                                             pct=round(profile.accuracy), days=profile.lead_days)}
            change = pending[:1]
            if change:
                change.write(vals)
            else:
                change = Change.create(vals)
            if manager or change.change_pct <= profile.company_id.tk_reorder_auto_limit:
                change._tk_apply()

    def action_apply_levels(self):
        """Approve new levels (story button). A planner's big change waits for a manager."""
        self._tk_propose(auto=False)
        return True

    def action_keep_odoo(self):
        """Keep Odoo's levels: the rule stops following the forecast and nothing waits for review."""
        self.orderpoint_id._tk_set_mode('odoo')
        if self.env.user.has_group('tk_advance_reordering.group_tk_reorder_manager'):   # rejecting is a manager's
            waiting = self.change_ids.filtered(lambda c: c.state == 'waiting')
            waiting.sudo().write({'state': 'rejected', 'decided_by': self.env.uid,
                                  'decided_on': fields.Datetime.now()})
        return True


def month_days(month):
    return ((month + relativedelta(months=1)) - month).days


def changed_level(old, new):
    return abs((old or 0.0) - (new or 0.0)) >= 0.5