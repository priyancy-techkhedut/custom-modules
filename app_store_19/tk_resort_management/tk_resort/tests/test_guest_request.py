# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo import fields
from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestGuestRequests(TkResortFolioCase):
    """A couple in R-1: towels, a noisy air conditioner, a late check-out."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env['tk.resort.guest.request']
        cls.towels = cls.env.ref('tk_resort.request_type_towels')
        cls.repair = cls.env.ref('tk_resort.request_type_repair')
        cls.late_checkout = cls.env.ref('tk_resort.request_type_late_checkout')

    def ask(self, stay, request_type, description='', **values):
        return self.Request.create({'reservation_id': stay.id, 'type_id': request_type.id, 'description': description,
                                    **values})

    def test_housekeeping_brings_the_towels(self):
        stay = self.in_house(unit=self.room_1)
        hk_state = self.room_1.hk_state
        first = self.ask(stay, self.towels, 'Two bath towels')
        second = self.ask(stay, self.towels, 'Coffee pods')
        task = first.hk_task_id
        self.assertEqual((task.unit_id, task.kind, task.date, task.priority), (self.room_1, 'request', self.today, '2'))
        self.assertEqual(second.hk_task_id, task, "one visit for both")
        self.assertIn('Coffee pods', task.note)
        self.assertEqual((first.res_model, first.res_id, first.unit_id), ('tk.resort.hk.task', task.id, self.room_1))
        task.action_done()
        self.assertEqual((first | second).mapped('state'), ['done', 'done'])
        self.assertEqual(self.room_1.hk_state, hk_state, "bringing towels does not clean the room")
        third = self.ask(stay, self.towels, 'More towels')
        self.assertEqual((third.hk_task_id, task.state), (task, 'todo'), "the task of the day comes back")

    def test_a_repair_closes_the_request(self):
        stay = self.in_house(unit=self.room_2)
        request = self.ask(stay, self.repair, 'The air conditioning is noisy', source='guest_app')
        repair = request.maintenance_request_id
        self.assertEqual((repair.tk_unit_id, request.state), (self.room_2, 'in_progress'))
        self.assertIn(request.name, repair.description)
        repair.stage_id = self.env['maintenance.stage'].search([('done', '=', True)], limit=1)
        self.assertEqual(request.state, 'done')
        self.assertTrue(request.done_at)

    def test_the_desk_answers_in_time(self):
        stay = self.in_house(unit=self.room_3)
        request = self.ask(stay, self.late_checkout, 'Until 3 pm')
        self.assertFalse(request.res_model, "the desk handles it itself")
        self.assertEqual(request.deadline, request.create_date + timedelta(minutes=120))
        self.assertFalse(request.is_late)
        request.deadline = fields.Datetime.now() - timedelta(minutes=1)
        self.assertTrue(request.is_late)
        self.assertIn(request, self.Request.search([('is_late', '=', True)]))
        self.assertEqual(stay.request_open_count, 1)
        request.action_start()
        self.assertEqual((request.state, request.user_id), ('in_progress', self.env.user))
        request.action_done()
        self.assertNotIn(request, self.Request.search([('is_late', '=', True)]))
        cancelled = self.book(start=20, state='draft')
        with self.assertUserError('confirmed and in-house'):
            self.ask(cancelled, self.towels)

    def test_leaving_cancels_what_is_open_and_asks_for_a_rating(self):
        self.property.tk_rating_request = True
        stay = self.in_house(unit=self.room_1, nights=1)
        request = self.ask(stay, self.late_checkout)
        self.audit()
        stay._tk_check_out()
        self.assertEqual(request.state, 'cancelled')
        mail = self.env['mail.mail'].search([('model', '=', stay._name), ('res_id', '=', stay.id),
                                            ('subject', 'ilike', 'How was your stay')])
        self.assertEqual(len(mail), 1)
        rating = stay.rating_ids
        self.assertIn(f'/resort/review/{rating.access_token}/5', mail.body_html, "the resort's own page")
        self.assertNotIn('Powered by', mail.body_html, "in the resort's e-mail layout, not Odoo's")
        stay.rating_apply(5, token=rating.access_token, feedback='Lovely staff')
        self.assertEqual((stay.rating_last_value, rating.feedback), (5, 'Lovely staff'))
        quiet = self.in_house(start=1, unit=self.room_2, nights=1)
        self.property.tk_rating_request = False
        self.audit()
        quiet._tk_check_out()
        self.assertFalse(quiet.rating_ids, "the property does not ask")
