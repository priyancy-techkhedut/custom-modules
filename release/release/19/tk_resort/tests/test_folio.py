# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestFolio(TkResortFolioCase):

    def test_a_charge_added_on_the_folio(self):
        """A posting typed in the folio's list has no date (read-only column): it takes the business date."""
        stay = self.in_house(nights=2)
        folio = stay.folio_ids[:1]
        line = self.env['tk.resort.folio.line'].new({'folio_id': folio.id})
        self.assertEqual(line.date, self.today)

    def test_a_folio_added_by_hand(self):
        """From Folios > New: the stay is chosen there, its guest pays until another payer is set."""
        stay = self.in_house(nights=2)
        folio = self.env['tk.resort.folio'].create({'reservation_id': stay.id})
        self.assertEqual(folio.partner_id, stay.partner_id)
        company = self.env['res.partner'].create({'name': 'Ridge Travel', 'is_company': True})
        other = self.env['tk.resort.folio'].create({'reservation_id': stay.id, 'partner_id': company.id})
        self.assertEqual(other.partner_id, company, "a payer given is kept")
        label = stay.with_context(tk_show_guest=True).display_name
        self.assertEqual(label, f"{stay.name} · {stay.partner_id.name}", "pickers of a stay name its guest")
        self.assertEqual(stay.display_name, stay.name)

    def test_routing(self):
        reservation = self.in_house()
        main = reservation._tk_main_folio()
        self.assertTrue(main.is_main)
        self.assertEqual(reservation._tk_folio_for('room'), main, "without other folios everything goes to the main one")
        company = self.env['tk.resort.folio'].create({'reservation_id': reservation.id, 'partner_id': self.agent.id,
                                                      'pays_room': True, 'pays_tourist_tax': True})
        self.assertEqual(reservation._tk_folio_for('room'), company)
        self.assertEqual(reservation._tk_folio_for('tourist_tax'), company)
        self.assertEqual(reservation._tk_folio_for('extra'), main)
        self.assertEqual(reservation._tk_folio_for('fee'), main)

    def test_taxes_follow_the_payers_fiscal_position(self):
        reservation = self.in_house()
        line = reservation._tk_post('extra', self.minibar, 'Minibar', 18)
        self.assertEqual(line.tax_ids, self.vat)
        self.assertAlmostEqual(line.price_total, 19.8)
        exempt = self.env['account.tax'].create({'name': 'Exempt', 'amount': 0, 'type_tax_use': 'sale'})
        diplomat = self.env['account.fiscal.position'].create({'name': 'Diplomatic exemption'})
        exempt.fiscal_position_ids = diplomat
        exempt.original_tax_ids = self.vat
        self.guest.property_account_position_id = diplomat
        line = reservation._tk_post('extra', self.minibar, 'Minibar', 18)
        self.assertEqual(line.tax_ids, exempt)
        self.assertAlmostEqual(line.price_total, 18.0)

    def test_closed_days_are_locked(self):
        reservation = self.in_house()
        self.audit()
        night = reservation.folio_ids.line_ids.filtered(lambda line: line.source == 'room')
        self.assertEqual(night.date, self.day(0))
        with self.assertRaises(UserError):
            night.price_unit = 1
        with self.assertRaises(UserError):
            night.unlink()
        night.action_correct()
        correction = reservation.folio_ids.line_ids.filtered(lambda line: line.source == 'adjustment')
        self.assertEqual((correction.quantity, correction.date), (-1.0, self.day(1)))
        self.assertAlmostEqual(reservation._tk_main_folio().amount_total, 0.0)
        # moving a posting to another folio of the same stay stays possible
        other = self.env['tk.resort.folio'].create({'reservation_id': reservation.id, 'partner_id': self.agent.id})
        night.folio_id = other
        self.assertEqual(other.line_ids, night)

    def test_postings_of_the_day_can_change(self):
        reservation = self.in_house()
        line = reservation._tk_post('extra', self.minibar, 'Minibar', 18)
        line.quantity = 3
        self.assertAlmostEqual(line.price_total, 59.4)
        line.unlink()

    def test_deposit_paid_online_later(self):
        reservation = self.book(start=10, nights=2)
        folio = reservation._tk_main_folio()
        wizard = self.env['tk.resort.deposit.wizard'].create({'folio_id': folio.id, 'amount': 60, 'pay_now': False})
        action = wizard.action_confirm()
        deposit = self.env['account.move'].browse(action['res_id'])
        self.assertTrue(deposit.tk_is_deposit)
        self.assertEqual(deposit.state, 'posted')
        self.assertEqual(deposit.payment_state, 'not_paid')
        self.assertTrue(deposit._get_share_url(), "the guest can pay it on the portal")
        self.assertEqual(folio.balance, 0.0, "nothing paid, nothing posted")
        with self.assertRaises(UserError):
            self.env['tk.resort.deposit.wizard'].create({'folio_id': folio.id, 'amount': 60}).action_confirm()

    def test_deposits_above_charges_are_refused_at_invoicing(self):
        reservation = self.in_house(nights=1)
        folio = reservation._tk_main_folio()
        folio._tk_create_deposit_invoice(500)
        folio._tk_register_payment(self.bank)
        self.audit()
        with self.assertRaises(UserError):
            folio._tk_invoice()

    def test_city_ledger_only_for_direct_billing(self):
        reservation = self.in_house(nights=1)
        self.audit()
        main = reservation._tk_main_folio()
        with self.assertUserError('direct billing'):
            reservation._tk_check_out({main.id: ('ledger', None)})

    def test_folios_and_reservations_with_postings_stay(self):
        reservation = self.in_house(nights=1)
        reservation._tk_post('extra', self.minibar, 'Minibar', 18)
        with self.assertRaises(UserError):
            reservation._tk_main_folio().unlink()
        empty = self.env['tk.resort.folio'].create({'reservation_id': reservation.id, 'partner_id': self.agent.id})
        empty.unlink()

    def test_charge_wizard_follows_routing(self):
        reservation = self.in_house()
        main = reservation._tk_main_folio()
        extras = self.env['tk.resort.folio'].create({'reservation_id': reservation.id, 'partner_id': self.agent.id,
                                                     'pays_extras': True})
        wizard = self.env['tk.resort.charge.wizard'].create({'folio_id': main.id, 'product_id': self.minibar.id,
                                                             'price_unit': 18, 'quantity': 2})
        wizard.action_confirm()
        self.assertEqual(extras.line_ids.product_id, self.minibar)
        self.assertFalse(main.line_ids)

    def test_cancellation_fee_is_posted(self):
        reservation = self.book(start=1, nights=3)       # Flexible: 1 night when cancelled within 2 days
        reservation._tk_cancel(reason='Flight cancelled')
        fee = reservation.folio_ids.line_ids
        self.assertEqual((fee.source, fee.price_unit), ('fee', 100.0))
        self.assertEqual(fee.product_id, self.env.company.tk_resort_fee_product_id)
