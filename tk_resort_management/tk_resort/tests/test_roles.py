# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime

from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import Form, new_test_user, tagged

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestRevenueManager(TkResortFolioCase):
    """The revenue manager prices and books, reads the services; the front desk's work (check-in and out, folios,
    payments) and housekeeping are not theirs (owner, 2026-10-27)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.revenue = new_test_user(cls.env, login='tkr_revenue_role', groups='tk_resort.group_tk_resort_revenue')

    def menus(self, user):
        visible = self.env['ir.ui.menu'].with_user(user)._visible_menu_ids()
        return {xmlid for xmlid in (
            'tk_resort.tk_resort_menu_reservations_top', 'tk_resort.tk_resort_menu_new_booking',
            'tk_resort.tk_resort_menu_guests_top', 'tk_resort.tk_resort_menu_rates', 'tk_resort.tk_resort_menu_services',
            'tk_resort.tk_resort_menu_activity_sessions', 'tk_resort.tk_resort_menu_fd_billing',
            'tk_resort.tk_resort_menu_fd_audit', 'tk_resort.tk_resort_menu_housekeeping',
        ) if self.env.ref(xmlid).id in visible}

    def test_books_without_running_the_desk(self):
        Reservation = self.env['tk.resort.reservation'].with_user(self.revenue)
        reservation = Reservation.create({
            'property_id': self.property.id, 'partner_id': self.guest.id, 'rate_plan_id': self.bar.id,
            'line_ids': [(0, 0, {'unit_type_id': self.type_room.id, 'rate_plan_id': self.bar.id,
                                 'date_from': self.day(10), 'date_to': self.day(13), 'adults': 2})]})
        reservation.action_confirm()
        self.assertEqual(reservation.state, 'confirmed')
        guest = self.env['res.partner'].with_user(self.revenue).create({'name': 'Walk-in Corporate'})
        self.assertTrue(guest, "a new guest can be booked")
        # cancelled inside the policy: the fee reaches the folio, although the revenue manager has no folio rights
        self.property.business_date = self.day(9)
        self.env['tk.resort.cancel.wizard'].with_user(self.revenue).create(
            {'reservation_id': reservation.id, 'reason': 'Plans changed'}).action_confirm()
        self.assertEqual((reservation.state, reservation.cancel_fee), ('cancelled', 100.0))
        self.assertEqual(reservation.sudo().folio_ids.line_ids.mapped('price_unit'), [100.0])
        # the money and the stay stay at the front desk
        for model in ('tk.resort.folio', 'tk.resort.folio.line', 'tk.resort.checkout.wizard', 'tk.resort.registration',
                      'tk.resort.spa.booking', 'tk.resort.activity.booking'):
            with self.subTest(model=model), self.assertRaises(AccessError):
                self.env[model].with_user(self.revenue).check_access('create')
        self.assertFalse(self.revenue.has_group('tk_resort.group_tk_resort_front_desk'))

    def test_menus_of_each_role(self):
        self.assertEqual(self.menus(self.revenue), {
            'tk_resort.tk_resort_menu_reservations_top', 'tk_resort.tk_resort_menu_new_booking',
            'tk_resort.tk_resort_menu_guests_top', 'tk_resort.tk_resort_menu_rates', 'tk_resort.tk_resort_menu_services',
            'tk_resort.tk_resort_menu_activity_sessions'})
        self.assertNotIn('tk_resort.tk_resort_menu_rates', self.menus(self.user_front_desk))
        self.assertIn('tk_resort.tk_resort_menu_fd_billing', self.menus(self.user_front_desk))
        self.assertTrue(self.user_manager.has_group('tk_resort.group_tk_resort_front_desk'), "the manager does both")


@tagged('post_install', '-at_install', 'tk_resort')
class TestRoleAccess(TkResortFolioCase):
    """What each role opens and does without an access error (owner's tests, 2026-10-27)."""

    def resort_menus(self, role):
        user = new_test_user(self.env, login=f'tkr_menu_{role}', groups=f'tk_resort.group_tk_resort_{role}')
        menus = self.env['ir.ui.menu'].with_user(user).load_menus(False)
        root = self.env.ref('tk_resort.tk_resort_menu_root').id
        return {menus[child]['name'] for child in menus[root]['children']}

    def test_a_housekeeper_sees_their_work_not_the_front_desk(self):
        menus = self.resort_menus('housekeeping')
        self.assertIn('Housekeeping', menus)
        self.assertNotIn('Front Desk', menus)
        for role in ('hk_supervisor', 'maintenance', 'front_desk', 'user'):
            self.assertIn('Front Desk', self.resort_menus(role), role)

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        features = ',tk_resort.group_tk_resort_feature_activities,tk_resort.group_tk_resort_feature_spa'
        cls.users = {role: new_test_user(cls.env, login=f'tkr_role_{role}',
                                         groups=f'tk_resort.group_tk_resort_{role}{features}')
                     for role in ('maintenance', 'activities', 'hk_supervisor', 'front_desk', 'manager')}
        cls.therapist = cls.env['hr.employee'].create({'name': 'Mira Spa', 'resource_calendar_id': False})
        cls.massage = cls.env['product.product'].create({'name': 'Massage', 'type': 'service', 'list_price': 90})
        cls.activity = cls.env['tk.resort.activity'].create({'name': 'Reef Walk', 'property_id': cls.property.id,
                                                             'product_id': cls.massage.id})
        cls.request_type = cls.env['tk.resort.request.type'].create({'name': 'Extra pillows', 'team': 'housekeeping'})

    def test_everyone_opens_the_stay_its_folio_and_takes_a_request(self):
        stay = self.in_house()
        stay._tk_post('extra', self.minibar, 'Minibar', 18)
        for role, user in self.users.items():
            with self.subTest(role=role):
                Form(stay.with_user(user))
                Form(stay.folio_ids[:1].with_user(user))
                self.env['tk.resort.guest.request'].with_user(user).create(
                    {'reservation_id': stay.id, 'type_id': self.request_type.id, 'description': role})
        self.assertEqual(len(stay.request_ids), len(self.users))

    def test_the_stay_buttons_of_each_role(self):
        stay = self.in_house()

        def buttons(user):
            arch = stay.with_user(user).get_views([[False, 'form']])['views']['form']['arch']
            return {button.get('name') for button in etree.fromstring(arch).iter('button')}
        for role, guest_app, services in (('front_desk', True, True), ('activities', False, True),
                                          ('hk_supervisor', False, False), ('maintenance', False, False),
                                          ('manager', True, True)):
            with self.subTest(role=role):
                user = self.users[role]
                self.assertEqual('action_open_guest_app' in buttons(user), guest_app)
                self.assertEqual(stay.with_user(user).tk_books_services, services)

    def test_the_housekeeping_board_from_the_menu(self):
        action = self.env.ref('tk_resort.tk_resort_hk_board_server_action')
        for role in ('maintenance', 'hk_supervisor', 'front_desk'):
            with self.subTest(role=role):
                self.assertEqual(action.with_user(self.users[role]).run()['res_model'], 'tk.resort.hk.task')

    def test_the_front_desk_opens_an_owner_contract(self):
        owner = self.env['res.partner'].create({'name': 'Villa Owner'})
        contract = self.env['tk.resort.owner.contract'].create({
            'owner_id': owner.id, 'property_id': self.property.id, 'unit_ids': [(6, 0, self.villa.ids)]})
        form = Form(contract.with_user(self.users['front_desk']))
        self.assertEqual(form.owner_id, owner)
        arch = contract.with_user(self.users['front_desk']).get_views([[False, 'form']])['views']['form']['arch']
        self.assertNotIn('action_open_statements', arch, "statements are the revenue manager's")

    def test_treatments_and_sessions_with_their_staff(self):
        for role in ('activities', 'manager'):
            with self.subTest(role=role):
                user = self.users[role]
                treatment = Form(self.env['tk.resort.spa.treatment'].with_user(user))
                treatment.name = f'Massage by {role}'
                treatment.product_id = self.massage
                treatment.therapist_ids.add(self.therapist)
                self.assertEqual(treatment.save().therapist_ids, self.therapist)
                session = Form(self.env['tk.resort.activity.session'].with_user(user))
                session.activity_id = self.activity
                session.start = datetime(2027, 3, 5, 8, 0) if role == 'manager' else datetime(2027, 3, 6, 8, 0)
                session.guide_ids.add(self.therapist)
                self.assertEqual(session.save().guide_ids, self.therapist)

    def test_the_supervisor_deletes_a_found_item(self):
        item = self.env['tk.resort.lost.found'].create({'description': 'Blue umbrella', 'property_id': self.property.id})
        item.with_user(self.users['hk_supervisor']).unlink()
        self.assertFalse(item.exists())
        other = self.env['tk.resort.lost.found'].create({'description': 'Sandals', 'property_id': self.property.id})
        with self.assertRaises(AccessError):
            other.with_user(self.user_housekeeping).unlink()
