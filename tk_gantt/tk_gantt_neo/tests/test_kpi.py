# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date

from odoo import Command
from odoo.tests import tagged

from ..models.engine.calendar import epoch
from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestKpi(GanttNeoCase):
    """The KPIs of a small plan, every number worked out by hand (40 h calendar, Mon 5 Oct 2026).

    status date: Wed 7 Oct 08:00
    A  Mon 08:00 -> Tue 17:00  16 h  done
    E  Mon 08:00 -> Tue 17:00  16 h  80 %, float -8 h     (overdue: due Tue, not done)
    B  Tue 08:00 -> Thu 17:00  24 h  50 %, started, critical   (welder 100 %)
    G  Wed 08:00 -> Thu 17:00  16 h  0 %                        (welder 100 %: 8 h over on Wed and Thu)
    D  milestone Fri 17:00, deadline Thu 17:00 (late)
    C  Mon 12 08:00 -> 17:00    8 h  critical
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].set_bool('tk_gantt_neo.auto_reschedule', False)
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31),
                           'tk_status_date': cls.dt('2026-10-07 08:00')})
        Task = cls.env['project.task']
        deadline_field = Task._tk_gantt_date_fields()['deadline']

        def plan(task, start, end, **values):
            task.write(dict({'tk_schedule_mode': 'manual', 'tk_start': cls.dt(start), 'tk_end': cls.dt(end)}, **values))

        cls.task_e = Task.create({'name': 'Task E', 'project_id': cls.project.id, 'user_ids': [Command.clear()]})
        cls.task_g = Task.create({'name': 'Task G', 'project_id': cls.project.id, 'user_ids': [Command.clear()]})
        plan(cls.task_a, '2026-10-05 08:00', '2026-10-06 17:00', tk_duration=2, state='1_done')
        plan(cls.task_e, '2026-10-05 08:00', '2026-10-06 17:00', tk_duration=2, tk_progress=80,
             tk_total_float_hours=-8)
        plan(cls.task_b, '2026-10-06 08:00', '2026-10-08 17:00', tk_duration=3, tk_progress=50,
             tk_actual_start=cls.dt('2026-10-06 08:00'), tk_is_critical=True)
        plan(cls.task_g, '2026-10-07 08:00', '2026-10-08 17:00', tk_duration=2)
        plan(cls.task_d, '2026-10-09 17:00', '2026-10-09 17:00', tk_is_milestone=True,
             **{deadline_field: cls.dt('2026-10-08 17:00')})
        plan(cls.task_c, '2026-10-12 08:00', '2026-10-12 17:00', tk_duration=1, tk_is_critical=True)
        welder = cls.env['resource.resource'].create({'name': 'Welder', 'calendar_id': cls.calendar.id, 'tz': 'UTC',
                                                      'company_id': cls.company.id})
        cls.env['tk.gantt.assignment'].create([{'task_id': cls.task_b.id, 'resource_id': welder.id},
                                               {'task_id': cls.task_g.id, 'resource_id': welder.id}])
        cls.welder = welder

    def test_numbers(self):
        kpis = self.env['tk.gantt.kpi']._tk_kpis(self.project)
        self.assertEqual((kpis['tasks'], kpis['done'], kpis['in_progress'], kpis['unscheduled']), (6, 1, 2, 0))
        self.assertEqual(kpis['start'], epoch(self.dt('2026-10-05 08:00')))
        self.assertEqual(kpis['finish'], epoch(self.dt('2026-10-12 17:00')))
        # weights 16 + 16 + 24 + 16 + 1 (milestone) + 8 = 81 h
        # done: 16 + 12.8 + 12 = 40.8 -> 50.4 %; planned at Wed 08:00: 16 + 16 + 8 (B: 8 of 24 h) = 40 -> 49.4 %
        self.assertEqual((kpis['progress'], kpis['planned_progress'], kpis['schedule_index']), (50.4, 49.4, 1.02))
        self.assertEqual((kpis['critical'], kpis['negative_float'], kpis['late'], kpis['overdue']), (2, 1, 1, 1))
        self.assertEqual([m['name'] for m in kpis['milestones']], ['Task D'])
        self.assertEqual(kpis['over_allocated'], [{'id': self.welder.id, 'name': 'Welder', 'hours': 16.0}])
        self.assertIsNone(kpis['slip_days'], "no baseline yet")

    def test_under_way_the_odoo_ways(self):
        """A task counts as under way when its card leaves the first stage or hours are logged,
        not only with % complete or an actual start (G: 0 %, no actual start)."""
        Kpi = self.env['tk.gantt.kpi']
        self.assertEqual(Kpi._tk_kpis(self.project)['in_progress'], 2, "E (80 %) and B (started)")
        # Odoo 20 gives a new project its stages (New, In Progress, Done, Cancelled) and starts tasks in
        # the first one; Odoo 19 projects had none, so the test made its own
        stages = self.project.type_ids.sorted(lambda stage: (stage.sequence, stage.id))
        todo = stages[:1]
        doing = stages.filtered(lambda stage: not stage.fold and stage != todo)[:1]
        held = self.env['project.task.type'].create(
            {'name': 'On Hold', 'sequence': doing.sequence + 1, 'fold': True, 'project_ids': [Command.link(self.project.id)]})
        self.assertTrue(todo and doing, "Odoo 20 created the project's stages")
        self.task_g.stage_id = todo
        self.assertEqual(Kpi._tk_kpis(self.project)['in_progress'], 2, "the first stage: not started")
        self.task_g.stage_id = held
        self.assertEqual(Kpi._tk_kpis(self.project)['in_progress'], 2, "a folded stage does not count")
        self.task_g.stage_id = doing
        self.assertEqual(Kpi._tk_kpis(self.project)['in_progress'], 3, "past the first stage")
        self.task_a.stage_id = doing
        self.assertEqual(Kpi._tk_kpis(self.project)['in_progress'], 3, "a done task stays done")
        if 'effective_hours' in self.env['project.task']._fields:
            self.task_g.stage_id = todo
            employee = self.env['hr.employee'].create({'name': 'Welder Joe', 'company_id': self.company.id})
            self.env['account.analytic.line'].create({
                'name': 'Work', 'task_id': self.task_g.id, 'project_id': self.project.id,
                'employee_id': employee.id, 'unit_amount': 2.0, 'date': date(2026, 10, 7)})
            self.assertEqual(Kpi._tk_kpis(self.project)['in_progress'], 3, "hours logged")

    def test_against_the_baseline(self):
        self.env['tk.gantt.baseline']._tk_capture(self.project, name='Signed')
        self.task_c.write({'tk_start': self.dt('2026-10-13 08:00'), 'tk_end': self.dt('2026-10-13 17:00')})
        kpis = self.env['tk.gantt.kpi']._tk_kpis(self.project)
        self.assertEqual((kpis['baseline'], kpis['slip_days']), ('Signed', 1.0), "C finishes a working day later")
        # planned progress follows the baseline's dates: unchanged here (C starts after the status date)
        self.assertEqual(kpis['planned_progress'], 49.4)
        lines = dict(self.env['tk.gantt.kpi']._tk_kpi_lines(kpis))
        self.assertIn('1.0 working days', lines['Against baseline'])

    def test_rpc_access(self):
        kpis = self.env['tk.gantt.kpi'].with_user(self.user_viewer).gantt_neo_kpis(self.project.id)
        self.assertEqual(kpis['tasks'], 6)
        with self.assertRaises(Exception):
            self.env['tk.gantt.kpi'].with_user(self.user_project).gantt_neo_kpis(self.project.id)
