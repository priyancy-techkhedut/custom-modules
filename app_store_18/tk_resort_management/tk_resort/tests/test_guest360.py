# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo.tests import HttpCase, tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestGuest360(TkResortFolioCase):
    """Ines came once, rated it, and is back in R-2 with a request."""

    def test_the_whole_guest(self):
        self.guest.write({'tk_allergies': 'Peanuts', 'tk_preferences': 'High floor'})
        past = self.in_house(unit=self.room_1, nights=1)
        self.audit()
        past._tk_check_out()
        past.rating_apply(5, token=past.rating_ids.access_token, feedback='Wonderful')
        now = self.in_house(start=1, unit=self.room_2, nights=3)
        request = self.env['tk.resort.guest.request'].create({
            'reservation_id': now.id, 'type_id': self.env.ref('tk_resort.request_type_towels').id})
        data = self.env['res.partner'].with_user(self.user_resort).tk_guest360(self.guest.id)
        self.assertEqual((data['partner']['name'], data['partner']['allergies']), ('Ines Duarte', 'Peanuts'))
        self.assertEqual((data['kpis']['stays'], data['kpis']['nights'], data['kpis']['rating']), (2, 4, 5),
                         "the stay before and the one now")
        self.assertAlmostEqual(data['kpis']['spend'], sum((past | now).folio_ids.mapped('amount_total')))
        self.assertGreater(data['kpis']['spend'], 0)
        self.assertEqual((data['current']['id'], data['current']['state']), (now.id, 'checked_in'))
        self.assertEqual([r['id'] for r in data['requests']], [request.id])
        self.assertEqual([s['id'] for s in data['stays']], [now.id, past.id])
        self.assertEqual(data['ratings'][0]['feedback'], 'Wonderful')
        action = now.action_tk_guest360()
        self.assertEqual((action['tag'], action['params']['partner_id']), ('tk_resort.guest360', self.guest.id))
        self.assertEqual(now.folio_ids[:1].action_tk_guest360()['params']['partner_id'], self.guest.id)
        self.assertEqual(self.env['res.partner'].tk_guest360(0), {})


@tagged('post_install', '-at_install', 'tk_resort')
class TestGuest360Tour(HttpCase):

    def test_the_panel_opens_from_a_reservation(self):
        prop = self.env['tk.resort.property'].create({'name': 'Panel Bay', 'code': 'PNB'})
        unit_type = self.env['tk.resort.unit.type'].create({'name': 'Panel Room', 'code': 'PNR', 'property_id': prop.id})
        self.env['tk.resort.unit'].create({'name': 'PN-1', 'unit_type_id': unit_type.id})
        plan = self.env['tk.resort.rate.plan'].create({'name': 'Panel Rate', 'code': 'PNL', 'property_id': prop.id,
                                                       'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 90})]})
        guest = self.env['res.partner'].create({'name': 'Zara Panelli', 'tk_is_guest': True, 'tk_allergies': 'Shellfish'})
        day = prop.business_date
        reservation = self.env['tk.resort.reservation'].create({
            'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'rate_plan_id': plan.id, 'date_from': day + timedelta(days=3),
                                 'date_to': day + timedelta(days=5), 'adults': 2})]})
        reservation.action_confirm()
        reservation._tk_main_folio()  # the summary's "Open the folio"
        self.start_tour(f'/odoo/action-tk_resort.tk_resort_reservation_action/{reservation.id}',
                        'tk_resort_guest360_tour', login='admin', timeout=120)
