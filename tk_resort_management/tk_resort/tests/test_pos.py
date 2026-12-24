# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import uuid
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import HttpCase, new_test_user, tagged

from .common import TkResortFolioCase

PIXEL = b'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='


def setup_outlet(env, property_, taxes):
    """A pool bar selling a Tk Test Mojito (12) and a Tk Test Steak (30), with cash and Charge to Room; an all-inclusive package
    covering one cocktail per guest per day."""
    Category = env['product.category']
    drinks = Category.create({'name': 'Bar Drinks'})
    food = Category.create({'name': 'Bar Food'})
    Product = env['product.product']
    mojito = Product.create({'name': 'Tk Test Mojito', 'categ_id': drinks.id, 'list_price': 12, 'available_in_pos': True,
                             'taxes_id': [(6, 0, taxes.ids)]})
    steak = Product.create({'name': 'Tk Test Steak', 'categ_id': food.id, 'list_price': 30, 'available_in_pos': True,
                            'taxes_id': [(6, 0, taxes.ids)]})
    cash_journal = env['account.journal'].create({'name': 'Pool Bar Cash', 'type': 'cash', 'code': 'PBC'})
    cash = env['pos.payment.method'].create({'name': 'Cash', 'journal_id': cash_journal.id})
    config = env['pos.config'].create({'name': 'Pool Bar', 'payment_method_ids': [(6, 0, cash.ids)],
                                       'tk_property_id': property_.id})
    config.action_tk_setup_room_charge()
    package = env['tk.resort.package'].create({
        'name': 'All Inclusive', 'meal_plan_id': env.ref('tk_resort.meal_plan_ai').id,
        'entitlement_ids': [(0, 0, {'name': 'Cocktails', 'categ_ids': [(6, 0, drinks.ids)], 'quantity': 1})]})
    return {'mojito': mojito, 'steak': steak, 'cash': cash, 'config': config, 'package': package,
            'room': config.payment_method_ids.filtered('tk_charge_to_room')}


@tagged('post_install', '-at_install', 'tk_resort')
class TestPosRoomCharge(TkResortFolioCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        outlet = setup_outlet(cls.env, cls.property, cls.vat)
        for key, value in outlet.items():
            setattr(cls, key, value)
        cls.bar.package_id = cls.package
        cls.bartender = new_test_user(cls.env, login='tkr_bartender', groups='point_of_sale.group_pos_user')

    def setUp(self):
        super().setUp()
        self.stay = self.in_house(nights=2, unit=self.room_1, adults=2)
        self.config.open_ui()
        self.session = self.config.current_session_id
        self.session.set_opening_control(0, None)

    def order(self, lines, payments, stay=None):
        """Sync an order as the till sends it: lines (product, quantity, covered), payments (method, amount)."""
        currency = self.session.currency_id
        ui_lines = []
        for product, quantity, covered in lines:
            discount = covered / quantity * 100 if covered else 0.0
            taxes = product.taxes_id
            values = taxes.compute_all(product.lst_price * (1 - discount / 100), currency, quantity)
            ui_lines.append((0, 0, {
                'product_id': product.id, 'qty': quantity, 'price_unit': product.lst_price, 'discount': discount,
                'tk_covered': covered, 'tax_ids': [(6, 0, taxes.ids)], 'full_product_name': product.name,
                'price_subtotal': values['total_excluded'], 'price_subtotal_incl': values['total_included'],
            }))
        total = currency.round(sum(line[2]['price_subtotal_incl'] for line in ui_lines))
        payment_lines = [(0, 0, {'amount': total if amount is None else amount, 'payment_method_id': method.id,
                                 'name': fields.Datetime.now()}) for method, amount in payments]
        uid = str(uuid.uuid4())
        self.env['pos.order'].sync_from_ui([{
            'uuid': uid, 'name': f'Order {uid[:8]}', 'session_id': self.session.id, 'user_id': self.env.uid,
            'pricelist_id': self.config.pricelist_id.id, 'lines': ui_lines, 'payment_ids': payment_lines,
            'amount_tax': total - sum(line[2]['price_subtotal'] for line in ui_lines), 'amount_total': total,
            'amount_paid': sum(p[2]['amount'] for p in payment_lines), 'amount_return': 0,
            'date_order': fields.Datetime.to_string(fields.Datetime.now()), 'to_invoice': False,
            'last_order_preparation_change': '{}',
            'tk_stay_ref': stay.id if stay else 0, 'tk_stay_label': stay._tk_summary() if stay else False,
        }])
        return self.env['pos.order'].search([('uuid', '=', uid)])

    def outlet_postings(self):
        return self.stay.folio_ids.line_ids.filtered(lambda posting: posting.source == 'outlet')

    def test_setup_once_per_company(self):
        journal = self.room.journal_id
        account = self.room._tk_room_charge_account()
        self.assertEqual((journal.type, account.account_type), ('bank', 'asset_current'))
        self.assertTrue(self.config.tk_room_charge_enabled)
        other = self.env['pos.config'].create({'name': 'Beach Grill', 'payment_method_ids': [(6, 0, [])]})
        other.action_tk_setup_room_charge()
        self.assertEqual(other.payment_method_ids, self.room, "one Charge to Room method per company")

    def test_the_till_finds_the_guest_and_the_package(self):
        Order = self.env['pos.order'].with_user(self.bartender)
        found = Order.tk_resort_find_stays(self.config.id, self.stay.tk_pass_token)
        self.assertEqual(found, [{'id': self.stay.id, 'label': 'R-1 · Ines Duarte · AI'}])
        self.assertEqual(Order.tk_resort_find_stays(self.config.id, 'R-1')[0]['id'], self.stay.id)
        covered = Order.tk_resort_cover(self.config.id, self.stay.id, [
            {'product_id': self.mojito.id, 'quantity': 3, 'price_unit': 12},
            {'product_id': self.steak.id, 'quantity': 1, 'price_unit': 30}])
        self.assertEqual(covered, [2, 0], "one cocktail per guest, no steak")
        with self.assertRaises(AccessError):
            self.env['pos.order'].with_user(self.user_resort).tk_resort_find_stays(self.config.id, 'R-1')

    def test_charge_to_room_and_redemption(self):
        order = self.order([(self.mojito, 3, 2), (self.steak, 1, 0)], [(self.room, None)], stay=self.stay)
        self.assertEqual((order.state, order.tk_reservation_id, order.tk_charged), ('paid', self.stay, True))
        redemption = self.stay.tk_redemption_ids
        self.assertEqual((redemption.product_id, redemption.quantity, redemption.amount, redemption.outlet_id),
                         (self.mojito, 2.0, 24.0, self.config))
        postings = self.outlet_postings()
        self.assertEqual(sorted(postings.mapped(lambda p: (p.name, p.price_unit))),
                         [('1 × Tk Test Mojito', 13.2), ('1 × Tk Test Steak', 33.0),
                          ('2 × Tk Test Mojito (included: All Inclusive)', 0.0)],
                         "what the package gave is on the folio at no charge, the rest at its price")
        self.assertFalse(postings.tax_ids, "taxed once, by the outlet")
        self.assertEqual(postings.account_id, self.room._tk_room_charge_account())
        self.assertEqual((postings.outlet_id, set(postings.mapped('origin'))), (self.config, {order.name}))
        leakage = self.env['tk.resort.leakage.report'].search([('reservation_id', '=', self.stay.id)])
        self.assertEqual(sorted(leakage.mapped(lambda r: (r.kind, r.product_id.name, r.quantity, r.amount))),
                         [('included', 'Tk Test Mojito', 2.0, 24.0), ('paid', 'Tk Test Mojito', 1.0, 13.2),
                          ('paid', 'Tk Test Steak', 1.0, 33.0)])

    def test_part_cash_part_room(self):
        order = self.order([(self.steak, 2, 0)], [(self.cash, 20.0), (self.room, 46.0)], stay=self.stay)
        posting = self.outlet_postings()
        self.assertEqual((posting.price_unit, posting.name), (46.0, f'Pool Bar, order {order.name}'))

    def test_a_guest_gone_cannot_be_charged(self):
        self.audit()
        self.audit()
        self.stay._tk_check_out()
        with self.assertUserError('not in house'):
            self.order([(self.steak, 1, 0)], [(self.room, None)], stay=self.stay)

    def test_accounted_once(self):
        """The outlet books the sale and its tax at closing; the guest's invoice clears Room Charges."""
        self.order([(self.mojito, 3, 2), (self.steak, 1, 0)], [(self.room, None)], stay=self.stay)
        self.session.post_closing_cash_details(0)
        self.session.close_session_from_ui()
        self.audit()
        self.audit()
        self.stay._tk_check_out({folio.id: ('pay', self.bank) for folio in self.stay.folio_ids})
        account = self.room._tk_room_charge_account()
        lines = self.env['account.move.line'].search([('account_id', '=', account.id), ('parent_state', '=', 'posted')])
        self.assertAlmostEqual(sum(lines.mapped('debit')), 46.2)
        self.assertAlmostEqual(sum(lines.mapped('balance')), 0.0, msg="Room Charges to Folios is cleared")
        invoice_lines = self.stay.folio_ids.invoice_ids.invoice_line_ids.filtered(lambda l: l.account_id == account)
        self.assertEqual((len(invoice_lines), invoice_lines.tax_ids), (3, self.env['account.tax']))
        self.assertEqual(sorted(invoice_lines.mapped('price_unit')), [0.0, 13.2, 33.0],
                         "what the package gave is on the invoice too, at no charge")

    def test_room_service_from_the_unit(self):
        admin = self.env.ref('base.user_admin')
        self.property.write({'image_1920': PIXEL, 'logo': PIXEL})
        service = self.env['pos.config'].create({'name': 'In-Room Dining', 'payment_method_ids': [(6, 0, [])],
                                                 'tk_property_id': self.property.id})
        action = service.with_user(admin).action_tk_room_service()
        self.assertTrue(action, "the QR cards to print")
        # the guests' menu looks like the resort: its photo in place of Odoo's samples, its logo and name
        home = service.self_ordering_image_home_ids
        self.assertEqual((len(home), home.name, home.public, bool(home.datas)), (1, self.property.name, True, True))
        self.assertEqual(service.self_ordering_image_brand_name, self.property.name)
        self.assertTrue(service.self_ordering_image_brand)
        mine = self.env['ir.attachment'].create({'name': 'Our terrace', 'datas': PIXEL, 'res_model': 'pos.config'})
        service.self_ordering_image_home_ids = mine
        service._tk_room_service_look()
        self.assertEqual(service.self_ordering_image_home_ids, mine, "the resort's own pictures stay")
        floor = self.env['restaurant.floor'].search([('tk_room_service', '=', True), ('pos_config_ids', 'in', service.id)])
        self.assertIn(self.room_1, floor.table_ids.tk_unit_id)
        self.assertEqual((service.self_ordering_mode, service.module_pos_restaurant), ('mobile', True))
        service.with_user(admin).action_tk_room_service()
        self.assertEqual(len(floor.table_ids), len(set(floor.table_ids.tk_unit_id)), "a table per unit, once")
        service.action_tk_setup_room_charge()
        service.open_ui()
        table = floor.table_ids.filtered(lambda t: t.tk_unit_id == self.room_1)
        order = self.env['pos.order'].create({
            'session_id': service.current_session_id.id, 'self_ordering_table_id': table.id, 'amount_tax': 0,
            'amount_total': 0, 'amount_paid': 0, 'amount_return': 0})
        self.assertEqual((order.tk_stay_ref, order.tk_stay_label), (self.stay.id, 'R-1 · Ines Duarte · AI'))
        html = self.env['ir.actions.report']._render_qweb_html('tk_resort.report_room_service_qr', floor.ids)[0].decode()
        self.assertIn('R-1', html)
        self.assertIn(f'/pos-self/{service.id}?access_token=', service._tk_room_service_cards(floor)[0]['url'])


@tagged('post_install', '-at_install', 'tk_resort')
class TestPosTour(HttpCase):
    """Phase 5 exit in the till: an all-inclusive guest's mojito is redeemed, the steak charged to the room, and
    the leakage report shows both."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env.company
        if not cls.env['account.journal'].search_count([('type', '=', 'sale'), ('company_id', '=', company.id)]):
            cls.env['account.chart.template'].try_loading('generic_coa', company, install_demo=False)
        prop = cls.env['tk.resort.property'].create({'name': 'Tour Bay', 'code': 'TBAY'})
        unit_type = cls.env['tk.resort.unit.type'].create({'name': 'Tour Suite', 'code': 'TSU', 'property_id': prop.id})
        unit = cls.env['tk.resort.unit'].create({'name': 'TOUR-1', 'unit_type_id': unit_type.id})
        outlet = setup_outlet(cls.env, prop, cls.env['account.tax'])
        cls.config, cls.mojito, cls.steak = outlet['config'], outlet['mojito'], outlet['steak']
        plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Tour All Inclusive', 'code': 'TAI', 'property_id': prop.id, 'package_id': outlet['package'].id,
            'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 300})]})
        guest = cls.env['res.partner'].create({'name': 'Tour Guest'})
        day = prop.business_date
        cls.stay = cls.env['tk.resort.reservation'].create({
            'property_id': prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2), 'adults': 2})]})
        cls.stay.action_confirm()
        cls.stay.action_check_in()

    def test_all_inclusive_guest_at_the_bar(self):
        self.config.with_user(self.env.ref('base.user_admin')).open_ui()
        self.start_tour(f'/pos/ui/{self.config.id}', 'tk_resort_pos_room_charge_tour', login='admin', timeout=180)
        order = self.env['pos.order'].search([('config_id', '=', self.config.id)])
        self.assertEqual((order.state, order.tk_reservation_id, order.amount_total), ('paid', self.stay, 30.0))
        self.assertEqual(self.stay.tk_redemption_ids.mapped(lambda r: (r.product_id, r.amount)), [(self.mojito, 12.0)])
        posting = self.stay.folio_ids.line_ids.filtered(lambda p: p.source == 'outlet' and p.price_unit)
        self.assertEqual((posting.name, posting.price_unit), ('1 × Tk Test Steak', 30.0))
        leakage = self.env['tk.resort.leakage.report'].search([('reservation_id', '=', self.stay.id)])
        self.assertEqual(sorted(leakage.mapped(lambda r: (r.kind, r.product_id.name, r.amount))),
                         [('included', 'Tk Test Mojito', 12.0), ('paid', 'Tk Test Steak', 30.0)])

    def test_an_entitlement_of_products_covers_only_them(self):
        """Products named on the entitlement are free; the others (same category or not) are charged."""
        beer = self.env['product.product'].create({'name': 'Tk Test Beer', 'categ_id': self.mojito.categ_id.id,
                                                   'list_price': 7, 'available_in_pos': True, 'taxes_id': [(5, 0, 0)]})
        entitlement = self.stay.tk_package_ids.entitlement_ids
        entitlement.write({'categ_ids': [(5, 0, 0)], 'product_ids': [(6, 0, self.mojito.ids)]})
        self.config.with_user(self.env.ref('base.user_admin')).open_ui()
        self.start_tour(f'/pos/ui/{self.config.id}', 'tk_resort_pos_product_entitlement_tour', login='admin',
                        timeout=180)
        order = self.env['pos.order'].search([('config_id', '=', self.config.id)])
        self.assertEqual(order.amount_total, 37.0, "beer and steak are paid")
        self.assertEqual(self.stay.tk_redemption_ids.product_id, self.mojito)
        self.assertNotIn(beer, self.stay.tk_redemption_ids.product_id)
