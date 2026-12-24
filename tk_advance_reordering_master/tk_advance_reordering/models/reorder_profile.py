# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""One reorder profile per product and warehouse: its cleaned sales history, month by month.

The history comes from stock moves, not sales orders, so shop tills, web orders, sales and production use all count.
`_recompute` reads every move of the period in one SQL query per company and writes only what changed."""
from collections import defaultdict
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.tools import float_compare, format_date

from .demand_engine import analyse

MONTH_FIELDS = ('days', 'stockout_days', 'sold', 'returned', 'spike_cut', 'clean')


class TkReorderProfile(models.Model):
    _name = 'tk.reorder.profile'
    _description = "Product demand in a warehouse"
    _order = 'clean_daily desc, id'
    _rec_names_search = ['product_id']

    product_id = fields.Many2one('product.product', "Product", required=True, index=True, ondelete='cascade')
    product_tmpl_id = fields.Many2one(related='product_id.product_tmpl_id', string="Product Template")
    categ_id = fields.Many2one(related='product_id.categ_id', string="Product Category", store=True)
    warehouse_id = fields.Many2one('stock.warehouse', "Warehouse", required=True, index=True, ondelete='cascade')
    company_id = fields.Many2one(related='warehouse_id.company_id', store=True, index=True)
    uom_id = fields.Many2one(related='product_id.uom_id', string="Unit")
    orderpoint_id = fields.Many2one('stock.warehouse.orderpoint', "Reordering Rule",
                                    compute='_compute_orderpoint_id')
    on_hand = fields.Float("On Hand", digits='Product Unit', readonly=True)
    last_sale = fields.Date("Last Sale", readonly=True)
    first_day = fields.Date("First Day in Stock or Sold", readonly=True,
                            help="Days before this one do not count: the product was not on sale yet.")
    history_days = fields.Integer("Days Looked At", readonly=True)
    sold_qty = fields.Float("Sold", digits='Product Unit', readonly=True,
                            help="Everything that left this warehouse to customers or to production.")
    returned_qty = fields.Float("Returned", digits='Product Unit', readonly=True,
                                help="What customers sent back. Taken off the sales.")
    spike_qty = fields.Float("Cut From One-off Orders", digits='Product Unit', readonly=True,
                             help="Part of very large days left out, so one project order does not lift every "
                                  "future order. Mark a day as real demand to put it back.")
    stockout_days = fields.Integer("Days With an Empty Shelf", readonly=True,
                                   help="Days that ended with nothing in stock. Their sales are guessed from the "
                                        "days around them, because the customers were there but the stock was not.")
    clean_qty = fields.Float("Real Demand", digits='Product Unit', readonly=True)
    plain_daily = fields.Float("Plain Average per Day", digits='Product Unit', readonly=True,
                               help="Sold minus returned, divided by the days. This is what a simple average sees.")
    clean_daily = fields.Float("Real Demand per Day", digits='Product Unit', readonly=True,
                               help="The demand per day once empty-shelf days, one-off orders and returns are "
                                    "handled.")
    gap_percent = fields.Integer("Plain Average Is Off By (%)", compute='_compute_gap_percent',
                               help="How far the plain average is from the real demand. Below zero: a plain "
                                    "average would order too little.")
    last_update = fields.Datetime("Last Update", readonly=True)
    month_ids = fields.One2many('tk.reorder.demand.month', 'profile_id', "Months")
    spike_ids = fields.One2many('tk.reorder.spike', 'profile_id', "One-off Days")
    spike_count = fields.Integer(compute='_compute_spike_count')

    _product_warehouse_unique = models.Constraint(
        'UNIQUE (product_id, warehouse_id)', "A product has one demand history per warehouse.")

    @api.depends('product_id', 'warehouse_id')
    def _compute_display_name(self):
        for profile in self:
            profile.display_name = f"{profile.product_id.display_name} · {profile.warehouse_id.name}"

    def _compute_orderpoint_id(self):
        rules = self.env['stock.warehouse.orderpoint'].search([
            ('product_id', 'in', self.product_id.ids), ('warehouse_id', 'in', self.warehouse_id.ids)])
        by_key = {(r.product_id.id, r.warehouse_id.id): r for r in rules}
        for profile in self:
            rule = by_key.get((profile.product_id.id, profile.warehouse_id.id), rules.browse())
            profile.orderpoint_id, profile.planning_mode = rule, rule.tk_mode or False

    @api.depends('plain_daily', 'clean_daily')
    def _compute_gap_percent(self):
        for profile in self:
            profile.gap_percent = (round((profile.plain_daily - profile.clean_daily) / profile.clean_daily * 100)
                                   if profile.clean_daily else 0)

    @api.depends('spike_ids')
    def _compute_spike_count(self):
        for profile in self:
            profile.spike_count = len(profile.spike_ids)

    # ------------------------------------------------------------------ actions

    def action_recompute(self):
        """Recompute now: the selected rows, or every product of the companies in use."""
        if self:
            for company, profiles in self.grouped('company_id').items():
                self.with_company(company)._recompute(company, products=profiles.product_id)
        else:
            for company in self.env.companies:
                self.with_company(company)._recompute(company)
        return {'type': 'ir.actions.client', 'tag': 'reload'}

    def action_open_months(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.display_name,
            'res_model': 'tk.reorder.demand.month',
            'view_mode': 'graph,list',
            'domain': [('profile_id', '=', self.id)],
            'context': {'graph_measure': 'clean_qty', 'graph_mode': 'bar'},
        }

    # ------------------------------------------------------------------ engine

    def _history_start(self, company):
        today = fields.Date.context_today(self)
        return month_floor(today - relativedelta(months=company.tk_reorder_history_months - 1))

    @api.model
    def _recompute(self, company, products=None):
        """Read the moves of `company` and rewrite the profiles of `products` (all products if None)."""
        today = fields.Date.context_today(self)
        start, end = self._history_start(company), today
        product_ids = products.ids if products else None
        rows = self._read_moves(company, start, product_ids)
        stock = self._read_stock(company, product_ids)

        out, ret, delta, waiting, held = (defaultdict(lambda: defaultdict(float)) for _i in range(5))
        for product_id, src_wh, dst_wh, dst_usage, src_usage, day, qty, short, pending in rows:
            if pending:
                # confirmed delivery not done yet; the stock does not change. The part the stock covers (ready)
                # counts as sold: plain average and real demand. The part it could not cover (`short`) was
                # wanted by the customer, so it only raises the real demand.
                if src_wh:
                    held[product_id, src_wh][day] += qty
                    waiting[product_id, src_wh][day] += short
                continue
            if src_wh:
                delta[product_id, src_wh][day] -= qty
                if dst_usage in ('customer', 'production'):
                    out[product_id, src_wh][day] += qty
            if dst_wh:
                delta[product_id, dst_wh][day] += qty
                if src_usage == 'customer':
                    ret[product_id, dst_wh][day] += qty

        warehouse_ids = set(self.env['stock.warehouse'].search([('company_id', '=', company.id)]).ids)
        # a product with only customer orders waiting (nothing done yet) gets its line too: the app orders for them
        keys = {k for k in set(delta) | set(waiting) | set(held) | {k for k, qty in stock.items() if qty}
                if k[1] in warehouse_ids}
        # a reordering rule of a warehouse is a reason for a record of its own, with or without moves there
        rule_domain = [('company_id', '=', company.id), ('warehouse_id', 'in', list(warehouse_ids))]
        if product_ids is not None:
            rule_domain.append(('product_id', 'in', product_ids))
        rule_keys = {(r.product_id.id, r.warehouse_id.id)
                     for r in self.env['stock.warehouse.orderpoint'].sudo().search(rule_domain)}
        keys |= rule_keys

        domain = [('company_id', '=', company.id)]
        if product_ids is not None:
            domain.append(('product_id', 'in', product_ids))
        # no chatter work for the thousands of lines the nightly run creates and rewrites
        quiet = self.with_context(tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True)
        existing = {(p.product_id.id, p.warehouse_id.id): p for p in quiet.search(domain)}
        kept_days = defaultdict(set)
        for spike in self.env['tk.reorder.spike'].search([('profile_id', 'in', [p.id for p in existing.values()]),
                                                          ('kept', '=', True)]):
            kept_days[spike.profile_id.id].add(spike.date)
        planned_days = self._tk_past_event_days(company, start, end)

        factor, min_days = company.tk_reorder_spike_factor, company.tk_reorder_spike_min_days
        spread = company.tk_reorder_spread_days
        now = fields.Datetime.now()
        to_create, results = [], {}
        for key in keys:
            profile = existing.get(key)
            kept = (kept_days.get(profile.id, set()) if profile else set()) \
                | planned_days.get(key, set()) | planned_days.get((key[0], False), set())
            result = analyse(start, end, out[key], ret[key], delta[key], stock.get(key, 0.0), kept, factor, min_days,
                             pending=waiting[key], spread_days=spread, held=held[key])
            if not result['totals']['days'] and key not in rule_keys:
                continue
            results[key] = result
            if not profile:
                to_create.append({'product_id': key[0], 'warehouse_id': key[1]})
        for profile in quiet.create(to_create):
            existing[profile.product_id.id, profile.warehouse_id.id] = profile

        for key, result in results.items():
            profile, totals = existing[key], result['totals']
            profile.write({
                'on_hand': stock.get(key, 0.0), 'first_day': totals['first_day'], 'history_days': totals['days'],
                'sold_qty': totals['sold'], 'returned_qty': totals['returned'], 'spike_qty': totals['spike_cut'],
                'stockout_days': totals['stockout_days'], 'clean_qty': totals['clean'],
                'plain_daily': totals['plain_daily'], 'clean_daily': totals['clean_daily'], 'last_update': now,
                'last_sale': totals['last_sale'],
            })
        self._write_months({existing[key].id: result['months'] for key, result in results.items()})
        self._write_spikes({existing[key].id: result['spikes'] for key, result in results.items()})
        quiet.browse([existing[key].id for key in results])._tk_plan(company, {
            existing[key].id: result for key, result in results.items()})
        # a product that left the history window keeps no stale numbers
        (self.browse([p.id for k, p in existing.items() if k not in results])).unlink()
        return len(results)

    MONTH_FIELDS = ('days', 'stockout_days', 'sold_qty', 'returned_qty', 'spike_qty', 'clean_qty')

    @api.model
    def _write_months(self, months_by_profile):
        """{profile id: engine months}. Old rows are read in one query and only changed months are written:
        a nightly run then touches about one month per product (reading them record by record took minutes)."""
        Month = self.env['tk.reorder.demand.month']
        Month.flush_model()
        self.env.cr.execute("SELECT id, profile_id, month, " + ", ".join(self.MONTH_FIELDS) +
                            " FROM tk_reorder_demand_month WHERE profile_id = ANY(%s)", [list(months_by_profile)])
        current = {(row[1], row[2]): row for row in self.env.cr.fetchall()}
        digits = self.env['decimal.precision'].precision_get('Product Unit')   # what the database keeps
        new = []
        for profile_id, months in months_by_profile.items():
            for row in months:
                vals = {'days': row['days'], 'stockout_days': row['stockout_days'], 'sold_qty': row['sold'],
                        'returned_qty': row['returned'], 'spike_qty': row['spike_cut'], 'clean_qty': row['clean']}
                old = current.pop((profile_id, row['month']), None)
                if old is None:
                    new.append({'profile_id': profile_id, 'month': row['month'], **vals})
                elif any(changed(o, vals[f], digits) for o, f in zip(old[3:], self.MONTH_FIELDS)):
                    Month.browse(old[0]).write(vals)
        gone = [row[0] for row in current.values()]
        Month.create(new)
        Month.browse(gone).unlink()

    @api.model
    def _write_spikes(self, spikes_by_profile):
        """{profile id: engine one-off days}: only new or changed days are written, like the months."""
        Spike = self.env['tk.reorder.spike']
        Spike.flush_model()
        self.env.cr.execute("SELECT id, profile_id, date, sold_qty, usual_qty, kept FROM tk_reorder_spike "
                            "WHERE profile_id = ANY(%s)", [list(spikes_by_profile)])
        current = {(row[1], row[2]): row for row in self.env.cr.fetchall()}
        digits = self.env['decimal.precision'].precision_get('Product Unit')
        new = []
        for profile_id, spikes in spikes_by_profile.items():
            for s in spikes:
                old = current.pop((profile_id, s['date']), None)
                if old and not changed(old[3], s['sold'], digits) and not changed(old[4], s['usual'], digits) \
                        and bool(old[5]) == bool(s['kept']):
                    continue
                if old:
                    current[profile_id, s['date']] = old     # replaced below
                new.append({'profile_id': profile_id, 'date': s['date'], 'sold_qty': s['sold'],
                            'usual_qty': s['usual'], 'kept': s['kept']})
        Spike.browse([row[0] for row in current.values()]).unlink()
        Spike.create(new)

    def _read_moves(self, company, start, product_ids):
        """(product, from warehouse, to warehouse, to type, from type, local day, qty, short, pending) of done moves
        since `start`, and of confirmed deliveries to customers not done yet (pending): `qty` is what the stock
        covers (done or reserved), `short` what it could not cover.

        A done move dated in the future (a date of transfer typed ahead) counts on today: the history walks back
        from today's stock, so a move after today would make the stock look as if it had always been there.
        A warehouse is only set on its own stock places, so moves inside one warehouse (stock to packing)
        are not read at all. Quantities are in the product's unit."""
        tz = self.env.user.tz or 'UTC'
        query = """
            SELECT m.product_id,
                   CASE WHEN src.usage = 'internal' THEN src.warehouse_id END AS src_wh,
                   CASE WHEN dst.usage = 'internal' THEN dst.warehouse_id END AS dst_wh,
                   dst.usage, src.usage,
                   ((CASE WHEN m.state = 'done' THEN LEAST(m.date, NOW() AT TIME ZONE 'UTC')
                          ELSE LEAST(m.create_date, NOW() AT TIME ZONE 'UTC') END)
                    AT TIME ZONE 'UTC' AT TIME ZONE %(tz)s)::date AS day,
                   SUM(CASE WHEN m.state = 'done' THEN m.quantity * mu.factor / pu.factor
                            ELSE LEAST(m.quantity * mu.factor / pu.factor, m.product_qty) END),
                   SUM(CASE WHEN m.state = 'done' THEN 0
                            ELSE GREATEST(m.product_qty - m.quantity * mu.factor / pu.factor, 0) END),
                   (m.state <> 'done') AS pending
              FROM stock_move m
              JOIN stock_location src ON src.id = m.location_id
         LEFT JOIN stock_location fl ON fl.id = m.location_final_id
              -- 2 and 3 step delivery: until the goods leave, a confirmed order only has a move inside the warehouse
              JOIN stock_location dst ON dst.id = CASE
                       WHEN m.state <> 'done' AND fl.usage = 'customer'
                            AND NOT EXISTS (SELECT 1 FROM stock_move_move_rel r WHERE r.move_orig_id = m.id)
                       THEN fl.id ELSE m.location_dest_id END
              JOIN product_product pp ON pp.id = m.product_id
              JOIN product_template pt ON pt.id = pp.product_tmpl_id
              JOIN uom_uom mu ON mu.id = m.product_uom
              JOIN uom_uom pu ON pu.id = pt.uom_id
             WHERE m.company_id = %(company)s AND pt.is_storable
               AND ((m.state = 'done' AND m.date >= %(start)s)
                    OR (m.state IN ('confirmed', 'waiting', 'partially_available', 'assigned')
                        AND src.usage = 'internal' AND dst.usage = 'customer' AND m.create_date >= %(start)s))
               AND COALESCE(CASE WHEN src.usage = 'internal' THEN src.warehouse_id END, 0)
                   <> COALESCE(CASE WHEN dst.usage = 'internal' THEN dst.warehouse_id END, 0)
               {products}
          GROUP BY 1, 2, 3, 4, 5, 6, 9
        """.format(products="AND m.product_id = ANY(%(products)s)" if product_ids is not None else "")
        self.env['stock.move'].flush_model(['state', 'date', 'create_date', 'quantity', 'product_uom', 'product_qty',
                                            'location_id', 'location_dest_id', 'product_id', 'company_id',
                                            'location_final_id', 'move_dest_ids'])
        self.env.cr.execute(query, {'tz': tz, 'company': company.id, 'start': start, 'products': product_ids})
        return self.env.cr.fetchall()

    def _read_stock(self, company, product_ids):
        self.env['stock.quant'].flush_model(['quantity', 'location_id', 'product_id', 'company_id'])
        self.env.cr.execute("""
            SELECT q.product_id, l.warehouse_id, SUM(q.quantity)
              FROM stock_quant q
              JOIN stock_location l ON l.id = q.location_id
              JOIN product_product pp ON pp.id = q.product_id
              JOIN product_template pt ON pt.id = pp.product_tmpl_id
             WHERE l.usage = 'internal' AND l.warehouse_id IS NOT NULL AND q.company_id = %(company)s
               AND pt.is_storable {products}
          GROUP BY 1, 2
        """.format(products="AND q.product_id = ANY(%(products)s)" if product_ids is not None else ""),
            {'company': company.id, 'products': product_ids})
        return {(p, w): qty for p, w, qty in self.env.cr.fetchall()}

    @api.model
    def _cron_recompute(self):
        for company in self.env['res.company'].search([]):
            self.with_company(company)._recompute(company)
            self.with_company(company)._tk_schedule_todos(company)


def month_floor(day):
    return day.replace(day=1)


def changed(old, new, digits=4):
    return float_compare(old or 0.0, new or 0.0, precision_digits=digits) != 0


class TkReorderDemandMonth(models.Model):
    _name = 'tk.reorder.demand.month'
    _description = "Demand of one month"
    _order = 'month desc, id'

    profile_id = fields.Many2one('tk.reorder.profile', required=True, index=True, ondelete='cascade')
    product_id = fields.Many2one(related='profile_id.product_id', store=True, index=True)
    warehouse_id = fields.Many2one(related='profile_id.warehouse_id', store=True)
    categ_id = fields.Many2one(related='profile_id.categ_id', store=True, string="Product Category")
    company_id = fields.Many2one(related='profile_id.company_id', store=True, index=True)
    month = fields.Date("Month Start", required=True)
    month_label = fields.Char("Month", compute='_compute_month_label', store=True)
    days = fields.Integer("Days", help="Days of this month inside the history (fewer in the first and current "
                                       "month).")
    stockout_days = fields.Integer("Days With an Empty Shelf", aggregator='sum')
    sold_qty = fields.Float("Sold", digits='Product Unit')
    returned_qty = fields.Float("Returned", digits='Product Unit')
    spike_qty = fields.Float("Cut From One-off Orders", digits='Product Unit')
    clean_qty = fields.Float("Real Demand", digits='Product Unit')

    _profile_month_unique = models.Constraint('UNIQUE (profile_id, month)', "One row per month.")

    @api.depends('month')
    def _compute_month_label(self):
        for row in self:
            row.month_label = format_date(self.env, row.month, date_format='MMM y') if row.month else False


class TkReorderSpike(models.Model):
    _name = 'tk.reorder.spike'
    _description = "One-off day"
    _order = 'date desc, id'

    profile_id = fields.Many2one('tk.reorder.profile', required=True, index=True, ondelete='cascade')
    product_id = fields.Many2one(related='profile_id.product_id', store=True)
    warehouse_id = fields.Many2one(related='profile_id.warehouse_id', store=True)
    company_id = fields.Many2one(related='profile_id.company_id', store=True, index=True)
    date = fields.Date("Day", required=True)
    sold_qty = fields.Float("Sold That Day", digits='Product Unit')
    usual_qty = fields.Float("Usual Day", digits='Product Unit')
    kept = fields.Boolean("Real Demand", help="Count this whole day in the history: it will happen again.")

    def action_keep(self):
        self.kept = True
        return self.profile_id.action_recompute()

    def action_cut(self):
        self.kept = False
        return self.profile_id.action_recompute()


class StockWarehouseOrderpointDemand(models.Model):
    _inherit = 'stock.warehouse.orderpoint'

    @api.model_create_multi
    def create(self, vals_list):
        rules = super().create(vals_list)
        rules._tk_ensure_profiles()
        return rules

    def _tk_ensure_profiles(self):
        """Each reordering rule shows on the Demand page in its own warehouse, even before any move there."""
        rules = self.filtered(lambda r: r.product_id and r.warehouse_id)
        if not rules:
            return
        Profile = self.env['tk.reorder.profile'].sudo().with_context(
            tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True)
        seen = {(p.product_id.id, p.warehouse_id.id) for p in Profile.search([
            ('product_id', 'in', rules.product_id.ids), ('warehouse_id', 'in', rules.warehouse_id.ids)])}
        new = []
        for rule in rules:
            key = (rule.product_id.id, rule.warehouse_id.id)
            if key not in seen:
                seen.add(key)
                new.append({'product_id': key[0], 'warehouse_id': key[1]})
        if new:
            Profile.create(new)