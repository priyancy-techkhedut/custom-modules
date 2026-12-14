# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Orders of guests in house: what their package covers is given at no charge (and recorded), the rest may be
charged to the room. The till keeps the stay as a plain id (the POS does not load reservations); the server
checks everything again when the order is paid."""
from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class PosOrder(models.Model):
    _inherit = 'pos.order'

    tk_stay_ref = fields.Integer(string='Stay', copy=False, help="Reservation chosen at the till (its id).")
    tk_stay_label = fields.Char(string='Room', copy=False)
    tk_reservation_id = fields.Many2one('tk.resort.reservation', string='Reservation', readonly=True, copy=False,
                                        index='btree_not_null')
    tk_charged = fields.Boolean(readonly=True, copy=False, help="Covered items recorded and the charge posted.")
    tk_business_date = fields.Date(string='Business Date', readonly=True, copy=False)

    # ------------------------------------------------------------------ calls from the till

    @api.model
    def _tk_check_pos_user(self):
        if not self.env.user.has_group('point_of_sale.group_pos_user'):
            raise AccessError(self.env._("Only point of sale users find guests in house."))

    @api.model
    def tk_resort_find_stays(self, config_id, query):
        """Stays in house matching a wristband, a unit or a guest name, for the till."""
        self._tk_check_pos_user()
        config = self.env['pos.config'].browse(config_id)
        config.check_access('read')
        stays = self.env['tk.resort.reservation'].sudo()._tk_find_stays(query, properties=config._tk_properties())
        return [{'id': stay.id, 'label': stay._tk_summary()} for stay in stays]

    @api.model
    def tk_resort_cover(self, config_id, stay_id, lines):
        """Covered quantity of each line ({'product_id', 'quantity', 'price_unit'}) for this stay, now."""
        self._tk_check_pos_user()
        config = self.env['pos.config'].browse(config_id)
        config.check_access('read')
        stay = self.env['tk.resort.reservation'].sudo().browse(stay_id).exists()
        if not stay or not lines:
            return [0.0 for _line in lines]
        Product = self.env['product.product'].sudo()
        items = [{'product': Product.browse(line['product_id']), 'quantity': line['quantity'],
                  'price_unit': line['price_unit']} for line in lines]
        return stay._tk_cover(items, outlet=config)

    # ------------------------------------------------------------------ when paid

    def _process_saved_order(self, draft):
        order_id = super()._process_saved_order(draft)
        if not draft and self.state in ('paid', 'done') and self.tk_stay_ref and not self.tk_charged:
            self._tk_charge_to_stay()
        return order_id

    def _tk_charge_to_stay(self):
        """Record what the package covered, post the rest paid by Charge to Room to the guest's folio."""
        self.ensure_one()
        stay = self.env['tk.resort.reservation'].sudo().browse(self.tk_stay_ref).exists()
        if not stay or stay.state != 'checked_in':
            raise UserError(self.env._("%(stay)s is not in house any more: settle %(order)s another way.",
                                       stay=self.tk_stay_label or self.env._("This guest"), order=self.name))
        currency = self.currency_id
        covered = self.lines.filtered(lambda line: line.tk_covered > 0)
        if covered:
            stay._tk_consume([{'product': line.product_id, 'quantity': min(line.tk_covered, line.qty),
                               'price_unit': line.price_unit} for line in covered],
                             origin=self.name, outlet=self.config_id)
        outlet = self.config_id
        # what the package gave is on the folio too, at no charge: the guest sees everything they had (booked like
        # the outlet's other charges: no taxes again)
        room_method = outlet.payment_method_ids.filtered('tk_charge_to_room')[:1]
        package = ', '.join(stay.tk_package_ids.mapped('name'))
        for line in covered:
            stay._tk_post('outlet', line.product_id, self.env._(
                "%(quantity)s × %(product)s (included: %(package)s)", quantity=f"{min(line.tk_covered, line.qty):g}",
                product=line.full_product_name, package=package), 0.0,
                account=room_method._tk_room_charge_account() if room_method else False, outlet=outlet,
                origin=self.name)
        room_payments = self.payment_ids.filtered(lambda payment: payment.payment_method_id.tk_charge_to_room)
        amount = sum(room_payments.mapped('amount'))
        if room_payments and not currency.is_zero(amount):
            account = room_payments.payment_method_id[:1]._tk_room_charge_account()
            if not currency.compare_amounts(amount, self.amount_total):
                # the whole order on the room: the guest sees each item (the paid part of a partly covered one)
                for line in self.lines.filtered(lambda line: not currency.is_zero(line.price_subtotal_incl)):
                    paid = line.qty - min(line.tk_covered, line.qty)
                    stay._tk_post('outlet', line.product_id, f"{paid:g} × {line.full_product_name}",
                                  line.price_subtotal_incl, account=account, outlet=outlet, origin=self.name)
            else:
                stay._tk_post('outlet', self._tk_outlet_product(), self.env._("%(outlet)s, order %(order)s",
                              outlet=outlet.name, order=self.name), amount, account=account, outlet=outlet,
                              origin=self.name)
        self.write({'tk_reservation_id': stay.id, 'tk_charged': True,
                    'tk_business_date': stay.property_id.business_date})

    def _tk_outlet_product(self):
        company = self.company_id
        Product = self.env['product.product'].sudo()
        product = Product.search([('default_code', '=', 'TK-RESORT-OUTLET'), ('company_id', 'in', (company.id, False))],
                                 limit=1)
        return product or Product.create({
            'name': self.env._("Outlet Charge"), 'default_code': 'TK-RESORT-OUTLET', 'type': 'service',
            'sale_ok': True, 'purchase_ok': False, 'available_in_pos': False, 'company_id': company.id,
        })


class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'

    tk_covered = fields.Float(string='Covered by Package', digits='Product Unit', copy=False,
                              help="Quantity given under the guest's package (at no charge).")

    @api.model
    def _load_pos_data_fields(self, config):
        return super()._load_pos_data_fields(config) + ['tk_covered']


class TkResortReservation(models.Model):
    _inherit = 'tk.resort.reservation'

    tk_pos_order_ids = fields.One2many('pos.order', 'tk_reservation_id', string='Outlet Orders')

    def action_tk_pos_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window', 'name': self.env._("Outlet Orders"), 'res_model': 'pos.order',
            'view_mode': 'list,form', 'domain': [('tk_reservation_id', '=', self.id)],
        }
