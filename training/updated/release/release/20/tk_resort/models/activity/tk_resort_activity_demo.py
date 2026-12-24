# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
from datetime import datetime, time, timedelta

import pytz

from odoo import api, models
from odoo.tools.misc import file_open


class TkResortActivityDemo(models.Model):
    _inherit = 'tk.resort.activity'

    @api.model
    def _tk_demo_activities(self):
        """Demo data for Azure Lagoon: two guides, masks and kayaks, three activities with sessions over the next
        three days, guests in house booked on some."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not prop:
            return
        Employee = self.env['hr.employee']
        kai, lena = Employee.create([{'name': 'Kai Nakamura', 'job_title': self.env._("Dive Guide")},
                                     {'name': 'Lena Ortiz', 'job_title': self.env._("Activities Host")}])
        Equipment = self.env['tk.resort.equipment']
        masks = Equipment.create({'name': self.env._("Snorkel Mask"), 'property_id': prop.id, 'quantity': 12})
        kayaks = Equipment.create({'name': self.env._("Kayak"), 'property_id': prop.id, 'quantity': 6})
        Product = self.env['product.product']

        def product(name, price):
            return Product.create({'name': name, 'type': 'service', 'list_price': price, 'sale_ok': True})

        snorkel, kayak, cooking = self.create([
            {'name': self.env._("Snorkelling at the House Reef"), 'property_id': prop.id,
             'categ_id': self.env.ref('tk_resort.activity_category_water').id, 'duration': 2, 'capacity': 10,
             'outdoor': True, 'product_id': product(self.env._("Snorkelling Trip"), 45).id, 'child_price': 25,
             'min_age': 8, 'meeting_point': self.env._("Dive centre jetty"), 'waiver_required': True,
             'waiver_text': self.env._("<p>I can swim, I have no heart or lung condition, and I follow the guide.</p>"),
             'equipment_ids': [(0, 0, {'equipment_id': masks.id, 'quantity': 1})]},
            {'name': self.env._("Sunset Kayak Tour"), 'property_id': prop.id,
             'categ_id': self.env.ref('tk_resort.activity_category_excursion').id, 'duration': 1.5, 'capacity': 6,
             'outdoor': True, 'product_id': product(self.env._("Kayak Tour"), 60).id,
             'meeting_point': self.env._("Beach club"),
             'equipment_ids': [(0, 0, {'equipment_id': kayaks.id, 'quantity': 1})]},
            {'name': self.env._("Maldivian Cooking Class"), 'property_id': prop.id,
             'categ_id': self.env.ref('tk_resort.activity_category_class').id, 'duration': 2, 'capacity': 8,
             'product_id': product(self.env._("Cooking Class"), 55).id,
             'meeting_point': self.env._("Lagoon restaurant")},
        ])
        # their pictures in the guest app (static/img/demo; where each comes from is in CREDITS.md there)
        for activity, name in ((snorkel, 'azl_snorkel'), (kayak, 'azl_kayak'), (cooking, 'azl_cooking')):
            with file_open(f'tk_resort/static/img/demo/{name}.jpg', 'rb') as image:
                activity.image_1920 = base64.b64encode(image.read()).decode()
        tz = pytz.timezone(prop.tz or 'UTC')
        Session = self.env['tk.resort.activity.session']

        def at(days, hour):
            local = tz.localize(datetime.combine(prop.business_date + timedelta(days=days), time()) + timedelta(hours=hour))
            return local.astimezone(pytz.utc).replace(tzinfo=None)

        sessions = Session.create(
            [{'activity_id': snorkel.id, 'start': at(day, 9.5), 'guide_ids': [(6, 0, kai.ids)]} for day in range(3)]
            + [{'activity_id': kayak.id, 'start': at(day, 17), 'guide_ids': [(6, 0, lena.ids)]} for day in range(3)]
            + [{'activity_id': cooking.id, 'start': at(1, 11), 'guide_ids': [(6, 0, lena.ids)]}])
        stays = self.env['tk.resort.reservation'].search([('state', '=', 'checked_in'), ('property_id', '=', prop.id)],
                                                          limit=4)
        Booking = self.env['tk.resort.activity.booking']
        for session, stay in zip(sessions.filtered(lambda s: s.activity_id == snorkel)[:2] | sessions.filtered(
                lambda s: s.activity_id == kayak)[:2], stays):
            Booking.create({'session_id': session.id, 'reservation_id': stay.id, 'partner_id': stay.partner_id.id,
                            'adults': min(stay.adults, 2)})
