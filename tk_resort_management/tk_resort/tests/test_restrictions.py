# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo.exceptions import UserError, ValidationError
from odoo.tests import new_test_user, tagged
from odoo.tools import mute_logger

from .common import TkResortBookingCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestRestrictions(TkResortBookingCase):

    def reasons(self, plan, start, nights, unit_type=None):
        return self.env['tk.resort.restriction']._tk_check(plan, unit_type or self.type_room, self.day(start),
                                                           self.day(start + nights))

    def restrict(self, offset, **values):
        return self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'date': self.day(offset),
                                                         **values})

    def test_stays_read_on_arrival(self):
        self.restrict(5, min_stay=3, max_stay=5)
        self.assertTrue(self.reasons(self.bar, 5, 2))
        self.assertFalse(self.reasons(self.bar, 5, 3))
        self.assertTrue(self.reasons(self.bar, 5, 6))
        self.assertFalse(self.reasons(self.bar, 4, 2), "a minimum stay on a night that is not the arrival does not apply")

    def test_closures_and_stop_sell(self):
        self.restrict(5, closed_arrival=True)
        self.restrict(8, closed_departure=True)
        self.restrict(12, stop_sell=True)
        self.assertTrue(self.reasons(self.bar, 5, 2))
        self.assertFalse(self.reasons(self.bar, 4, 2), "closed to arrival only stops arrivals")
        self.assertTrue(self.reasons(self.bar, 6, 2))
        self.assertFalse(self.reasons(self.bar, 6, 3))
        self.assertTrue(self.reasons(self.bar, 10, 4), "a stop-sell on any night stops the stay")
        self.assertFalse(self.reasons(self.bar, 10, 2), "the departure day is not a night")

    def test_strictest_wins_and_scopes(self):
        self.restrict(5, min_stay=2)
        self.restrict(5, min_stay=4, unit_type_id=self.type_room.id)
        self.restrict(5, min_stay=3, rate_plan_id=self.nr.id)
        self.assertTrue(self.reasons(self.bar, 5, 3))
        self.assertFalse(self.reasons(self.bar, 5, 3, unit_type=self.type_villa), "type rows only bind that type")
        self.assertTrue(self.reasons(self.nr, 5, 2, unit_type=self.type_villa))
        self.assertFalse(self.reasons(self.hb, 5, 2, unit_type=self.type_villa))

    def test_derived_plans_inherit_when_asked(self):
        self.restrict(5, stop_sell=True, rate_plan_id=self.bar.id)
        self.assertTrue(self.reasons(self.nr, 5, 1))
        self.nr.inherit_restrictions = False
        self.assertFalse(self.reasons(self.nr, 5, 1))

    def test_plan_windows_lead_time_and_types(self):
        self.nr.write({'min_lead_days': 30, 'max_lead_days': 90})
        self.assertTrue(self.reasons(self.nr, 10, 2))
        self.assertFalse(self.reasons(self.nr, 40, 2))
        self.assertTrue(self.reasons(self.nr, 100, 2))
        self.hb.write({'date_start': self.day(20), 'date_end': self.day(29)})
        self.assertTrue(self.reasons(self.hb, 18, 3))
        self.assertFalse(self.reasons(self.hb, 20, 10))
        self.assertTrue(self.reasons(self.hb, 25, 6), "the last night is after the window")
        self.hb.unit_type_ids = self.type_villa
        self.assertTrue(self.reasons(self.hb, 22, 2))
        with self.assertRaises(ValidationError):
            self.hb.write({'min_lead_days': 10, 'max_lead_days': 5})

    def test_one_row_per_scope_and_date(self):
        self.restrict(5, min_stay=2)
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.restrict(5, stop_sell=True)
        self.restrict(5, stop_sell=True, unit_type_id=self.type_room.id)
        with self.assertRaises(ValidationError):
            self.restrict(6, min_stay=5, max_stay=2)

    def test_booking_respects_restrictions_unless_overridden(self):
        self.restrict(10, min_stay=3)
        with self.assertRaises(UserError):
            self.book(start=10, nights=2)
        revenue = new_test_user(self.env, login='tkr_revenue', groups='tk_resort.group_tk_resort_revenue')
        reservation = self.env['tk.resort.reservation'].with_user(revenue).create({
            'property_id': self.property.id, 'partner_id': self.guest.id, 'rate_plan_id': self.bar.id,
            'override_restrictions': True,
            'line_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'rate_plan_id': self.bar.id,
                                 'date_from': self.day(10), 'date_to': self.day(12)})]})
        self.assertEqual(reservation.nights, 2)
        # an override never lifts a hard rule
        with self.assertRaises(UserError):
            reservation.line_ids.with_user(revenue).children = 3

    def test_bulk_wizard(self):
        wizard = self.env['tk.resort.rate.update.wizard'].create({
            'property_id': self.property.id, 'date_from': self.day(0), 'date_to': self.day(13),
            'sat': False, 'sun': False, 'unit_type_ids': [(6, 0, self.type_room.ids)],
            'rate_plan_ids': [(6, 0, self.bar.ids)], 'set_price': True, 'price': 140,
            'set_min_stay': True, 'min_stay': 2, 'stop_sell': 'set'})
        wizard.action_apply()
        rates = self.env['tk.resort.rate'].search([('rate_plan_id', '=', self.bar.id)])
        self.assertEqual(len(rates), 10, "two weeks without weekends")
        self.assertEqual(set(rates.mapped('price')), {140.0})
        self.assertEqual(set(rates.mapped('extra_adult_price')), {30.0}, "extras kept from the default price")
        self.assertTrue(all(rate.date.weekday() < 5 for rate in rates))
        rows = self.env['tk.resort.restriction'].search([('unit_type_id', '=', self.type_room.id)])
        self.assertEqual(len(rows), 10)
        # clearing what was set leaves no empty rows behind
        self.env['tk.resort.rate.update.wizard'].create({
            'property_id': self.property.id, 'date_from': self.day(0), 'date_to': self.day(13),
            'unit_type_ids': [(6, 0, self.type_room.ids)], 'set_min_stay': True, 'min_stay': 0,
            'stop_sell': 'clear'}).action_apply()
        self.assertFalse(self.env['tk.resort.restriction'].search([('unit_type_id', '=', self.type_room.id)]))
        with self.assertRaises(UserError):
            self.env['tk.resort.rate.update.wizard'].create({
                'property_id': self.property.id, 'date_from': self.day(0), 'date_to': self.day(3)}).action_apply()
