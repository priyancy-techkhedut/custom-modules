# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Real concurrency (Phase 2 exit): separate database transactions book the last unit at the same moment.

The test commits its own data in its own cursors (a TransactionCase cannot: other transactions would not
see it) and removes everything at the end. Each booking runs like an Odoo request: REPEATABLE READ, retried
on serialization failure up to 5 times (odoo/service/model.py)."""
import threading
import time
import uuid
from datetime import timedelta

from psycopg2 import errors

from odoo import SUPERUSER_ID, api
from odoo.exceptions import UserError
from odoo.modules.registry import Registry
from odoo.orm.environments import Transaction
from odoo.tests import BaseCase, get_db_name, tagged

RETRY = (errors.SerializationFailure, errors.DeadlockDetected, errors.LockNotAvailable)


@tagged('post_install', '-at_install', 'tk_resort')
class TestConcurrentBooking(BaseCase):

    def setUp(self):
        super().setUp()
        self.registry = Registry(get_db_name())
        self.code = uuid.uuid4().hex[:6].upper()
        self._remove_leftovers()
        with self.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            prop = env['tk.resort.property'].create({'name': f'Race {self.code}', 'code': f'R{self.code}'})
            unit_type = env['tk.resort.unit.type'].create({'name': 'Last Room', 'code': 'LR', 'property_id': prop.id})
            env['tk.resort.unit'].create({'name': 'LR-1', 'unit_type_id': unit_type.id})
            plan = env['tk.resort.rate.plan'].create({
                'name': 'BAR', 'code': 'BAR', 'property_id': prop.id,
                'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 100})]})
            partner = env['res.partner'].create({'name': f'Racer {self.code}'})
            self.race = {'property': prop.id, 'type': unit_type.id, 'plan': plan.id, 'partner': partner.id,
                        'start': prop.business_date + timedelta(days=30)}
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        self._remove(self.race['property'])

    def _remove_leftovers(self):
        """Data of an earlier run that was killed before its cleanup."""
        with self.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            leftovers = env['tk.resort.property'].with_context(active_test=False).search(
                [('name', '=like', 'Race ______'), ('code', '=like', 'R______')]).ids
        for property_id in leftovers:
            self._remove(property_id)

    def _remove(self, property_id):
        with self.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            prop = env['tk.resort.property'].browse(property_id)
            reservations = env['tk.resort.reservation'].search([('property_id', '=', prop.id)])
            partners = reservations.partner_id | prop.partner_id
            reservations.write({'state': 'cancelled'})
            reservations.unlink()
            env['tk.resort.rate.plan'].with_context(active_test=False).search([('property_id', '=', prop.id)]).unlink()
            types = env['tk.resort.unit.type'].with_context(active_test=False).search([('property_id', '=', prop.id)])
            env['tk.resort.unit'].with_context(active_test=False).search([('unit_type_id', 'in', types.ids)]).unlink()
            types.unlink()
            prop.unlink()
            partners.filtered(lambda partner: partner.name.startswith(('Racer ', 'Race '))).unlink()

    def _book(self, offset, outcome, barrier, index):
        barrier.wait()
        for attempt in range(5):
            try:
                with self.registry.cursor() as cr:
                    # an ORM transaction on the loaded registry: Registry(dbname) would wait for the lock the
                    # test runner holds while it runs post-install tests
                    cr.transaction = Transaction(self.registry)
                    env = api.Environment(cr, SUPERUSER_ID, {})
                    reservation = env['tk.resort.reservation'].create({
                        'property_id': self.race['property'], 'partner_id': self.race['partner'],
                        'rate_plan_id': self.race['plan'],
                        'line_ids': [(0, 0, {'unit_type_id': self.race['type'], 'rate_plan_id': self.race['plan'],
                                             'date_from': self.race['start'] + timedelta(days=offset),
                                             'date_to': self.race['start'] + timedelta(days=offset + 2)})]})
                    reservation.action_hold()
                outcome[index] = 'booked'
                return
            except RETRY:
                time.sleep(0.02 * (attempt + 1))         # Odoo retries the request the same way
            except UserError:
                outcome[index] = 'refused'
                return
        outcome[index] = 'gave up'

    def test_last_unit_goes_to_exactly_one(self):
        rounds = 3
        for round_index in range(rounds):
            threads, barrier, outcome = [], threading.Barrier(4), {}
            # four overlapping stays at once for one unit
            for index in range(4):
                offset = round_index * 10 + (index % 2)
                threads.append(threading.Thread(target=self._book, args=(offset, outcome, barrier, index)))
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            results = [outcome[index] for index in range(4)]
            self.assertEqual(results.count('booked'), 1, f"round {round_index}: {results}")
            self.assertNotIn('gave up', results)
        with self.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            inventory = env['tk.resort.inventory'].search([('unit_type_id', '=', self.race['type'])])
            self.assertTrue(inventory)
            self.assertTrue(all(row.sold <= row.total == 1 for row in inventory))
            self.assertEqual(env['tk.resort.reservation'].search_count(
                [('property_id', '=', self.race['property']), ('state', '=', 'hold')]), rounds)
