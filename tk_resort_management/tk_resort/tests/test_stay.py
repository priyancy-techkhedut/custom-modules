# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestWholeStay(TkResortFolioCase):

    def test_booking_to_invoice(self):
        """Phase 3 exit: booking → deposit → check-in → 3 night audits → extras → check-out → invoices, every
        amount on the right folio.

        Room 100 a night + 10 % VAT, 3 nights from 1 March 2027, 2 adults; tourist tax 2.50 per adult per night.
        The travel agent's folio pays the room: 3 × 110 = 330.00, left on the city ledger.
        The guest's main folio pays the rest: tourist tax 3 × 5 = 15.00, minibar 2 × 18 + 10 % = 39.60,
        minus a 50.00 deposit paid at booking → invoice 4.60, paid at the desk.
        """
        self.env['tk.resort.tourist.tax'].create({'name': 'City tax', 'property_id': self.property.id,
                                                  'basis': 'person_night', 'amount': 2.5})
        reservation = self.book(start=0, nights=3)
        main = reservation._tk_main_folio()
        agent_folio = self.env['tk.resort.folio'].create({'reservation_id': reservation.id, 'partner_id': self.agent.id,
                                                          'pays_room': True})
        # deposit, paid at booking
        deposit = main._tk_create_deposit_invoice(50)
        main._tk_register_payment(self.bank)
        self.assertIn(deposit.payment_state, ('paid', 'in_payment'))   # in_payment: awaits bank reconciliation
        self.assertEqual((main.amount_deposit_paid, main.balance), (50.0, 0.0), "paid ahead: nothing owed, not less")
        # check-in and three night audits
        reservation.action_check_in()
        self.assertEqual(reservation.state, 'checked_in')
        self.assertTrue(reservation.line_ids.unit_id, "a unit is assigned at check-in")
        audits = self.audit() | self.audit() | self.audit()
        self.assertEqual(audits.mapped('business_date'), [self.day(0), self.day(1), self.day(2)])
        self.assertEqual(self.property.business_date, self.day(3))
        self.assertEqual(sum(audits.mapped('nights_posted')), 3)
        # extras at the bar
        reservation._tk_post('extra', self.minibar, 'Minibar', 18, quantity=2)
        # where everything went
        self.assertEqual(agent_folio.line_ids.mapped('source'), ['room'] * 3)
        self.assertAlmostEqual(agent_folio.amount_total, 330.0)
        self.assertEqual(sorted(set(main.line_ids.mapped('source'))), ['extra', 'tourist_tax'])
        self.assertAlmostEqual(main.amount_total, 15.0 + 39.6)
        # check-out: the agent on the city ledger, the guest pays the rest
        reservation._tk_check_out({agent_folio.id: ('ledger', None), main.id: ('pay', self.bank)})
        self.assertEqual(reservation.state, 'checked_out')
        agent_invoice = agent_folio.invoice_ids
        self.assertEqual(agent_invoice.partner_id, self.agent)
        self.assertAlmostEqual(agent_invoice.amount_total, 330.0)
        self.assertAlmostEqual(agent_invoice.amount_residual, 330.0, msg="open on the city ledger")
        final = main.invoice_ids.filtered(lambda move: not move.tk_is_deposit)
        self.assertAlmostEqual(final.amount_total, 4.6)
        self.assertIn(final.payment_state, ('paid', 'in_payment'))
        self.assertEqual(deposit.tk_deducted_by_id, final)
        self.assertAlmostEqual(main.balance, 0.0)
        self.assertAlmostEqual(agent_folio.balance, 330.0)
        self.assertEqual((main.state, agent_folio.state), ('closed', 'closed'))
        self.assertTrue(all(main.line_ids.mapped('invoiced')))
        self.assertLedgerConsistent()
