# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Earned value with timesheets: the employee's hourly cost, timesheets as actual cost."""
from datetime import date, datetime, timezone
from unittest import SkipTest

from odoo import Command
from odoo.tests import TransactionCase, tagged
from .common import office_week


def ts(text):
    return int(datetime.strptime(text, '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp())


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestTimesheetEvm(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        if not env['tk.gantt.evm']._tk_has_timesheets():
            raise SkipTest("Timesheets is not installed")
        calendar = env['resource.calendar'].create({'name': 'TS 40h', 'tz': 'UTC', 'attendance_ids': office_week()})
        cls.project = env['project.project'].create({
            'name': 'Timesheet EVM', 'tk_calendar_id': calendar.id, 'allow_timesheets': True,
            'privacy_visibility': 'employees', 'tk_status_date': '2026-10-07 17:00:00'})
        cls.employee = env['hr.employee'].create({'name': 'Mason', 'hourly_cost': 40.0, 'resource_calendar_id': calendar.id})
        Task = env['project.task'].with_context(tk_gantt_no_schedule=True)
        cls.task = Task.create({'name': 'Walls', 'project_id': cls.project.id, 'user_ids': [Command.clear()],
                                'tk_schedule_mode': 'manual', 'tk_start': '2026-10-05 08:00:00',
                                'tk_end': '2026-10-09 17:00:00'})
        cls.assignment = env['tk.gantt.assignment'].create(
            {'task_id': cls.task.id, 'resource_id': cls.employee.resource_id.id})
        Line = env['account.analytic.line']
        for day, hours in (('2026-10-05', 8), ('2026-10-06', 8), ('2026-10-08', 4)):
            Line.create({'name': 'Walls', 'project_id': cls.project.id, 'task_id': cls.task.id,
                         'employee_id': cls.employee.id, 'unit_amount': hours, 'date': day})
        cls.Evm = env['tk.gantt.evm']

    def test_the_employee_hourly_cost_is_the_rate(self):
        self.assertEqual(self.assignment._tk_hourly_rates(), {self.assignment.id: 40.0})
        self.assertEqual(self.task.tk_planned_cost, 1600.0, "40 h at 40")
        self.employee.resource_id.tk_hourly_cost = 45.0
        self.assertEqual(self.assignment._tk_hourly_rates()[self.assignment.id], 45.0, "the resource's own rate first")
        self.assignment.cost_rate = 50.0
        self.assertEqual(self.assignment._tk_hourly_rates()[self.assignment.id], 50.0, "the assignment's rate first")

    def test_timesheets_are_actual_cost(self):
        self.task.tk_other_actual_cost = 100.0
        self.assertEqual(self.task.tk_actual_cost, 20 * 40.0 + 100.0)
        self.assertEqual(self.Evm._tk_actual_costs(self.task, until=date(2026, 10, 6)), {self.task.id: 16 * 40.0 + 100.0})
        series = self.Evm._tk_actual_cost_series(self.project, self.task, [ts('2026-10-05 00:00'), ts('2026-10-07 00:00'),
                                                                           ts('2026-10-12 00:00')])
        self.assertEqual([value for _moment, value in series], [0.0, 640.0, 800.0], "added up day by day")

    def test_the_figures_count_the_timesheets(self):
        self.env['tk.gantt.baseline']._tk_capture(self.project, name='Budget', baseline_type='full')
        self.task.tk_progress = 50.0
        figures = self.Evm._tk_measure(self.project)
        # by the status date (Wed 17:00): Monday and Tuesday's 16 h; Thursday's 4 h come later
        self.assertEqual((figures['bac'], figures['pv'], figures['ev'], figures['ac']), (1600.0, 960.0, 800.0, 640.0))
        self.assertEqual(figures['cpi'], 1.25)
        report = self.Evm._tk_report(self.project)
        self.assertEqual(report['ac'][-1], [report['status_date'], 640.0])
