# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The desk's board of guest requests: the strip above it (what guests wait for and how late), the steps a card
dropped in another column runs, the folded columns, the card's wait and promised time; and its accessibility."""
from datetime import timedelta

from odoo import fields
from odoo.tests import HttpCase, tagged

from .common import TkResortFolioCase
from .test_accessibility import AXE


@tagged('post_install', '-at_install', 'tk_resort')
class TestRequestBoard(TkResortFolioCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Request = cls.env['tk.resort.guest.request']
        cls.towels = cls.env.ref('tk_resort.request_type_towels')
        cls.late_checkout = cls.env.ref('tk_resort.request_type_late_checkout')
        cls.transport = cls.env.ref('tk_resort.request_type_transport')
        cls.vip = cls.env['tk.resort.vip.level'].create({'name': 'Gold'})

    def ask(self, stay, request_type, **values):
        return self.Request.create({'reservation_id': stay.id, 'type_id': request_type.id, **values})

    def board(self, domain=None):
        return self.Request.with_user(self.user_front_desk).tk_board_summary(domain or [])

    def test_the_strip_says_what_guests_wait_for(self):
        stay = self.in_house(unit=self.room_1)
        other = self.in_house(unit=self.room_2)
        now = fields.Datetime.now()
        late = self.ask(stay, self.late_checkout, description='Until 3 pm')
        late.deadline = now - timedelta(minutes=50)
        soon = self.ask(stay, self.transport, description='Taxi to the airport')
        soon.deadline = now + timedelta(minutes=20)
        later = self.ask(other, self.late_checkout)
        later.deadline = now + timedelta(hours=3)
        towels = self.ask(other, self.towels)
        towels.deadline = now - timedelta(minutes=5)
        towels.action_start()
        done = self.ask(other, self.transport)
        done.action_done()
        yesterday = self.ask(other, self.transport)
        yesterday.action_done()
        yesterday.done_at = now - timedelta(days=1, hours=1)
        cancelled = self.ask(other, self.transport)
        cancelled.action_cancel()

        mine = [('reservation_id', 'in', (stay | other).ids)]
        data = self.board(mine)
        self.assertEqual(data['counts'], {'new': 3, 'in_progress': 1, 'done': 2, 'cancelled': 1})
        self.assertEqual((data['open'], data['late'], data['soon'], data['done_today']), (4, 2, 1, 1))
        self.assertGreaterEqual(data['longest'], 0)
        teams = {row['key']: (row['open'], row['late']) for row in data['teams']}
        self.assertEqual(teams, {'front_desk': (2, 1), 'housekeeping': (1, 1), 'concierge': (1, 0)})
        self.assertEqual([row['key'] for row in data['teams']], ['front_desk', 'housekeeping', 'concierge'],
                         "the teams in their usual order")
        self.assertEqual(data['types'][0], {'id': self.late_checkout.id, 'name': self.late_checkout.name,
                                            'icon': self.late_checkout.icon, 'open': 2, 'late': 1})
        # the strip follows the board's search
        self.assertEqual(self.board(mine + [('team', '=', 'concierge')])['open'], 1)
        self.assertEqual(self.board(mine + [('is_late', '=', True)])['late'], 2)
        empty = self.board([('id', '=', 0)])
        self.assertEqual((empty['open'], empty['longest'], empty['teams'], empty['types']), (0, 0, [], []))

    def test_the_card_says_how_long_and_how_late(self):
        stay = self.in_house(unit=self.room_1, partner=self.env['res.partner'].create({
            'name': 'Vera Vip', 'tk_vip_level_id': self.vip.id}))
        request = self.ask(stay, self.late_checkout)
        self.assertEqual((request.vip_level_id, request.type_icon), (self.vip, self.late_checkout.icon))
        now = fields.Datetime.now()
        request.write({'deadline': now - timedelta(hours=2, minutes=5, seconds=30)})
        request.invalidate_recordset(['tk_due_label', 'tk_due_state'])
        self.assertEqual((request.tk_due_state, request.tk_due_label), ('late', 'Late by 2 h 05'))
        request.deadline = now + timedelta(minutes=20, seconds=30)
        self.assertEqual((request.tk_due_state, request.tk_due_label), ('soon', 'Due in 20 min'))
        request.deadline = now + timedelta(days=2)
        self.assertEqual(request.tk_due_state, 'later')
        self.assertTrue(request.tk_due_label.startswith('By '))
        self.assertTrue(request.tk_wait_label)
        request.action_done()
        self.assertEqual(request.tk_due_state, 'closed')
        self.assertTrue(request.tk_wait_label.startswith('Done in '))
        self.assertEqual(request._tk_duration(3 * 1440 + 4 * 60 + 9), '3 d 4 h')
        self.assertEqual(request._tk_duration(60), '1 h')

    def test_a_dropped_card_runs_the_requests_steps(self):
        stay = self.in_house(unit=self.room_1)
        request = self.ask(stay, self.late_checkout).with_user(self.user_front_desk)
        request.tk_board_move('in_progress')
        self.assertEqual((request.state, request.user_id), ('in_progress', self.user_front_desk), "Start: taken")
        with self.assertUserError('does not go back to New'):
            request.tk_board_move('new')
        request.tk_board_move('done')
        self.assertEqual(request.state, 'done')
        self.assertTrue(request.done_at, "Done: the time is kept and the guest told")
        with self.assertUserError('is closed'):
            request.tk_board_move('in_progress')
        request.tk_board_move('done')  # the same column: nothing to do
        cancelled = self.ask(stay, self.late_checkout).with_user(self.user_front_desk)
        cancelled.tk_board_move('cancelled')
        self.assertEqual(cancelled.state, 'cancelled')
        with self.assertUserError('is closed'):
            cancelled.tk_board_move('done')

    def test_done_and_cancelled_are_folded(self):
        stay = self.in_house(unit=self.room_1)
        self.ask(stay, self.late_checkout)
        self.ask(stay, self.transport).action_done()
        result = self.Request.with_context(read_group_expand=True).web_read_group(
            [('reservation_id', '=', stay.id)], ['state'], ['__count'], auto_unfold=True,
            unfold_read_specification={'id': {}})
        groups = {group['state']: group for group in result['groups']}
        self.assertEqual(set(groups), {'new', 'in_progress', 'done', 'cancelled'})
        self.assertIn('__records', groups['new'])
        self.assertNotIn('__records', groups['done'], "done: counted, not loaded")
        self.assertEqual(groups['done']['__count'], 1)
        listed = self.Request.web_read_group([('reservation_id', '=', stay.id)], ['state'], ['__count'])
        self.assertFalse(any('__records' in group for group in listed['groups']), "the list keeps its groups closed")


@tagged('post_install', '-at_install', 'tk_resort')
class TestRequestBoardUi(HttpCase):
    """The board in the browser: its accessibility (the strip and the cards; Odoo's own column headers and
    avatars are left out), and a drag, a refused drag, Done and Start from the cards, the Late filter."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        prop = env['tk.resort.property'].create({'name': 'Request Bay', 'code': 'RQB', 'sequence': -9})
        room = env['tk.resort.unit.type'].create({'name': 'Bay Room', 'code': 'RQR', 'property_id': prop.id})
        unit = env['tk.resort.unit'].create({'name': 'RQ-1', 'unit_type_id': room.id})
        plan = env['tk.resort.rate.plan'].create({'name': 'Bay Rate', 'code': 'RQB', 'property_id': prop.id,
                                                  'price_ids': [(0, 0, {'unit_type_id': room.id, 'price': 120})]})
        guest = env['res.partner'].create({
            'name': 'Ada Asks', 'tk_vip_level_id': env['tk.resort.vip.level'].create({'name': 'Gold'}).id})
        day = prop.business_date
        stay = env['tk.resort.reservation'].create({
            'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': room.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2), 'adults': 2})]})
        stay.action_confirm()
        Request = env['tk.resort.guest.request']
        late = Request.create({'reservation_id': stay.id, 'type_id': env.ref('tk_resort.request_type_late_checkout').id,
                               'description': 'Until 3 pm'})
        late.deadline = fields.Datetime.now() - timedelta(minutes=30)
        transport = env.ref('tk_resort.request_type_transport')
        Request.create({'reservation_id': stay.id, 'type_id': transport.id, 'description': 'Taxi at 6'}).action_start()
        Request.create([{'reservation_id': stay.id, 'type_id': transport.id, 'description': 'Board Taxi'},
                        {'reservation_id': stay.id, 'type_id': env.ref('tk_resort.request_type_towels').id,
                         'description': 'Board Towels'}])

    def test_request_board_accessibility(self):
        self.browser_js(
            '/odoo/action-tk_resort.tk_resort_guest_request_action',
            AXE % {'scope': repr('.o_tk_rq_board .o_content'), 'before': '', 'after': '',
                   'exclude': '[".o_kanban_header", ".o_field_many2one_avatar_user"]'},
            ready="!!document.querySelector('.o_tk_rq_summary .o_tk_rq_chip') && !!document.querySelector('.o_tk_rq_late')",
            login='admin', timeout=90)

    def test_request_board_tour(self):
        self.start_tour('/odoo/action-tk_resort.tk_resort_guest_request_action', 'tk_resort_request_board_tour',
                        login='admin', timeout=120)
