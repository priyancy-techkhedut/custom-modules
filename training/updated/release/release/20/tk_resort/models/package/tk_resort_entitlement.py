# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Entitlements: what a package's guests may consume each business day without paying (all-inclusive drinks,
the half-board dinner…), at which outlets and hours, how much. A redemption records each covered item at its
menu price, so the resort sees what the package gives away (leakage)."""
import base64
import math

from odoo import api, fields, models


class TkResortEntitlement(models.Model):
    _name = 'tk.resort.entitlement'
    _description = 'Package Entitlement'
    _order = 'sequence, id'

    package_id = fields.Many2one('tk.resort.package', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='package_id.company_id', store=True)
    currency_id = fields.Many2one(related='package_id.currency_id')
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True, translate=True, help="e.g. Drinks at the bars, Dinner at the buffet")
    product_ids = fields.Many2many('product.product', 'tk_resort_entitlement_product_rel', 'entitlement_id',
                                   'product_id', string='Products',
                                   help="Only these products are free. Empty: every product of the categories.")
    categ_ids = fields.Many2many('product.category', 'tk_resort_entitlement_categ_rel', 'entitlement_id', 'categ_id',
                                 string='Product Categories',
                                 help="Every product of these categories (sub-categories too), unless Products names "
                                      "the ones that are free.")
    outlet_ids = fields.Many2many('pos.config', 'tk_resort_entitlement_outlet_rel', 'entitlement_id', 'config_id',
                                  string='Outlets', help="Empty: every outlet.")
    hour_from = fields.Float(string='From', default=0.0, help="Local time of the property.")
    hour_to = fields.Float(string='Until', default=24.0, help="Before `From`: until that time after midnight.")
    quantity = fields.Integer(string='Items per Guest per Day', help="0: no limit.")
    max_amount = fields.Monetary(string='Value per Guest per Day', help="At menu prices. 0: no limit.")
    adults_only = fields.Boolean(help="Counted for adults only, and not given to children (alcohol).")

    def _tk_covers(self, product, outlet, hour):
        self.ensure_one()
        outlet = outlet or self.env['pos.config']
        if self.outlet_ids and outlet not in self.outlet_ids:
            return False
        if self.hour_from <= self.hour_to:
            if not self.hour_from <= hour < self.hour_to:
                return False
        elif self.hour_to <= hour < self.hour_from:
            return False
        # products named: only they are free (they narrow the categories, owner's choice 2026-10-23)
        if self.product_ids:
            return product in self.product_ids
        path = product.categ_id.parent_path or ''
        return any(path.startswith(categ.parent_path) for categ in self.categ_ids)


class TkResortPackage(models.Model):
    _inherit = 'tk.resort.package'

    entitlement_ids = fields.One2many('tk.resort.entitlement', 'package_id', string='Entitlements', copy=True)


class TkResortRedemption(models.Model):
    """One item a guest had without paying, under an entitlement of the stay's package."""
    _name = 'tk.resort.redemption'
    _description = 'Entitlement Redemption'
    _order = 'id desc'
    _rec_name = 'product_id'

    reservation_id = fields.Many2one('tk.resort.reservation', required=True, ondelete='cascade', index=True)
    property_id = fields.Many2one(related='reservation_id.property_id', store=True, index=True)
    company_id = fields.Many2one(related='reservation_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='reservation_id.currency_id')
    partner_id = fields.Many2one(related='reservation_id.partner_id', store=True, string='Guest')
    entitlement_id = fields.Many2one('tk.resort.entitlement', ondelete='set null', index=True)
    package_id = fields.Many2one('tk.resort.package', ondelete='set null', index=True)
    date = fields.Date(required=True, index=True, help="Business date.")
    product_id = fields.Many2one('product.product', required=True, ondelete='restrict')
    quantity = fields.Float(required=True, digits='Product Unit')
    price_unit = fields.Monetary(string='Menu Price')
    amount = fields.Monetary(string='Value', compute='_compute_amount', store=True)
    outlet_id = fields.Many2one('pos.config', string='Outlet', ondelete='set null')
    origin = fields.Char(help="The order it was served on.")
    over_allowance = fields.Boolean(
        readonly=True, help="Served beyond what is left of the allowance (two outlets at the same moment).")
    user_id = fields.Many2one('res.users', string='Served By', default=lambda self: self.env.user)

    @api.depends('quantity', 'price_unit')
    def _compute_amount(self):
        for redemption in self:
            redemption.amount = redemption.currency_id.round(redemption.quantity * redemption.price_unit) \
                if redemption.currency_id else redemption.quantity * redemption.price_unit


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_redemption_ids = fields.One2many('tk.resort.redemption', 'reservation_id', string='Redemptions')
    tk_package_ids = fields.Many2many('tk.resort.package', compute='_compute_tk_package_ids', string='Packages')
    tk_meal_plan_codes = fields.Char(compute='_compute_tk_package_ids', string='Meal Plan')

    @api.depends('line_ids.rate_plan_id.package_id', 'line_ids.rate_plan_id.parent_id.package_id')
    def _compute_tk_package_ids(self):
        for reservation in self:
            packages = self.env['tk.resort.package']
            for line in reservation.line_ids:
                packages |= line.rate_plan_id._tk_package()
            reservation.tk_package_ids = packages
            reservation.tk_meal_plan_codes = ', '.join(dict.fromkeys(packages.meal_plan_id.mapped('code')))

    def _tk_summary(self):
        summary = super()._tk_summary()
        return f"{summary} · {self.tk_meal_plan_codes}" if self.tk_meal_plan_codes else summary

    def _tk_allowance(self, outlet=False):
        """[[entitlement, items left or None, value left or None]] of the stay right now: its units in house
        today, their guests, what they already had today."""
        self.ensure_one()
        if self.state != 'checked_in':
            return []
        outlet = outlet or self.env['pos.config']
        prop = self.property_id
        day = prop.business_date
        now = prop._tk_local_now()
        hour = now.hour + now.minute / 60.0
        guests = {}
        for line in self.line_ids.filtered(lambda line: line.date_from <= day <= line.date_to):
            package = line.rate_plan_id._tk_package()
            if package:
                adults, children = guests.get(package, (0, 0))
                guests[package] = (adults + line.adults, children + line.children)
        if not guests:
            return []
        used = {}
        for redemption in self.tk_redemption_ids.filtered(lambda r: r.date == day and r.entitlement_id):
            quantity, amount = used.get(redemption.entitlement_id, (0.0, 0.0))
            used[redemption.entitlement_id] = (quantity + redemption.quantity, amount + redemption.amount)
        allowance = []
        for package, (adults, children) in guests.items():
            for entitlement in package.entitlement_ids:
                if entitlement.outlet_ids and outlet not in entitlement.outlet_ids:
                    continue
                count = adults if entitlement.adults_only else adults + children
                used_quantity, used_amount = used.get(entitlement, (0.0, 0.0))
                allowance.append([
                    entitlement,
                    entitlement.quantity * count - used_quantity if entitlement.quantity else None,
                    entitlement.max_amount * count - used_amount if entitlement.max_amount else None,
                    hour,
                ])
        return allowance

    def _tk_allocate(self, items, outlet=False):
        """[(item index, entitlement, quantity)]: the items the allowance covers, first entitlement first."""
        self.ensure_one()
        allowance = self._tk_allowance(outlet)
        allocation = []
        for index, item in enumerate(items):
            left = item['quantity']
            for entry in allowance:
                entitlement, items_left, value_left, hour = entry
                if left <= 0:
                    break
                if not entitlement._tk_covers(item['product'], outlet, hour):
                    continue
                cover = left
                if items_left is not None:
                    cover = min(cover, math.floor(items_left + 1e-9))
                if value_left is not None and item['price_unit'] > 0:
                    cover = min(cover, math.floor(value_left / item['price_unit'] + 1e-9))
                if cover <= 0:
                    continue
                if items_left is not None:
                    entry[1] -= cover
                if value_left is not None:
                    entry[2] -= cover * item['price_unit']
                allocation.append((index, entitlement, cover))
                left -= cover
        return allocation

    def _tk_cover(self, items, outlet=False):
        covered = super()._tk_cover(items, outlet=outlet)
        if len(self) == 1:
            for index, _entitlement, quantity in self._tk_allocate(items, outlet):
                covered[index] += quantity
        return covered

    def _tk_consume(self, items, origin, outlet=False):
        super()._tk_consume(items, origin, outlet=outlet)
        self.ensure_one()
        Redemption = self.env['tk.resort.redemption'].sudo()
        day = self.property_id.business_date
        allocated = {}
        vals_list = []
        for index, entitlement, quantity in self._tk_allocate(items, outlet):
            allocated[index] = allocated.get(index, 0.0) + quantity
            vals_list.append(self._tk_redemption_vals(items[index], quantity, entitlement, day, origin, outlet))
        for index, item in enumerate(items):
            beyond = item['quantity'] - allocated.get(index, 0.0)
            if beyond > 1e-9:
                vals = self._tk_redemption_vals(item, beyond, self.env['tk.resort.entitlement'], day, origin, outlet)
                vals['over_allowance'] = True
                vals['package_id'] = self.tk_package_ids[:1].id
                vals_list.append(vals)
        return Redemption.create(vals_list) if vals_list else Redemption

    def _tk_redemption_vals(self, item, quantity, entitlement, day, origin, outlet):
        return {
            'reservation_id': self.id, 'entitlement_id': entitlement.id, 'package_id': entitlement.package_id.id,
            'date': day, 'product_id': item['product'].id, 'quantity': quantity, 'price_unit': item['price_unit'],
            'origin': origin, 'outlet_id': outlet.id if outlet else False,
        }

    # ------------------------------------------------------------------ wristbands

    def _tk_pass_qr(self, size=240):
        """The guest pass as a QR code image (data URI), for wristbands and cards."""
        self.ensure_one()
        self._tk_ensure_pass()
        png = self.env['ir.actions.report'].barcode('QR', self.tk_pass_token, width=size, height=size)
        return 'data:image/png;base64,' + base64.b64encode(png).decode()

    def _tk_wristbands(self):
        """One wristband per guest: [{'name', 'unit', 'adult', 'number', 'count'}]. Bands carry the names of the
        registration cards (the main guest first); the others are numbered, so no two bands read the same."""
        self.ensure_one()
        bands = []
        for line in self.line_ids:
            unit = line.unit_id.name or line.unit_type_id.name
            bands += [{'unit': unit, 'adult': True} for _i in range(line.adults)]
            bands += [{'unit': unit, 'adult': False} for _i in range(line.children)]
        registered = self.registration_ids.partner_id
        names = (self.partner_id | registered).mapped('name') if bands else []
        for number, band in enumerate(bands, start=1):
            band.update(number=number, count=len(bands), name=names[number - 1] if number <= len(names) else False)
        return bands

    def action_print_wristbands(self):
        self._tk_ensure_pass()
        return self.env.ref('tk_resort.action_report_tk_resort_wristbands').report_action(self)
