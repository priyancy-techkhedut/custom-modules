# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import TkResortCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestProperty(TkResortCase):

    def test_new_property_gets_its_own_address(self):
        company = self.env.company
        company.partner_id.write({'city': 'Malé', 'country_id': self.env.ref('base.mv').id})
        prop = self.env['tk.resort.property'].create({'name': 'Sandbank', 'code': 'SND'})
        self.assertTrue(prop.partner_id)
        self.assertNotEqual(prop.partner_id, company.partner_id, "editing the property must not edit the company")
        self.assertEqual(prop.city, 'Malé')
        self.assertEqual(prop.country_id, self.env.ref('base.mv'))
        self.assertEqual(prop.partner_id.name, 'Sandbank')
        prop.city = 'Maafushi'
        self.assertEqual(company.partner_id.city, 'Malé')

    def test_defaults_come_from_settings(self):
        ICP = self.env['ir.config_parameter'].sudo()
        ICP.set_param('tk_resort.default_check_in_time', 15.5)
        ICP.set_param('tk_resort.default_check_out_time', 10.0)
        ICP.set_param('tk_resort.default_area_uom', 'ft2')
        prop = self.env['tk.resort.property'].create({'name': 'Dune', 'code': 'DUN'})
        self.assertEqual((prop.check_in_time, prop.check_out_time, prop.area_uom), (15.5, 10.0, 'ft2'))
        self.assertTrue(prop.business_date)
        self.assertTrue(prop.tz)

    def test_code_unique_per_company(self):
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env['tk.resort.property'].create({'name': 'Copy', 'code': 'TLG'})
        other = self.env['res.company'].create({'name': 'Other Resorts Ltd'})
        self.env['tk.resort.property'].create({'name': 'Same code elsewhere', 'code': 'TLG', 'company_id': other.id})

    def test_counts_and_actions(self):
        self.assertEqual(self.property.unit_count, 4)
        self.assertEqual(self.property.unit_type_count, 2)
        self.assertEqual(self.property.zone_count, 2)
        action = self.property.action_open_units()
        self.assertEqual(self.env['tk.resort.unit'].search(action['domain']), self.room_1 | self.room_2 | self.room_3
                         | self.villa)
        self.assertEqual(action['context']['default_property_id'], self.property.id)
        self.assertEqual(self.property.action_open_unit_types()['view_mode'], 'kanban,list,form')
        self.assertEqual(len(self.env['tk.resort.zone'].search(self.property.action_open_zones()['domain'])), 2)


@tagged('post_install', '-at_install', 'tk_resort')
class TestZone(TkResortCase):

    def test_complete_name_and_unit_count(self):
        self.assertEqual(self.zone_beach.complete_name, 'Island / Beach')
        self.zone_island.name = 'Main Island'
        self.assertEqual(self.zone_beach.complete_name, 'Main Island / Beach')
        self.assertEqual(self.zone_beach.unit_count, 2)
        self.assertEqual(self.zone_island.unit_count, 3, "a zone counts the units of its sub-zones")

    def test_no_cycle_and_same_property(self):
        with self.assertRaises(UserError):           # Odoo's parent store stops the loop first
            self.zone_island.parent_id = self.zone_beach
        other = self.env['tk.resort.zone'].create({'name': 'Camp', 'property_id': self.property_b.id})
        with self.assertRaises(ValidationError):
            other.parent_id = self.zone_island

    def test_default_property(self):
        zone = self.env['tk.resort.zone'].create({'name': 'Somewhere'})
        self.assertTrue(zone.property_id)


@tagged('post_install', '-at_install', 'tk_resort')
class TestUnitType(TkResortCase):

    def test_capacity_rules(self):
        with self.assertRaises(ValidationError):
            self.type_room.standard_occupancy = 4      # above max_occupancy 3
        with self.assertRaises(ValidationError):
            self.type_room.max_adults = 4
        with self.assertRaises(ValidationError):
            self.type_room.max_occupancy = 0             # below the 2 guests included
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.type_room.write({'max_occupancy': 0, 'standard_occupancy': 0, 'max_adults': 0})  # database check
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.type_room.area = -5

    def test_code_unique_per_property(self):
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env['tk.resort.unit.type'].create({'name': 'Room 2', 'code': 'RM', 'property_id': self.property.id})
        self.env['tk.resort.unit.type'].create({'name': 'Room', 'code': 'RM', 'property_id': self.property_b.id})

    def test_cannot_move_with_units(self):
        with self.assertRaises(ValidationError):
            self.type_room.property_id = self.property_b
        empty = self.env['tk.resort.unit.type'].create({'name': 'Empty', 'code': 'EM', 'property_id': self.property.id})
        empty.property_id = self.property_b
        self.assertEqual(empty.property_id, self.property_b)

    def test_unit_count_and_area_unit(self):
        self.assertEqual(self.type_room.unit_count, 3)
        self.assertEqual(self.type_room.area_uom, self.property.area_uom)
        self.assertEqual(self.env['tk.resort.unit'].search(self.type_room.action_open_units()['domain']),
                         self.room_1 | self.room_2 | self.room_3)


@tagged('post_install', '-at_install', 'tk_resort')
class TestUnit(TkResortCase):

    def test_property_follows_type(self):
        self.assertEqual(self.room_1.property_id, self.property)
        self.assertEqual(self.tent.property_id, self.property_b)
        self.assertEqual(self.room_1.company_id, self.property.company_id)

    def test_name_unique_per_property(self):
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env['tk.resort.unit'].create({'name': 'R-1', 'unit_type_id': self.type_villa.id})
        self.env['tk.resort.unit'].create({'name': 'R-1', 'unit_type_id': self.type_b.id})

    def test_amenities_of_type_and_unit(self):
        self.room_1.amenity_ids = self.amenity_pool
        self.assertEqual(self.room_1.all_amenity_ids, self.amenity_wifi | self.amenity_pool)
        self.assertEqual(self.room_2.all_amenity_ids, self.amenity_wifi)

    def test_multi_key_villa(self):
        Unit = self.env['tk.resort.unit']
        key_a = Unit.create({'name': 'V-1A', 'unit_type_id': self.type_room.id, 'parent_id': self.villa.id})
        key_b = Unit.create({'name': 'V-1B', 'unit_type_id': self.type_room.id, 'parent_id': self.villa.id})
        self.assertTrue(self.villa.is_multi_key)
        self.assertEqual(self.villa.child_ids, key_a | key_b)
        self.assertFalse(key_a.is_multi_key)
        with self.assertRaises(ValidationError):
            self.villa.parent_id = self.villa
        with self.assertRaises(ValidationError):
            Unit.create({'name': 'V-1A-1', 'unit_type_id': self.type_room.id, 'parent_id': key_a.id})  # one level
        with self.assertRaises(ValidationError):
            self.villa.parent_id = self.room_3                                                         # has keys
        with self.assertRaises(ValidationError):
            self.tent.parent_id = self.villa                                                           # other property
        (key_a | key_b).parent_id = False
        self.assertFalse(self.villa.is_multi_key)

    def test_zone_must_match_property(self):
        with self.assertRaises(ValidationError):
            self.tent.zone_id = self.zone_beach

    def test_connecting_units_work_both_ways(self):
        self.room_1.connecting_unit_ids = self.room_2
        self.assertEqual(self.room_2.connecting_unit_ids, self.room_1)
        self.room_1.write({'connecting_unit_ids': [Command.link(self.room_3.id)]})
        self.assertEqual(self.room_3.connecting_unit_ids, self.room_1)
        self.assertEqual(self.room_1.connecting_unit_ids, self.room_2 | self.room_3)
        self.room_2.write({'connecting_unit_ids': [Command.unlink(self.room_1.id)]})
        self.assertEqual(self.room_1.connecting_unit_ids, self.room_3)
        self.room_1.connecting_unit_ids = False
        self.assertFalse(self.room_3.connecting_unit_ids)
        created = self.env['tk.resort.unit'].create({'name': 'R-4', 'unit_type_id': self.type_room.id,
                                                     'connecting_unit_ids': [Command.set(self.room_1.ids)]})
        self.assertEqual(self.room_1.connecting_unit_ids, created)

    def test_connecting_rules(self):
        with self.assertRaises(ValidationError):
            self.room_1.connecting_unit_ids = self.room_1 | self.room_2
        with self.assertRaises(ValidationError):
            self.room_1.connecting_unit_ids = self.tent

    def test_search_by_type_name(self):
        found = self.env['tk.resort.unit'].name_search('Villa')
        self.assertIn(self.villa.id, [record_id for record_id, _name in found])


@tagged('post_install', '-at_install', 'tk_resort')
class TestGuest(TkResortCase):

    def test_consent_date_follows_changes(self):
        Partner = self.env['res.partner']
        guest = Partner.create({'name': 'No Consent', 'tk_is_guest': True})
        self.assertFalse(guest.tk_marketing_consent_date)
        guest.tk_marketing_consent = True
        first = guest.tk_marketing_consent_date
        self.assertTrue(first)
        guest.write({'tk_marketing_consent': True, 'tk_marketing_consent_source': 'Front desk'})
        self.assertEqual(guest.tk_marketing_consent_date, first, "no change, no new date")
        with_consent = Partner.create({'name': 'Yes', 'tk_marketing_consent': True})
        self.assertTrue(with_consent.tk_marketing_consent_date)

    def test_guest_profile_fields(self):
        guest = self.env['res.partner'].create({
            'name': 'Ana Silva', 'tk_is_guest': True, 'tk_vip_level_id': self.env.ref('tk_resort.vip_level_vip').id,
            'tk_guest_tag_ids': [Command.set(self.env.ref('tk_resort.guest_tag_vegan').ids)],
            'tk_nationality_id': self.env.ref('base.br').id, 'tk_allergies': 'Peanuts',
        })
        found = self.env['res.partner'].search([('tk_is_guest', '=', True), ('id', '=', guest.id)])
        self.assertEqual(found, guest)
        self.assertEqual(guest.tk_guest_tag_ids.name, 'Vegan')


@tagged('post_install', '-at_install', 'tk_resort')
class TestSettingsAndHook(TkResortCase):

    def test_multi_property_setting(self):
        group = self.env.ref('tk_resort.group_tk_resort_multi_property')
        settings = self.env['res.config.settings'].create({'group_tk_resort_multi_property': True,
                                                           'tk_resort_default_area_uom': 'ft2'})
        settings.execute()
        self.assertIn(group, self.env.ref('base.group_user').implied_ids)
        self.assertEqual(self.env['ir.config_parameter'].sudo().get_param('tk_resort.default_area_uom'), 'ft2')
        self.env['res.config.settings'].create({'group_tk_resort_multi_property': False}).execute()
        self.assertNotIn(group, self.env.ref('base.group_user').implied_ids)

    def test_a_second_property_shows_the_property_fields(self):
        """Like a second currency in Odoo: the property fields appear without a trip to the settings."""
        group = self.env.ref('tk_resort.group_tk_resort_multi_property')
        user_group = self.env.ref('base.group_user')
        user_group._remove_group(group)
        self.property_b.active = False
        self.property_b.active = True
        self.assertIn(group, user_group.implied_ids, "a property unarchived")
        user_group._remove_group(group)
        self.env['tk.resort.property'].create({'name': 'Test Cove', 'code': 'TCV'})
        self.assertIn(group, user_group.implied_ids, "a property created")

    def test_post_init_creates_a_property_once(self):
        from odoo.addons.tk_resort.hooks import _tk_resort_post_init
        company = self.env['res.company'].create({'name': 'Fresh Resort Co'})
        env = self.env(context=dict(self.env.context, allowed_company_ids=[company.id]))
        _tk_resort_post_init(env)
        props = self.env['tk.resort.property'].search([('company_id', '=', company.id)])
        self.assertEqual(len(props), 1)
        self.assertEqual((props.name, props.code), ('Fresh Resort Co', 'MAIN'))
        _tk_resort_post_init(env)
        self.assertEqual(self.env['tk.resort.property'].search_count([('company_id', '=', company.id)]), 1)
