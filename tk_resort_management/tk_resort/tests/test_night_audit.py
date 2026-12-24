# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime
from unittest.mock import patch

import pytz
from psycopg2 import IntegrityError

from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import TkResortFolioCase


@tagged('post_install', '-at_install', 'tk_resort')
class TestNightAudit(TkResortFolioCase):

    def test_posts_each_night_once_and_moves_the_date(self):
        reservation = self.in_house(nights=2)
        audit = self.audit()
        self.assertEqual((audit.business_date, audit.nights_posted, audit.in_house), (self.day(0), 1, 1))
        self.assertAlmostEqual(audit.room_amount, 110.0)
        self.assertEqual(self.property.business_date, self.day(1))
        line = reservation.line_ids
        self.assertFalse(reservation._tk_post_night(line, self.day(0)), "a night is posted only once")
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.cr.savepoint():
            self.Audit.create({'property_id': self.property.id, 'business_date': self.day(0)})
        self.audit()
        rooms = reservation.folio_ids.line_ids.filtered(lambda posting: posting.source == 'room')
        self.assertEqual(rooms.mapped('night_date'), [self.day(0), self.day(1)])
        self.assertEqual(set(rooms.mapped('date')), {self.day(0), self.day(1)}, "dated with the closed business date")

    def test_nights_use_the_price_frozen_at_booking(self):
        reservation = self.book(start=0, nights=2)
        reservation.line_ids.night_ids[0].amount = 80          # a front-desk discount on the first night
        self.bar.price_ids.filtered(lambda line: line.unit_type_id == self.type_room).price = 300   # rates go up
        reservation.action_check_in()
        self.audit()
        room = reservation.folio_ids.line_ids.filtered(lambda posting: posting.source == 'room')
        self.assertEqual(room.price_unit, 80.0)

    def test_tourist_taxes_per_night(self):
        Tax = self.env['tk.resort.tourist.tax']
        city = Tax.create({'name': 'City', 'property_id': self.property.id, 'basis': 'person_night', 'amount': 2,
                           'max_nights': 2})
        stay = Tax.create({'name': 'Arrival levy', 'property_id': self.property.id, 'basis': 'person_stay',
                           'amount': 7})
        reservation = self.in_house(nights=3)
        for _night in range(3):
            self.audit()
        taxes = reservation.folio_ids.line_ids.filtered(lambda posting: posting.source == 'tourist_tax')
        city_lines = taxes.filtered(lambda posting: posting.tourist_tax_id == city)
        stay_lines = taxes.filtered(lambda posting: posting.tourist_tax_id == stay)
        self.assertEqual(city_lines.mapped('night_date'), [self.day(0), self.day(1)], "capped at 2 nights")
        self.assertEqual(set(city_lines.mapped('price_unit')), {4.0})
        self.assertEqual((stay_lines.night_date, stay_lines.price_unit), (self.day(0), 14.0), "a per-stay tax, once")
        self.assertAlmostEqual(sum(taxes.mapped('price_total')), reservation.amount_tourist_tax)

    def test_no_shows_and_holds(self):
        no_show = self.book(start=0, nights=2)                 # Flexible: the first night as no-show fee
        hold = self.book(start=0, nights=2, state='hold')
        audit = self.audit()
        self.assertEqual(no_show.state, 'no_show')
        self.assertEqual(no_show.folio_ids.line_ids.price_unit, 100.0)
        self.assertEqual(hold.state, 'draft')
        self.assertEqual((audit.no_show_count, audit.released_holds, audit.no_show_fees), (1, 1, 100.0))
        self.assertEqual(self.free(self.type_room, 1, 1), [3], "both released their units")

    def test_without_automatic_no_show(self):
        self.property.tk_auto_no_show = False
        late = self.book(start=0, nights=2)
        audit = self.audit()
        self.assertEqual(late.state, 'confirmed')
        self.assertIn(late.name, audit.note)
        # the guest arrives a day late: the night already closed is charged at check-in
        late.action_check_in()
        rooms = late.folio_ids.line_ids.filtered(lambda posting: posting.source == 'room')
        self.assertEqual(rooms.night_date, self.day(0))

    def test_departures_must_leave_first(self):
        reservation = self.in_house(nights=1)
        self.audit()
        with self.assertUserError(reservation.name):
            self.audit()
        reservation._tk_check_out()
        self.assertEqual(self.audit().business_date, self.day(1))

    def test_wizard_preview(self):
        self.in_house(nights=2)
        self.book(start=0, nights=1)
        wizard = self.env['tk.resort.night.audit.wizard'].create({'property_id': self.property.id})
        self.assertEqual((wizard.in_house_count, wizard.arrivals_count, wizard.departures_count), (1, 1, 0))
        action = wizard.action_run()
        self.assertEqual(self.Audit.browse(action['res_id']).business_date, self.day(0))

    def test_checklist_before_closing(self):
        """The wizard's checklist: what blocks the close, what it will do, and the same figures as the audit."""
        self.env['tk.resort.tourist.tax'].create({'name': 'City', 'property_id': self.property.id,
                                                  'basis': 'person_night', 'amount': 2})
        staying = self.in_house(nights=2)
        late = self.book(start=0, nights=1)
        hold = self.book(start=0, nights=2, state='hold')
        data = self.Audit.with_user(self.user_front_desk).tk_checklist(self.property.id)
        self.assertEqual((data['date'], data['next_date']), (str(self.day(0)), str(self.day(1))))
        self.assertFalse(data['blocked'])
        self.assertEqual((data['departures']['count'], data['arrivals']['count'], data['holds']['count']), (0, 1, 1))
        self.assertEqual([stay['id'] for stay in data['arrivals']['stays']], late.ids)
        self.assertEqual(data['holds']['stays'][0]['name'], hold.name)
        self.assertEqual((data['in_house']['units'], data['in_house']['nights']), (1, 1))
        units = self.env['tk.resort.unit'].search_count([('property_id', '=', self.property.id),
                                                         ('booking_mode', '=', 'night')])
        self.assertEqual(data['in_house']['total_units'], units)
        audit = self.audit()
        self.assertAlmostEqual(data['in_house']['amount'], audit.room_amount, msg="the room estimate, with its taxes")
        self.assertAlmostEqual(data['tourist_tax']['amount'], audit.tourist_tax_amount)
        self.assertEqual(data['tourist_tax']['count'], 1)
        # two days later the stay leaves but is still in house: the close is blocked, the stay listed
        self.audit()
        data = self.Audit.tk_checklist(self.property.id)
        self.assertTrue(data['blocked'])
        stay = data['departures']['stays'][0]
        self.assertEqual((stay['id'], stay['name'], stay['date_to']), (staying.id, staying.name, str(self.day(2))))
        self.assertEqual(data['in_house']['units'], 0)
        self.assertFalse(self.Audit.tk_checklist(0), "no property, no checklist")

    def test_automatic_audit_at_the_set_hour(self):
        self.property.write({'tk_night_audit_auto': True, 'tk_night_audit_hour': 3.0, 'tz': 'Asia/Dubai'})
        self.in_house(nights=2)
        Property = type(self.property)
        local = pytz.timezone('Asia/Dubai')
        at_one = local.localize(datetime(2027, 3, 2, 1, 0))
        at_four = local.localize(datetime(2027, 3, 2, 4, 0))
        with patch.object(Property, '_tk_local_now', lambda prop: at_one):
            self.assertEqual(self.env['tk.resort.property']._tk_cron_night_audit(), 0, "not yet 03:00")
        with patch.object(Property, '_tk_local_now', lambda prop: at_four):
            self.assertEqual(self.env['tk.resort.property']._tk_cron_night_audit(), 1)
            self.assertEqual(self.env['tk.resort.property']._tk_cron_night_audit(), 0, "the day is closed")
        audit = self.Audit.search([('property_id', '=', self.property.id)])
        self.assertTrue(audit.automatic)
        self.assertEqual(self.property.business_date, self.day(1))
