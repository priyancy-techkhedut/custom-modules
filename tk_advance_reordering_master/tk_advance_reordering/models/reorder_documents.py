# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Printed documents from the lines themselves: the purchase plan per vendor and the too-much-stock list, and the
weekly plan e-mail to the buyers."""
from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import format_date, formatLang

from .reorder_levels import REASONS


class TkReorderProfileDocuments(models.Model):
    _inherit = 'tk.reorder.profile'

    def _tk_check_planner(self):
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can print this document."))

    def _plan_pages(self):
        """One page per vendor: its terms, the lines to order, totals and price-break tips."""
        self._tk_check_planner()
        company = self.company_id[:1] or self.env.company
        money = lambda value: formatLang(self.env, value, currency_obj=company.currency_id)
        pages = []
        for vendor, group in self.filtered(lambda p: p.suggested_qty > 0).grouped('vendor_id').items():
            lines = []
            for p in group.sorted('urgency'):
                seller = p._tk_vendor()
                price = p._tk_seller_price(seller) if seller else p.product_id.standard_price
                lines.append({'product': p.product_id.display_name, 'code': seller.product_code or '',
                              'warehouse': p.warehouse_id.name, 'qty': formatLang(self.env, p.suggested_qty, digits=0),
                              'unit': p.uom_id.name, 'price': money(price), 'value': money(p.suggested_value),
                              'lasts': _("%s days", p.days_left) if p.days_left < 365 else _("Months"),
                              'runs_out': p.runs_out_first, 'tip': p.price_tip or ''})
            total = sum(group.mapped('suggested_value'))
            minimum = vendor.tk_min_order_value if vendor else 0.0
            pages.append({
                'vendor': vendor, 'name': vendor.name or _("No vendor"), 'lines': lines, 'total': money(total),
                'minimum': money(minimum) if minimum else '', 'reached': total >= minimum if minimum else None,
                'short': money(max(0.0, minimum - total)),
                'days': (_("%(promised)s days promised · %(real)s days real · on time %(pct)s %%",
                           promised=round(vendor.tk_promised_days), real=round(vendor.tk_real_days),
                           pct=round(vendor.tk_on_time_pct)) if vendor.tk_receipts else
                         _("%s days promised", max(group.mapped('promised_days'))) if vendor else ''),
                'order_days': vendor.tk_order_days_text if vendor else '',
                'next_day': format_date(self.env, vendor._tk_next_order_day(fields.Date.context_today(self)))
                if vendor and vendor._tk_order_days() else '',
                'warehouses': ", ".join(sorted(set(group.mapped('warehouse_id.name')))),
            })
        return pages

    def _over_rows(self):
        """The too-much-stock list, biggest money first, with what to do about each line."""
        self._tk_check_planner()
        company = self.company_id[:1] or self.env.company
        money = lambda value: formatLang(self.env, value, currency_obj=company.currency_id)
        reasons = dict(REASONS)
        rows = []
        for p in self.filtered('too_much').sorted(lambda p: -p.excess_value):
            if p.reason == 'no_sale':
                todo = _("Stop buying. Sell off or return to the vendor.")
            elif self.search_count([('product_id', '=', p.product_id.id), ('need_order', '=', True),
                                    ('company_id', '=', p.company_id.id)]):
                todo = _("Another warehouse needs it: move it there.")
            else:
                todo = _("Do not reorder until the stock comes down.")
            rows.append({'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                         'on_hand': formatLang(self.env, p.on_hand, digits=0), 'unit': p.uom_id.name,
                         'last_sale': format_date(self.env, p.last_sale) if p.last_sale else _("Never"),
                         'lasts': _("No sales") if p.reason == 'no_sale' else
                         _("Months") if p.days_on_hand >= 365 else _("%s days", p.days_on_hand),   # too much = shelf days
                         'money': money(p.excess_value), 'value': p.excess_value,
                         'why': p.why or reasons.get(p.reason, ''), 'todo': todo, 'stop': p.reason == 'no_sale'})
        return {'rows': rows, 'stop': sum(1 for r in rows if r['stop']), 'total': money(sum(r['value'] for r in rows)),
                'today': format_date(self.env, fields.Date.context_today(self), date_format='d MMM y')}

    @api.model
    def action_print_plan(self, profile_ids):
        """Print button of a planner card: that vendor's plan."""
        self._tk_check_planner()
        lines = self.browse(profile_ids).exists()
        if not lines:
            raise UserError(_("Tick at least one line."))
        return self.env.ref('tk_advance_reordering.action_report_purchase_plan').report_action(lines)

    @api.model
    def action_print_too_much(self):
        """Reports > Too Much Stock: every line of the company with more stock than it needs."""
        self._tk_check_planner()
        lines = self.search([('too_much', '=', True), ('company_id', '=', self.env.company.id)])
        if not lines:
            raise UserError(_("No product has more stock than it needs."))
        return self.env.ref('tk_advance_reordering.action_report_too_much').report_action(lines)

