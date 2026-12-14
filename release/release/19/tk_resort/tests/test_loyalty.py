# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestLoyalty(TkResortFolioCase):
    """Test Lagoon's club: 10 points a night, 50 more for a stay of 1,000 or more. Its eWallet: top-ups of 50."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Program = cls.env['loyalty.program']
        cls.club = Program.create({
            'name': 'Lagoon Club', 'program_type': 'loyalty', 'applies_on': 'both', 'trigger': 'auto',
            'rule_ids': [(5, 0, 0),
                         (0, 0, {'reward_point_mode': 'unit', 'reward_point_amount': 10, 'minimum_qty': 1}),
                         (0, 0, {'reward_point_mode': 'order', 'reward_point_amount': 50, 'minimum_amount': 1000})],
            'reward_ids': [(5, 0, 0), (0, 0, {'reward_type': 'discount', 'discount': 5, 'required_points': 100})],
        })
        cls.property.tk_loyalty_program_id = cls.club
        cls.top_up = cls.env['product.product'].create({'name': 'Wallet Top-up', 'type': 'service', 'list_price': 50})
        cls.wallet = Program.create({
            'name': 'Resort Wallet', 'program_type': 'ewallet', 'applies_on': 'future', 'trigger': 'auto',
            'rule_ids': [(5, 0, 0), (0, 0, {'reward_point_mode': 'money', 'reward_point_amount': 1,
                                            'product_ids': [(6, 0, cls.top_up.ids)]})],
            'reward_ids': [(5, 0, 0), (0, 0, {'reward_type': 'discount', 'discount_mode': 'per_point', 'discount': 1,
                                              'discount_applicability': 'order', 'required_points': 1})],
        })

    def leave(self, reservation, **settlement):
        wizard = self.env['tk.resort.checkout.wizard'].create({'reservation_id': reservation.id})
        wizard.settlement_ids.write(settlement or {'how': 'open'})
        wizard.action_confirm()
        return reservation

    def test_points_when_the_guest_leaves(self):
        reservation = self.in_house(nights=2)
        self.audit()
        self.audit()
        self.assertFalse(reservation.tk_loyalty_card_id, "nothing before departure")
        self.leave(reservation)
        card = reservation.tk_loyalty_card_id
        self.assertEqual((card.program_id, card.partner_id, card.points), (self.club, self.guest, 20))
        history = card.history_ids
        self.assertEqual((history.issued, history.order_model, history.order_id),
                         (20, 'tk.resort.reservation', reservation.id))
        villa = self.in_house(start=2, nights=2, unit=self.villa)
        self.audit()
        self.audit()
        self.leave(villa)
        self.assertEqual(villa.tk_loyalty_card_id, card, "the same card")
        self.assertEqual((villa.tk_loyalty_points, card.points), (70, 90), "20 for the nights, 50 for 1,100 spent")
        other = self.in_house(nights=1, unit=self.tent)
        self.leave(other)
        self.assertFalse(other.tk_loyalty_card_id, "Test Ridge has no club")

    def test_the_wallet_pays_at_check_out(self):
        card = self.env['loyalty.card'].create({'program_id': self.wallet.id, 'partner_id': self.guest.id, 'points': 150})
        reservation = self.in_house(nights=3)
        for _night in range(3):
            self.audit()
        offered = self.env['tk.resort.checkout.wizard'].create({'reservation_id': reservation.id}).settlement_ids
        self.assertEqual(offered.how_available, 'pay,open,ewallet', "the dialog offers the eWallet")
        self.leave(reservation, how='ewallet', card_id=card.id)
        invoice = reservation.folio_ids.invoice_ids
        self.assertAlmostEqual(invoice.amount_total, 330.0)
        self.assertAlmostEqual(invoice.amount_residual, 180.0, msg="150 from the wallet")
        self.assertEqual(card.points, 0)
        self.assertEqual((card.history_ids.used, card.history_ids.order_model), (150, 'tk.resort.folio'))
        journal = self.wallet.tk_journal_id
        self.assertTrue(journal.tk_resort_clearing)
        self.assertIn('tk_resort_clearing', self.env['tk.resort.checkout.wizard.folio']._fields['journal_id'].domain,
                      "not offered at the desk")
        income = self.top_up.product_tmpl_id._get_product_accounts()['income']
        self.assertEqual(journal.inbound_payment_method_line_ids.payment_account_id, income,
                         "the payment debits what the top-up credited")
        folio = reservation.folio_ids
        with self.assertUserError('is not an eWallet'):
            folio._tk_pay_with_wallet(card)
        card.points = 100
        wizard = self.env['tk.resort.wallet.wizard'].with_context(**folio.action_pay_wallet()['context']).create({})
        self.assertEqual((wizard.card_id, wizard.amount_due, wizard.amount), (card, 180.0, 100.0))
        wizard.action_confirm()
        self.assertAlmostEqual(invoice.amount_residual, 80.0)
        self.assertEqual(card.points, 0)
