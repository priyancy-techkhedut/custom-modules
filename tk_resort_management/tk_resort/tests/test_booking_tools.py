# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import TkResortBookingCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestBookingWizard(TkResortBookingCase):

    def wizard(self, start=5, nights=3, **values):
        return self.env['tk.resort.booking.wizard'].create({
            'property_id': self.property.id, 'partner_id': self.guest.id, 'date_from': self.day(start),
            'date_to': self.day(start + nights), **values})

    def option(self, wizard, unit_type, plan):
        return wizard.option_ids.filtered(lambda o: o.unit_type_id == unit_type and o.rate_plan_id == plan)

    def test_options_show_price_free_units_and_reasons(self):
        self.book(start=5, nights=3)
        wizard = self.wizard()
        room_bar = self.option(wizard, self.type_room, self.bar)
        self.assertEqual((room_bar.free, room_bar.room_total, room_bar.bookable), (2, 300.0, True))
        self.assertEqual(self.option(wizard, self.type_room, self.nr).room_total, 270.0)
        self.assertEqual(self.option(wizard, self.type_room, self.hb).avg_night, 120.0)
        self.assertFalse(self.option(wizard, self.type_b, self.bar), "another property's types are not offered")
        self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'date': self.day(5),
                                                  'min_stay': 4})
        wizard = self.wizard()
        self.assertFalse(self.option(wizard, self.type_room, self.bar).bookable)
        self.assertIn('at least 4 nights', self.option(wizard, self.type_room, self.bar).reason)
        self.assertEqual(wizard.bookable_count, 0, "the minimum stay applies to every type and plan")

    def test_book_and_confirm(self):
        wizard = self.wizard(adults=2, children=1)
        self.option(wizard, self.type_room, self.nr).quantity = 2
        action = wizard.action_book_confirm()
        reservation = self.env['tk.resort.reservation'].browse(action['res_id'])
        self.assertEqual(reservation.state, 'confirmed')
        self.assertEqual(len(reservation.line_ids), 2)
        self.assertEqual(set(reservation.line_ids.mapped('children')), {1})
        self.assertEqual(reservation.cancel_policy_id, self.env.ref('tk_resort.cancel_policy_non_refundable'))
        self.assertEqual(self.free(self.type_room, 5, 1), [1])

    def test_cannot_book_more_than_free_or_nothing(self):
        wizard = self.wizard()
        with self.assertRaises(UserError):
            wizard.action_book_quote()
        self.option(wizard, self.type_room, self.bar).quantity = 4
        with self.assertUserError("Only 3"):
            wizard.action_book_hold()

    def test_add_units_to_an_existing_reservation(self):
        reservation = self.book(start=5, nights=3)
        action = reservation.action_open_booking_wizard()
        wizard = self.env['tk.resort.booking.wizard'].with_context(action['context']).create({})
        self.assertEqual((wizard.date_from, wizard.date_to), (self.day(5), self.day(8)))
        self.option(wizard, self.type_villa, self.bar).quantity = 1
        wizard.action_book_confirm()
        self.assertEqual(len(reservation.line_ids), 2)
        self.assertEqual(reservation.state, 'confirmed')

    def test_choose_the_units_in_the_wizard(self):
        wizard = self.wizard(start=3, nights=2)
        option = self.option(wizard, self.type_room, self.bar)
        self.assertIn(self.room_2, option.free_unit_ids)
        option.unit_ids = self.room_2
        action = wizard.action_book_confirm()
        reservation = self.env['tk.resort.reservation'].browse(action['res_id'])
        self.assertEqual(reservation.line_ids.unit_id, self.room_2, "booked that many, in that unit")

    def test_choose_a_unit_at_the_top(self):
        wizard = self.wizard(start=3, nights=2)
        self.assertIn(self.villa, wizard.free_unit_ids)
        wizard.unit_id = self.villa
        wizard._onchange_unit_id()
        self.assertEqual(wizard.unit_type_id, self.type_villa, "the options are the unit's type")
        self.option(wizard, self.type_villa, self.bar).quantity = 1
        reservation = self.env['tk.resort.reservation'].browse(wizard.action_book_confirm()['res_id'])
        self.assertEqual(reservation.line_ids.unit_id, self.villa)

    def test_day_use_option_is_one_day(self):
        cabana = self.env['tk.resort.unit.type'].create({'name': 'Cabana', 'code': 'CB',
                                                         'property_id': self.property.id, 'booking_mode': 'day'})
        self.env['tk.resort.unit'].create({'name': 'CB-1', 'unit_type_id': cabana.id})
        self.bar.price_ids = [(0, 0, {'unit_type_id': cabana.id, 'price': 60})]
        wizard = self.wizard(nights=3)
        option = self.option(wizard, cabana, self.bar)
        self.assertEqual((option.date_to, option.room_total), (self.day(6), 60.0))
        option.quantity = 1
        reservation = self.env['tk.resort.reservation'].browse(wizard.action_book_quote()['res_id'])
        self.assertEqual(reservation.line_ids.nights, 1)


@tagged('post_install', '-at_install', 'tk_resort')
class TestRateGrid(TkResortBookingCase):

    def test_load(self):
        self.book(start=0, nights=2)
        self.env['tk.resort.restriction'].create({'property_id': self.property.id, 'date': self.day(1),
                                                  'unit_type_id': self.type_room.id, 'stop_sell': True})
        data = self.env['tk.resort.rate.grid'].tk_load(self.property.id, fields.Date.to_string(self.today), 7)
        self.assertEqual(len(data['dates']), 7)
        self.assertEqual(data['today'], fields.Date.to_string(self.today))
        room = next(row for row in data['types'] if row['id'] == self.type_room.id)
        self.assertEqual(room['total'], 3)
        self.assertEqual(room['free'][:3], [2, 2, 3])
        self.assertEqual(room['stop_sell'][:3], [False, True, False])
        plans = {plan['code']: plan for plan in room['plans']}
        self.assertEqual(plans['BAR']['prices'][0], 100)
        self.assertEqual(plans['NR']['prices'][0], 90)
        self.assertTrue(plans['NR']['derived'])
        self.assertEqual((plans['NR']['adjustment'], plans['NR']['parent']),
                         ({'type': 'percent', 'value': -10.0}, self.bar.name), "the rule the grid shows: −10 %")
        self.assertFalse(plans['BAR']['adjustment'])
        self.assertTrue(data['can_edit'])

    def test_write_prices_and_restrictions(self):
        Grid = self.env['tk.resort.rate.grid']
        day = fields.Date.to_string(self.day(2))
        data = Grid.tk_write(self.property.id, [
            {'kind': 'price', 'plan_id': self.bar.id, 'type_id': self.type_room.id, 'date': day, 'value': 175},
            {'kind': 'stop_sell', 'type_id': self.type_room.id, 'date': day, 'value': True},
            {'kind': 'min_stay', 'type_id': self.type_room.id, 'date': day, 'value': 3},
        ], fields.Date.to_string(self.today), 7)
        room = next(row for row in data['types'] if row['id'] == self.type_room.id)
        plans = {plan['code']: plan for plan in room['plans']}
        self.assertEqual(plans['BAR']['prices'][2], 175)
        self.assertTrue(plans['BAR']['overridden'][2])
        self.assertEqual(plans['NR']['prices'][2], 158, "derived plans follow: 175 − 10 %, rounded")
        self.assertEqual((room['stop_sell'][2], room['min_stay'][2]), (True, 3))
        # clearing both removes the row
        Grid.tk_write(self.property.id, [
            {'kind': 'stop_sell', 'type_id': self.type_room.id, 'date': day, 'value': False},
            {'kind': 'min_stay', 'type_id': self.type_room.id, 'date': day, 'value': 0}])
        self.assertFalse(self.env['tk.resort.restriction'].search([('unit_type_id', '=', self.type_room.id)]))
        with self.assertUserError("derived"):
            Grid.tk_write(self.property.id, [{'kind': 'price', 'plan_id': self.nr.id, 'type_id': self.type_room.id,
                                               'date': day, 'value': 1}])
        with self.assertUserError("Only revenue managers"):
            Grid.with_user(self.user_front_desk).tk_write(self.property.id, [
                {'kind': 'stop_sell', 'type_id': self.type_room.id, 'date': day, 'value': True}])
        self.assertFalse(Grid.with_user(self.user_front_desk).tk_load(self.property.id)['can_edit'])
