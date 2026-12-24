# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestAgentCommission(TkResortFolioCase):
    """Coral Tours sells rooms at 10 %; Sun Travel at 12 %."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.agent.write({'tk_is_agent': True, 'tk_commission': 10})
        cls.agent_b = cls.env['res.partner'].create({'name': 'Sun Travel', 'is_company': True, 'tk_is_agent': True,
                                                     'tk_commission': 12})

    def left(self, agent, unit, nights=2):
        reservation = self.in_house(nights=nights, unit=unit, agent_id=agent.id)
        reservation._tk_check_out()
        return reservation

    def test_the_commission_of_a_stay(self):
        reservation = self.book(start=10, nights=2, agent_id=self.agent.id)
        self.assertEqual((reservation.commission_percent, reservation.commission_amount, reservation.commission_state),
                         (10, 20.0, 'pending'), "10 % of two nights at 100")
        reservation.commission_percent = 15
        self.assertEqual(reservation.commission_amount, 30.0)
        reservation._tk_cancel(fee=0.0)
        self.assertEqual((reservation.commission_amount, reservation.commission_state), (0.0, 'none'))
        channel = self.env.ref('tk_resort.channel_airbnb')
        from_channel = self.book(start=20, nights=1, channel_id=channel.id)
        self.assertEqual((from_channel.commission_percent, from_channel.commission_amount), (15, 15.0),
                         "the channel's, for net revenue")
        self.assertEqual(from_channel.commission_state, 'none', "channels bill their own commission")

    def test_bills_once_the_guests_have_left(self):
        first = self.left(self.agent, self.room_1)
        second = self.left(self.agent, self.room_2, nights=1)
        other = self.left(self.agent_b, self.room_3)
        upcoming = self.book(start=10, agent_id=self.agent.id)
        self.assertEqual((first.commission_state, upcoming.commission_state), ('due', 'pending'))
        Reservation = self.env['tk.resort.reservation']
        stays = first | second | other | upcoming
        action = stays.action_bill_commissions()
        bills = self.env['account.move'].search(action['domain'])
        self.assertEqual(len(bills), 2, "one bill per agent")
        coral = bills.filtered(lambda bill: bill.partner_id == self.agent)
        self.assertEqual((coral.move_type, coral.state), ('in_invoice', 'draft'))
        self.assertEqual(coral.invoice_line_ids.mapped('price_unit'), [first.commission_amount, second.commission_amount])
        self.assertEqual((first.commission_line_id.move_id, first.commission_state), (coral, 'billed'))
        self.assertEqual(upcoming.commission_state, 'pending', "not before the guest leaves")
        self.assertEqual(coral.invoice_line_ids.product_id, self.env.company.tk_resort_commission_product_id)
        with self.assertUserError('No commission to bill'):
            (first | upcoming).action_bill_commissions()
        coral.button_cancel()
        self.assertEqual(first.commission_state, 'due', "a cancelled bill: to bill again")
        Reservation.browse(first.ids).action_bill_commissions()
        self.assertNotEqual(first.commission_line_id.move_id, coral)
