# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The facts, the Monte Carlo and the what-ifs, against the plan worked out by hand (common.py)."""
from odoo.exceptions import UserError
from odoo.tests import tagged

from ..models.analytics.risk import monte_carlo, runs_for, spread_for
from .common import AiGanttCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestFacts(AiGanttCase):

    def test_facts(self):
        facts = self.env['tk.gantt.ai.analytics']._tk_facts(self.project)
        project = facts['project']
        self.assertEqual((project['start'], project['finish'], project['deadline']),
                         ('2026-10-05 08:00', '2026-10-12 17:00', '2026-10-16'))
        self.assertEqual([line['ref'] for line in facts['critical_path']],
                         [self.ref(self.task_a), self.ref(self.task_b), self.ref(self.task_c)])
        floats = facts['float']
        self.assertEqual((floats['critical'], floats['near_critical'], floats['negative'], floats['min_days']),
                         (3, 1, 0, 0.0), "D: 5 days of float, near-critical")
        records = facts['records']
        self.assertEqual(records[self.ref(self.task_b)], {'model': 'project.task', 'id': self.task_b.id,
                                                          'name': 'Task B'})
        risk = facts['risk']
        self.assertEqual((risk['target'], risk['target_date']), ('project_end', '2026-10-16 23:59'))
        self.assertEqual(risk['on_time_percent'], 100, "4 days of slack on a 6-day chain: always on time")
        self.assertLessEqual(risk['p50_finish'], risk['p80_finish'])
        self.assertLessEqual(risk['p80_finish'], risk['p95_finish'])
        self.assertIn(self.ref(self.task_b), [driver['ref'] for driver in risk['drivers']])
        again = self.env['tk.gantt.ai.analytics']._tk_facts(self.project)
        self.assertEqual(again['risk'], risk, "the same project, the same simulations (seeded)")

    def test_risk_against_a_task_deadline(self):
        """The latest deadline of an open task is the target: C is due at noon, it finishes at 17:00."""
        deadline_field = self.env['project.task']._tk_gantt_date_fields()['deadline']
        self.task_c.with_context(tk_gantt_no_schedule=True)[deadline_field] = self.dt('2026-10-12 12:00')
        risk = self.env['tk.gantt.ai.analytics']._tk_facts(self.project)['risk']
        self.assertEqual((risk['target'], risk['target_date'], risk['target_task']['ref']),
                         ('task_deadline', '2026-10-12 12:00', self.ref(self.task_c)))
        self.assertEqual(risk['on_time_percent'], 0, "C can only finish later than planned, never earlier enough")

    def test_monte_carlo(self):
        Analytics = self.env['tk.gantt.ai.analytics']
        data = Analytics._tk_built(self.project).data
        varied = Analytics._tk_varied(data)
        self.assertEqual(sorted(varied), sorted((self.task_a | self.task_b | self.task_c | self.task_d).ids))
        fixed = monte_carlo(data, [], 20, seed=1, spread=0.25)
        self.assertEqual(fixed['p50'], fixed['p95'], "nothing varies: one finish")
        result = monte_carlo(data, varied, 100, seed=1, spread=1.0)
        self.assertGreater(result['p95'], fixed['p50'], "the worst cases finish later")
        self.assertEqual(result['criticality'].get(self.task_b.id), 1.0, "B is on the only long chain")
        self.assertLess(result['criticality'].get(self.task_d.id, 0.0), 0.5)
        self.assertEqual((spread_for(None), spread_for(1.1), spread_for(0.6), spread_for(0.1)), (0.25, 0.25, 0.65, 1.0))
        self.assertEqual((runs_for(10), runs_for(500), runs_for(10000)), (200, 40, 30))

    def test_simulate(self):
        Analytics = self.env['tk.gantt.ai.analytics']
        simulate = lambda *changes: Analytics._tk_simulate(self.project, [
            {'kind': kind, 'task': self.ref(task), 'value': value, 'predecessor': self.ref(pred) if pred else ''}
            for kind, task, value, pred in changes])
        longer = simulate(('duration', self.task_b, 5, None))
        self.assertEqual((longer['finish_before'], longer['finish_after'], longer['shift_working_days']),
                         ('2026-10-12 17:00', '2026-10-14 17:00', 2.0))
        self.assertTrue(longer['meets_deadline_after'])
        self.assertEqual(simulate(('duration', self.task_d, 2, None))['shift_working_days'], 0.0, "D has float")
        self.assertEqual(simulate(('add_people', self.task_b, 1, None))['shift_working_days'], -1.5,
                         "one more person halves B's 3 days")
        self.assertEqual(simulate(('delay', self.task_c, 2, None))['shift_working_days'], 2.0)
        self.assertEqual(simulate(('remove_link', self.task_c, 0, self.task_b))['shift_working_days'], -1.0,
                         "C no longer waits: the finish is B's, Fri 9")
        self.assertEqual(self.task_c.tk_end, self.dt('2026-10-12 17:00'), "nothing is saved")
        with self.assertRaisesRegex(UserError, 'No task'):
            simulate(('duration', self.task_b, 5, None), ('duration', self.env['project.task'], 1, None))
        by_name = Analytics._tk_simulate(self.project, [{'kind': 'duration', 'task': 'task b', 'value': 4,
                                                         'predecessor': ''}])
        self.assertEqual(by_name['shift_working_days'], 1.0, "a task can also be named")

    def test_delay_facts(self):
        self.env['tk.gantt.baseline']._tk_capture(self.project, name='Signed')
        self.task_b.write({'tk_duration': 5})
        self.env['tk.gantt.scheduler']._tk_schedule_projects(self.project)
        delay = self.env['tk.gantt.ai.analytics']._tk_delay_facts(self.project)
        self.assertEqual(delay['baseline'], 'Signed')
        moved = {(event['ref'], event['shift_working_days']) for event in delay['events']}
        self.assertIn((self.ref(self.task_c), 2.0), moved, "C's finish moved two working days")
