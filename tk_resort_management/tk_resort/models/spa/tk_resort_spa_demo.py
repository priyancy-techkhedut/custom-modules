# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import api, models


class TkResortSpaDemo(models.Model):
    _inherit = 'tk.resort.spa.treatment'

    @api.model
    def _tk_demo_spa(self):
        """Demo data for Azure Lagoon: two therapists, a single and a couples' room, three treatments, today's
        first bookings for guests in house."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not prop:
            return
        Employee = self.env['hr.employee']
        # they work whenever the spa is open (20.0: a flexible calendar; 19 had none)
        flexible = self.env['resource.calendar'].create({'name': self.env._("Spa: Flexible Hours"), 'calendar_type': 'undefined'})
        ana, ben = Employee.create([
            {'name': 'Ana Silva', 'job_title': self.env._("Spa Therapist"), 'tk_therapist_gender': 'female',
             'resource_calendar_id': flexible.id},
            {'name': 'Ben Okoye', 'job_title': self.env._("Spa Therapist"), 'tk_therapist_gender': 'male',
             'resource_calendar_id': flexible.id}])
        Room = self.env['tk.resort.spa.room']
        Room.create({'name': self.env._("Lotus"), 'property_id': prop.id, 'capacity': 1})
        orchid = Room.create({'name': self.env._("Orchid (couples)"), 'property_id': prop.id, 'capacity': 2})
        Product = self.env['product.product']

        def product(name, price):
            return Product.create({'name': name, 'type': 'service', 'list_price': price, 'sale_ok': True})

        massage, _couples, _facial = self.create([
            {'name': self.env._("Balinese Massage"), 'property_id': prop.id, 'duration': 60, 'buffer': 15,
             'product_id': product(self.env._("Balinese Massage"), 95).id,
             'therapist_ids': [(6, 0, (ana | ben).ids)]},
            {'name': self.env._("Couples' Retreat"), 'property_id': prop.id, 'duration': 90, 'buffer': 15, 'persons': 2,
             'product_id': product(self.env._("Couples' Retreat"), 90).id, 'therapist_ids': [(6, 0, ana.ids)],
             'room_ids': [(6, 0, orchid.ids)]},
            {'name': self.env._("Coconut Facial"), 'property_id': prop.id, 'duration': 45, 'buffer': 10,
             'product_id': product(self.env._("Coconut Facial"), 70).id, 'therapist_ids': [(6, 0, ana.ids)]},
        ])
        stays = self.env['tk.resort.reservation'].search([('state', '=', 'checked_in'), ('property_id', '=', prop.id)],
                                                          limit=3)
        Booking = self.env['tk.resort.spa.booking']
        slots = Booking._tk_free_slots(massage, prop.business_date + timedelta(days=1))
        for (start, therapist, room), stay in zip(slots[::4], stays):
            Booking.create({'treatment_id': massage.id, 'reservation_id': stay.id, 'partner_id': stay.partner_id.id,
                            'start': start, 'therapist_id': therapist.id, 'room_id': room.id})
        if stays:
            stays[0].partner_id.write({'tk_spa_pressure': 'firm', 'tk_spa_therapist_gender': 'female'})
