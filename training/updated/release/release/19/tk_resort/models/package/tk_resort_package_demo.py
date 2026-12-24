# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, models


class TkResortPackageDemo(models.Model):
    _inherit = 'tk.resort.package'

    @api.model
    def _tk_demo_packages(self):
        """Demo data for Azure Lagoon: board products, Bed and Breakfast / Half Board / All Inclusive packages on
        rate plans, two all-inclusive and one half-board stay in house today."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        bar = self.env.ref('tk_resort.rate_plan_azl_bar', raise_if_not_found=False)
        half_board = self.env.ref('tk_resort.rate_plan_azl_hb', raise_if_not_found=False)
        if not (prop and bar and half_board):
            return
        Category = self.env['product.category']
        board = Category.create({'name': self.env._("Board")})
        drinks = Category.create({'name': self.env._("Bar Drinks")})
        cocktails = Category.create({'name': self.env._("Cocktails"), 'parent_id': drinks.id})
        snacks = Category.create({'name': self.env._("Pool Snacks")})
        Product = self.env['product.product']

        def service(name, categ, price=0.0):
            return Product.create({'name': name, 'type': 'service', 'categ_id': categ.id, 'list_price': price,
                                   'sale_ok': True, 'purchase_ok': False})

        breakfast = service(self.env._("Breakfast"), board, 25)
        dinner = service(self.env._("Dinner"), board, 45)
        all_in = service(self.env._("All-Inclusive Food and Drinks"), board, 110)
        packages = self.create([
            {'name': self.env._("Bed and Breakfast"), 'code': 'BB', 'meal_plan_id': self.env.ref('tk_resort.meal_plan_bb').id,
             'component_ids': [(0, 0, {'name': self.env._("Breakfast"), 'product_id': breakfast.id,
                                       'basis': 'person_night', 'amount': 25, 'child_amount': 12})]},
            {'name': self.env._("Half Board"), 'code': 'HB', 'meal_plan_id': self.env.ref('tk_resort.meal_plan_hb').id,
             'component_ids': [
                 (0, 0, {'name': self.env._("Breakfast"), 'product_id': breakfast.id, 'basis': 'person_night',
                         'amount': 25, 'child_amount': 12}),
                 (0, 0, {'name': self.env._("Dinner"), 'product_id': dinner.id, 'basis': 'person_night',
                         'amount': 45, 'child_amount': 22})]},
            {'name': self.env._("All Inclusive"), 'code': 'AI', 'meal_plan_id': self.env.ref('tk_resort.meal_plan_ai').id,
             'description': self.env._("All meals at the lagoon restaurant, drinks and snacks at the pool bar."),
             'component_ids': [(0, 0, {'name': self.env._("All-inclusive food and drinks"), 'product_id': all_in.id,
                                       'basis': 'person_night', 'amount': 110, 'child_amount': 55,
                                       'included': False})],
             'entitlement_ids': [
                 (0, 0, {'name': self.env._("Drinks at the bars"), 'categ_ids': [(6, 0, drinks.ids)],
                         'hour_from': 10, 'hour_to': 24}),
                 (0, 0, {'name': self.env._("Cocktails"), 'categ_ids': [(6, 0, cocktails.ids)], 'max_amount': 40,
                         'adults_only': True, 'sequence': 5}),
                 (0, 0, {'name': self.env._("Pool snacks"), 'categ_ids': [(6, 0, snacks.ids)], 'quantity': 2})]},
        ])
        bed_breakfast, half, all_inclusive = packages
        half_board.package_id = half
        Plan = self.env['tk.resort.rate.plan']
        _bed_breakfast_plan, all_inclusive_plan = Plan.create([
            {'name': self.env._("Bed and Breakfast"), 'code': 'BB', 'property_id': prop.id, 'plan_type': 'derived',
             'parent_id': bar.id, 'adjustment_type': 'amount', 'adjustment_value': 50, 'sequence': 3,
             'package_id': bed_breakfast.id, 'cancel_policy_id': bar.cancel_policy_id.id},
            {'name': self.env._("All Inclusive"), 'code': 'AI', 'property_id': prop.id, 'plan_type': 'derived',
             'parent_id': bar.id, 'adjustment_type': 'amount', 'adjustment_value': 0, 'sequence': 5,
             'package_id': all_inclusive.id, 'cancel_policy_id': bar.cancel_policy_id.id},
        ])
        # half-board arrivals still to come take the board out of the room price
        upcoming = self.env['tk.resort.reservation'].search([
            ('state', 'in', ('hold', 'confirmed')), ('date_from', '>', prop.business_date),
            ('line_ids.rate_plan_id', '=', half_board.id)])
        upcoming.line_ids.filtered(lambda line: line.rate_plan_id == half_board)._tk_reprice()
        self._tk_demo_board_guests(prop, all_inclusive_plan, half_board)

    @api.model
    def _tk_demo_board_guests(self, prop, all_inclusive, half_board):
        """Two all-inclusive families and a half-board couple in house today, wristbands issued."""
        Availability = self.env['tk.resort.availability']
        Reservation = self.env['tk.resort.reservation']
        day = prop.business_date
        guests = [
            (self.env._("Amelia Novak"), all_inclusive, 'tk_resort.type_azl_ocean', 2, 1, 4),
            (self.env._("Rahul Mehta"), all_inclusive, 'tk_resort.type_azl_garden', 2, 0, 3),
            (self.env._("Chloé Laurent"), half_board, 'tk_resort.type_azl_garden', 2, 0, 2),
        ]
        for name, plan, type_xmlid, adults, children, nights in guests:
            unit_type = self.env.ref(type_xmlid)
            free = Availability._tk_free_units(unit_type, day, day + timedelta(days=nights))
            if not free or not plan:
                continue
            partner = self.env['res.partner'].create({'name': name, 'tk_is_guest': True,
                                                      'email': f"{name.split()[0].lower()}@example.com"})
            stay = Reservation.create({
                'property_id': prop.id, 'partner_id': partner.id, 'rate_plan_id': plan.id,
                'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': free[0].id, 'rate_plan_id': plan.id,
                                     'date_from': day, 'date_to': day + timedelta(days=nights), 'adults': adults,
                                     'children': children})]})
            stay.action_confirm()
            stay.action_check_in()
