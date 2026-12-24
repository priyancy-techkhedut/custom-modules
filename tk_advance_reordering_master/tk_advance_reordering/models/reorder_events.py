# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Planned demand: what the history cannot know. Promotions and big orders added to the guess, a new product that
sells like an existing one, and products being stopped (sell what is left, or one last order)."""
from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class TkReorderEvent(models.Model):
    _name = 'tk.reorder.event'
    _description = "Planned demand"
    _order = 'date_from desc, id desc'

    name = fields.Char("What", required=True, help="E.g. Monsoon promotion, School uniform contract.")
    kind = fields.Selection([('promotion', "Promotion"), ('order', "Big order or contract"),
                             ('season', "Season start"), ('other', "Other")], "Kind", default='promotion',
                            required=True)
    product_id = fields.Many2one('product.product', "Product", required=True, index=True,
                                 domain="[('is_storable', '=', True)]")
    warehouse_id = fields.Many2one('stock.warehouse', "Warehouse",
                                   help="Leave empty for every warehouse that sells the product: extra units are then shared out by each "
                                        "warehouse's real demand.")
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True, index=True)
    date_from = fields.Date("From", required=True)
    date_to = fields.Date("To", required=True)
    uplift_pct = fields.Float("Sells More By (%)", digits=(16, 0),
                              help="On those days the product sells this much more than usual (100 = twice as much).")
    extra_qty = fields.Float("Extra Units", digits='Product Unit',
                             help="Units on top of the usual sales, spread over the days (a contract, a project).")
    note = fields.Text("Note")
    active = fields.Boolean(default=True)

    @api.constrains('uplift_pct', 'extra_qty', 'date_from', 'date_to')
    def _check_effect(self):
        for event in self:
            if event.date_to < event.date_from:
                raise ValidationError(_("The end comes on or after the start."))
            if event.uplift_pct < -100 or event.extra_qty < 0:
                raise ValidationError(_("Sales cannot drop below zero, and extra units cannot be negative."))
            if not event.uplift_pct and not event.extra_qty:
                raise ValidationError(_("Say how much more it sells (%) or how many extra units."))

    def _days(self):
        return (self.date_to - self.date_from).days + 1

    def _tk_ordered(self):
        """{warehouse id: units} already ordered for this planned demand from the Purchase Planner."""
        self.ensure_one()
        ordered = {}
        for line in self.env['purchase.order.line'].sudo().search([('tk_event_id', '=', self.id),
                                                                   ('order_id.state', '!=', 'cancel')]):
            warehouse = line.order_id.picking_type_id.warehouse_id.id
            ordered[warehouse] = ordered.get(warehouse, 0.0) + line.product_uom_qty
        return ordered

    def _month_share(self, month):
        """(days of the month inside the event, days of the event inside the month)."""
        end = month + relativedelta(months=1) - timedelta(days=1)
        overlap = (min(end, self.date_to) - max(month, self.date_from)).days + 1
        return max(0, overlap), (end - month).days + 1


class PurchaseOrderLinePlanned(models.Model):
    _inherit = 'purchase.order.line'

    tk_event_id = fields.Many2one('tk.reorder.event', "Planned Demand", readonly=True, index='btree_not_null',
                                  ondelete='set null', help="Ordered from the Purchase Planner for this planned demand.")


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    tk_sells_like_id = fields.Many2one(
        'product.product', "Sells Like", help="A new product with too little history uses this product's guess.")
    tk_sells_like_pct = fields.Integer(
        "Share of Its Sales (%)", default=100, help="100 = sells as much; 30 = about a third of it.")
    tk_last_buy = fields.Boolean(
        "Being Stopped", help="Stop reordering: the levels go to 0 and what is left is sold off.")
    tk_end_date = fields.Date(
        "Sell Until", help="With a date: one last order covers the sales until that day, then nothing more.")


class TkReorderProfilePlanned(models.Model):
    _inherit = 'tk.reorder.profile'

    event_ids = fields.Many2many('tk.reorder.event', compute='_compute_event_ids', string="Planned Demand")
    last_buy = fields.Boolean(related='product_id.tk_last_buy', string="Being Stopped")

    def _events(self, start=None):
        domain = [('product_id', 'in', self.product_id.ids), ('company_id', 'in', self.company_id.ids),
                  '|', ('warehouse_id', '=', False), ('warehouse_id', 'in', self.warehouse_id.ids)]
        if start:
            domain.append(('date_to', '>=', start))
        return self.env['tk.reorder.event'].search(domain)

    def _compute_event_ids(self):
        today = fields.Date.context_today(self)
        for profile in self:
            profile.event_ids = profile._events(today).filtered(
                lambda e: e.product_id == profile.product_id and (not e.warehouse_id or e.warehouse_id == profile.warehouse_id))

    def _tk_my_events(self, today, upcoming=None):
        """This line's coming events. `upcoming`: {product: events} read once by the nightly run."""
        events = self._events(today) if upcoming is None else upcoming.get(self.product_id, self.env['tk.reorder.event'])
        return events.filtered(
            lambda e: e.product_id == self.product_id and (not e.warehouse_id or e.warehouse_id == self.warehouse_id))

    def _tk_with_events(self, future, today, events=None):
        """The guessed months with the planned demand added; the events that changed something."""
        events = self._tk_my_events(today) if events is None else events
        if not events:
            return future, events
        out = []
        for month, qty in future:
            added = 0.0
            for event in events:
                inside, month_len = event._month_share(month)
                if inside:
                    added += qty * event.uplift_pct / 100 * inside / month_len
                    added += event.extra_qty * self._tk_extra_share(event) * inside / event._days()
            out.append((month, max(0.0, qty + added)))
        return out, events

    def _tk_extra_share(self, event):
        """Extra units planned for every warehouse are shared out by each warehouse's real demand, not added in
        full to each one."""
        if event.warehouse_id or not event.extra_qty:
            return 1.0
        lines = self.search([('product_id', '=', self.product_id.id), ('company_id', '=', self.company_id.id)])
        total = sum(lines.mapped('clean_daily'))
        return self.clean_daily / total if total else 1.0 / max(1, len(lines))

    def _tk_event_rate(self, rate, today, events=None):
        """The daily sales guess with each planned event added on its own days."""
        events = self._tk_my_events(today) if events is None else events
        if not events:
            return rate
        spans = [(e.date_from, e.date_to, e.uplift_pct / 100, e.extra_qty * self._tk_extra_share(e) / e._days())
                 for e in events]

        def planned(offset):
            day, value = today + timedelta(days=offset), rate(offset)
            return value + sum(value * pct + extra for start, end, pct, extra in spans if start <= day <= end)
        return planned

    def _tk_sells_like(self, chosen, today):
        """A product too new to test borrows the guess of the product it sells like (same warehouse)."""
        like = self.product_id.tk_sells_like_id
        if chosen['method'] != 'new' or not like or like == self.product_id:
            return chosen
        model = self.search([('product_id', '=', like.id), ('warehouse_id', '=', self.warehouse_id.id)], limit=1)
        if not model.forecast:
            return chosen
        share = self.product_id.tk_sells_like_pct / 100
        months = [(fields.Date.to_date(m), q * share) for m, q in model.forecast]
        months = [(m, q) for m, q in months if m >= today.replace(day=1)] or months
        return dict(chosen, method='like', months=months)

    @api.model
    def _tk_past_event_days(self, company, start, end):
        """{(product, warehouse or False): days} of planned demand in the history: those days are real, never cut.
        Keyed by product, so it works on the first run too, before any profile exists."""
        days = {}
        for event in self.env['tk.reorder.event'].search([('date_from', '<=', end), ('date_to', '>=', start),
                                                          ('company_id', '=', company.id)]):
            first = max(start, event.date_from)
            span = [first + timedelta(days=i) for i in range((min(end, event.date_to) - first).days + 1)]
            days.setdefault((event.product_id.id, event.warehouse_id.id), set()).update(span)
        return days
