# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Buying: real delivery times from receipts, vendor order days and minimum order, packs and price breaks, moving
spare stock before buying, and the purchase planner (by vendor, inside the budget, most urgent first)."""
from collections import defaultdict
from datetime import datetime, time, timedelta
from statistics import median, pstdev

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_round
from odoo.tools.misc import format_date, formatLang

from .reorder_levels import ORIGIN

WEEKDAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
PLAN_DAYS = 90      # planned demand starting within this many days gets its own card in the Purchase Planner


class ResPartner(models.Model):
    _inherit = 'res.partner'

    tk_order_mon = fields.Boolean("Monday")
    tk_order_tue = fields.Boolean("Tuesday")
    tk_order_wed = fields.Boolean("Wednesday")
    tk_order_thu = fields.Boolean("Thursday")
    tk_order_fri = fields.Boolean("Friday")
    tk_order_sat = fields.Boolean("Saturday")
    tk_order_sun = fields.Boolean("Sunday")
    tk_min_order_value = fields.Float("Minimum Order", digits='Product Price',
                                      help="The vendor only takes orders of at least this amount (company currency).")
    tk_promised_days = fields.Float("Promised Days", digits=(16, 1), readonly=True,
                                    help="Average delivery days the vendor's orders promised (last 12 months).")
    tk_real_days = fields.Float("Real Days", digits=(16, 2), readonly=True,
                                help="Usual delivery days, from order to receipt (last 12 months).")
    tk_on_time_pct = fields.Float("On Time (%)", digits=(16, 0), readonly=True, aggregator='avg')
    tk_receipts = fields.Integer("Receipts Measured", readonly=True)
    tk_late = fields.Integer("Late Receipts", readonly=True)
    tk_order_days_text = fields.Char("Takes Orders", compute='_compute_tk_order_days_text')

    def _tk_order_days(self):
        return [i for i, day in enumerate(WEEKDAYS) if self[f'tk_order_{day}']]

    def _compute_tk_order_days_text(self):
        names = dict(zip(range(7), [_("Mondays"), _("Tuesdays"), _("Wednesdays"), _("Thursdays"), _("Fridays"),
                                    _("Saturdays"), _("Sundays")]))
        for partner in self:
            days = partner._tk_order_days()
            partner.tk_order_days_text = ", ".join(names[d] for d in days) if days and len(days) < 7 else _("Any day")

    def _tk_next_order_day(self, today):
        days = self._tk_order_days()
        if not days:
            return today
        return next(today + timedelta(days=n) for n in range(7) if (today + timedelta(days=n)).weekday() in days)


class StockPickingReceipts(models.Model):
    _inherit = 'stock.picking'

    def write(self, vals):
        result = super().write(vals)
        if 'date_done' in vals:
            self._tk_measure_vendors()
        return result

    def _tk_measure_vendors(self):
        """A vendor's delivery days change as soon as a receipt is done or its date of transfer is corrected, not
        only in the nightly run."""
        receipts = self.filtered(lambda p: p.state == 'done' and p.picking_type_code == 'incoming' and p.purchase_id)
        for company in receipts.company_id:
            self.env['tk.reorder.profile'].sudo().with_company(company)._tk_lead_stats(company)


class TkReorderProfileBuying(models.Model):
    _inherit = 'tk.reorder.profile'

    lead_source = fields.Selection([('receipts', "Measured on receipts"), ('rule', "Reordering rule"),
                                    ('vendor', "Vendor's promise"), ('default', "Settings")],
                                   "Delivery Days From", readonly=True)
    lead_std = fields.Float("Delivery Ups and Downs (Days)", digits=(16, 1), readonly=True)
    promised_days = fields.Integer("Vendor Promises (Days)", readonly=True)
    move_from_id = fields.Many2one('stock.warehouse', "Move From", readonly=True,
                                   help="Another warehouse with more than it needs of this product.")
    move_qty = fields.Float("Move Before Buying", digits='Product Unit', readonly=True, index=True)
    move_value = fields.Monetary("Buying Saved", readonly=True, groups='tk_advance_reordering.group_tk_reorder_planner')
    price_tip = fields.Char("Price Break", readonly=True, groups='tk_advance_reordering.group_tk_reorder_planner')
    urgency = fields.Integer("Days to Spare", readonly=True,
                             help="Days of stock left minus the delivery days: below zero, it runs out first.")
    wait_until = fields.Date("Waits Until", readonly=True)

    # ------------------------------------------------------------------ delivery days

    def _tk_lead_stats(self, company):
        """Receipts of the last 12 months: {(product, vendor): [(real days, on time)]} and per vendor."""
        self.env['purchase.order'].flush_model(['company_id', 'partner_id', 'date_approve'])
        self.env['purchase.order.line'].flush_model()
        self.env['stock.move'].flush_model(['state', 'date', 'purchase_line_id', 'picking_id'])
        self.env['stock.picking'].flush_model(['date_done'])
        # the receipt date is the effective date of the receipt (Date of Transfer), else the date of its moves
        self.env.cr.execute("""
            SELECT pol.product_id, po.partner_id, po.date_approve, pol.date_planned,
                   COALESCE(MAX(sp.date_done), MAX(sm.date)) AS received, po.id
              FROM purchase_order_line pol
              JOIN purchase_order po ON po.id = pol.order_id
              JOIN stock_move sm ON sm.purchase_line_id = pol.id AND sm.state = 'done'
         LEFT JOIN stock_picking sp ON sp.id = sm.picking_id
             WHERE po.company_id = %s AND po.date_approve IS NOT NULL
               AND po.date_approve >= (NOW() AT TIME ZONE 'UTC') - INTERVAL '365 days'
          GROUP BY pol.id, pol.product_id, po.partner_id, po.date_approve, pol.date_planned, po.id
          ORDER BY received, pol.id
        """, [company.id])   # oldest first: "the last receipts" below are the latest ones
        by_product, by_order = defaultdict(list), defaultdict(dict)
        for product_id, vendor_id, approved, planned, done, order_id in self.env.cr.fetchall():
            real = max(0.0, (done - approved).total_seconds() / 86400)
            promised = max(0.0, (planned - approved).total_seconds() / 86400) if planned else real
            on_time = not planned or done.date() <= planned.date()
            by_product[product_id, vendor_id].append((real, on_time, promised))
            by_order[vendor_id][order_id] = (real, on_time, promised)    # a vendor's figures count each order once
        by_vendor = {vendor_id: list(orders.values()) for vendor_id, orders in by_order.items()}
        # this company's vendors with no receipt left in the 12 months lose their old figures
        self.env.cr.execute("SELECT DISTINCT partner_id FROM purchase_order WHERE company_id = %s", [company.id])
        own = [row[0] for row in self.env.cr.fetchall() if row[0] not in by_vendor]
        self.env['res.partner'].sudo().search([('tk_receipts', '>', 0), ('id', 'in', own)]).write(
            {'tk_real_days': 0.0, 'tk_promised_days': 0.0, 'tk_on_time_pct': 0.0, 'tk_receipts': 0, 'tk_late': 0})
        for vendor_id, rows in by_vendor.items():
            self.env['res.partner'].browse(vendor_id).sudo().write({  # sudo: measured numbers only
                'tk_real_days': median(r[0] for r in rows), 'tk_promised_days': median(r[2] for r in rows),
                'tk_on_time_pct': sum(1 for r in rows if r[1]) / len(rows) * 100,
                'tk_receipts': len(rows), 'tk_late': sum(1 for r in rows if not r[1])})
        return by_product, by_vendor

    def _tk_lead(self, company, seller, stats):
        """(delivery days, their ups and downs, where they come from, what the vendor promises)."""
        by_product, by_vendor = stats
        promised = seller.delay if seller else 0
        vendor_id = seller.partner_id.id
        rows = by_product.get((self.product_id.id, vendor_id)) or []
        if len(rows) < company.tk_reorder_min_receipts:
            rows = by_vendor.get(vendor_id) or []
        rows = rows[-company.tk_reorder_lead_receipts:]
        if seller and len(rows) >= company.tk_reorder_min_receipts:
            days = [r[0] for r in rows]
            return max(1, round(median(days))), pstdev(days), 'receipts', promised
        if self.orderpoint_id:
            rule = self.orderpoint_id
            days = (rule.lead_days_date - fields.Date.context_today(self)).days if rule.lead_days_date else 0
            return max(1, days), 0.0, 'rule', promised
        if seller:
            return max(1, seller.delay), 0.0, 'vendor', promised
        return max(1, company.tk_reorder_default_lead_days), 0.0, 'default', promised

    # ------------------------------------------------------------------ packs, minimum, price breaks

    def _tk_round_order(self, seller, qty):
        """The vendor's minimum quantity, then whole packs when the vendor sells in packs (e.g. by the dozen)."""
        if qty <= 0 or not seller:
            return qty
        qty = max(qty, self._tk_min_qty(seller))
        uom = self.product_id.uom_id
        if seller.product_uom and seller.product_uom != uom:
            pack = seller.product_uom._compute_quantity(1, uom)
            if pack > 0:
                qty = -(-qty // pack) * pack
        return qty

    # vendor price lines are in the purchase unit; the planner counts in the product's unit

    def _tk_min_qty(self, seller):
        if not seller:
            return 0.0
        return seller.product_uom._compute_quantity(seller.min_qty, self.product_id.uom_id, rounding_method='UP')

    def _tk_seller_price(self, seller):
        """The vendor's price of one product unit, in the vendor's currency."""
        if not seller:
            return 0.0
        return seller.product_uom._compute_price(seller.price, self.product_id.uom_id)

    def _tk_price_tip(self, seller, qty):
        """The next price break of this vendor above the quantity, if it is cheaper overall per unit."""
        if qty <= 0 or not seller:
            return False
        tiers = self.product_id.seller_ids.filtered(
            lambda s: s.partner_id == seller.partner_id and self._tk_min_qty(s) > qty and s.price < seller.price
            and (not s.company_id or s.company_id == self.company_id)).sorted('min_qty')
        if not tiers:
            return False
        tier = tiers[0]
        currency = self.company_id.currency_id
        return _("Order %(more)s more (%(min)s in all) for %(price)s each: saves %(saved)s on this line.",
                 more=round(self._tk_min_qty(tier) - qty), min=round(self._tk_min_qty(tier)),
                 price=formatLang(self.env, self._tk_seller_price(tier), currency_obj=currency),
                 saved=formatLang(self.env, (self._tk_seller_price(seller) - self._tk_seller_price(tier)) * self._tk_min_qty(tier), currency_obj=currency))

    # ------------------------------------------------------------------ move before buying

    def _tk_unit_price(self, seller=None):
        """Price of one unit, in the company currency, to value stock that is moved instead of bought.

        The vendor's price comes first, then the product's cost, then its sales price: a product with no price on
        the vendor line and no cost would otherwise make the whole "Move before buying" money figure 0."""
        self.ensure_one()
        company, product = self.company_id, self.product_id
        price = 0.0
        if seller and seller.price:
            price = self._tk_seller_price(seller)
            if seller.currency_id and seller.currency_id != company.currency_id:
                price = seller.currency_id._convert(price, company.currency_id, company,
                                                    fields.Date.context_today(self))
        return price or product.standard_price or product.list_price

    def _tk_balance(self, company):
        """Before buying, look for spare stock of the same product in another warehouse of the company."""
        products = self.product_id
        profiles = self.search([('company_id', '=', company.id), ('product_id', 'in', products.ids)])
        profiles.write({'move_from_id': False, 'move_qty': 0.0, 'move_value': 0.0})
        for _product, group in profiles.grouped('product_id').items():
            spare = {p: max(0.0, p.on_hand - p.suggested_max) for p in group if not p.need_order}
            for needy in group.filtered('need_order').sorted('urgency'):
                giver = max(spare, key=spare.get, default=None)
                if not giver or spare[giver] < 1:
                    break
                qty = float(int(min(spare[giver], needy.suggested_qty)))
                if qty < 1:
                    continue
                spare[giver] -= qty
                seller = needy._tk_vendor()
                left = needy._tk_round_order(seller, needy.suggested_qty - qty)   # vendor minimum and packs again
                price = needy._tk_unit_price(seller)
                needy.write({'move_from_id': giver.warehouse_id.id, 'move_qty': qty, 'move_value': qty * price,
                             'suggested_qty': left, 'suggested_value': left * price, 'need_order': left > 0,
                             'reason': 'move', 'why': _("%(wh)s has %(qty)s more than it needs: move them before "
                                                         "buying.", wh=giver.warehouse_id.name, qty=round(qty))})

    def action_move_now(self):
        """Make the transfer from the warehouse with spare stock (to be validated by the warehouse team)."""
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can move stock."))
        self.ensure_one()
        if not self.move_qty or not self.move_from_id:
            raise UserError(_("No spare stock to move for %s right now.", self.display_name))
        source, target = self.move_from_id, self.warehouse_id
        picking = self.env['stock.picking'].create({
            'picking_type_id': source.int_type_id.id, 'location_id': source.lot_stock_id.id,
            'location_dest_id': target.lot_stock_id.id, 'origin': ORIGIN,
            'move_ids': [fields.Command.create({
                'name': self.product_id.display_name,
                'product_id': self.product_id.id, 'product_uom_qty': self.move_qty, 'product_uom': self.product_id.uom_id.id,
                'location_id': source.lot_stock_id.id, 'location_dest_id': target.lot_stock_id.id})],
        })
        picking.action_confirm()
        self.write({'move_qty': 0.0, 'move_from_id': False})
        return {'type': 'ir.actions.act_window', 'res_model': 'stock.picking', 'res_id': picking.id,
                'views': [(False, 'form')]}

    # ------------------------------------------------------------------ purchase planner

    @api.model
    def _tk_spent_this_week(self, company, warehouse=None):
        """Money of the app's orders made since Monday (not cancelled): it comes off the weekly budget."""
        today = fields.Date.context_today(self)
        domain = [('company_id', '=', company.id), ('origin', 'ilike', ORIGIN), ('state', '!=', 'cancel'),
                  ('create_date', '>=', fields.Datetime.to_datetime(today - timedelta(days=today.weekday())))]
        if warehouse:
            domain.append(('picking_type_id.warehouse_id', '=', warehouse.id))
        orders = self.env['purchase.order'].search(domain)
        return orders, sum(o.currency_id._convert(o.amount_untaxed, company.currency_id, company, today) for o in orders)

    @api.model
    def get_planner(self, warehouse_id=False):
        """Lines to order grouped by vendor, the weekly budget filled most urgent first across vendors (what the
        app already ordered this week comes off it first)."""
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can open the purchase planner."))
        company = self.env.company
        today = fields.Date.context_today(self)
        currency = company.currency_id
        money = lambda value: formatLang(self.env, value, currency_obj=currency)
        warehouse = self.env['stock.warehouse'].browse(int(warehouse_id)) if warehouse_id else None
        lines = self.search([('need_order', '=', True), ('company_id', '=', company.id), '|',
                             ('wait_until', '=', False), ('wait_until', '<=', today)]
                            + ([('warehouse_id', '=', warehouse.id)] if warehouse else []), order='urgency, id')
        budget = company.tk_reorder_budget
        _orders, spent = self._tk_spent_this_week(company, warehouse) if budget else (None, 0.0)
        used, fits = spent, set()
        for line in lines:
            if not budget or used + line.suggested_value <= budget:
                used += line.suggested_value
                fits.add(line.id)
        vendors = []
        for vendor, group in lines.grouped('vendor_id').items():
            chosen = group.filtered(lambda l: l.id in fits)
            total = sum(chosen.mapped('suggested_value'))
            minimum = vendor.tk_min_order_value if vendor else 0.0
            next_day = vendor._tk_next_order_day(today) if vendor else today
            tips = [l.price_tip for l in group if l.price_tip]
            vendors.append({
                'id': vendor.id, 'name': vendor.name or _("No vendor"),
                'promised': round(vendor.tk_promised_days) if vendor.tk_receipts else None,
                'real': round(vendor.tk_real_days) if vendor.tk_receipts else None,
                'late': vendor.tk_late, 'receipts': vendor.tk_receipts,
                'on_time': round(vendor.tk_on_time_pct) if vendor.tk_receipts else None,
                'order_days': vendor.tk_order_days_text if vendor else "",
                'next_day': (next_day.strftime('%a %d %b') if next_day != today else _("today"))
                if vendor and vendor._tk_order_days() else "",
                'minimum': minimum, 'minimum_text': money(minimum) if minimum else "",
                'total': total, 'total_text': money(total),
                'reached': total >= minimum if minimum else bool(chosen),
                'short_text': money(max(0.0, minimum - total)),
                'tip': tips[0] if tips else "",
                'urgent': min(group.mapped('urgency')) if group else 0,
                'lines': [{
                    'id': l.id, 'key': f"p{l.id}", 'product': l.product_id.display_name, 'warehouse': l.warehouse_id.name,
                    'qty': l.suggested_qty, 'unit': l.uom_id.name, 'value': l.suggested_value,
                    'value_text': money(l.suggested_value), 'fits': l.id in fits, 'urgency': l.urgency,
                    'abc': l.abc_class or 'C', 'runs_out': l.runs_out_first,
                } for l in group],
            })
        vendors.sort(key=lambda v: v['urgent'])
        return {'vendors': vendors, 'plans': self._tk_planned_cards(company, today, warehouse, money), 'budget': budget, 'spent': spent, 'spent_text': money(spent), 'budget_text': money(budget) if budget else "",
                'used': used, 'used_text': money(used), 'left_text': money(max(0.0, budget - used)) if budget else "",
                'pct': min(100, used / budget * 100) if budget else 0}

    @api.model
    def _tk_planned_cards(self, company, today, warehouse, money):
        """Planned demand of the next 90 days that the stock will not cover: one card per plan, for its own
        period, with the date to order by (its start minus the real delivery days)."""
        events = self.env['tk.reorder.event'].search([
            ('company_id', '=', company.id), ('date_to', '>=', today),
            ('date_from', '<=', today + timedelta(days=PLAN_DAYS))], order='date_from, id')
        cover = company.tk_reorder_cover_days
        cards = []
        for event in events:
            domain = [('company_id', '=', company.id), ('product_id', '=', event.product_id.id)]
            if event.warehouse_id:
                domain.append(('warehouse_id', '=', event.warehouse_id.id))
            if warehouse:
                domain.append(('warehouse_id', '=', warehouse.id))
            profiles = self.search(domain)
            if not profiles:
                continue
            live, ordered = profiles._tk_forecast_stock(), event._tk_ordered()   # live: an order made now counts
            days = (event.date_to - max(event.date_from, today)).days + 1          # the days still to come
            lines, leads, seller = [], [], None
            for p in profiles:
                units = event.uplift_pct / 100 * p.clean_daily * days \
                    + event.extra_qty * p._tk_extra_share(event) * days / event._days()
                got = ordered.get(p.warehouse_id.id, 0.0)
                spare = max(0.0, live.get(p.id, 0.0) - got - p.suggested_max)    # stock above the usual fill-up
                # this week's order of the line already counts the planned days that fall in its delivery time
                in_order = p.suggested_qty if p.need_order and event.date_from <= today + timedelta(
                    days=p.lead_days + cover) else 0.0
                missing = units - got - spare - in_order
                if missing < 0.5:
                    continue
                seller = p._tk_vendor()
                qty = p._tk_round_order(seller, float_round(missing, precision_rounding=p.uom_id.rounding, rounding_method='UP'))
                value = qty * p._tk_unit_price(seller)
                leads.append(p.lead_days)
                lines.append({'id': p.id, 'key': f"e{event.id}-{p.id}", 'product': p.product_id.display_name,
                              'warehouse': p.warehouse_id.name, 'qty': qty, 'unit': p.uom_id.name, 'value': value,
                              'value_text': money(value), 'fits': True, 'abc': p.abc_class or 'C', 'runs_out': False})
            if not lines:
                continue
            order_by = event.date_from - timedelta(days=max(leads))
            vendor = seller.partner_id if seller else self.env['res.partner']
            total = sum(line['value'] for line in lines)
            cards.append({
                'key': f"e{event.id}", 'event_id': event.id, 'id': vendor.id, 'name': event.name,
                'vendor': vendor.name or _("No vendor"), 'kind': dict(event._fields['kind'].selection).get(event.kind),
                'period': _("%(start)s to %(end)s", start=format_date(self.env, event.date_from),
                            end=format_date(self.env, event.date_to)),
                'order_by': format_date(self.env, order_by) if order_by > today else _("today"),
                'late': order_by <= today, 'order_by_date': fields.Date.to_string(order_by),
                'total': total, 'total_text': money(total), 'lines': lines,
            })
        cards.sort(key=lambda card: card['order_by_date'])
        return cards

    @api.model
    def action_create_rfqs(self, profile_ids, event_id=False, quantities=None):
        """One request for quotation per vendor and warehouse, with the chosen lines. For a planned demand card
        (`event_id`), the card's quantities are ordered to arrive before the plan starts, and the lines keep the
        plan, so the card counts them as ordered."""
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can order."))
        if event_id:
            return self._tk_create_planned_rfqs(self.env['tk.reorder.event'].browse(event_id),
                                                {int(k): v for k, v in (quantities or {}).items()}, profile_ids)
        profiles = self.browse(profile_ids).exists().filtered(lambda p: p.need_order and p.suggested_qty > 0)
        orders = self.env['purchase.order']
        for (vendor, warehouse), group in profiles.grouped(lambda p: (p.vendor_id, p.warehouse_id)).items():
            if not vendor:
                raise UserError(_("%s has no vendor. Add one on the product first.", group[0].product_id.display_name))
            planned = datetime.combine(fields.Date.context_today(self) + timedelta(days=max(group.mapped('lead_days'))),
                                       time(12))
            orders |= self.env['purchase.order'].create({
                'partner_id': vendor.id, 'company_id': group[0].company_id.id,
                'picking_type_id': warehouse.in_type_id.id, 'origin': ORIGIN,
                'order_line': [fields.Command.create(dict(p._tk_line_qty(p.suggested_qty), product_id=p.product_id.id,
                                                           date_planned=planned)) for p in group],
            })
        profiles.write({'need_order': False, 'suggested_qty': 0.0, 'suggested_value': 0.0})
        return {'type': 'ir.actions.act_window', 'name': _("Requests for Quotation"), 'res_model': 'purchase.order',
                'views': [(False, 'list'), (False, 'form')], 'domain': [('id', 'in', orders.ids)]}

    def _tk_line_qty(self, qty):
        """Quantity and unit of a purchase line: `qty` product units, bought in the product's purchase unit."""
        product = self.product_id
        unit = product.uom_po_id or product.uom_id
        return {'product_qty': product.uom_id._compute_quantity(qty, unit, rounding_method='UP'),
                'product_uom': unit.id}

    def _tk_create_planned_rfqs(self, event, quantities, profile_ids):
        event.check_access('read')
        today = fields.Date.context_today(self)
        profiles = self.browse(profile_ids).exists().filtered(lambda p: quantities.get(p.id, 0.0) > 0)
        orders = self.env['purchase.order']
        for warehouse, group in profiles.grouped('warehouse_id').items():
            vendor = group[0]._tk_vendor().partner_id
            if not vendor:
                raise UserError(_("%s has no vendor. Add one on the product first.", group[0].product_id.display_name))
            # arrive the day before the plan starts, or as soon as the vendor can deliver
            arrive = max(event.date_from - timedelta(days=1), today + timedelta(days=max(group.mapped('lead_days'))))
            orders |= self.env['purchase.order'].create({
                'partner_id': vendor.id, 'company_id': group[0].company_id.id,
                'picking_type_id': warehouse.in_type_id.id, 'origin': ORIGIN,
                'order_line': [fields.Command.create({
                    **p._tk_line_qty(quantities[p.id]), 'product_id': p.product_id.id, 'tk_event_id': event.id,
                    'date_planned': datetime.combine(arrive, time(12))}) for p in group],
            })
        return {'type': 'ir.actions.act_window', 'name': _("Requests for Quotation"), 'res_model': 'purchase.order',
                'views': [(False, 'list'), (False, 'form')], 'domain': [('id', 'in', orders.ids)]}

    @api.model
    def action_wait(self, profile_ids):
        """Leave these lines for the vendor's next order day (or a week)."""
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can move lines to next week."))
        today = fields.Date.context_today(self)
        for vendor, group in self.browse(profile_ids).grouped('vendor_id').items():
            day = vendor._tk_next_order_day(today + timedelta(days=1)) if vendor and vendor._tk_order_days() \
                else today + timedelta(days=7)
            group.write({'wait_until': day})
        return True