# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io
from datetime import timedelta

from PIL import Image, ImageDraw

from odoo import api, fields, models

from .tk_resort_map_art import H, W, beach_plan, forest_plan


def _jpeg(image):
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=90, optimize=True)
    return base64.b64encode(buffer.getvalue()).decode()


class TkResortMap(models.Model):
    _inherit = 'tk.resort.map'

    @api.model
    def _tk_demo_layout(self, units):
        """Where each kind of unit stands on Azure Lagoon's plan: {unit: (x, y, w, h)} in pixels."""
        by_type = {}
        for unit in units:
            by_type.setdefault(unit.unit_type_id.code, []).append(unit)
        places = {}
        for i, unit in enumerate(by_type.get('GR', [])):            # garden rooms: two blocks of six
            col, row = i % 6, i // 6
            places[unit] = (120 + col * 95, 250 + row * 120, 80, 90)
        for i, unit in enumerate(by_type.get('OR', [])):            # ocean rooms: a row behind the beach
            places[unit] = (100 + i * 82, 560, 70, 70)
        for i, unit in enumerate(by_type.get('BV', [])):            # beach villas: on the sand, to the east
            places[unit] = (980 + i * 150, 520, 120, 110)
        for i, unit in enumerate(by_type.get('CAB', [])):           # cabanas: on the beach
            places[unit] = (180 + i * 160, 700, 60, 45)
        for i, unit in enumerate(by_type.get('OWB', [])):           # overwater bungalows: along the jetty
            side = -1 if i % 2 == 0 else 1
            places[unit] = (1240 + side * 85, 140 + (i // 2) * 120, 70, 70)
        return places

    @api.model
    def _tk_demo_plan(self, places):
        """Azure Lagoon's site plan, drawn from above (tk_resort_map_art): garden, beach, ocean, lagoon, jetty."""
        return _jpeg(beach_plan(places))

    @api.model
    def _tk_demo_forest_layout(self, units):
        """Where each kind of unit stands on Cedar Ridge's plan: the lodge's two floors, cottages by the creek,
        tents in the forest. {unit: (x, y, w, h)} in pixels."""
        by_type = {}
        for unit in units:
            by_type.setdefault(unit.unit_type_id.code, []).append(unit)
        places = {}
        for i, unit in enumerate(by_type.get('LR', [])):            # lodge rooms: two floors of four
            col, row = i % 4, i // 4
            places[unit] = (560 + col * 110, 330 + row * 110, 95, 90)
        for i, unit in enumerate(by_type.get('FC', [])):            # family cottages: along the creek
            places[unit] = (180 + i * 150, 720, 120, 100)
        for i, unit in enumerate(by_type.get('ST', [])):            # safari tents: a clearing to the east
            col, row = i % 4, i // 4
            places[unit] = (1120 + col * 110, 220 + row * 150, 80, 80)
        return places

    @api.model
    def _tk_demo_forest_plan(self, places):
        """Cedar Ridge's site plan, drawn from above: the forest, the lodge, the camp, the creek."""
        return _jpeg(forest_plan(places))

    @api.model
    def _tk_demo_second_map(self):
        """Cedar Ridge's map: a second plan for the map switcher."""
        prop = self.env.ref('tk_resort.property_crl', raise_if_not_found=False)
        if not prop or self.search_count([('property_id', '=', prop.id)]):
            return
        units = self.env['tk.resort.unit'].search([('property_id', '=', prop.id), ('parent_id', '=', False)])
        places = self._tk_demo_forest_layout(units)
        site_map = self.create({'name': self.env._("Cedar Ridge"), 'property_id': prop.id,
                                'image': self._tk_demo_forest_plan(places)})
        site_map.tk_save_shapes([{'unit_id': unit.id, 'points': [
            [round(x / W, 4), round(y / H, 4)], [round((x + w) / W, 4), round(y / H, 4)],
            [round((x + w) / W, 4), round((y + h) / H, 4)], [round(x / W, 4), round((y + h) / H, 4)]]}
            for unit, (x, y, w, h) in places.items()])

    @api.model
    def _tk_demo_experience(self):
        """Phase 7 demo for Azure Lagoon: the resort map, a kiosk, guest requests, ratings, an online check-in,
        what the guest app shows."""
        prop = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not prop:
            return
        units = self.env['tk.resort.unit'].search([('property_id', '=', prop.id), ('parent_id', '=', False)])
        places = self._tk_demo_layout(units)
        site_map = self.create({'name': self.env._("Azure Lagoon"), 'property_id': prop.id,
                                'image': self._tk_demo_plan(places)})
        site_map.tk_save_shapes([{'unit_id': unit.id, 'points': [
            [round(x / W, 4), round(y / H, 4)], [round((x + w) / W, 4), round(y / H, 4)],
            [round((x + w) / W, 4), round((y + h) / H, 4)], [round(x / W, 4), round((y + h) / H, 4)]]}
            for unit, (x, y, w, h) in places.items()])
        prop.write({
            'tk_wifi_name': 'AzureLagoon-Guests', 'tk_wifi_password': 'coral-reef-2026', 'tk_whatsapp': '+960 000 0000',
            'tk_registration_text': '<p>%s</p>' % self.env._(
                "I confirm these details. Check-out is at 11:00. Smoking is allowed only in the marked areas. "
                "Your details are kept as long as the law requires, then deleted."),
        })
        self.env['tk.resort.kiosk'].create({'name': self.env._("Lobby Kiosk"), 'property_id': prop.id,
                                            'payment': 'optional'})
        self._tk_demo_requests(prop)
        self._tk_demo_ratings(prop)
        self._tk_demo_online_checkin(prop)
        self._tk_demo_kiosk_arrival(prop)

    @api.model
    def _tk_demo_kiosk_arrival(self, prop):
        """A guest arriving today in a ready room, to try the kiosk with (last name and booking number)."""
        unit_type = self.env['tk.resort.unit.type'].search([('property_id', '=', prop.id), ('code', '=', 'GR')], limit=1)
        plan = self.env.ref('tk_resort.rate_plan_azl_bar', raise_if_not_found=False)
        day = prop.business_date
        free = self.env['tk.resort.availability']._tk_free_units(unit_type, day, day + timedelta(days=2)) \
            if unit_type else self.env['tk.resort.unit']
        if not free or not plan:
            return
        guest = self.env['res.partner'].create({'name': 'Hana Kobayashi', 'email': 'hana.kobayashi@example.com',
                                                'tk_is_guest': True, 'country_id': self.env.ref('base.jp').id})
        stay = self.env['tk.resort.reservation'].create({
            'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': free[0].id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2), 'adults': 2})]})
        stay.with_context(tk_resort_no_confirmation=True).action_confirm()
        free[0].sudo()._tk_set_hk_state('inspected')
        stay.message_post(body=self.env._("Demo: try the lobby kiosk with the last name Kobayashi and this booking "
                                          "number."))

    @api.model
    def _tk_demo_requests(self, prop):
        Request = self.env['tk.resort.guest.request']
        stays = self.env['tk.resort.reservation'].search(
            [('property_id', '=', prop.id), ('state', '=', 'checked_in')], order='id', limit=3)
        kinds = [('tk_resort.request_type_towels', "Two extra bath towels, please", 'guest_app'),
                 ('tk_resort.request_type_repair', "The air conditioning is very noisy", 'phone'),
                 ('tk_resort.request_type_transport', "Airport transfer the day we leave, 9 am", 'desk')]
        for stay, (xmlid, text, source) in zip(stays, kinds):
            request = Request.create({'reservation_id': stay.id, 'type_id': self.env.ref(xmlid).id,
                                      'description': text, 'source': source})
            if source == 'desk':
                request.deadline = fields.Datetime.now() - timedelta(minutes=20)

    @api.model
    def _tk_demo_ratings(self, prop):
        stays = self.env['tk.resort.reservation'].search(
            [('property_id', '=', prop.id), ('state', '=', 'checked_out')], order='id', limit=3)
        feedback = [(5, "The overwater villa was a dream; the staff remembered our names."),
                    (5, "Perfect honeymoon. The snorkelling trip was the highlight."),
                    (3, "Lovely place, but our room was not ready until 4 pm.")]
        for stay, (score, text) in zip(stays, feedback):
            token = stay._rating_get_access_token()
            stay.rating_apply(score, token=token, feedback=text)

    @api.model
    def _tk_demo_online_checkin(self, prop):
        stay = self.env['tk.resort.reservation'].search(
            [('property_id', '=', prop.id), ('state', '=', 'confirmed'), ('date_from', '>=', prop.business_date)],
            order='date_from, id', limit=1)
        if not stay:
            return
        signature = io.BytesIO()
        image = Image.new('RGB', (360, 120), 'white')
        ImageDraw.Draw(image).line([(20, 80), (90, 30), (150, 90), (230, 40), (330, 70)], fill='#1f2937', width=4)
        image.save(signature, 'PNG')
        stay._tk_checkin_register({
            'document_type': 'passport', 'document_number': 'X7K29104', 'nationality': stay.partner_id.tk_nationality_id.code or 'GB',
            'document_country': stay.partner_id.tk_nationality_id.code or 'GB', 'document_expiry': '2031-06-30',
            'arriving_from': 'Malé', 'purpose': 'leisure',
            'signature': base64.b64encode(signature.getvalue()).decode(), 'scanned': True}, 'online')
