# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The product story: the at-a-glance header (plain words, the product's own numbers), the chart values, Order now."""
from collections import defaultdict
from datetime import datetime, time, timedelta

from markupsafe import Markup, escape

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import format_date
from odoo.tools.misc import formatLang

from odoo.addons.stock.models.stock_rule import Procurement

from . import forecast_engine as fe
from .reorder_levels import METHOD_LABELS, ORIGIN, REASONS

TONE = {'no_sale': 'warn', 'too_much': 'warn', 'season': 'bad', 'empty_shelf': 'bad', 'faster': 'warn',
        'slower': 'info', 'new': 'info', 'under': 'warn', 'move': 'warn', 'event': 'info', 'last_buy': 'warn',
        'ok': 'ok'}


class TkReorderProfileStory(models.Model):
    _inherit = 'tk.reorder.profile'

    story_html = fields.Html("At a Glance", compute='_compute_story', sanitize=False)
    chart_data = fields.Json("Chart", compute='_compute_story')
    reason_tone = fields.Char(compute='_compute_story')

    def _rate(self):
        return fe.per_day([(fields.Date.to_date(m), q) for m, q in (self.forecast or [])],
                          fields.Date.context_today(self))

    def _compute_story(self):
        today = fields.Date.context_today(self)
        for profile in self:
            profile.reason_tone = TONE.get(profile.reason or 'ok', 'ok')
            dated = profile._tk_dated_moves(today) if profile.method else None
            profile.story_html = profile._story_html(dated) if profile.method else False
            profile.chart_data = profile._chart_data(dated) if profile.method else False

    def _tk_dated_moves(self, today):
        """What is still expected to move in or out of this warehouse for this product, by day (0 is today; what is
        overdue counts today): `out` deliveries to customers and other places, `receipts` coming from vendors
        (confirmed, or still a request for quotation), `returns` coming back from customers."""
        self.ensure_one()
        warehouse, product = self.warehouse_id, self.product_id
        dated = {'out': defaultdict(float), 'receipts': defaultdict(float), 'returns': defaultdict(float)}

        def offset(moment):
            return max(0, (fields.Datetime.context_timestamp(self, moment).date() - today).days)

        moves = self.env['stock.move'].sudo().search([
            ('product_id', '=', product.id), ('company_id', '=', self.company_id.id),
            ('state', 'in', ('waiting', 'confirmed', 'partially_available', 'assigned')),
            '|', ('location_id.warehouse_id', '=', warehouse.id), ('location_dest_id.warehouse_id', '=', warehouse.id)])
        for move in moves:
            src, dst = move.location_id, move.location_dest_id
            # first step of a 2 or 3 step delivery: the goods are on their way to the customer
            if dst.usage == 'internal' and move.forecasted_location_id.usage == 'customer' and not move.move_dest_ids:
                dst = move.forecasted_location_id
            src_in = src.usage == 'internal' and src.warehouse_id == warehouse
            dst_in = dst.usage == 'internal' and dst.warehouse_id == warehouse
            if src_in == dst_in:   # inside the warehouse, or not ours
                continue
            if src_in:
                dated['out'][offset(move.date)] += move.product_qty
            elif src.usage == 'customer':
                dated['returns'][offset(move.date)] += move.product_qty
            else:
                dated['receipts'][offset(move.date)] += move.product_qty
        lines = self.env['purchase.order.line'].sudo().search([
            ('product_id', '=', product.id), ('order_id.state', 'in', ('draft', 'sent', 'to approve')),
            ('order_id.company_id', '=', self.company_id.id),
            ('order_id.picking_type_id.warehouse_id', '=', warehouse.id)])
        for line in lines:
            # the unit field is named differently from one Odoo version to the next
            uom = next((line[name] for name in ('uom_id', 'product_uom_id', 'product_uom') if name in line._fields),
                       product.uom_id)
            dated['receipts'][offset(line.date_planned or fields.Datetime.now())] += \
                uom._compute_quantity(line.product_qty, product.uom_id)
        return dated

    def _tk_physical_days_left(self, rate, dated, cap=365):
        """Days the stock that is physically in the warehouse lasts: the deliveries on their dates and the guessed
        daily sales are taken off it. Nothing that is only expected to arrive (receipts, returns) is added."""
        level = self.on_hand
        if level <= 0:
            return 0
        for day in range(cap):
            level -= dated['out'].get(day, 0.0) + rate(day)
            if level < 0:
                return day
        return cap

    def _story_html(self, dated=None):
        methods, reasons = dict(METHOD_LABELS), dict(REASONS)
        num = lambda value: escape(f"{value:,.0f}") if abs(value) >= 10 or value == int(value) else escape(f"{value:,.1f}")
        rate = self._rate()
        ahead = self.lead_days + self.company_id.tk_reorder_cover_days
        coming = fe.demand_between(rate, 0, ahead) / ahead if ahead else 0.0
        chips = [Markup('<span class="o_tkr_chip o_tkr_%s">%s</span>') % (self.reason_tone, reasons.get(self.reason, ''))]
        chips += [Markup('<span class="o_tkr_tag">%s</span>') % text for text in (
            _("Class %s", self.abc_class or 'C'), dict(self._fields['xyz_class'].selection).get(self.xyz_class, ''),
            _("Guessed by: %s", methods.get(self.method, '')))]
        # "Stock lasts" counts only the stock that is physically here, never what is still to arrive
        physical = self._tk_physical_days_left(rate, dated or self._tk_dated_moves(fields.Date.context_today(self)))
        stock_lasts = _("Months") if physical >= 365 else _("%s days", physical)
        shelf_lasts = _("Months") if self.days_on_hand >= 365 else _("%s days", self.days_on_hand)
        # "Stock lasts" is the stock here, less customer deliveries and daily sales; "On the shelves lasts" ignores
        # the deliveries (the too-much-stock figure)
        kpis = [(_("Real demand a day"), num(self.clean_daily), True), (_("Plain average sees"), num(self.plain_daily), False),
                (_("Stock lasts"), escape(stock_lasts), False),
                (_("On the shelves lasts"), escape(shelf_lasts), False),
                (_("Delivery takes"), escape(_("%s days", self.lead_days)), False)]
        steps = [(_("You should sell about %(qty)s a day in the next %(days)s days.", qty=num(coming), days=ahead),
                  _("Coming days"))]
        if self.stockout_days:
            steps.append((_("The shelf was empty %(days)s days. Those days count as real demand, not as no sales.",
                            days=self.stockout_days), _("+%s units", num(max(0.0, self.clean_qty - self.sold_qty + self.returned_qty)))))
        if self.spike_qty:
            steps.append((_("%(qty)s units from one-off orders were left out, so they do not lift every order.",
                            qty=num(self.spike_qty)), _("One-off orders")))
        if self.method == 'new':
            steps.append((_("Too new to test a way of guessing yet: a plain average is used."), _("New")))
        elif self.method == 'like':
            like = self.product_id.tk_sells_like_id
            steps.append((_("Too new to test: it borrows the guess of %(like)s (%(pct)s%% of its sales).",
                            like=like.display_name, pct=self.product_id.tk_sells_like_pct), _("Sells like")))
        else:
            steps.append((_("%(method)s came closest on the last 3 months: %(pct)s%% close.",
                            method=methods.get(self.method, ''), pct=round(self.accuracy)), _("Tested")))
        vendor = self.vendor_id
        if self.lead_source == 'receipts' and self.promised_days and self.promised_days != self.lead_days:
            steps.append((_("%(vendor)s promises %(promised)s days but really takes %(days)s (late %(late)s of the "
                            "last %(n)s times).", vendor=vendor.name, promised=self.promised_days, days=self.lead_days,
                            late=vendor.tk_late, n=vendor.tk_receipts), _("From receipts")))
        steps.append((_("A delivery takes %(days)s days. %(buffer)s extra cover %(level)s of 100 days.",
                        days=self.lead_days, buffer=num(self.buffer_qty), level=round(self.service_level)),
                      _("Class %s", self.abc_class or 'C')))
        if self.move_qty:
            steps.append((_("%(wh)s has %(qty)s more than it needs: move them before buying.",
                            wh=self.move_from_id.name, qty=num(self.move_qty)), _("Move first")))
        for event in self.event_ids:
            effect = (_("+%s%% sales", round(event.uplift_pct)) if event.uplift_pct else "") + \
                (" · " if event.uplift_pct and event.extra_qty else "") + \
                (_("+%s units", num(event.extra_qty)) if event.extra_qty else "")
            steps.append((_("%(name)s, %(start)s to %(end)s: %(effect)s.", name=event.name,
                            start=format_date(self.env, event.date_from), end=format_date(self.env, event.date_to),
                            effect=effect), _("Planned")))
        if self.product_id.tk_last_buy:
            steps.append((_("Being stopped: no new order levels; what is left is sold off."), _("Stopping")))
        steps.append((_("Order when stock falls to %(low)s; fill up to %(high)s.",
                        low=num(self.suggested_min), high=num(self.suggested_max)), _("Result")))
        rows = Markup('').join(
            Markup('<li><i>%s</i><span>%s</span><span class="o_tkr_tag">%s</span></li>') % (n + 1, text, tag)
            for n, (text, tag) in enumerate(steps))
        cards = Markup('').join(
            Markup('<div class="o_tkr_kpi%s"><small>%s</small><b>%s</b></div>') % (' o_tkr_key' if key else '', label, value)
            for label, value, key in kpis)
        compare = Markup(
            '<div class="o_tkr_cmp"><div></div><div>%s</div><div>%s</div>'
            '<div>%s</div><div>%s</div><div class="o_tkr_new">%s</div>'
            '<div>%s</div><div>%s</div><div class="o_tkr_new">%s</div></div>') % (
            _("Odoo now") if self.orderpoint_id else _("No rule yet"), _("Suggested"),
            _("Order when stock falls to"), num(self.current_min), num(self.suggested_min),
            _("Fill up to"), num(self.current_max), num(self.suggested_max))
        return Markup(
            '<div class="o_tkr_story"><div class="o_tkr_chips">%s</div><div class="o_tkr_kpis">%s</div>'
            '<div class="o_tkr_story_cols"><section><h3>%s</h3><ul class="o_tkr_how">%s</ul></section>'
            '<section><h3>%s</h3>%s</section></div></div>') % (
            Markup('').join(chips), cards, _("How this number was made"), rows, _("Order levels"), compare)

    def _chart_data(self, dated=None):
        months = self.month_ids.sorted('month')
        label = lambda day: format_date(self.env, day, date_format='MMM yy')
        future = [(fields.Date.to_date(m), q) for m, q in (self.forecast or [])]
        rate = self._rate()
        if dated is None:
            dated = self._tk_dated_moves(fields.Date.context_today(self))
        # day by day from the stock in the warehouse now: deliveries go off, receipts and returns come in on their
        # expected dates, and the guessed daily sales go off every day
        level, stock = self.on_hand, []
        for day in range(61):
            level += dated['receipts'].get(day, 0.0) + dated['returns'].get(day, 0.0) - dated['out'].get(day, 0.0)
            if day == self.lead_days and self.suggested_qty:
                level += self.suggested_qty
            stock.append(max(0.0, round(level, 2)))
            level -= rate(day)
        return {
            'labels': [label(m.month) for m in months] + [label(m) for m, _q in future
                                                          if not months or m > months[-1].month],
            'real': [round(m.clean_qty, 1) for m in months],
            'sold': [round(m.sold_qty - m.returned_qty, 1) for m in months],
            'empty': [m.stockout_days for m in months],
            'forecast': [round(q, 1) for m, q in future if not months or m > months[-1].month],
            'stock': stock, 'order_at': self.suggested_min, 'delivery': self.lead_days if self.suggested_qty else None,
            'words': {'real': _("Real demand"), 'sold': _("What was sold"), 'next': _("Next months"),
                      'empty': _("Empty shelf %s days"), 'stock': _("Stock"), 'order_at': _("Order level"),
                      'delivery': _("Delivery"), 'day': _("Day %s")},
        }

    def action_order_now(self):
        """Order the suggested quantity through Odoo's own buying rules (vendor, price, delivery date)."""
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can order."))
        self.ensure_one()
        if self.suggested_qty <= 0:
            raise UserError(_("Nothing to order for %s right now.", self.display_name))
        planned = datetime.combine(fields.Date.context_today(self) + timedelta(days=self.lead_days), time(12))
        self.env['stock.rule'].run([Procurement(
            self.product_id, self.suggested_qty, self.product_id.uom_id, self.warehouse_id.lot_stock_id,
            self.product_id.display_name, ORIGIN, self.company_id,
            {'warehouse_id': self.warehouse_id, 'date_planned': planned})])
        # the request may be a new one or an open one of the same vendor that got a new line
        line = self.env['purchase.order.line'].search([('product_id', '=', self.product_id.id),
                                                       ('order_id.state', 'in', ('draft', 'sent'))],
                                                      limit=1, order='write_date desc, id desc')
        self.write({'need_order': False, 'suggested_qty': 0.0, 'suggested_value': 0.0})   # ordered: off the lists
        return {'type': 'ir.actions.act_window', 'res_model': 'purchase.order', 'res_id': line.order_id.id,
                'views': [(False, 'form')]} if line else True

    @api.model
    def get_today_strip(self):
        """The Today tiles: count (= the list the tile opens) and one supporting figure."""
        planner = self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner')
        currency = self.env.company.currency_id
        money = lambda value: formatLang(self.env, value, digits=0, currency_obj=currency)
        tiles = []
        order = self.search([('need_order', '=', True)])
        tiles.append({'key': 'order', 'filter': 'need_order', 'label': _("Order now"), 'count': len(order),
                      'extra': _("%s to spend", money(sum(order.sudo().mapped('suggested_value')))) if planner else False})
        soon = self.search([('runs_out_first', '=', True)])
        class_a = len(soon.filtered(lambda p: p.abc_class == 'A'))
        # what it takes to cover these products: what is still to buy plus what is to be moved instead
        cover = sum(soon.sudo().mapped('suggested_value')) + sum(soon.sudo().mapped('move_value')) if planner else 0.0
        tiles.append({'key': 'soon', 'filter': 'runs_out_first', 'label': _("Will run out before delivery"),
                      'count': len(soon),
                      'extra': _("%(value)s to cover · Class A: %(count)s", value=money(cover), count=class_a)
                      if planner else _("Class A: %s", class_a)})
        over = self.search([('too_much', '=', True)])
        moves = self.search([('move_qty', '>', 0)])
        tiles.append({'key': 'move', 'filter': 'move_first', 'label': _("Move before buying"), 'count': len(moves),
                      'extra': _("saves %s", money(sum(moves.sudo().mapped('move_value')))) if planner else False})
        tiles.append({'key': 'over', 'filter': 'too_much', 'label': _("Too much stock"), 'count': len(over),
                      'extra': _("%s tied up", money(sum(over.sudo().mapped('excess_value')))) if planner else False})
        waiting = self.env['tk.reorder.change'].search([('state', '=', 'waiting')], order='create_date')
        oldest = (fields.Datetime.now() - waiting[0].create_date).days if waiting else 0
        tiles.append({'key': 'review', 'filter': 'waiting_review', 'label': _("Waiting for review"),
                      'count': len(waiting.profile_id),
                      'extra': (_("waiting since today") if not oldest else _("oldest 1 day") if oldest == 1 else _("oldest %s days", oldest)) if waiting else _("nothing waiting")})
        return tiles

    def action_approve_waiting(self):
        # the newest proposal only: approving older ones after it would put older levels back on the rule
        self.change_ids.filtered(lambda c: c.state == 'waiting').sorted('create_date')[-1:].action_approve()
        return True