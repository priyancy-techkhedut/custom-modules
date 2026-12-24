# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The Enterprise views open on the resort's screens."""
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'tk_resort_enterprise')
class TestEnterpriseViews(TransactionCase):

    def test_the_views_load(self):
        for model, view_type in (('tk.resort.event', 'gantt'), ('tk.resort.activity.session', 'gantt'),
                                 ('tk.resort.spa.booking', 'gantt'), ('maintenance.request', 'gantt'),
                                 ('tk.resort.property', 'map'), ('tk.resort.activity', 'map'),
                                 ('res.partner', 'cohort'), ('planning.slot', 'gantt')):
            with self.subTest(model=model, view=view_type):
                views = self.env[model].get_views([(False, view_type)])
                self.assertIn(view_type, views['views'])

    def test_the_resort_screens_offer_them(self):
        for action, view_type in (('tk_resort.tk_resort_event_action', 'gantt'),
                                  ('tk_resort.tk_resort_activity_session_action', 'gantt'),
                                  ('tk_resort.tk_resort_spa_booking_action', 'gantt'),
                                  ('tk_resort.tk_resort_maintenance_action', 'gantt'),
                                  ('tk_resort.tk_resort_property_action', 'map'),
                                  ('tk_resort.tk_resort_activity_action', 'map'),
                                  ('tk_resort_enterprise.tk_resort_guest_cohort_action', 'cohort'),
                                  ('tk_resort_enterprise.tk_resort_staff_shift_action', 'gantt')):
            with self.subTest(action=action):
                views = [kind for _id, kind in self.env.ref(action).views]
                self.assertIn(view_type, views)

    def test_the_screens_still_open_as_before(self):
        """The added views come last: Properties still opens on its cards, Events on theirs, and so on."""
        for action, first in (('tk_resort.tk_resort_event_action', 'kanban'),
                              ('tk_resort.tk_resort_activity_session_action', 'kanban'),
                              ('tk_resort.tk_resort_spa_booking_action', 'kanban'),
                              ('tk_resort.tk_resort_maintenance_action', 'kanban'),
                              ('tk_resort.tk_resort_property_action', 'kanban'),
                              ('tk_resort.tk_resort_activity_action', 'kanban')):
            with self.subTest(action=action):
                self.assertEqual(self.env.ref(action).views[0][1], first)

    def test_repeat_guests(self):
        partner = self.env['res.partner'].create({'name': 'Never Stayed'})
        self.assertEqual((partner.tk_stay_count, partner.tk_first_stay), (0, False))

    def test_the_appointment_menu_is_for_guests(self):
        """Visitors and owners book appointments on the website; staff do not see the menu (owner's test 2026-10-23)."""
        from odoo.addons.tk_resort_enterprise.hooks import _tk_appointment_menu_for_guests
        _tk_appointment_menu_for_guests(self.env)
        menus = self.env['website.menu'].with_context(active_test=False).search([('url', '=', '/appointment')])
        self.assertTrue(menus)
        for menu in menus:
            self.assertIn(self.env.ref('base.group_portal'), menu.group_ids)
            self.assertNotIn(self.env.ref('base.group_user'), menu.group_ids)
