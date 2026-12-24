# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged

from .common import TkResortBookingCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestReservationFlow(TkResortBookingCase):

    def test_reference_and_totals(self):
        reservation = self.book(start=3, nights=2)
        self.assertTrue(reservation.name.startswith('RES/'))
        self.assertEqual((reservation.date_from, reservation.date_to, reservation.nights),
                         (self.day(3), self.day(5), 2))
        self.assertEqual(reservation.cancel_policy_id, self.policy, "the policy comes from the rate plan")
        self.assertEqual(reservation.amount_total, 200.0)
        second = self.env['tk.resort.reservation.line'].create({
            'reservation_id': reservation.id, 'unit_type_id': self.type_villa.id, 'date_from': self.day(3),
            'date_to': self.day(6), 'adults': 4 - 2})
        self.assertEqual(second.rate_plan_id, self.bar, "a new line takes the reservation's plan")
        self.assertEqual(reservation.date_to, self.day(6))
        self.assertEqual(reservation.amount_total, 200.0 + 3 * 500)
        self.assertIn(second.unit_id.name, reservation.unit_names)

    def test_confirmation_email(self):
        reservation = self.book(start=3, nights=2, state='draft')
        reservation.action_confirm()
        self.assertTrue(reservation.confirmation_sent_on)
        message = reservation.message_ids.filtered(lambda m: 'is confirmed' in (m.subject or ''))
        self.assertTrue(message, "the confirmation is in the chatter")
        self.assertIn(self.guest, message.partner_ids)
        self.assertIn('Best Available', message.body)
        # switched off in Settings: nothing sent
        self.env['res.config.settings'].create({'tk_resort_send_confirmation': False}).execute()
        quiet = self.book(start=8, nights=1)
        self.assertFalse(quiet.confirmation_sent_on)
        # a guest without e-mail: a note instead
        self.env['res.config.settings'].create({'tk_resort_send_confirmation': True}).execute()
        no_email = self.env['res.partner'].create({'name': 'No Mail'})
        reservation = self.book(start=12, nights=1, partner=no_email)
        self.assertFalse(reservation.confirmation_sent_on)
        self.assertTrue(reservation.message_ids.filtered(lambda m: 'no e-mail' in (m.body or '')))
        action = reservation.action_send_confirmation()
        self.assertEqual(action['res_model'], 'mail.compose.message')

    def test_cancellation_fees_follow_the_policy(self):
        """Flexible: free until 2 days before arrival, then the first night."""
        reservation = self.book(start=10, nights=3)
        self.assertEqual(reservation.free_cancel_until, self.day(8))
        self.assertEqual(reservation._tk_cancel_fee(), 0.0)
        self.property.business_date = self.day(9)                 # 1 day before arrival
        self.assertEqual(reservation._tk_cancel_fee(), 100.0)
        wizard = self.env['tk.resort.cancel.wizard'].create({'reservation_id': reservation.id, 'reason': 'Ill'})
        self.assertEqual(wizard.fee, 100.0)
        wizard.action_confirm()
        self.assertEqual((reservation.state, reservation.cancel_fee, reservation.cancel_reason),
                         ('cancelled', 100.0, 'Ill'))
        # non-refundable: the whole stay, whenever
        nr = self.book(start=30, nights=2, plan=self.nr)
        self.assertFalse(nr.free_cancel_until)
        self.assertEqual(nr._tk_cancel_fee(), nr.amount_room)
        # holds and quotations cancel for free
        hold = self.book(start=11, nights=2, state='hold')
        self.assertEqual(hold._tk_cancel_fee(), 0.0)

    def test_manager_can_waive_the_fee(self):
        reservation = self.book(start=10, nights=3)
        self.property.business_date = self.day(9)
        wizard = self.env['tk.resort.cancel.wizard'].with_user(self.user_manager).create({
            'reservation_id': reservation.id, 'reason': 'Storm', 'waive_fee': True})
        wizard.action_confirm()
        self.assertEqual(reservation.cancel_fee, 0.0)
        other = self.book(start=20, nights=2)
        self.property.business_date = self.day(19)
        with self.assertRaises(AccessError):
            self.env['tk.resort.cancel.wizard'].with_user(self.user_front_desk).create({
                'reservation_id': other.id, 'reason': 'Storm', 'waive_fee': True})

    def test_no_show_fee(self):
        reservation = self.book(start=10, nights=3)
        self.assertEqual(reservation._tk_cancel_fee(no_show=True), 100.0, "Flexible: first night")

    def test_holds_expire(self):
        hold = self.book(start=4, nights=2, state='hold')
        self.assertEqual(self.free(self.type_room, 4, 1), [2])
        hold.hold_until = fields.Datetime.now() - timedelta(minutes=1)
        # the demo's own holds may have run out too (real time passes): count at least this one
        self.assertGreaterEqual(self.env['tk.resort.reservation']._tk_cron_expire_holds(), 1)
        self.assertEqual(hold.state, 'draft')
        self.assertEqual(self.free(self.type_room, 4, 1), [3])
        self.assertTrue(hold.message_ids.filtered(lambda m: 'hold expired' in (m.body or '')))

    def test_state_rules(self):
        reservation = self.book(start=4, nights=2)
        with self.assertRaises(UserError):
            reservation.action_hold()
        with self.assertRaises(UserError):
            reservation.unlink()
        empty = self.env['tk.resort.reservation'].create({'property_id': self.property.id,
                                                          'partner_id': self.guest.id})
        with self.assertRaises(UserError):
            empty.action_confirm()
        empty.unlink()
        reservation._tk_cancel(reason='Test')
        reservation.unlink()

    def test_front_desk_books_but_cannot_override(self):
        Reservation = self.env['tk.resort.reservation'].with_user(self.user_front_desk)
        reservation = Reservation.create({
            'property_id': self.property.id, 'partner_id': self.guest.id, 'rate_plan_id': self.bar.id,
            'line_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'date_from': self.day(4),
                                 'date_to': self.day(6)})]})
        reservation.action_confirm()
        self.assertEqual(reservation.state, 'confirmed')
        with self.assertRaises(AccessError):
            reservation.override_restrictions = True
        with self.assertRaises(AccessError):
            self.env['tk.resort.rate'].with_user(self.user_front_desk).create({
                'rate_plan_id': self.bar.id, 'unit_type_id': self.type_room.id, 'date': self.day(4), 'price': 1})
        with self.assertRaises(AccessError):
            self.env['tk.resort.reservation'].with_user(self.user_resort).create({
                'property_id': self.property.id, 'partner_id': self.guest.id})

    def test_restricted_property_hides_its_reservations(self):
        reservation = self.book(unit_type=self.type_b, start=4, nights=2)
        self.property_b.user_ids = self.user_front_desk
        other_desk = new_test_user(self.env, login='tkr_fd2', groups='tk_resort.group_tk_resort_front_desk')
        self.assertNotIn(reservation, self.env['tk.resort.reservation'].with_user(other_desk).search([]))
        self.assertIn(reservation, self.env['tk.resort.reservation'].with_user(self.user_front_desk).search([]))
        self.assertIn(reservation, self.env['tk.resort.reservation'].with_user(self.user_manager).search([]))
        self.assertNotIn(reservation.line_ids,
                         self.env['tk.resort.reservation.line'].with_user(other_desk).search([]))
