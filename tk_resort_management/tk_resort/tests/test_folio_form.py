# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import json
from datetime import timedelta

from odoo.exceptions import UserError
from odoo.tests import Form, HttpCase, tagged

from .common import TkResortFolioCase
from . import test_accessibility


@tagged('post_install', '-at_install', 'tk_resort')
class TestFolioForm(TkResortFolioCase):
    """The folio form: its summary, Take Payment, Move and Correct for several postings, corrections marked."""

    def stay_with_charges(self):
        stay = self.in_house(nights=2)
        night = stay._tk_post('room', self.type_room._tk_product(), 'Room', 100, night_date=self.today,
                              line=stay.line_ids)
        minibar = stay._tk_post('extra', self.minibar, 'Minibar', 18)
        return stay, night, minibar

    def test_summary(self):
        stay, night, minibar = self.stay_with_charges()
        folio = stay.folio_ids
        minibar.action_correct()
        data = folio.with_user(self.user_front_desk).tk_folio_summary()
        self.assertEqual(data['payer']['name'], self.guest.name)
        self.assertTrue(data['payer']['is_guest'])
        self.assertTrue(data['is_main'])
        self.assertEqual((data['stay']['id'], data['stay']['nights'], data['stay']['folios']), (stay.id, 2, 1))
        self.assertEqual(data['stay']['date_from'], str(self.today))
        self.assertEqual(data['postings'], {'count': 3, 'corrections': 1, 'invoiced': 0})
        self.assertAlmostEqual(data['money']['charges'], 110.0)
        self.assertAlmostEqual(data['money']['balance'], 110.0)
        self.assertEqual(data['money']['paid'], 0)
        company = self.env['tk.resort.folio'].create({'reservation_id': stay.id, 'partner_id': self.agent.id,
                                                      'pays_room': True})
        data = company.with_user(self.user_front_desk).tk_folio_summary()
        self.assertFalse(data['is_main'])
        self.assertFalse(data['payer']['is_guest'])
        self.assertTrue(data['payer']['city_ledger'])
        self.assertEqual(data['routed'], ['Accommodation'])
        with self.assertRaises(UserError, msg="the summary is read with the folio's own rights"):
            folio.with_user(self.user_internal).tk_folio_summary()

    def test_take_payment(self):
        # before anything is posted: the usual deposit (30 % of the stay)
        coming = self.book(start=5, nights=2)
        folio = coming._tk_main_folio()
        action = folio.action_take_payment()
        self.assertEqual(action['res_model'], 'tk.resort.deposit.wizard')
        self.assertNotIn('default_amount', action['context'])
        wizard = Form(self.env['tk.resort.deposit.wizard'].with_context(action['context']))
        self.assertAlmostEqual(wizard.amount, coming.amount_total * 0.3)

        # during the stay: what is still to pay, paid at the desk
        stay, _night, _minibar = self.stay_with_charges()
        folio = stay.folio_ids
        action = folio.with_user(self.user_front_desk).action_take_payment()
        self.assertEqual(action['name'], 'Take Payment')
        self.assertAlmostEqual(action['context']['default_amount'], 129.8)  # 100 + 18, 10 % VAT
        wizard = Form(self.env['tk.resort.deposit.wizard'].with_user(self.user_front_desk).with_context(
            action['context']))
        self.assertAlmostEqual(wizard.amount, 129.8, msg="the balance, not 30 % of the stay")
        wizard.journal_id = self.bank
        wizard.save().action_confirm()
        self.assertTrue(folio.currency_id.is_zero(folio.balance))

        # an invoice waiting for the guest: only what is not invoiced yet goes on a new deposit
        stay = self.in_house(nights=2, unit=self.room_2)
        stay._tk_post('extra', self.minibar, 'Minibar', 100)
        folio = stay.folio_ids
        self.env['tk.resort.deposit.wizard'].create({'folio_id': folio.id, 'amount': 50, 'pay_now': False}).action_confirm()
        action = folio.action_take_payment()
        self.assertAlmostEqual(action['context']['default_amount'], 60.0)  # 110 - 50 on the open deposit
        wizard = self.env['tk.resort.deposit.wizard'].create({'folio_id': folio.id, 'amount': 60,
                                                              'journal_id': self.bank.id})
        self.assertAlmostEqual(wizard.amount_open, 50.0)
        wizard.action_confirm()
        self.assertTrue(folio.currency_id.is_zero(folio.balance), "the open deposit is paid with it")

        # invoiced and closed, still owed: Odoo's payment of the open invoice
        stay = self.in_house(nights=2, unit=self.room_3)
        stay._tk_post('extra', self.minibar, 'Minibar', 40)
        folio = stay.folio_ids
        invoice = folio._tk_invoice()
        self.assertEqual(folio.state, 'closed')
        action = folio.action_take_payment()
        self.assertEqual(action['res_model'], 'account.payment.register')
        self.assertEqual(action['context']['active_ids'], invoice.line_ids.ids)

    def test_a_posting_is_corrected_once(self):
        stay, night, minibar = self.stay_with_charges()
        minibar.action_correct()
        correction = minibar.correction_ids
        self.assertEqual(correction.corrected_id, minibar)
        self.assertEqual(correction.source, 'adjustment')
        self.assertTrue(minibar.is_corrected)
        with self.assertRaises(UserError):
            minibar.action_correct()
        correction.unlink()
        self.assertFalse(minibar.is_corrected, "the correction taken back (same day): the posting stands again")

    def test_correct_several_postings(self):
        stay, night, minibar = self.stay_with_charges()
        folio = stay.folio_ids
        action = folio.with_user(self.user_front_desk).action_tk_correct_postings()
        wizard = self.env[action['res_model']].with_user(self.user_front_desk).with_context(action['context']).create({
            'line_ids': [(6, 0, (night | minibar).ids)]})
        self.assertAlmostEqual(wizard.amount, 129.8)
        wizard.action_confirm()
        self.assertTrue(night.is_corrected and minibar.is_corrected)
        self.assertTrue(folio.currency_id.is_zero(folio.amount_total))
        other = self.in_house(nights=2, unit=self.room_2)
        elsewhere = other._tk_post('extra', self.minibar, 'Minibar', 18)
        wizard = self.env[action['res_model']].with_context(action['context']).create({
            'line_ids': [(6, 0, elsewhere.ids)]})
        with self.assertRaises(UserError, msg="postings of this folio only"):
            wizard.action_confirm()

    def test_move_several_postings(self):
        stay, night, minibar = self.stay_with_charges()
        tax = stay._tk_post('tourist_tax', self.minibar, 'City tax', 2)
        folio = stay.folio_ids
        company = self.env['tk.resort.folio'].create({'reservation_id': stay.id, 'partner_id': self.agent.id})
        action = folio.with_user(self.user_front_desk).action_tk_move_postings()
        wizard = Form(self.env[action['res_model']].with_user(self.user_front_desk).with_context(action['context']))
        self.assertEqual(wizard.folio_id, company, "the only other open folio of the stay")
        wizard.pick = 'room'
        self.assertEqual(wizard.line_ids[:], night)
        wizard.pick = 'all'
        self.assertEqual(len(wizard.line_ids), 3)
        wizard.pick = 'extras'
        self.assertEqual(wizard.line_ids[:], minibar)
        wizard.save().action_move()
        self.assertEqual(minibar.folio_id, company)
        self.assertEqual((night | tax).folio_id, folio)
        self.assertEqual(night.action_tk_move()['context']['default_folio_id'], company.id,
                         "from a row too: the only other open folio")

    def test_the_stays_folios(self):
        """The reservation's Balance button: one folio opens itself, several open as a list."""
        stay, _night, _minibar = self.stay_with_charges()
        action = stay.action_open_folios()
        self.assertEqual((action['view_mode'], action['res_id']), ('form', stay.folio_ids.id))
        self.env['tk.resort.folio'].create({'reservation_id': stay.id, 'partner_id': self.agent.id})
        action = stay.action_open_folios()
        self.assertEqual(action['view_mode'], 'list,form')
        self.assertEqual(stay.folio_ids[0].action_tk_open_reservation()['res_id'], stay.id)

    def test_postings_name_their_day(self):
        _stay, _night, minibar = self.stay_with_charges()
        self.assertIn('Minibar', minibar.display_name)
        self.assertNotEqual(minibar.display_name, 'Minibar', "pickers show the day of a posting")


@tagged('post_install', '-at_install', 'tk_resort')
class TestFolioFormTour(HttpCase):
    """The folio form in the browser: the tour, then the accessibility of its summary and postings."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.prop = env['tk.resort.property'].create({'name': 'Folio Bay', 'code': 'FOB'})
        room = env['tk.resort.unit.type'].create({'name': 'Folio Room', 'code': 'FOR', 'property_id': cls.prop.id})
        unit = env['tk.resort.unit'].create({'name': 'FO-1', 'unit_type_id': room.id})
        plan = env['tk.resort.rate.plan'].create({
            'name': 'Folio Rate', 'code': 'FOR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': room.id, 'price': 100})]})
        guest = env['res.partner'].create({'name': 'Tara Folio', 'email': 'tara@example.com'})
        day = cls.prop.business_date
        cls.stay = env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': room.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2), 'adults': 2})]})
        cls.stay.action_confirm()
        Product = env['product.product']
        spa = Product.create({'name': 'Spa Voucher', 'type': 'service', 'list_price': 50, 'taxes_id': False})
        snack = Product.create({'name': 'Late Snack', 'type': 'service', 'list_price': 10, 'taxes_id': False})
        cls.stay._tk_post('extra', spa, spa.name, 50)
        cls.stay._tk_post('extra', snack, snack.name, 10)
        cls.folio = cls.stay.folio_ids

    def test_folio_tour(self):
        self.start_tour(f'/odoo/action-tk_resort.tk_resort_folio_action/{self.folio.id}', 'tk_resort_folio_tour',
                        login='admin', timeout=180)
        lines = self.folio.line_ids
        self.assertEqual(len(lines), 5, "two postings, a charge, two corrections")
        self.assertEqual(len(lines.filtered('is_corrected')), 2)
        self.assertAlmostEqual(self.folio.balance, 10.0)

    def test_folio_form_accessibility(self):
        """The summary and the postings (day lines, kind pills, marks); Odoo's own fields and list chrome left out."""
        exclude = ['.o_field_many2one', '.o_list_table thead', '.o_field_x2many_list_row_add', '.oe_subtotal_footer',
                   '.o_optional_columns_dropdown', '.o_list_button']
        script = test_accessibility.AXE % {'scope': repr('.o_tk_folio_form .o_form_sheet'), 'before': '', 'after': '',
                                           'exclude': json.dumps(exclude)}
        self.browser_js(f'/odoo/action-tk_resort.tk_resort_folio_action/{self.folio.id}', script,
                        ready="!!document.querySelector('.o_tk_fs .o_tk_fs_money')", login='admin', timeout=90)
