# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The day boards in the browser: the spa's tour (the day turns, a treatment done from its card) and the
accessibility of the three boards (spa bookings, sessions, activity bookings)."""
import json
from datetime import timedelta

from odoo.tests import HttpCase, tagged

from . import test_accessibility  # its audit script (not its class: the loader would run it twice)

# Odoo's own widgets inside the boards: column headers, the avatar fields
ODOO_WIDGETS = ['.o_kanban_header', '.o_field_many2one_avatar_user', '.o_field_many2many_avatar_employee']


@tagged('post_install', '-at_install', 'tk_resort')
class TestDayBoardUi(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        # sequence -10: the admin's property, so the boards open on its business date
        cls.prop = env['tk.resort.property'].create({'name': 'Board Bay', 'code': 'BBY', 'sequence': -10,
                                                     'tz': 'Asia/Kolkata'})
        day = cls.prop.business_date
        Employee = env['hr.employee']
        therapist = Employee.create({'name': 'Tara Therapist', 'resource_calendar_id': False})
        guide = Employee.create({'name': 'Gus Guide'})
        lotus, _orchid = env['tk.resort.spa.room'].create([
            {'name': 'Bay Lotus', 'property_id': cls.prop.id, 'sequence': -10},
            {'name': 'Bay Orchid', 'property_id': cls.prop.id, 'capacity': 2, 'sequence': -9}])
        Product = env['product.product']
        massage = env['tk.resort.spa.treatment'].create({
            'name': 'Bay Massage', 'property_id': cls.prop.id, 'duration': 60, 'therapist_ids': [(6, 0, therapist.ids)],
            'product_id': Product.create({'name': 'Bay massage', 'type': 'service', 'list_price': 80}).id})
        Spa = env['tk.resort.spa.booking']
        opening = Spa._tk_spa_hours(cls.prop, day)[0]
        tess, tom = env['res.partner'].create([{'name': 'Tess Today'}, {'name': 'Tom Tomorrow'}])
        cls.today_booking = Spa.create({'treatment_id': massage.id, 'partner_id': tess.id, 'therapist_id': therapist.id,
                                        'room_id': lotus.id, 'start': opening + timedelta(hours=1)})
        Spa.create({'treatment_id': massage.id, 'partner_id': tom.id, 'therapist_id': therapist.id,
                    'room_id': lotus.id, 'start': opening + timedelta(days=1, hours=1)})
        activity = env['tk.resort.activity'].create({
            'name': 'Bay Kayak', 'property_id': cls.prop.id, 'capacity': 6, 'waiver_required': True,
            'waiver_text': '<p>I can swim.</p>',
            'product_id': Product.create({'name': 'Bay kayak', 'type': 'service', 'list_price': 30}).id})
        session = env['tk.resort.activity.session'].create({
            'activity_id': activity.id, 'start': opening + timedelta(hours=2), 'guide_ids': [(6, 0, guide.ids)]})
        env['tk.resort.activity.booking'].create({'session_id': session.id, 'partner_id': tess.id, 'adults': 2})

    def audit(self, url, scope, ready, exclude=ODOO_WIDGETS):
        script = test_accessibility.AXE % {'scope': repr(scope), 'before': '', 'exclude': json.dumps(list(exclude)), 'after': ''}
        self.browser_js(url, script, ready=ready, login='admin', timeout=90)

    def test_spa_day_board_tour(self):
        self.start_tour('/odoo/action-tk_resort.tk_resort_spa_booking_action', 'tk_resort_spa_day_board_tour',
                        login='admin', timeout=120)
        self.assertEqual(self.today_booking.state, 'done')

    def test_spa_day_board_accessibility(self):
        self.audit('/odoo/action-tk_resort.tk_resort_spa_booking_action', '.o_tk_day_board .o_content',
                   "!!document.querySelector('.o_tk_day_strip .o_tk_day_person') && "
                   "!!document.querySelector('.o_tk_day_card')")

    def test_sessions_day_board_accessibility(self):
        self.audit('/odoo/action-tk_resort.tk_resort_activity_session_action', '.o_tk_day_board .o_content',
                   "!!document.querySelector('.o_tk_day_strip .o_tk_day_person') && "
                   "!!document.querySelector('.o_tk_day_card .o_tk_day_seats')")

    def test_activity_bookings_day_board_accessibility(self):
        self.audit('/odoo/action-tk_resort.tk_resort_activity_booking_action', '.o_tk_day_board .o_content',
                   "!!document.querySelector('.o_tk_day_strip .o_tk_day_book') && "
                   "!!document.querySelector('.o_tk_day_card .o_tk_day_flag_warn')")
