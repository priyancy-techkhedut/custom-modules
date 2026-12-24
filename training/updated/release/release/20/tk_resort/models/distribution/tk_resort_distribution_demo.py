# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
from datetime import timedelta

from odoo import api, models
from odoo.tools import file_open


class TkResortChannel(models.Model):
    _inherit = 'tk.resort.channel'

    @api.model
    def _tk_demo_distribution(self):
        """Demo data: both resorts on the booking site; Airbnb calendars for two overwater bungalows of Azure
        Lagoon, one bringing a booking and one an overbooking to resolve; a channel manager on the API; Blue
        Horizon Travel as a travel agent with commissions to bill."""
        azl = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not azl:
            return
        crl = self.env.ref('tk_resort.property_crl', raise_if_not_found=False)
        terms = self.env._("A deposit secures the booking. Free cancellation until the date shown with your offer; "
                           "after it, the first night is charged. Check-in from 14:00, check-out until 11:00.")
        (azl | (crl or azl)).write({'tk_web_published': True, 'tk_web_terms': f"<p>{terms}</p>"})
        for xmlid in ('rate_plan_azl_bar', 'rate_plan_azl_nr', 'rate_plan_crl_bar'):
            plan = self.env.ref(f'tk_resort.{xmlid}', raise_if_not_found=False)
            if plan:
                plan.tk_web_published = True
        self._tk_demo_photos()
        self._tk_demo_calendars(azl)
        self.create({'name': self.env._("Channel Manager (demo)"), 'kind': 'api', 'commission': 18,
                     'property_ids': [(6, 0, azl.ids)], 'sequence': 50})
        self._tk_demo_agent(azl)

    @api.model
    def _tk_demo_photos(self):
        """The pictures of the booking site: the first is the cover, the others the gallery (static/img/demo; where
        each comes from is in CREDITS.md there)."""
        galleries = {
            'property_azl': ('azl_islet', 'azl_lagoon', 'azl_beach', 'azl_sunset'),
            'type_azl_garden': ('azl_garden_room', 'azl_garden_view', 'azl_palms'),
            'type_azl_ocean': ('azl_ocean_room', 'azl_ocean_lounge', 'azl_beach'),
            'type_azl_villa': ('azl_villa', 'azl_plunge_pool', 'azl_bathroom'),
            'type_azl_villa_key': ('azl_plunge_pool', 'azl_villa', 'azl_bathroom'),
            'type_azl_overwater': ('azl_lagoon', 'azl_sunset', 'azl_ocean_lounge'),
            'type_azl_cabana': ('azl_cabana', 'azl_parasols'),
            'property_crl': ('crl_cabin_meadow', 'crl_lake', 'crl_dusk_lake', 'crl_cottage'),
            'type_crl_lodge': ('crl_lodge', 'crl_lodge_room', 'crl_lake'),
            'type_crl_cottage': ('crl_cottage', 'crl_creek', 'crl_dusk_lake'),
            'type_crl_tent': ('crl_tent', 'crl_forest', 'crl_creek'),
        }
        for xmlid, names in galleries.items():
            record = self.env.ref(f'tk_resort.{xmlid}', raise_if_not_found=False)
            if not record:
                continue
            images = []
            for name in names:
                with file_open(f'tk_resort/static/img/demo/{name}.jpg', 'rb') as image:
                    images.append(base64.b64encode(image.read()).decode())
            record.image_1920 = images[0]
            parent = 'property_id' if record._name == 'tk.resort.property' else 'unit_type_id'
            self.env['tk.resort.photo'].create([{parent: record.id, 'image_1920': image} for image in images[1:]])

    @api.model
    def _tk_demo_calendars(self, prop):
        airbnb = self.env.ref('tk_resort.channel_airbnb')
        plan = self.env.ref('tk_resort.rate_plan_azl_bar')
        Feed = self.env['tk.resort.ical.feed']
        owb_5 = self.env.ref('tk_resort.unit_azl_owb_5')
        owb_6 = self.env.ref('tk_resort.unit_azl_owb_6')
        feed_5, feed_6 = Feed.create([{'channel_id': airbnb.id, 'unit_id': unit.id, 'rate_plan_id': plan.id}
                                      for unit in (owb_5, owb_6)])
        day = prop.business_date
        Availability = self.env['tk.resort.availability']

        Pricing = self.env['tk.resort.pricing']

        def free_from(unit, nights, first):
            """The first arrival from `first` days on when the unit is free and sellable for `nights`."""
            for offset in range(first, 90):
                start, end = day + timedelta(days=offset), day + timedelta(days=offset + nights)
                if unit in Availability._tk_free_units(unit.unit_type_id, start, end) and not Pricing._tk_quote(
                        plan, unit.unit_type_id, start, end, 2, 0)['reasons']:
                    return start
            return None

        start = free_from(owb_6, 3, 8)
        if start:
            feed_6._tk_apply([{'uid': 'demo-hm1@airbnb.com', 'start': start, 'end': start + timedelta(days=3),
                               'summary': 'Reserved', 'status': 'CONFIRMED'}])
        # Airbnb sells OWB-5 on nights a guest booked direct: the conflict to resolve
        taken = self.env['tk.resort.reservation.line'].search(
            [('unit_id', '=', owb_5.id), ('state', '=', 'confirmed'), ('date_from', '>', day)], limit=1)
        start = not taken and free_from(owb_5, 2, 12)
        if start:
            guest = self.env['res.partner'].search([('tk_is_guest', '=', True)], order='id', limit=1)
            direct = self.env['tk.resort.reservation'].create({
                'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
                'line_ids': [(0, 0, {'unit_type_id': owb_5.unit_type_id.id, 'unit_id': owb_5.id, 'rate_plan_id': plan.id,
                                     'date_from': start, 'date_to': start + timedelta(days=2), 'adults': 2})]})
            direct.with_context(tk_resort_no_confirmation=True).action_confirm()
            taken = direct.line_ids
        if taken:
            feed_5._tk_apply([{'uid': 'demo-hm2@airbnb.com', 'start': taken.date_from, 'end': taken.date_to,
                               'summary': 'Reserved', 'status': 'CONFIRMED'}])

    @api.model
    def _tk_demo_agent(self, prop):
        agent = self.env.ref('tk_resort.partner_agent_blue_horizon', raise_if_not_found=False)
        if not agent:
            return
        agent.write({'tk_is_agent': True, 'tk_commission': 10})
        Reservation = self.env['tk.resort.reservation']
        stays = Reservation.search([('property_id', '=', prop.id), ('state', '=', 'checked_out')], order='id', limit=3)
        stays |= Reservation.search([('property_id', '=', prop.id), ('state', '=', 'confirmed')], order='id', limit=2)
        stays.write({'agent_id': agent.id})
