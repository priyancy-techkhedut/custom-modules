# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import logging
import time
from collections import Counter
from datetime import datetime, time as day_time, timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from .common import TkResortBookingCase, TkResortFolioCase

_logger = logging.getLogger(__name__)


@tagged('post_install', '-at_install', 'tk_resort')
class TestHousekeeping(TkResortFolioCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Task = cls.env['tk.resort.hk.task']
        cls.supervisor = new_test_user(cls.env, login='tkr_hk_sup', groups='tk_resort.group_tk_resort_hk_supervisor')

    def test_check_out_makes_the_unit_dirty_with_a_departure_clean(self):
        reservation = self.in_house(nights=1, unit=self.room_1)
        self.audit()
        reservation._tk_check_out()
        self.assertEqual(self.room_1.hk_state, 'dirty')
        task = self.Task.search([('unit_id', '=', self.room_1.id)])
        self.assertEqual((task.kind, task.date, task.state), ('departure', self.day(1), 'todo'))
        self.assertEqual(task.reservation_id, reservation)
        self.assertTrue(task.check_ids, "the departure checklist is copied in")

    def test_who_changes_the_status(self):
        """The front desk checks out (housekeeping gets the task), housekeepers mark units, other users do not."""
        reservation = self.in_house(nights=1, unit=self.room_1)
        self.audit()
        reservation.with_user(self.user_front_desk)._tk_check_out()
        self.assertTrue(self.Task.search([('unit_id', '=', self.room_1.id), ('kind', '=', 'departure')]))
        self.room_2.with_user(self.user_housekeeping).action_mark_dirty()
        self.assertEqual(self.room_2.hk_state, 'dirty')
        with self.assertRaises(AccessError):
            self.room_2.with_user(self.user_resort).action_mark_clean()

    def test_cleaning_then_inspection(self):
        self.property.tk_hk_inspection = True
        self.room_1.hk_state = 'dirty'
        task = self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'departure'})
        task.with_user(self.user_housekeeping).action_start()
        self.assertEqual((task.state, task.user_id), ('in_progress', self.user_housekeeping))
        task.with_user(self.user_housekeeping).action_done()
        self.assertEqual((task.state, self.room_1.hk_state, self.room_1.hk_ready), ('done', 'clean', False))
        with self.assertUserError("supervisors"):
            task.with_user(self.user_housekeeping).action_inspect()
        task.with_user(self.supervisor).action_reject()
        self.assertEqual((task.state, self.room_1.hk_state), ('todo', 'dirty'))
        task.with_user(self.user_housekeeping).action_done()
        task.with_user(self.supervisor).action_inspect()
        self.assertEqual((task.state, self.room_1.hk_state, self.room_1.hk_ready), ('inspected', 'inspected', True))
        self.assertEqual(task.inspected_by_id, self.supervisor)

    def test_without_inspection_clean_is_ready(self):
        self.room_1.hk_state = 'dirty'
        task = self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'departure'})
        task.action_done()
        self.assertTrue(self.room_1.hk_ready)
        self.assertIn(self.room_1, self.env['tk.resort.unit'].search([('hk_ready', '=', True)]))

    def test_night_audit_creates_stay_overs(self):
        self.property.tk_hk_stayover_every = 2
        self.in_house(nights=5, unit=self.room_1)
        self.audit()                                           # day 1: first night done, no service (every 2)
        self.assertFalse(self.Task.search([('unit_id', '=', self.room_1.id), ('kind', '=', 'stayover')]))
        self.audit()                                           # day 2: service due
        task = self.Task.search([('unit_id', '=', self.room_1.id), ('kind', '=', 'stayover')])
        self.assertEqual(task.date, self.day(2))
        self.assertEqual(self.room_1.hk_state, 'dirty')

    def test_arrivals_go_first(self):
        self.room_2.hk_state = 'dirty'
        task = self.Task._tk_ensure(self.room_2, self.today, 'departure')
        self.assertEqual(task.priority, '0')
        self.book(start=0, nights=2, unit=self.room_2)
        self.Task._tk_generate(self.property, self.today)
        self.assertEqual(task.priority, '1')
        self.assertEqual(self.room_2.occupancy, 'arriving')
        # an arriving unit that is not ready and has no task gets an arrival check
        self.room_3.hk_state = 'dirty'
        self.book(start=0, nights=1, unit=self.room_3)
        generated = self.Task._tk_generate(self.property, self.today)
        self.assertIn('arrival', generated.filtered(lambda t: t.unit_id == self.room_3).mapped('kind'))

    def test_checklists_per_unit_type(self):
        generic = self.env.ref('tk_resort.hk_checklist_departure')
        villa_list = self.env['tk.resort.hk.checklist'].create({
            'name': 'Villa departure', 'kind': 'departure', 'unit_type_ids': [(6, 0, self.type_villa.ids)],
            'line_ids': [(0, 0, {'name': 'Pool skimmed'})]})
        room_task = self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'departure'})
        villa_task = self.Task.create({'unit_id': self.villa.id, 'date': self.today, 'kind': 'departure'})
        self.assertEqual(len(room_task.check_ids), len(generic.line_ids))
        self.assertEqual(villa_task.check_ids.mapped('name'), villa_list.line_ids.mapped('name'))

    def test_a_new_task_is_for_the_business_date(self):
        """A task added on the board without a date is for the property's business date (it failed to save)."""
        task = self.Task.create({'unit_id': self.room_1.id, 'kind': 'deep'})
        self.assertEqual(task.date, self.today)
        later = self.Task.create({'unit_id': self.room_2.id, 'kind': 'deep', 'date': self.day(3)})
        self.assertEqual(later.date, self.day(3), "a date given is kept")

    def test_todays_cleaning_button(self):
        """The property's smart button plans the day and opens it on the board, for this property only."""
        self.book(start=0, nights=1, unit=self.room_1)
        self.room_1.hk_state = 'dirty'
        self.book(start=0, nights=1, unit=self.tent, adults=1)  # another property: not on this board
        self.tent.hk_state = 'dirty'
        action = self.property.action_generate_hk_tasks()
        tasks = self.Task.search(action['domain'])
        self.assertTrue(tasks)
        self.assertEqual(tasks.property_id, self.property)
        self.assertEqual(set(tasks.mapped('date')), {self.today})
        self.assertEqual(self.property.tk_hk_open_count, len(tasks))

    def test_today_is_the_business_date(self):
        """After midnight and before the night audit, "today" on the board is still the business date."""
        today = self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'departure'})
        tomorrow = self.Task.create({'unit_id': self.room_2.id, 'date': self.day(1), 'kind': 'departure'})
        found = self.Task.search([('on_business_date', '=', True), ('id', 'in', (today | tomorrow).ids)])
        self.assertEqual(found, today)
        self.assertEqual(self.Task.search([('on_business_date', '=', False), ('id', 'in', (today | tomorrow).ids)]),
                         tomorrow)

    def test_the_board_shows_every_column(self):
        self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'departure'})
        board = self.Task.with_context(read_group_expand=True)     # what the kanban asks
        result = board.web_read_group([('on_business_date', '=', True)], ['state'], ['__count'])
        self.assertEqual([group['state'] for group in result['groups']][:4], ['todo', 'in_progress', 'done', 'inspected'])

    def test_skip_and_one_task_per_day(self):
        task = self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'stayover'})
        task.action_skip()
        self.assertEqual(task.state, 'skipped')
        self.assertEqual(self.Task._tk_ensure(self.room_1, self.today, 'stayover'), task)

    def test_report_issue_becomes_a_repair(self):
        task = self.Task.create({'unit_id': self.room_1.id, 'date': self.today, 'kind': 'departure'})
        task._tk_report_issue('Shower drain blocked')
        request = self.env['maintenance.request'].search([('tk_unit_id', '=', self.room_1.id)])
        self.assertEqual(request.name, 'Shower drain blocked')
        self.assertEqual(self.room_1.maintenance_count, 1)
        self.assertEqual(request.tk_reported_from, task, "the repair knows where it was reported")

    def test_a_repair_from_start_to_done(self):
        """Start, Done: the unit's block ends, the unit goes to housekeeping, the task that reported it is told."""
        task = self.Task.create({'unit_id': self.room_2.id, 'date': self.today, 'kind': 'departure'})
        request = task._tk_report_issue('Air conditioning leaking')
        request.write({'tk_block_kind': 'out_of_order', 'tk_block_from': self.today, 'tk_block_to': self.day(2)})
        self.assertEqual(request.tk_block_id.state, 'active')
        self.assertEqual(request.tk_repair_state, 'new')
        request.action_tk_start()
        self.assertEqual((request.tk_repair_state, request.user_id), ('in_progress', self.env.user))
        self.room_2._tk_set_hk_state('inspected')
        request.action_tk_done()
        self.assertEqual(request.tk_repair_state, 'done')
        self.assertNotEqual(request.tk_block_id.state, 'active', "the unit is for sale again")
        self.assertEqual(self.room_2.hk_state, 'dirty', "housekeeping cleans it first")
        self.assertIn('repaired', task.message_ids[:1].body)

    def test_status_change_is_broadcast(self):
        self.env.cr.precommit.run()
        before = self.env['bus.bus'].sudo().search_count([])
        self.room_1._tk_set_hk_state('dirty')
        self.env.cr.precommit.run()
        messages = self.env['bus.bus'].sudo().search([], order='id desc', limit=1)
        self.assertEqual(self.env['bus.bus'].sudo().search_count([]), before + 1)
        self.assertIn('tk_resort/unit_status', messages.message)
        self.assertIn(str(self.room_1.id), messages.message)

    def test_lost_and_found(self):
        reservation = self.in_house(nights=1, unit=self.room_1)
        self.audit()
        reservation._tk_check_out()
        item = self.env['tk.resort.lost.found'].create({
            'description': 'Silver watch', 'category': 'jewellery', 'property_id': self.property.id,
            'unit_id': self.room_1.id, 'found_on': datetime.combine(self.day(1), day_time(11))})
        self.assertTrue(item.name.startswith('LF/'))
        self.assertEqual(item.reservation_id, reservation, "the last stay in the unit")
        self.assertEqual(item.partner_id, self.guest)
        self.assertEqual(item.keep_until, item.found_on.date() + timedelta(days=90))
        with self.assertUserError("How does"):
            item.action_return()
        item.write({'return_method': 'shipped', 'shipping_reference': 'DHL 123'})
        item.action_return()
        self.assertEqual(item.state, 'returned')
        old = self.env['tk.resort.lost.found'].create({
            'description': 'Umbrella', 'property_id': self.property.id,
            'found_on': fields.Datetime.now() - timedelta(days=120)})
        self.assertGreaterEqual(self.env['tk.resort.lost.found']._tk_cron_keeping_period(), 1)
        self.assertTrue(old.activity_ids)


@tagged('post_install', '-at_install', 'tk_resort')
class TestUnitBlocks(TkResortFolioCase):

    def block(self, unit, start, nights, kind='out_of_order'):
        return self.env['tk.resort.unit.block'].create({
            'unit_id': unit.id, 'kind': kind, 'date_from': self.day(start), 'date_to': self.day(start + nights),
            'reason': 'Works'})

    def test_out_of_order_takes_the_unit_off_sale(self):
        block = self.block(self.room_1, 3, 2)
        self.assertEqual(self.free(self.type_room, 3, 3), [2, 2, 3])
        with self.assertUserError("out of order"):
            self.book(start=4, nights=1, unit=self.room_1)
        for _i in range(2):
            self.book(start=3, nights=2)
        with self.assertUserError("No Room left"):
            self.book(start=3, nights=1)
        block.action_cancel()
        self.assertEqual(self.free(self.type_room, 3, 1), [1])
        self.assertLedgerConsistent()

    def test_cannot_block_a_booked_unit(self):
        reservation = self.book(start=5, nights=2, unit=self.room_2)
        with self.assertUserError(reservation.name):
            self.block(self.room_2, 6, 3)

    def test_out_of_service_stays_for_sale_but_is_not_assigned(self):
        self.block(self.room_1, 0, 3, kind='out_of_service')
        self.assertEqual(self.free(self.type_room, 0, 1), [3])
        free = self.env['tk.resort.availability']._tk_free_units(self.type_room, self.day(0), self.day(1))
        self.assertNotIn(self.room_1, free)
        self.assertEqual(self.room_1.block_state, 'out_of_service')

    def test_finish_and_villa_family(self):
        block = self.block(self.key_a, 0, 4)
        self.assertEqual(self.free(self.type_villa, 0, 1), [1], "a key out of order blocks its villa")
        self.property.business_date = self.day(2)
        block.action_finish()
        self.assertEqual((block.state, block.date_to), ('done', self.day(2)))
        self.assertEqual(self.free(self.type_villa_key, 2, 1), [2])
        self.assertLedgerConsistent()

    def test_maintenance_request_drives_the_block(self):
        Request = self.env['maintenance.request']
        request = Request.create({'name': 'Replace the mini-split', 'tk_unit_id': self.room_3.id,
                                  'tk_block_kind': 'out_of_order', 'tk_block_from': self.day(0),
                                  'tk_block_to': self.day(4)})
        block = request.tk_block_id
        self.assertEqual((block.kind, block.date_from, block.date_to, block.state),
                         ('out_of_order', self.day(0), self.day(4), 'active'))
        request.tk_block_to = self.day(2)
        self.assertEqual(block.date_to, self.day(2))
        self.property.business_date = self.day(1)
        done_stage = self.env['maintenance.stage'].search([('done', '=', True)], limit=1)
        request.stage_id = done_stage
        self.assertEqual((block.state, block.date_to), ('done', self.day(1)))
        self.assertEqual(self.free(self.type_room, 1, 1), [3])

    def test_works_over_means_a_deep_clean(self):
        block = self.block(self.room_1, 0, 3)
        self.property.business_date = self.day(2)
        block.action_finish()
        self.assertEqual(self.room_1.hk_state, 'dirty')
        task = self.env['tk.resort.hk.task'].search([('unit_id', '=', self.room_1.id)])
        self.assertEqual((task.kind, task.date), ('deep', self.day(2)))
        # out of service (the TV): no works, no cleaning
        other = self.block(self.room_2, 0, 3, kind='out_of_service')
        other.action_finish()
        self.assertEqual(self.room_2.hk_state, 'inspected')

    def test_who_takes_a_unit_off_sale(self):
        engineer = new_test_user(self.env, login='tkr_engineer', groups='tk_resort.group_tk_resort_maintenance')
        values = {'name': 'Leak', 'tk_unit_id': self.room_1.id, 'tk_block_kind': 'out_of_order',
                  'tk_block_from': self.day(0), 'tk_block_to': self.day(2)}
        with self.assertRaises(AccessError):
            self.env['maintenance.request'].with_user(self.user_housekeeping).create(values)
        request = self.env['maintenance.request'].with_user(engineer).create(values)
        self.assertEqual(request.tk_block_id.state, 'active')
        self.assertIn(request, self.env['maintenance.request'].with_user(engineer).search([]),
                      "engineers see every repair")
        # anyone who may close the request ends the block with it
        request.with_user(engineer).stage_id = self.env['maintenance.stage'].search([('done', '=', True)], limit=1)
        self.assertEqual(request.tk_block_id.state, 'cancelled', "closed before it started: cancelled")

    def test_ready_units_first_and_check_in_rules(self):
        self.room_1.hk_state = 'dirty'
        self.room_2.hk_state = 'clean'
        free = self.env['tk.resort.availability']._tk_free_units(self.type_room, self.day(0), self.day(1))
        self.assertEqual(free[0], self.room_3, "inspected units are assigned first")
        self.property.tk_checkin_ready_only = True
        reservation = self.book(start=0, nights=1, unit=self.room_1)
        with self.assertUserError("not ready"):
            reservation.action_check_in()
        self.room_1.hk_state = 'inspected'
        reservation.action_check_in()
        self.assertEqual(reservation.state, 'checked_in')

    def test_tape_chart_shows_status_and_blocks(self):
        self.block(self.room_1, 1, 2)
        self.room_2.hk_state = 'dirty'
        data = self.env['tk.resort.tape.chart'].tk_load(self.property.id, fields.Date.to_string(self.day(0)), 14)
        rows = {row.get('name'): row for row in data['rows'] if row['kind'] == 'unit'}
        self.assertEqual((rows['R-2']['hk'], rows['R-2']['ready']), ('dirty', False))
        self.assertEqual(data['blocks'][0][1:4], [1, 2, 0])
        self.assertEqual(data['stats']['dirty'], 1)
        self.assertGreaterEqual(data['stats']['ready'], 3)


@tagged('post_install', '-at_install', 'tk_resort')
class TestHousekeepingBudget(TkResortBookingCase):
    """Plan, section 5: the housekeeping engine makes the day's work of 1,000 units in less than 5 s."""

    def test_a_day_of_1000_units_in_less_than_5_seconds(self):
        prop = self.env['tk.resort.property'].create({'name': 'Big Bay', 'code': 'BIG'})
        prop.business_date = self.today
        types = self.env['tk.resort.unit.type'].create([
            {'name': f'Big Type {i}', 'code': f'BT{i}', 'property_id': prop.id} for i in range(10)])
        units = self.env['tk.resort.unit'].create([
            {'name': f'B-{i:04d}', 'unit_type_id': types[i % 10].id} for i in range(1000)])
        plan = self.env['tk.resort.rate.plan'].create({
            'name': 'Big Rate', 'code': 'BIGR', 'property_id': prop.id,
            'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 100}) for unit_type in types]})
        # the business date moves to day 3 below: 300 stays leave that day, 400 are in house, 200 arrive
        # (100 into units not ready yet), 100 units stay empty
        shapes = [(1, 2, 'checked_out')] * 300 + [(0, 6, 'checked_in')] * 400 + [(3, 2, 'confirmed')] * 200
        reservations = self.env['tk.resort.reservation'].create([{
            'property_id': prop.id, 'partner_id': self.guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                 'date_from': self.day(start), 'date_to': self.day(start + nights)})],
        } for unit, (start, nights, _state) in zip(units, shapes)])
        # the states the front desk and three audits would have left (the ledger plays no part here)
        self.env.flush_all()
        for state in ('checked_out', 'checked_in', 'confirmed'):
            ids = [r.id for r, shape in zip(reservations, shapes) if shape[2] == state]
            self.env.cr.execute("UPDATE tk_resort_reservation SET state = %s WHERE id = ANY(%s)", [state, ids])
            self.env.cr.execute("UPDATE tk_resort_reservation_line SET state = %s WHERE reservation_id = ANY(%s)",
                                [state, ids])
        self.env.cr.execute("UPDATE tk_resort_unit SET hk_state = 'dirty' WHERE id = ANY(%s)", [units[700:800].ids])
        self.env.cr.execute("UPDATE tk_resort_property SET business_date = %s WHERE id = %s", [self.day(3), prop.id])
        self.env.invalidate_all()

        started = time.perf_counter()
        tasks = self.env['tk.resort.hk.task']._tk_generate(prop, self.day(3))
        self.env.flush_all()
        elapsed = time.perf_counter() - started
        _logger.info("housekeeping: the day's work of 1,000 units in %.2f s", elapsed)

        self.assertEqual(Counter(tasks.mapped('kind')), {'departure': 300, 'stayover': 400, 'arrival': 100})
        self.assertEqual(len(tasks.filtered(lambda task: task.priority == '1')), 100)
        self.assertTrue(all(tasks.mapped('check_ids')), "checklists copied")
        self.assertLess(elapsed, 5.0)
        # a second run the same day changes nothing
        self.assertEqual(self.env['tk.resort.hk.task']._tk_generate(prop, self.day(3)), tasks)
