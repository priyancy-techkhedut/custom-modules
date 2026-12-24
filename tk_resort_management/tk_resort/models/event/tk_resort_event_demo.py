# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime, time, timedelta

import pytz

from odoo import api, models


class TkResortEventDemo(models.Model):
    _inherit = 'tk.resort.event'

    @api.model
    def _tk_demo_events(self):
        """Demo data for Azure Lagoon: two venues, a confirmed conference with its banquet event order, a wedding
        still at the quotation."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not prop:
            return
        Product = self.env['product.product']

        def product(name, price):
            return Product.create({'name': name, 'type': 'service', 'list_price': price, 'sale_ok': True})

        ballroom, terrace = self.env['tk.resort.venue'].create([
            {'name': self.env._("Coral Ballroom"), 'property_id': prop.id, 'area': 420,
             'product_id': product(self.env._("Coral Ballroom Rental"), 2500).id,
             'layout_ids': [(0, 0, {'layout_id': self.env.ref('tk_resort.event_layout_banquet').id, 'capacity': 160}),
                            (0, 0, {'layout_id': self.env.ref('tk_resort.event_layout_theatre').id, 'capacity': 240}),
                            (0, 0, {'layout_id': self.env.ref('tk_resort.event_layout_classroom').id, 'capacity': 120})]},
            {'name': self.env._("Sunset Terrace"), 'property_id': prop.id, 'area': 300,
             'product_id': product(self.env._("Sunset Terrace Rental"), 1800).id,
             'layout_ids': [(0, 0, {'layout_id': self.env.ref('tk_resort.event_layout_cocktail').id, 'capacity': 180}),
                            (0, 0, {'layout_id': self.env.ref('tk_resort.event_layout_banquet').id, 'capacity': 100})]},
        ])
        tz = pytz.timezone(prop.tz or 'UTC')

        def at(days, hour):
            local = tz.localize(datetime.combine(prop.business_date + timedelta(days=days), time()) + timedelta(hours=hour))
            return local.astimezone(pytz.utc).replace(tzinfo=None)

        Partner = self.env['res.partner']
        pharma = Partner.create({'name': 'Atoll Pharma Ltd', 'is_company': True, 'email': 'events@atollpharma.example'})
        couple = Partner.create({'name': 'Sofia Mendes', 'email': 'sofia.mendes@example.com'})
        coffee, lunch, dinner, wine, av = (product(self.env._("Coffee Break"), 12), product(self.env._("Buffet Lunch"), 38),
                                           product(self.env._("Gala Dinner Menu"), 65),
                                           product(self.env._("Wine Package"), 25), product(self.env._("AV Package"), 450))
        summit = self.create({
            'name': self.env._("Atoll Pharma Sales Summit"), 'partner_id': pharma.id, 'property_id': prop.id,
            'venue_id': ballroom.id, 'layout_id': self.env.ref('tk_resort.event_layout_classroom').id,
            'start': at(7, 8.5), 'end': at(7, 22), 'attendees': 110,
            'setup_notes': self.env._("Classroom for 110, stage with lectern, registration desk at the entrance."),
            'kitchen_notes': self.env._("9 vegetarian, 3 gluten-free, 1 nut allergy."),
            'av_notes': self.env._("Two projectors, four wireless microphones, live stream to the head office."),
            'line_ids': [
                (0, 0, {'department': 'setup', 'name': self.env._("Classroom set, stage and lectern"), 'time': 7.5}),
                (0, 0, {'department': 'av', 'product_id': av.id, 'name': self.env._("AV package"), 'quantity': 1,
                        'price_unit': 450, 'time': 8.0}),
                (0, 0, {'department': 'food', 'product_id': coffee.id, 'name': self.env._("Morning coffee break"),
                        'per_guest': True, 'price_unit': 12, 'time': 10.5}),
                (0, 0, {'department': 'food', 'product_id': lunch.id, 'name': self.env._("Buffet lunch on the terrace"),
                        'per_guest': True, 'price_unit': 38, 'time': 12.5}),
                (0, 0, {'department': 'food', 'product_id': dinner.id, 'name': self.env._("Gala dinner"),
                        'per_guest': True, 'price_unit': 65, 'time': 19.5, 'note': self.env._("Plated, three courses")}),
                (0, 0, {'department': 'beverage', 'product_id': wine.id, 'name': self.env._("Wine package"),
                        'per_guest': True, 'price_unit': 25, 'time': 19.5}),
            ]})
        summit.action_add_venue_rental()
        summit.action_confirm()
        wedding = self.create({
            'name': self.env._("Mendes Wedding Reception"), 'partner_id': couple.id, 'property_id': prop.id,
            'venue_id': terrace.id, 'layout_id': self.env.ref('tk_resort.event_layout_banquet').id,
            'start': at(21, 17), 'end': at(21, 23.5), 'attendees': 90,
            'line_ids': [(0, 0, {'department': 'food', 'product_id': dinner.id, 'name': self.env._("Wedding dinner"),
                                 'per_guest': True, 'price_unit': 65, 'time': 19.0})]})
        wedding.action_add_venue_rental()
