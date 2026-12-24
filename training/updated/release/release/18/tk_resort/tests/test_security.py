# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common import TkResortCase

MASTER_MODELS = ['tk.resort.property', 'tk.resort.zone', 'tk.resort.unit.type', 'tk.resort.unit',
                 'tk.resort.amenity', 'tk.resort.amenity.category', 'tk.resort.unit.category', 'tk.resort.vip.level']


@tagged('post_install', '-at_install', 'tk_resort')
class TestSecurity(TkResortCase):

    def test_roles_read_master_data(self):
        for user in (self.user_resort, self.user_housekeeping, self.user_front_desk, self.user_manager):
            for model in MASTER_MODELS:
                with self.subTest(user=user.login, model=model):
                    self.assertTrue(self.env[model].with_user(user).search([], limit=1))

    def test_only_managers_change_master_data(self):
        for user in (self.user_resort, self.user_housekeeping, self.user_front_desk):
            with self.subTest(user=user.login):
                with self.assertRaises(AccessError):
                    self.room_1.with_user(user).name = 'Hacked'
                with self.assertRaises(AccessError):
                    self.env['tk.resort.unit'].with_user(user).create({'name': 'X', 'unit_type_id': self.type_room.id})
                with self.assertRaises(AccessError):
                    self.property.with_user(user).check_in_time = 9
        Unit = self.env['tk.resort.unit'].with_user(self.user_manager)
        unit = Unit.create({'name': 'M-1', 'unit_type_id': self.type_room.id})
        unit.name = 'M-2'
        unit.unlink()
        self.property.with_user(self.user_manager).check_in_time = 13

    def test_outsiders_see_nothing(self):
        for user in (self.user_internal, self.user_portal):
            for model in ('tk.resort.property', 'tk.resort.unit'):
                with self.subTest(user=user.login, model=model):
                    with self.assertRaises(AccessError):
                        self.env[model].with_user(user).search([])

    def test_front_desk_keeps_guest_preferences(self):
        Tag = self.env['tk.resort.guest.tag']
        tag = Tag.with_user(self.user_front_desk).create({'name': 'Feather-free pillows'})
        guest = self.env['res.partner'].with_user(self.user_front_desk).create({
            'name': 'Guest by front desk', 'tk_is_guest': True, 'tk_guest_tag_ids': [Command.link(tag.id)]})
        self.assertEqual(guest.tk_guest_tag_ids, tag)
        with self.assertRaises(AccessError):
            tag.with_user(self.user_front_desk).unlink()
        with self.assertRaises(AccessError):
            Tag.with_user(self.user_resort).create({'name': 'Read-only user cannot'})

    def test_restricted_property(self):
        """A property with people listed is seen by them and by managers only, with its zones, types and units."""
        self.property_b.user_ids = self.user_front_desk
        for model, record in (('tk.resort.property', self.property_b), ('tk.resort.unit.type', self.type_b),
                              ('tk.resort.unit', self.tent)):
            Model = self.env[model]
            with self.subTest(model=model):
                self.assertNotIn(record, Model.with_user(self.user_resort).search([]))
                self.assertIn(record, Model.with_user(self.user_front_desk).search([]))
                self.assertIn(record, Model.with_user(self.user_manager).search([]))
        # the open property stays visible to everyone with resort access
        self.assertIn(self.room_1, self.env['tk.resort.unit'].with_user(self.user_resort).search([]))
        self.assertEqual(self.user_front_desk.tk_resort_property_ids, self.property_b)
        zone_b = self.env['tk.resort.zone'].create({'name': 'Camp', 'property_id': self.property_b.id})
        self.assertNotIn(zone_b, self.env['tk.resort.zone'].with_user(self.user_resort).search([]))
        self.assertIn(zone_b, self.env['tk.resort.zone'].with_user(self.user_front_desk).search([]))

    def test_multi_company(self):
        other = self.env['res.company'].create({'name': 'Other Resorts Ltd'})
        prop = self.env['tk.resort.property'].create({'name': 'Elsewhere', 'code': 'ELS', 'company_id': other.id})
        unit_type = self.env['tk.resort.unit.type'].create({'name': 'Hut', 'code': 'HT', 'property_id': prop.id})
        unit = self.env['tk.resort.unit'].create({'name': 'H-1', 'unit_type_id': unit_type.id})
        manager = self.user_manager
        self.assertNotIn(unit, self.env['tk.resort.unit'].with_user(manager).search([]))
        manager.write({'company_ids': [Command.link(other.id)]})
        Unit = self.env['tk.resort.unit'].with_user(manager).with_context(allowed_company_ids=[other.id])
        self.assertIn(unit, Unit.search([]))
        self.assertEqual(unit.company_id, other)
