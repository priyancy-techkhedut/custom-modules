# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, tools
from odoo.tools import SQL


class TkResortLeakageReport(models.Model):
    """What package guests had at the outlets: items given under their package (at menu prices) and items they
    paid for. The share given away is the package's cost to the outlets, its "leakage"."""
    _name = 'tk.resort.leakage.report'
    _description = 'Package Leakage'
    _auto = False
    _order = 'date desc, id desc'
    _depends = {
        'tk.resort.redemption': ['date', 'property_id', 'company_id', 'reservation_id', 'partner_id', 'outlet_id',
                                 'product_id', 'quantity', 'amount', 'over_allowance'],
        'pos.order': ['tk_business_date', 'company_id', 'tk_reservation_id', 'config_id', 'tk_charged'],
        'pos.order.line': ['order_id', 'product_id', 'qty', 'tk_covered', 'price_subtotal_incl'],
        'tk.resort.reservation': ['partner_id', 'property_id'],
        'tk.resort.reservation.line': ['reservation_id', 'rate_plan_id'],
        'tk.resort.rate.plan': ['package_id', 'parent_id'],
        'tk.resort.entitlement': ['package_id'],
    }

    kind = fields.Selection([('included', 'Included in the Package'), ('paid', 'Paid')], readonly=True)
    date = fields.Date(readonly=True)
    property_id = fields.Many2one('tk.resort.property', string='Property', readonly=True)
    company_id = fields.Many2one('res.company', readonly=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    reservation_id = fields.Many2one('tk.resort.reservation', string='Reservation', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Guest', readonly=True)
    outlet_id = fields.Many2one('pos.config', string='Outlet', readonly=True)
    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    quantity = fields.Float(readonly=True)
    amount = fields.Monetary(string='Value', readonly=True, help="Included: at menu prices. Paid: as paid.")
    over_allowance = fields.Boolean(string='Beyond the Allowance', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(SQL("""
            CREATE OR REPLACE VIEW %(view)s AS (
                SELECT r.id * 2 AS id, 'included' AS kind, r.date, r.property_id, r.company_id, r.reservation_id,
                       r.partner_id, r.outlet_id, r.product_id, r.quantity, r.amount, r.over_allowance
                  FROM tk_resort_redemption r
                UNION ALL
                SELECT pl.id * 2 + 1, 'paid', o.tk_business_date, res.property_id, o.company_id,
                       o.tk_reservation_id, res.partner_id, o.config_id, pl.product_id,
                       pl.qty - COALESCE(pl.tk_covered, 0), pl.price_subtotal_incl, FALSE
                  FROM pos_order_line pl
                  JOIN pos_order o ON o.id = pl.order_id
                  JOIN tk_resort_reservation res ON res.id = o.tk_reservation_id
                 WHERE o.tk_charged AND pl.price_subtotal_incl <> 0
                   AND EXISTS (
                        SELECT 1 FROM tk_resort_reservation_line rl
                          JOIN tk_resort_rate_plan p ON p.id = rl.rate_plan_id
                          LEFT JOIN tk_resort_rate_plan pp ON pp.id = p.parent_id
                          JOIN tk_resort_entitlement e ON e.package_id = COALESCE(p.package_id, pp.package_id)
                         WHERE rl.reservation_id = o.tk_reservation_id)
            )""", view=SQL.identifier(self._table)))
