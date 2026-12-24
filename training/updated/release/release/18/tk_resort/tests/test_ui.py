# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta

from odoo.tests import HttpCase, tagged


@tagged('post_install', '-at_install', 'tk_resort')
class TestSetupTour(HttpCase):
    # the tour clicks the last menus of the bar (Configuration, Units): at 1366 pixels, Odoo Enterprise with demo data
    # (wider icons, the company switcher) moves them into the bar's "+" menu
    browser_size = '1920,1080'

    def test_manager_sets_up_a_resort_in_the_ui(self):
        """Phase 1 exit: property, unit type and unit created by clicking, as the admin (a resort manager)."""
        self.start_tour('/odoo', 'tk_resort_setup_tour', login='admin', timeout=180)
        prop = self.env['tk.resort.property'].search([('code', '=', 'TTR')])
        self.assertEqual((prop.name, prop.city), ('Treetop Retreat', 'Monteverde'))
        unit = self.env['tk.resort.unit'].search([('name', '=', 'CTH-1')])
        self.assertEqual(unit.unit_type_id.name, 'Canopy Treehouse')
        self.assertEqual(unit.floor, 'Canopy')
        self.assertEqual(unit.unit_type_id.bed_setup, '1 King bed')


@tagged('post_install', '-at_install', 'tk_resort')
class TestBookingTours(HttpCase):
    """Phase 2: book through the search; change a price on the grid (as the admin, a resort manager)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # sequence 0: the first property, so the wizard and the grid open on it
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Tour Lagoon', 'code': 'TOUR', 'sequence': 0})
        cls.unit_type = cls.env['tk.resort.unit.type'].create({
            'name': 'Tour Room', 'code': 'TRM', 'property_id': cls.prop.id, 'sequence': 0})
        cls.env['tk.resort.unit'].create([{'name': f'TR-{i}', 'unit_type_id': cls.unit_type.id} for i in (1, 2)])
        cls.bar = cls.env['tk.resort.rate.plan'].create({
            'name': 'Tour Rate', 'code': 'TBAR', 'property_id': cls.prop.id, 'sequence': 0,
            'price_ids': [(0, 0, {'unit_type_id': cls.unit_type.id, 'price': 180})]})
        cls.env['tk.resort.rate.plan'].create({
            'name': 'Tour Non-refundable', 'code': 'TNR', 'property_id': cls.prop.id, 'plan_type': 'derived',
            'parent_id': cls.bar.id, 'adjustment_value': -10, 'rounding': 1, 'sequence': 1})
        cls.guest = cls.env['res.partner'].create({'name': 'Tour Guest', 'email': 'tour.guest@example.com'})

    def test_book_through_the_search(self):
        self.start_tour('/odoo', 'tk_resort_booking_tour', login='admin', timeout=180)
        reservation = self.env['tk.resort.reservation'].search([('partner_id', '=', self.guest.id)])
        self.assertEqual(reservation.state, 'confirmed')
        self.assertEqual(reservation.line_ids.unit_type_id, self.unit_type)
        self.assertEqual(reservation.amount_room, 180.0)

    def test_change_a_price_on_the_grid(self):
        self.start_tour('/odoo', 'tk_resort_rate_grid_tour', login='admin', timeout=180)
        rates = self.env['tk.resort.rate'].search([('rate_plan_id', '=', self.bar.id)])
        day = self.prop.business_date
        self.assertEqual({rate.date: rate.price for rate in rates},
                         {day: 222.0, day + timedelta(days=1): 199.0, day + timedelta(days=2): 199.0,
                          day + timedelta(days=3): 199.0}, "one day typed in, then three dragged across")


@tagged('post_install', '-at_install', 'tk_resort')
class TestFrontDeskTour(HttpCase):
    """Phase 3: the tape chart opens a stay, which is checked in from its form."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # sequence -1: the first property, so the chart opens on it
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Desk Lagoon', 'code': 'DESK', 'sequence': -1})
        cls.unit_type = cls.env['tk.resort.unit.type'].create({
            'name': 'Desk Room', 'code': 'DKR', 'property_id': cls.prop.id, 'sequence': 0})
        cls.unit = cls.env['tk.resort.unit'].create({'name': 'DK-1', 'unit_type_id': cls.unit_type.id, 'sequence': 0})
        cls.env['tk.resort.unit'].create({'name': 'DK-2', 'unit_type_id': cls.unit_type.id, 'sequence': 1})
        plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Desk Rate', 'code': 'DBAR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.unit_type.id, 'price': 150})]})
        cls.guest = cls.env['res.partner'].create({'name': 'Desk Guest', 'email': 'desk.guest@example.com'})
        day = cls.prop.business_date
        cls.reservation = cls.env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': cls.guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': cls.unit_type.id, 'unit_id': cls.unit.id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2)})]})
        cls.reservation.action_confirm()

    def test_check_out_from_the_form(self):
        """Through the check-out dialog, as the desk does it (not only its Python method)."""
        self.guest.tk_city_ledger = True  # settled on the city ledger: no cash journal needed in the test
        self.reservation.action_check_in()
        url = f'/odoo/action-tk_resort.tk_resort_reservation_action/{self.reservation.id}'
        self.start_tour(url, 'tk_resort_check_out_tour', login='admin', timeout=180)
        self.assertEqual(self.reservation.state, 'checked_out')

    def test_the_desk_stays(self):
        """Arrivals: the guest's card checks in in one click; the strip opens In House, where the VIP flag filters
        the cards; the list shows the same stays."""
        self.guest.tk_vip_level_id = self.env['tk.resort.vip.level'].create({'name': 'Desk Gold'})
        self.start_tour('/odoo/action-tk_resort.tk_resort_arrivals_action', 'tk_resort_stays_board_tour',
                        login='admin', timeout=180)
        self.assertEqual(self.reservation.state, 'checked_in')

    def test_check_in_from_the_tape_chart(self):
        self.start_tour('/odoo', 'tk_resort_tape_chart_tour', login='admin', timeout=180)
        self.assertEqual(self.reservation.state, 'checked_in')
        self.assertTrue(self.reservation.folio_ids)


@tagged('post_install', '-at_install', 'tk_resort')
class TestNightAuditTour(HttpCase):
    """The night audit wizard: a stay that should have left blocks the close; once it is out, the day closes."""
    wizard_url = '/odoo/action-tk_resort.tk_resort_night_audit_wizard_action'

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # sequence -20: the first property, so the wizard opens on it
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Night Cove', 'code': 'NCOV', 'sequence': -20})
        unit_type = cls.env['tk.resort.unit.type'].create({'name': 'Cove Room', 'code': 'NCR', 'property_id': cls.prop.id})
        units = cls.env['tk.resort.unit'].create([{'name': f'NC-{i}', 'unit_type_id': unit_type.id} for i in (1, 2)])
        plan = cls.env['tk.resort.rate.plan'].create({
            'name': 'Cove Rate', 'code': 'NCBR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 120})]})
        day = cls.prop.business_date

        def stay(name, unit, start, end):
            guest = cls.env['res.partner'].create({'name': name, 'tk_city_ledger': True})
            reservation = cls.env['tk.resort.reservation'].create({
                'property_id': cls.prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
                'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                     'date_from': day + timedelta(days=start), 'date_to': day + timedelta(days=end)})]})
            reservation.action_confirm()
            reservation.action_check_in()
            return reservation

        cls.leaver = stay('Late Leaver', units[0], 0, 1)
        cls.sleeper = stay('Sound Sleeper', units[1], 0, 3)
        # the first night closed: the leaver should now leave, the sleeper stays in house
        cls.env['tk.resort.night.audit']._tk_run(cls.prop)

    def test_a_departure_blocks_the_close(self):
        self.start_tour(self.wizard_url, 'tk_resort_night_audit_blocked_tour', login='admin', timeout=180)
        self.assertEqual(self.prop.business_date, self.leaver.date_to, "nothing closed while a departure blocks")

    def test_close_the_day(self):
        self.leaver._tk_check_out()
        self.start_tour(self.wizard_url, 'tk_resort_night_audit_close_tour', login='admin', timeout=180)
        audit = self.env['tk.resort.night.audit'].search([('property_id', '=', self.prop.id)], limit=1)
        self.assertEqual((audit.business_date, audit.nights_posted, audit.automatic), (self.leaver.date_to, 1, False))
