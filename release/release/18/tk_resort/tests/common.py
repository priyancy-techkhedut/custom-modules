# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from contextlib import contextmanager

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, new_test_user


class TkResortCase(TransactionCase):
    """A small resort of its own (no demo data needed) and one user per role."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.property = cls.env['tk.resort.property'].create({'name': 'Test Lagoon', 'code': 'TLG', 'tz': 'Asia/Dubai'})
        cls.property_b = cls.env['tk.resort.property'].create({'name': 'Test Ridge', 'code': 'TRG', 'tz': 'Europe/Oslo'})
        cls.zone_island = cls.env['tk.resort.zone'].create({'name': 'Island', 'property_id': cls.property.id})
        cls.zone_beach = cls.env['tk.resort.zone'].create({'name': 'Beach', 'property_id': cls.property.id,
                                                           'parent_id': cls.zone_island.id})
        cls.amenity_pool = cls.env.ref('tk_resort.amenity_private_pool')
        cls.amenity_wifi = cls.env.ref('tk_resort.amenity_wifi')
        cls.type_room = cls.env['tk.resort.unit.type'].create({
            'name': 'Room', 'code': 'RM', 'property_id': cls.property.id, 'max_occupancy': 3, 'max_children': 1,
            'amenity_ids': [(4, cls.amenity_wifi.id)],
        })
        cls.type_villa = cls.env['tk.resort.unit.type'].create({
            'name': 'Villa', 'code': 'VL', 'property_id': cls.property.id, 'standard_occupancy': 4,
            'max_adults': 4, 'max_occupancy': 6, 'amenity_ids': [(4, cls.amenity_pool.id)],
        })
        cls.type_b = cls.env['tk.resort.unit.type'].create({'name': 'Tent', 'code': 'TN',
                                                            'property_id': cls.property_b.id})
        Unit = cls.env['tk.resort.unit']
        cls.room_1 = Unit.create({'name': 'R-1', 'unit_type_id': cls.type_room.id, 'zone_id': cls.zone_beach.id})
        cls.room_2 = Unit.create({'name': 'R-2', 'unit_type_id': cls.type_room.id, 'zone_id': cls.zone_beach.id})
        cls.room_3 = Unit.create({'name': 'R-3', 'unit_type_id': cls.type_room.id, 'zone_id': cls.zone_island.id})
        cls.villa = Unit.create({'name': 'V-1', 'unit_type_id': cls.type_villa.id})
        cls.tent = Unit.create({'name': 'T-1', 'unit_type_id': cls.type_b.id})

        cls.user_resort = new_test_user(cls.env, login='tkr_user', groups='tk_resort.group_tk_resort_user')
        cls.user_housekeeping = new_test_user(cls.env, login='tkr_hk', groups='tk_resort.group_tk_resort_housekeeping')
        cls.user_front_desk = new_test_user(cls.env, login='tkr_fd', groups='tk_resort.group_tk_resort_front_desk')
        cls.user_manager = new_test_user(cls.env, login='tkr_manager', groups='tk_resort.group_tk_resort_manager')
        cls.user_internal = new_test_user(cls.env, login='tkr_internal', groups='base.group_user')
        cls.user_portal = new_test_user(cls.env, login='tkr_portal', groups='base.group_portal')


class TkResortBookingCase(TkResortCase):
    """TkResortCase plus rates, a cancellation policy and a multi-key villa, on a fixed business date."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from datetime import date
        cls.today = date(2027, 3, 1)
        cls.property.business_date = cls.today
        cls.property_b.business_date = cls.today
        Unit = cls.env['tk.resort.unit']
        cls.type_villa_key = cls.env['tk.resort.unit.type'].create({
            'name': 'Villa Bedroom', 'code': 'VK', 'property_id': cls.property.id})
        cls.villa_2 = Unit.create({'name': 'V-2', 'unit_type_id': cls.type_villa.id})
        cls.key_a = Unit.create({'name': 'V-2A', 'unit_type_id': cls.type_villa_key.id, 'parent_id': cls.villa_2.id})
        cls.key_b = Unit.create({'name': 'V-2B', 'unit_type_id': cls.type_villa_key.id, 'parent_id': cls.villa_2.id})
        cls.policy = cls.env.ref('tk_resort.cancel_policy_flexible')
        cls.bar = cls.env['tk.resort.rate.plan'].create({
            'name': 'Best Available', 'code': 'BAR', 'property_id': cls.property.id,
            'cancel_policy_id': cls.policy.id,
            'price_ids': [
                (0, 0, {'unit_type_id': cls.type_room.id, 'price': 100, 'extra_adult_price': 30,
                        'extra_child_price': 10}),
                (0, 0, {'unit_type_id': cls.type_villa.id, 'price': 500, 'extra_adult_price': 50,
                        'extra_child_price': 25}),
                (0, 0, {'unit_type_id': cls.type_villa_key.id, 'price': 260}),
            ],
        })
        cls.nr = cls.env['tk.resort.rate.plan'].create({
            'name': 'Non-refundable', 'code': 'NR', 'property_id': cls.property.id, 'plan_type': 'derived',
            'parent_id': cls.bar.id, 'adjustment_type': 'percent', 'adjustment_value': -10, 'rounding': 1,
            'cancel_policy_id': cls.env.ref('tk_resort.cancel_policy_non_refundable').id,
        })
        cls.hb = cls.env['tk.resort.rate.plan'].create({
            'name': 'Half Board', 'code': 'HB', 'property_id': cls.property.id, 'plan_type': 'derived',
            'parent_id': cls.bar.id, 'adjustment_type': 'amount', 'adjustment_value': 20,
        })
        cls.bar_b = cls.env['tk.resort.rate.plan'].create({
            'name': 'Ridge BAR', 'code': 'BAR', 'property_id': cls.property_b.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.type_b.id, 'price': 80})],
        })
        cls.guest = cls.env['res.partner'].create({'name': 'Ines Duarte', 'email': 'ines@example.com',
                                                   'tk_is_guest': True})

    def day(self, offset):
        from datetime import timedelta
        return self.today + timedelta(days=offset)

    def book(self, unit_type=None, start=10, nights=2, unit=None, plan=None, state='confirmed', adults=2, children=0,
             partner=None, **values):
        """A reservation of one unit, `start` days after the business date; confirmed unless told otherwise."""
        unit_type = unit_type or (unit.unit_type_id if unit else self.type_room)
        plan = plan or (self.bar if unit_type.property_id == self.property else self.bar_b)
        reservation = self.env['tk.resort.reservation'].create({
            'property_id': unit_type.property_id.id, 'partner_id': (partner or self.guest).id,
            'rate_plan_id': plan.id, **values,
            'line_ids': [(0, 0, {
                'unit_type_id': unit_type.id, 'unit_id': unit.id if unit else False, 'rate_plan_id': plan.id,
                'date_from': self.day(start), 'date_to': self.day(start + nights), 'adults': adults,
                'children': children,
            })],
        })
        if state == 'hold':
            reservation.action_hold()
        elif state == 'confirmed':
            reservation.action_confirm()
        return reservation

    @contextmanager
    def assertUserError(self, pattern):
        """Odoo's assertRaises (it rolls the attempt back to a savepoint) plus a check of the message."""
        with self.assertRaises(UserError) as caught:
            yield
        self.assertRegex(str(caught.exception), pattern)

    def free(self, unit_type, start, nights=1):
        return self.env['tk.resort.availability']._tk_free(unit_type, self.day(start), self.day(start + nights))[unit_type.id]

    def assertLedgerConsistent(self):
        """Stored `sold` equals a fresh recount on every inventory row, and never exceeds `total`."""
        self.env.flush_all()
        self.env.cr.execute("SELECT unit_type_id, date, total, sold FROM tk_resort_inventory ORDER BY 1, 2")
        rows = self.env.cr.fetchall()
        if not rows:
            return
        Availability = self.env['tk.resort.availability']
        self.env.cr.execute(Availability._tk_sold_query([r[0] for r in rows], [r[1] for r in rows]))
        recount = {(type_id, day): sold for type_id, day, _total, sold in self.env.cr.fetchall()}
        for type_id, day, total, sold in rows:
            self.assertEqual(sold, recount[(type_id, day)], f"stored sold differs from a recount on {day}")
            self.assertLessEqual(sold, total, f"over capacity on {day}")


class TkResortFolioCase(TkResortBookingCase):
    """TkResortBookingCase plus accounting: a chart of accounts, a 10 % sales tax on rooms and extras, a bank
    journal, a minibar product, a direct-billing agent."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        company = cls.env.company
        if not cls.env['account.journal'].search_count([('type', '=', 'sale'), ('company_id', '=', company.id)]):
            cls.env['account.chart.template'].try_loading('generic_coa', company, install_demo=False)
        cls.bank = cls.env['account.journal'].search([('type', '=', 'bank'), ('company_id', '=', company.id)], limit=1)
        cls.vat = cls.env['account.tax'].create({
            'name': 'Resort VAT 10%', 'amount': 10, 'amount_type': 'percent', 'type_tax_use': 'sale',
            'company_id': company.id})
        for unit_type in (cls.type_room, cls.type_villa, cls.type_villa_key):
            unit_type._tk_product().taxes_id = cls.vat
        cls.minibar = cls.env['product.product'].create({
            'name': 'Minibar', 'type': 'service', 'list_price': 18, 'taxes_id': [(6, 0, cls.vat.ids)]})
        cls.agent = cls.env['res.partner'].create({'name': 'Coral Tours', 'is_company': True, 'tk_city_ledger': True})
        cls.Audit = cls.env['tk.resort.night.audit']

    def audit(self, prop=None):
        return self.Audit._tk_run(prop or self.property)

    def in_house(self, start=0, nights=3, **values):
        """A stay arriving on the business date (or `start` days later), confirmed and checked in."""
        reservation = self.book(start=start, nights=nights, **values)
        reservation.action_check_in()
        return reservation
