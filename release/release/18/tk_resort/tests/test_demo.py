# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'tk_resort')
class TestDemo(TransactionCase):
    """The demo resort shows every Phase 1 feature (skipped on databases without demo data)."""

    def setUp(self):
        super().setUp()
        self.azl = self.env.ref('tk_resort.property_azl', raise_if_not_found=False)
        if not self.azl:
            self.skipTest("no demo data")
        self.crl = self.env.ref('tk_resort.property_crl')

    def test_two_properties_sixty_units(self):
        self.assertEqual(self.azl.unit_count + self.crl.unit_count, 60)
        self.assertEqual((self.azl.unit_count, self.crl.unit_count), (41, 19))
        self.assertEqual((self.azl.tz, self.crl.tz), ('Indian/Maldives', 'America/Denver'))
        self.assertEqual(self.crl.area_uom, 'ft2')

    def test_multi_key_villas_and_connecting_cottages(self):
        villa = self.env.ref('tk_resort.unit_azl_bv_1')
        self.assertTrue(villa.is_multi_key)
        self.assertEqual(sorted(villa.child_ids.mapped('name')), ['BV-1A', 'BV-1B'])
        fc1, fc2 = self.env.ref('tk_resort.unit_crl_fc_1'), self.env.ref('tk_resort.unit_crl_fc_2')
        self.assertEqual(fc1.connecting_unit_ids, fc2)
        self.assertEqual(fc2.connecting_unit_ids, fc1)

    def test_day_use_and_zones(self):
        cabana = self.env.ref('tk_resort.unit_azl_cab_1')
        self.assertEqual(cabana.booking_mode, 'day')
        self.assertEqual(self.env.ref('tk_resort.zone_crl_floor2').complete_name, 'Main Lodge / Floor 2')
        self.assertEqual(self.env.ref('tk_resort.zone_azl_island').unit_count, 35)

    def test_guests(self):
        guests = self.env['res.partner'].search([('tk_is_guest', '=', True), ('email', 'like', '@example.com')])
        self.assertGreaterEqual(len(guests), 6)
        yuki = self.env.ref('tk_resort.guest_yuki')
        self.assertIn('Shellfish', yuki.tk_allergies)
        self.assertEqual(self.env.ref('tk_resort.guest_amara').tk_vip_level_id, self.env.ref('tk_resort.vip_level_vvip'))
