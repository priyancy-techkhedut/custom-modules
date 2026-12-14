# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Earned value from Odoo records, against numbers worked out by hand.

Calendar Mon-Fri 8-12, 13-17 UTC; 5 Oct 2026 is a Monday.
* A, Mon 5 08:00 - Fri 9 17:00 (40 h): the welder full time (50 / h: 2,000), the crane half
  time (100 / h, 20 h: 2,000), 1,000 of materials: 5,000.
* B, Mon 12 08:00 - Tue 13 17:00 (16 h): the welder at a negotiated 60 / h: 960.
Status date Wed 7 17:00: A is half done and cost 3,000 so far.
"""
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestEvm(GanttNeoCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Resource = cls.env['resource.resource']
        cls.welder = Resource.create({'name': 'Welder', 'resource_type': 'user', 'calendar_id': cls.calendar.id,
                                      'tz': 'UTC', 'tk_hourly_cost': 50.0})
        cls.crane = Resource.create({'name': 'Crane', 'resource_type': 'material', 'calendar_id': cls.calendar.id,
                                     'tz': 'UTC', 'tk_hourly_cost': 100.0})
        quiet = cls.env['project.task'].with_context(tk_gantt_no_schedule=True)
        quiet.browse(cls.task_a.id).write({'tk_schedule_mode': 'manual', 'tk_start': cls.dt('2026-10-05 08:00'),
                                           'tk_end': cls.dt('2026-10-09 17:00'), 'tk_fixed_cost': 1000.0})
        quiet.browse(cls.task_b.id).write({'tk_schedule_mode': 'manual', 'tk_start': cls.dt('2026-10-12 08:00'),
                                           'tk_end': cls.dt('2026-10-13 17:00')})
        Assignment = cls.env['tk.gantt.assignment']
        Assignment.create([
            {'task_id': cls.task_a.id, 'resource_id': cls.welder.id, 'units': 100},
            {'task_id': cls.task_a.id, 'resource_id': cls.crane.id, 'units': 50},
            {'task_id': cls.task_b.id, 'resource_id': cls.welder.id, 'units': 100, 'cost_rate': 60.0},
        ])
        cls.project.tk_status_date = cls.dt('2026-10-07 17:00')
        cls.Evm = cls.env['tk.gantt.evm']

    def _cost_baseline(self):
        return self.env['tk.gantt.baseline']._tk_capture(self.project, name='Budget', baseline_type='full')

    def test_planned_cost(self):
        costs = (self.task_a | self.task_b)._tk_planned_costs()
        self.assertEqual(costs, {self.task_a.id: 5000.0, self.task_b.id: 960.0},
                         "work at the resource's rate, the assignment's own rate first, plus the fixed cost")
        self.assertEqual(self.task_a.tk_planned_cost, 5000.0)

    def test_cost_baseline_holds_the_budget(self):
        baseline = self._cost_baseline()
        budgets = {line.task_id: line.bl_cost for line in baseline.line_ids}
        self.assertEqual((budgets[self.task_a], budgets[self.task_b]), (5000.0, 960.0))
        self.assertEqual(baseline.bl_cost, 5960.0)

    def test_the_figures(self):
        self._cost_baseline()
        self.task_a.write({'tk_progress': 50.0, 'tk_other_actual_cost': 3000.0})
        figures = self.Evm._tk_measure(self.project)
        self.assertTrue(figures['available'])
        expected = {'bac': 5960.0, 'pv': 3000.0, 'ev': 2500.0, 'ac': 3000.0, 'sv': -500.0, 'cv': -500.0,
                    'spi': 0.833, 'cpi': 0.833, 'eac': 7152.0, 'etc': 4152.0, 'vac': -1192.0, 'tcpi': 1.169}
        self.assertEqual({key: figures[key] for key in expected}, expected)
        self.assertEqual((self.task_a.tk_earned_value, self.task_a.tk_actual_cost, self.task_a.tk_cost_variance),
                         (2500.0, 3000.0, -500.0))
        # a finished task has earned its whole budget
        self.task_a.write({'tk_actual_finish': self.dt('2026-10-09 17:00'), 'tk_actual_start': self.dt('2026-10-05 08:00')})
        self.assertEqual(self.Evm._tk_measure(self.project)['ev'], 5000.0)

    def test_needs_a_cost_baseline(self):
        figures = self.Evm._tk_measure(self.project)
        self.assertFalse(figures['available'])
        self.assertIn("Schedule + Cost", figures['message'])
        self.env['tk.gantt.baseline']._tk_capture(self.project, name='Dates only', baseline_type='schedule')
        self.assertFalse(self.Evm._tk_measure(self.project)['available'], "a schedule baseline has no budget")
        with self.assertRaises(UserError):
            self.project.action_tk_evm_snapshot()

    def test_snapshots(self):
        self._cost_baseline()
        Snapshot = self.env['tk.gantt.evm.snapshot']
        first = Snapshot._tk_take(self.project)
        self.assertEqual((str(first.date), first.ev, first.bac), ('2026-10-07', 0.0, 5960.0))
        self.task_a.tk_progress = 50.0
        again = Snapshot._tk_take(self.project)
        self.assertEqual(again, first, "the same status date: the same snapshot, updated")
        self.assertEqual(first.ev, 2500.0)
        other = self.env['project.project'].create({'name': 'No budget'})
        Snapshot.search([]).unlink()
        Snapshot._cron_tk_snapshot()
        self.assertIn(self.project, Snapshot.search([]).project_id)
        self.assertFalse(Snapshot.search([('project_id', '=', other.id)]), "only projects with a cost baseline")
        with self.assertRaises(UserError):
            first.date = '2026-10-01'

    def test_kpis_and_pdf_lines(self):
        self._cost_baseline()
        self.task_a.write({'tk_progress': 50.0, 'tk_other_actual_cost': 3000.0})
        kpis = self.env['tk.gantt.kpi']._tk_kpis(self.project)
        self.assertEqual((kpis['evm']['spi'], kpis['evm']['cpi']), (0.833, 0.833))
        lines = dict(self.env['tk.gantt.kpi']._tk_kpi_lines(kpis))
        self.assertEqual(lines['SPI / CPI'], '0.83 / 0.83')
        self.assertIn('7,152', lines['Estimate at completion'])

    def test_s_curve(self):
        self._cost_baseline()
        self.task_a.write({'tk_progress': 50.0, 'tk_other_actual_cost': 3000.0})
        report = self.Evm._tk_report(self.project)
        values = [value for _moment, value in report['pv']]
        self.assertEqual(values, sorted(values), "planned value only grows")
        self.assertEqual(values[-1], 5960.0)
        self.assertEqual(report['ev'][-1], [report['status_date'], 2500.0])
        self.assertEqual(report['forecast'][0], [report['status_date'], 3000.0])
        self.assertEqual(report['forecast'][-1][1], 7152.0)

    def test_access(self):
        self._cost_baseline()
        self.assertTrue(self.Evm.with_user(self.user_viewer).gantt_neo_evm(self.project.id)['available'])
        with self.assertRaises(AccessError):
            self.Evm.with_user(self.user_project).gantt_neo_evm(self.project.id)
        with self.assertRaises(AccessError):
            self.project.with_user(self.user_viewer).action_tk_evm_snapshot()
        self.project.with_user(self.user_planner).action_tk_evm_snapshot()
        with self.assertRaises(AccessError):
            self.task_a.with_user(self.user_project).read(['tk_fixed_cost'])
        self.assertEqual(self.task_a.with_user(self.user_viewer).tk_planned_cost, 5000.0)
