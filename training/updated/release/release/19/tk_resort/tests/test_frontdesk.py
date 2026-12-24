# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64

from odoo.tests import tagged

from .common import TkResortFolioCase

PNG = base64.b64encode(
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00'
    b'\x00\x00\rIDATx\x9cc\xf8\xff\xff?\x00\x05\xfe\x02\xfe\xa75\x81\x84\x00\x00\x00\x00IEND\xaeB`\x82')


@tagged('post_install', '-at_install', 'tk_resort')
class TestCheckInOut(TkResortFolioCase):

    def test_check_in_rules(self):
        early = self.book(start=2, nights=2)
        with self.assertUserError("arrives on"):
            early.action_check_in()
        quote = self.book(start=0, nights=1, state='draft')
        with self.assertUserError("Only confirmed"):
            quote.action_check_in()
        today = self.book(start=0, nights=2)
        self.assertFalse(today.line_ids.unit_id)
        today.action_check_in()
        self.assertTrue(today.line_ids.unit_id, "free units are assigned at check-in")
        self.assertTrue(today.checked_in_at)
        self.assertTrue(today.folio_ids.is_main)

    def test_a_unit_is_chosen_among_the_free_ones(self):
        self.book(start=2, nights=2, unit=self.room_1)
        line = self.env['tk.resort.reservation.line'].new({
            'unit_type_id': self.type_room.id, 'date_from': self.day(3), 'date_to': self.day(4)})
        self.assertNotIn(self.room_1, line.free_unit_ids._origin, "booked those nights")
        self.assertIn(self.room_2, line.free_unit_ids._origin)

    def test_activities_and_spa_of_the_stay(self):
        stay = self.in_house(nights=1)
        action = stay.action_tk_activity_bookings()
        self.assertEqual((action['domain'], action['context']['default_reservation_id']),
                         ([('reservation_id', '=', stay.id)], stay.id))
        self.assertEqual(stay.tk_activity_booking_count, 0)
        self.assertEqual(stay.action_tk_spa_bookings()['context']['default_partner_id'], stay.partner_id.id)

    def test_assign_units_only_when_one_is_missing(self):
        reservation = self.book(start=2, nights=1)
        self.assertTrue(reservation.tk_unassigned)
        reservation.action_assign_units()
        self.assertTrue(reservation.line_ids.unit_id)
        self.assertFalse(reservation.tk_unassigned, "the button hides: nothing left to assign")

    def test_registration_card(self):
        self.property.tk_require_registration = True
        self.property.tk_registration_definition = [
            {'name': 'arrival_flight', 'string': 'Arrival Flight', 'type': 'char'}]
        reservation = self.book(start=0, nights=1)
        with self.assertUserError("registration card"):
            reservation.action_check_in()
        action = reservation.action_registration()
        card = self.env['tk.resort.registration'].browse(action['res_id'])
        self.assertEqual(card.partner_id, self.guest)
        card.write({'document_type': 'passport', 'document_number': 'X1234567',
                    'nationality_id': self.env.ref('base.pt').id, 'marketing_consent': True,
                    'details': {'arrival_flight': 'TP 1234'}})
        self.assertFalse(card.is_complete, "not signed yet")
        card.signature = PNG
        self.assertTrue(card.is_complete)
        self.assertTrue(card.signed_on)
        self.assertEqual(card.details['arrival_flight'], 'TP 1234')
        self.assertEqual(self.guest.tk_nationality_id, self.env.ref('base.pt'), "the profile learns from the card")
        self.assertTrue(self.guest.tk_marketing_consent)
        reservation.action_check_in()
        self.assertEqual(reservation.state, 'checked_in')

    def test_day_use_is_charged_at_check_in(self):
        cabana = self.env['tk.resort.unit.type'].create({'name': 'Cabana', 'code': 'CB',
                                                         'property_id': self.property.id, 'booking_mode': 'day'})
        self.env['tk.resort.unit'].create({'name': 'CB-1', 'unit_type_id': cabana.id})
        self.bar.price_ids = [(0, 0, {'unit_type_id': cabana.id, 'price': 60})]
        reservation = self.book(unit_type=cabana, start=0, nights=1)
        reservation.action_check_in()
        posting = reservation.folio_ids.line_ids.filtered(lambda line: line.source == 'room')
        self.assertEqual((posting.night_date, posting.price_unit), (self.day(0), 60.0))

    def test_normal_check_out_with_the_wizard(self):
        reservation = self.in_house(nights=2)
        self.audit()
        self.audit()
        wizard = self.env['tk.resort.checkout.wizard'].create({'reservation_id': reservation.id})
        self.assertFalse(wizard.early_departure)
        self.assertEqual(len(wizard.settlement_ids), 1)
        wizard.settlement_ids.write({'how': 'pay', 'journal_id': self.bank.id})
        wizard.action_confirm()
        self.assertEqual(reservation.state, 'checked_out')
        self.assertAlmostEqual(reservation.balance, 0.0)
        self.assertAlmostEqual(reservation.folio_ids.invoice_ids.amount_total, 220.0)

    def test_early_departure(self):
        reservation = self.in_house(nights=4)
        self.audit()                                            # night 1 posted; the guest leaves on day 1
        reservation._tk_check_out()
        line = reservation.line_ids
        self.assertEqual((line.date_to, line.nights), (self.day(1), 1))
        self.assertEqual(len(line.night_ids), 1)
        self.assertEqual(reservation.amount_room, 100.0)
        self.assertEqual(self.free(self.type_room, 1, 3), [3, 3, 3], "the nights not stayed are on sale again")
        self.assertAlmostEqual(reservation.folio_ids.amount_total, 110.0)
        self.assertLedgerConsistent()

    def test_leaving_on_arrival_day_pays_one_night(self):
        reservation = self.in_house(nights=3)
        unit = reservation.line_ids.unit_id
        reservation._tk_check_out()
        self.assertEqual(reservation.line_ids.nights, 1)
        self.assertAlmostEqual(reservation.folio_ids.amount_total, 110.0)
        # the night is paid, but the room is empty: it can be sold again tonight (owner's test, 2026-10-21)
        self.assertEqual(reservation.line_ids.tk_released_on, self.today)
        free = self.env['tk.resort.availability']._tk_free_units(unit.unit_type_id, self.today, self.day(1))
        self.assertIn(unit, free)
        tonight = self.book(start=0, nights=1, unit=unit)
        self.assertEqual(tonight.state, 'confirmed')


@tagged('post_install', '-at_install', 'tk_resort')
class TestCheckOutDialog(TkResortFolioCase):
    """The check-out dialog: who leaves, a card per folio (charges, paid, to pay now, the settle choices its payer
    has), and what the desk collects now."""

    def test_each_folio_and_what_to_collect(self):
        reservation = self.in_house(nights=2)
        self.audit()
        self.audit()
        guest_folio = reservation.folio_ids
        guest_folio._tk_create_deposit_invoice(100.0)
        guest_folio._tk_register_payment(self.bank)
        company_folio = self.env['tk.resort.folio'].create({'reservation_id': reservation.id,
                                                           'partner_id': self.agent.id})
        self.env['tk.resort.folio.line'].create({'folio_id': company_folio.id, 'product_id': self.minibar.id,
                                                 'name': 'Minibar', 'price_unit': 18.0, 'source': 'extra'})
        wizard = self.env['tk.resort.checkout.wizard'].create({'reservation_id': reservation.id})
        self.assertEqual((wizard.partner_id, wizard.unit_names, wizard.date_from, wizard.date_to, wizard.nights),
                         (self.guest, reservation.unit_names, self.day(0), self.day(2), 2))
        self.assertFalse(wizard.early_departure)
        self.assertFalse(wizard.nights_to_post, "both nights are posted")
        guest_line = wizard.settlement_ids.filtered(lambda line: line.folio_id == guest_folio)
        company_line = wizard.settlement_ids - guest_line
        self.assertEqual((guest_line.amount_total, guest_line.amount_paid, guest_line.balance), (220.0, 100.0, 120.0))
        self.assertTrue(guest_line.is_main)
        self.assertEqual((guest_line.how, guest_line.how_available), ('pay', 'pay,open'),
                         "no city ledger for a guest without direct billing, no eWallet without one")
        self.assertEqual((company_line.how, company_line.how_available), ('ledger', 'pay,ledger,open'))
        self.assertFalse(company_line.journal_id)
        self.assertAlmostEqual(wizard.amount_to_collect, 120.0, msg="the city ledger is not collected now")
        company_line.how = 'pay'
        company_line._onchange_how_journal()
        self.assertEqual(company_line.journal_id, wizard._tk_default_journal(), "Pay Now proposes the desk's cash")
        self.assertAlmostEqual(wizard.amount_to_collect, 120.0 + company_line.balance)
        guest_line.how = 'open'
        self.assertAlmostEqual(wizard.amount_to_collect, company_line.balance, msg="left open: not collected now")
        wizard.action_confirm()
        self.assertEqual(reservation.state, 'checked_out')
        self.assertAlmostEqual(company_folio.balance, 0.0)
        self.assertAlmostEqual(guest_folio.balance, 120.0)

    def test_nights_not_posted_yet(self):
        arriving = self.in_house(nights=2)
        wizard = self.env['tk.resort.checkout.wizard'].create({'reservation_id': arriving.id})
        self.assertTrue(wizard.early_departure)
        self.assertTrue(wizard.nights_to_post, "leaving on the arrival day: its night is posted at check-out")
        self.audit()
        wizard = self.env['tk.resort.checkout.wizard'].create({'reservation_id': arriving.id})
        self.assertTrue(wizard.early_departure)
        self.assertFalse(wizard.nights_to_post, "the night stayed is posted; the later one is not charged")

    def test_the_dialog_view(self):
        arch = self.env['tk.resort.checkout.wizard'].get_views([(False, 'form')])['views']['form']['arch']
        for part in ('widget="tk_settle_choice"', 'name="journal_id"', 'name="card_id"', 'o_tk_co_print',
                     'name="amount_to_collect"'):
            self.assertIn(part, arch)


@tagged('post_install', '-at_install', 'tk_resort')
class TestRoomMove(TkResortFolioCase):

    def test_move_mid_stay_keeps_prices(self):
        reservation = self.book(start=0, nights=4, unit=self.room_1)
        reservation.line_ids.night_ids.sorted('date')[3].amount = 70      # a discount on the last night
        reservation.action_check_in()
        self.audit()
        self.audit()                                           # two nights in R-1, business date day 2
        line = reservation.line_ids
        Wizard = self.env['tk.resort.room.move.wizard']
        preview = Wizard.new({'line_id': line.id})
        self.assertEqual(preview.move_date, self.day(2))
        self.assertIn(self.room_2, preview.free_unit_ids._origin)
        self.assertNotIn(self.room_1, preview.free_unit_ids._origin)
        Wizard.create({'line_id': line.id, 'unit_id': self.room_2.id, 'reason': 'Air conditioning broken'}).action_confirm()
        first, second = reservation.line_ids.sorted('date_from')
        self.assertEqual((first.unit_id, first.date_from, first.date_to), (self.room_1, self.day(0), self.day(2)))
        self.assertEqual((second.unit_id, second.date_from, second.date_to), (self.room_2, self.day(2), self.day(4)))
        self.assertEqual(second.night_ids.sorted('date').mapped('amount'), [100.0, 70.0], "prices travel with the nights")
        self.assertEqual(reservation.amount_room, 370.0)
        self.assertEqual(first.state, 'checked_in')
        self.assertEqual(len(reservation.folio_ids.line_ids.filtered(lambda p: p.source == 'room')), 2,
                         "nights already posted stay on the first unit")
        self.assertEqual(self.free(self.type_room, 2, 1), [2])
        self.audit()
        self.assertEqual(reservation.folio_ids.line_ids.filtered(lambda p: p.night_date == self.day(2)).reservation_line_id,
                         second)
        self.assertLedgerConsistent()

    def test_move_before_arrival_changes_the_unit(self):
        reservation = self.book(start=5, nights=2, unit=self.room_1)
        moved = reservation.line_ids._tk_move(self.room_3)
        self.assertEqual(moved, reservation.line_ids)
        self.assertEqual(reservation.line_ids.unit_id, self.room_3)
        with self.assertUserError("already booked"):
            self.book(start=5, nights=1, unit=self.room_3)
