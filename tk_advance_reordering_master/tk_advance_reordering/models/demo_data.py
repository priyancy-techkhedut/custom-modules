# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Demo: a rainwear wholesaler with 2 years of real-looking stock history.

Each product runs through a small day-by-day shop: customers come, the shelf sells what it has, the buyer orders
with a flat old-style rule (so the monsoon empties the shelf), vendors are sometimes late, a few customers return
items, a few project orders hit. The days become done stock moves; the stock levels follow from them."""
import random
from collections import defaultdict
from datetime import datetime, time, timedelta

from dateutil.relativedelta import relativedelta
from psycopg2.extras import execute_values

from odoo import Command, api, fields, models

from .reorder_levels import month_days

MONSOON = {5: 1.5, 6: 6.0, 7: 8.0, 8: 6.0, 9: 3.0, 10: 1.2}
WINTER = {11: 3.0, 12: 5.0, 1: 4.0, 2: 1.5}

VENDORS = [
    # name, lead typed on the vendor line, real lead (min, max)
    ("Monsoon Wear", 12, (18, 30)),
    ("Kids & Boots", 10, (9, 14)),
    ("City Basics", 5, (4, 7)),
    ("Umbra Parts", 15, (14, 20)),
    ("North Wool", 20, (20, 26)),
]
CATEGORIES = ["Rainwear", "Everyday", "Spare Parts", "Winter"]

PRODUCTS = [
    # name, category, units a day in the main warehouse, pattern, vendor, cost, price, also in the hubs
    ("Rain Jacket", "Rainwear", 3.0, 'monsoon', "Monsoon Wear", 18.0, 39.0, True),
    ("Umbrella", "Rainwear", 4.0, 'monsoon', "Monsoon Wear", 4.5, 12.0, True),
    ("Raincoat Kids", "Rainwear", 2.0, 'monsoon', "Kids & Boots", 9.0, 22.0, True),
    ("Rain Boots", "Rainwear", 1.5, 'monsoon', "Kids & Boots", 14.0, 32.0, True),
    ("Rain Hat", "Rainwear", 1.0, 'monsoon', "Monsoon Wear", 3.0, 9.0, True),
    ("Poncho", "Rainwear", 1.2, 'monsoon', "Monsoon Wear", 2.5, 7.5, False),
    ("Backpack Rain Cover", "Rainwear", 0.8, 'monsoon', "Monsoon Wear", 2.0, 6.0, False),
    ("Rain Pants", "Rainwear", 0.7, 'monsoon', "Monsoon Wear", 8.0, 19.0, False),
    ("Gum Boots Kids", "Rainwear", 0.6, 'monsoon', "Kids & Boots", 7.0, 17.0, False),
    ("Folding Umbrella", "Rainwear", 1.8, 'monsoon', "Monsoon Wear", 5.5, 14.0, True),
    ("Cotton T-Shirt", "Everyday", 6.0, 'steady', "City Basics", 3.2, 9.0, True),
    ("Ankle Socks (3 pairs)", "Everyday", 5.0, 'steady', "City Basics", 1.8, 5.0, False),
    ("Baseball Cap", "Everyday", 1.5, 'steady', "City Basics", 2.4, 8.0, False),
    ("Canvas Tote Bag", "Everyday", 1.2, 'steady', "City Basics", 2.0, 6.5, False),
    ("Flip Flops", "Everyday", 2.5, 'steady', "City Basics", 1.5, 5.0, False),
    ("Hand Towel", "Everyday", 2.0, 'steady', "City Basics", 1.6, 4.5, False),
    ("Water Bottle 1L", "Everyday", 2.2, 'steady', "City Basics", 2.8, 8.5, True),
    ("Cotton Shorts", "Everyday", 1.4, 'steady', "City Basics", 3.5, 10.0, False),
    ("Laundry Bag", "Everyday", 0.9, 'steady', "City Basics", 1.4, 4.0, False),
    ("Shoe Spray", "Everyday", 0.8, 'steady', "City Basics", 2.2, 6.0, False),
    ("Microfiber Towel", "Everyday", 1.1, 'steady', "City Basics", 2.6, 7.0, False),
    ("Mosquito Net", "Everyday", 0.7, 'monsoon', "City Basics", 3.0, 9.0, False),
    ("LED Torch", "Everyday", 1.0, 'steady', "City Basics", 2.9, 8.0, False),
    ("Storage Box", "Everyday", 0.6, 'steady', "City Basics", 4.0, 11.0, False),
    ("Shoe Rack", "Everyday", 0.3, 'steady', "City Basics", 12.0, 29.0, False),
    ("Bike Seat Cover", "Everyday", 0.6, 'monsoon', "City Basics", 1.2, 4.0, False),
    ("Waterproof Phone Pouch", "Everyday", 0.8, 'rising', "City Basics", 1.5, 6.0, True),
    ("Reflective Vest", "Everyday", 0.5, 'rising', "City Basics", 2.5, 7.0, False),
    ("Plastic Raincoat", "Rainwear", 2.5, 'falling', "Monsoon Wear", 1.0, 3.5, False),
    ("Umbrella Rib Set", "Spare Parts", 0.06, 'rare', "Umbra Parts", 1.2, 4.0, False),
    ("Zip Puller", "Spare Parts", 0.10, 'rare', "Umbra Parts", 0.3, 1.5, False),
    ("Boot Insole", "Spare Parts", 0.08, 'rare', "Kids & Boots", 1.0, 3.5, False),
    ("Spare Buckle", "Spare Parts", 0.05, 'rare', "Umbra Parts", 0.4, 1.8, False),
    ("Repair Patch Kit", "Spare Parts", 0.07, 'rare', "Umbra Parts", 0.9, 3.0, False),
    ("Hoodie", "Winter", 1.2, 'winter', "North Wool", 9.0, 24.0, False),
    ("Winter Gloves", "Winter", 1.0, 'dead', "North Wool", 4.0, 11.0, False),
    ("Wool Scarf", "Winter", 0.8, 'dead', "North Wool", 5.0, 13.0, False),
    ("Thermal Socks", "Winter", 1.0, 'winter', "North Wool", 2.2, 6.0, False),
    ("Kids Boots", "Rainwear", 1.2, 'new', "Kids & Boots", 11.0, 26.0, False),
    ("Rain Gauge", "Everyday", 0.2, 'monsoon', "Umbra Parts", 3.5, 10.0, False),
]
ONE_OFF = {("Umbrella", 'main'): [(-410, 120)], ("Cotton T-Shirt", 'main'): [(-200, 150), (-95, 90)],
           ("Rain Boots", 'main'): [(-300, 40)]}
RULES = ["Rain Jacket", "Umbrella", "Raincoat Kids", "Rain Boots", "Cotton T-Shirt", "Ankle Socks (3 pairs)",
         "Water Bottle 1L", "Winter Gloves", "Hoodie", "Umbrella Rib Set"]
RULE_MODES = {"Umbrella": 'forecast', "Rain Jacket": 'forecast', "Cotton T-Shirt": 'try', "Water Bottle 1L": 'try'}
HISTORY_DAYS = 760
VENDOR_TERMS = {
    "Monsoon Wear": {'tk_order_mon': True, 'tk_min_order_value': 5000},
    "Kids & Boots": {'tk_min_order_value': 1500},
    "City Basics": {'tk_min_order_value': 300},
    "Umbra Parts": {'tk_order_thu': True, 'tk_min_order_value': 200},
    "North Wool": {'tk_min_order_value': 1000},
}
PRICE_BREAKS = {"Umbrella": (1000, 4.2), "Rain Jacket": (500, 17.0)}


def factor(pattern, day, index, total):
    """How busy this day is compared to a normal one."""
    if pattern == 'monsoon':
        return MONSOON.get(day.month, 0.6)
    if pattern == 'winter':
        return WINTER.get(day.month, 0.4)
    if pattern == 'rising':
        return 0.4 + 2.2 * index / total
    if pattern == 'falling':
        return 1.8 - 1.5 * index / total
    if pattern == 'dead':
        return WINTER.get(day.month, 0.4) if index < total - 240 else 0.0
    if pattern == 'new':
        return 1.0 if index >= total - 75 else 0.0
    return 1.0


def simulate(rng, pattern, rate, lead, start, total, one_offs):
    """Day by day: {day: (sold, received, returned)} and the open order still on its way."""
    year_avg = rate * (sum(MONSOON.get(m, 0.6) for m in range(1, 13)) / 12 if pattern == 'monsoon' else 1.0)
    point, batch = max(2, round(year_avg * (lead[0] + 7))), max(5, round(year_avg * 30))
    stock = 0
    incoming, days = ([] if pattern == 'new' else [(start, batch)]), {}
    pending_returns = defaultdict(float)
    spikes = {start + timedelta(days=total + offset): qty for offset, qty in one_offs}
    for index in range(total):
        day = start + timedelta(days=index)
        received = sum(q for d, q in incoming if d == day)
        incoming = [(d, q) for d, q in incoming if d != day]
        stock += received
        mean = rate * factor(pattern, day, index, total)
        if pattern == 'rare':
            wanted = rng.randint(1, 3) if rng.random() < mean else 0
        else:
            wanted = max(0, round(rng.gauss(mean, mean * 0.35))) if mean else 0
        wanted += spikes.get(day, 0)
        sold = min(stock, wanted)
        stock -= sold
        if sold and rng.random() < 0.02:
            pending_returns[day + timedelta(days=rng.randint(3, 12))] += 1
        returned = pending_returns.pop(day, 0.0)
        stock += returned
        # the old flat rule: order when stock + on the way falls under the point
        if pattern not in ('dead', 'new') or factor(pattern, day, index, total):
            if stock + sum(q for _d, q in incoming) <= point:
                incoming.append((day + timedelta(days=rng.randint(*lead)), batch))
        elif pattern == 'new' and index == total - 80:
            incoming.append((day + timedelta(days=5), batch * 2))
        if sold or received or returned:
            days[day] = (sold, received, returned)
    return days


class TkReorderProfileDemo(models.Model):
    _inherit = 'tk.reorder.profile'

    @api.model
    def _tk_load_demo(self):
        company = self.env.ref('base.main_company')
        Product = self.env['product.product'].with_company(company)
        main = self.env['stock.warehouse'].search([('company_id', '=', company.id)], limit=1)
        main.name = "Main Warehouse"
        hubs = [self.env['stock.warehouse'].search([('code', '=', code), ('company_id', '=', company.id)], limit=1)
                or self.env['stock.warehouse'].create({'name': name, 'code': code, 'company_id': company.id})
                for name, code in (("North Hub", "NHUB"), ("South Hub", "SHUB"))]
        vendors = {name: self.env['res.partner'].create({'name': name, 'is_company': True, 'supplier_rank': 1})
                   for name, _typed, _real in VENDORS}
        leads = {name: (typed, real) for name, typed, real in VENDORS}
        categories = {name: self.env['product.category'].create({'name': name}) for name in CATEGORIES}

        products = {}
        for name, categ, _rate, _pattern, vendor, cost, price, _hubs in PRODUCTS:
            products[name] = Product.create({
                'name': name, 'type': 'consu', 'is_storable': True, 'categ_id': categories[categ].id,
                'standard_price': cost, 'list_price': price,
                'seller_ids': [Command.create({'partner_id': vendors[vendor].id, 'price': cost,
                                               'delay': leads[vendor][0],
                                               'min_qty': 50 if vendor == "Monsoon Wear" else 1})],
            })

        customers = self.env.ref('stock.stock_location_customers')
        suppliers = self.env.ref('stock.stock_location_suppliers')
        today = fields.Date.context_today(self)
        start = today - timedelta(days=HISTORY_DAYS)
        rng = random.Random(20261203)
        moves = []
        for name, _categ, rate, pattern, vendor, _cost, _price, in_hubs in PRODUCTS:
            product = products[name]
            places = [('main', main, rate)] + ([(h.code, h, rate * 0.4) for h in hubs] if in_hubs else [])
            for key, warehouse, place_rate in places:
                days = simulate(rng, pattern, place_rate, leads[vendor][1], start, HISTORY_DAYS,
                                ONE_OFF.get((name, key), []))
                stock = warehouse.lot_stock_id
                for day, (sold, received, returned) in days.items():
                    moment = datetime.combine(day, time(10, rng.randint(0, 59)))
                    for qty, source, dest in ((received, suppliers, stock), (sold, stock, customers),
                                              (returned, customers, stock)):
                        if qty:
                            moves.append((product.id, product.uom_id.id, qty, source.id, dest.id, moment))
        # a delivery of phone pouches that went to the main warehouse only: the hubs can take from it (Move first)
        pouch = products["Waterproof Phone Pouch"]
        moves.append((pouch.id, pouch.uom_id.id, 160, suppliers.id, main.lot_stock_id.id,
                      datetime.combine(today - timedelta(days=3), time(9, 0))))
        self._tk_insert_done_moves(moves, company)

        # made as the admin: Odoo deletes empty manual rules that the system user made
        Rule = self.env['stock.warehouse.orderpoint'].with_user(self.env.ref('base.user_admin'))
        for name in RULES:
            product = products[name]
            Rule.create({
                'product_id': product.id, 'warehouse_id': main.id, 'location_id': main.lot_stock_id.id,
                'product_min_qty': 20, 'product_max_qty': 60, 'trigger': 'manual', 'min_max_based_on': 'custom',
                'company_id': company.id, 'tk_mode': RULE_MODES.get(name, 'odoo')})
        self._tk_load_demo_buying(company, main, vendors, products, leads)
        self._tk_load_demo_planned(company, main, products)
        self.with_company(company)._recompute(company)
        self._tk_load_demo_scores(company)

    def _tk_load_demo_scores(self, company):
        """Six months of kept guesses, scored, so the scorecard and the dashboard have a history.
        The AI guessed too for class A and B, as if a key had been in Settings for half a year."""
        rng = random.Random(20261207)
        this_month = fields.Date.context_today(self).replace(day=1)
        months = [this_month - relativedelta(months=n) for n in range(6, 0, -1)]
        Snapshot = self.env['tk.reorder.snapshot']
        taken = set(Snapshot.search([('company_id', '=', company.id)]).mapped(lambda s: (s.profile_id.id, s.month)))
        vals = []
        for profile in self.search([('company_id', '=', company.id), ('method', '!=', False)]):
            real = {m.month: m.clean_qty * month_days(m.month) / m.days for m in profile.month_ids if m.days}
            for month in months:
                actual = real.get(month)
                if not actual or (profile.id, month) in taken:
                    continue
                guess = max(0.0, actual * rng.gauss(1.0, 0.22))
                row = {'profile_id': profile.id, 'month': month, 'method': profile.method, 'done': True,
                       'guess_qty': round(guess, 1), 'real_qty': round(actual, 1),
                       'accuracy': max(0.0, 1 - abs(actual - guess) / actual) * 100}
                if profile.abc_class in ('A', 'B'):
                    ai = max(0.0, actual * rng.gauss(1.0, 0.18))
                    row.update(ai_guess_qty=round(ai, 1), ai_accuracy=max(0.0, 1 - abs(actual - ai) / actual) * 100)
                vals.append(row)
        Snapshot.create(vals)
        logs = self.env['tk.reorder.ai.log'].create([{
            'company_id': company.id, 'kind': 'opinion', 'provider': 'claude', 'model': 'claude-sonnet-5-5', 'ok': True,
            'tokens_in': rng.randint(30000, 42000), 'tokens_out': rng.randint(4000, 7000)} for _month in months])
        self.env.flush_all()
        for log, month in zip(logs, months):   # one second-opinion run on the night before each month
            self.env.cr.execute("UPDATE tk_reorder_ai_log SET create_date = %s WHERE id = %s",
                                [datetime.combine(month - timedelta(days=1), time(2, 30)), log.id])
        logs.invalidate_recordset(['create_date'])

    def _tk_load_demo_planned(self, company, warehouse, products):
        """What the history cannot know: a promotion, a school contract, a past corporate order, a new product that
        sells like another one, and two products being stopped."""
        today = fields.Date.context_today(self)
        june = today.replace(month=6, day=1)
        june = june if june > today else june.replace(year=june.year + 1)
        Event = self.env['tk.reorder.event']
        Event.create([
            {'name': "Monsoon promotion", 'kind': 'promotion', 'product_id': products["Umbrella"].id,
             'warehouse_id': warehouse.id, 'date_from': june, 'date_to': june + timedelta(days=29), 'uplift_pct': 50,
             'company_id': company.id},
            {'name': "School uniform contract", 'kind': 'order', 'product_id': products["Raincoat Kids"].id,
             'warehouse_id': warehouse.id, 'date_from': today + timedelta(days=20),
             'date_to': today + timedelta(days=40), 'extra_qty': 300, 'company_id': company.id},
            {'name': "Corporate gift order", 'kind': 'order', 'product_id': products["Cotton T-Shirt"].id,
             'warehouse_id': warehouse.id, 'date_from': today - timedelta(days=95),  # the one-off day of 90 (ONE_OFF)
             'date_to': today - timedelta(days=95), 'extra_qty': 90, 'company_id': company.id},
        ])
        products["Kids Boots"].write({'tk_sells_like_id': products["Rain Boots"].id, 'tk_sells_like_pct': 30})
        products["Plastic Raincoat"].write({'tk_last_buy': True, 'tk_end_date': today + timedelta(days=60)})
        products["Wool Scarf"].tk_last_buy = True

    def _tk_load_demo_buying(self, company, warehouse, vendors, products, leads):
        """Vendor order days, minimums, price breaks, a weekly budget, and a year of purchase orders whose receipts
        came as late as each vendor really is (Monsoon Wear promises 12 days, takes 18 to 30)."""
        for name, values in VENDOR_TERMS.items():
            vendors[name].write(values)
        for product_name, (min_qty, price) in PRICE_BREAKS.items():
            product = products[product_name]
            seller = product.seller_ids[:1]
            seller.copy({'min_qty': min_qty, 'price': price, 'product_tmpl_id': product.product_tmpl_id.id})
        company.tk_reorder_budget = 20000
        rng = random.Random(4)
        today = fields.Date.context_today(self)
        cr = self.env.cr
        for vendor_name, (promised, real) in leads.items():
            items = [name for name, _c, _r, _p, vendor, *_rest in PRODUCTS if vendor == vendor_name][:2]
            for n in range(6):
                start = today - timedelta(days=330 - n * 50 + rng.randint(0, 9))
                order = self.env['purchase.order'].create({
                    'partner_id': vendors[vendor_name].id, 'company_id': company.id,
                    'picking_type_id': warehouse.in_type_id.id,
                    'order_line': [Command.create({'product_id': products[i].id, 'product_qty': 10}) for i in items],
                })
                order.button_confirm()
                for move in order.picking_ids.move_ids:
                    move.quantity = move.product_uom_qty
                    move.picked = True
                order.picking_ids.button_validate()
                approved = datetime.combine(start, time(9))
                done = approved + timedelta(days=rng.randint(*real))
                self.env.flush_all()
                cr.execute("UPDATE purchase_order SET date_approve = %s, date_order = %s WHERE id = %s",
                           [approved, approved, order.id])
                cr.execute("UPDATE purchase_order_line SET date_planned = %s WHERE order_id = %s",
                           [approved + timedelta(days=promised), order.id])
                cr.execute("UPDATE stock_move SET date = %s WHERE picking_id IN %s", [done, tuple(order.picking_ids.ids)])
                cr.execute("UPDATE stock_move_line SET date = %s WHERE picking_id IN %s",
                           [done, tuple(order.picking_ids.ids)])
                cr.execute("UPDATE stock_picking SET date_done = %s WHERE id IN %s", [done, tuple(order.picking_ids.ids)])
        self.env.invalidate_all()


    def _tk_insert_done_moves(self, moves, company):
        """29,000 done moves in seconds: plain SQL rows, then the stock set once per product and place.
        shortcut: no stock valuation for the demo history, fine for demand screens; real moves go through Odoo."""
        self.env.flush_all()
        cr, uid, now = self.env.cr, self.env.uid, fields.Datetime.now()
        for start in range(0, len(moves), 5000):
            chunk = moves[start:start + 5000]
            ids = execute_values(cr, """
                INSERT INTO stock_move (product_id, uom_id, product_uom_qty, product_qty, quantity,
                    quantity_product_uom, location_id, location_dest_id, company_id, state, date, procure_method,
                    reference, picked, create_uid, write_uid, create_date, write_date)
                VALUES %s RETURNING id""", [
                (p, u, q, q, q, q, src, dst, company.id, 'done', d, 'make_to_stock', 'Demo history', True,
                 uid, uid, now, now) for p, u, q, src, dst, d in chunk], page_size=len(chunk), fetch=True)
            execute_values(cr, """
                INSERT INTO stock_move_line (move_id, product_id, uom_id, quantity, quantity_product_uom,
                    location_id, location_dest_id, company_id, state, date, picked,
                    create_uid, write_uid, create_date, write_date)
                VALUES %s""", [
                (move_id, p, u, q, q, src, dst, company.id, 'done', d, True, uid, uid, now, now)
                for (move_id,), (p, u, q, src, dst, d) in zip(ids, chunk)], page_size=len(chunk))
        net = defaultdict(float)
        internal = set(self.env['stock.location'].search([('usage', '=', 'internal')]).ids)
        for p, _u, q, src, dst, _d in moves:
            if src in internal:
                net[p, src] -= q
            if dst in internal:
                net[p, dst] += q
        Quant, Product, Location = self.env['stock.quant'], self.env['product.product'], self.env['stock.location']
        for (product_id, location_id), qty in net.items():
            if qty:
                Quant._update_available_quantity(Product.browse(product_id), Location.browse(location_id), qty)
        self.env.invalidate_all()


def _done_move(product, qty, source, dest, company, moment):
    return {
        'product_id': product.id, 'uom_id': product.uom_id.id, 'product_uom_qty': qty,
        'location_id': source.id, 'location_dest_id': dest.id, 'company_id': company.id,
        'state': 'done', 'date': moment,
        'move_line_ids': [Command.create({
            'product_id': product.id, 'uom_id': product.uom_id.id, 'quantity': qty,
            'location_id': source.id, 'location_dest_id': dest.id, 'company_id': company.id, 'date': moment})],
    }
