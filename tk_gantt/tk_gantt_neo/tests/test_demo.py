# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestDemo(TransactionCase):
    """The demo data every later phase tests against (only when demo data is installed)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tower = cls.env.ref('tk_gantt_neo.demo_project_tower', raise_if_not_found=False)

    def setUp(self):
        super().setUp()
        if not self.tower:
            self.skipTest("demo data not installed")

    def test_demo_shape(self):
        projects = self.tower | self.env.ref('tk_gantt_neo.demo_project_erp') | self.env.ref(
            'tk_gantt_neo.demo_project_launch')
        tasks = self.env['project.task'].search([('project_id', 'in', projects.ids)])
        links = self.env['tk.gantt.link'].search([('project_id', 'in', projects.ids)])
        self.assertGreaterEqual(len(tasks), 110)
        self.assertGreaterEqual(len(links), 60)
        self.assertEqual(set(links.mapped('link_type')), {'fs', 'ss', 'ff', 'sf'})
        self.assertTrue(links.filtered(lambda l: l.lag_value < 0), "a lead")
        self.assertTrue(links.filtered(lambda l: l.lag_calendar_mode == 'elapsed'), "an elapsed lag")
        self.assertEqual(max(tasks.mapped('tk_level')), 4)
        self.assertFalse(tasks.filtered(lambda t: not (t.tk_start and t.tk_end)))
        self.assertEqual({(p, l.successor_task_id) for l in links for p in l.predecessor_task_id},
                         {(p, t) for t in tasks for p in t.depend_on_ids})

    def test_demo_resources_and_calendars(self):
        crane = self.env.ref('tk_gantt_neo.demo_resource_crane')
        self.assertTrue(self.env['tk.gantt.assignment'].search([('resource_id', '=', crane.id)]))
        site = self.env.ref('tk_gantt_neo.demo_calendar_site')
        self.assertEqual(self.tower.tk_calendar_id, site)
        self.assertTrue(self.env['resource.calendar.leaves'].search([('calendar_id', '=', site.id),
                                                                     ('resource_id', '=', False)]))
        kabir = self.env.ref('tk_gantt_neo.demo_user_kabir')
        self.assertTrue(self.env['resource.calendar.leaves'].search([('resource_id.user_id', '=', kabir.id)]))

    def test_demo_baseline_shows_the_slip(self):
        """The crane arrives 2 working days late: the slip runs down the critical path
        and Practical Completion misses its deadline (negative float)."""
        baseline = self.env.ref('tk_gantt_neo.demo_baseline_tower')
        self.assertTrue(baseline.is_current)
        ref = lambda code: self.env.ref('tk_gantt_neo.demo_task_tower_%s' % code)
        for code in ('3_1_1_1', '3_2', '5_5'):
            line = baseline.line_ids.filtered(lambda l: l.task_id == ref(code))
            self.assertAlmostEqual(line.var_finish_days, 2.0, places=1, msg=code)
        completion = ref('5_5')
        self.assertAlmostEqual(completion.tk_total_float_days, -2.0, places=1)
        self.assertTrue(completion.tk_is_critical)
        self.assertFalse(ref('2_2_1').tk_is_critical, "finished work is never critical")

    def test_demo_is_a_real_schedule(self):
        """Every link is honoured by the dates the scheduler wrote."""
        links = self.env['tk.gantt.link'].search([('project_id', '=', self.tower.id)])
        self.assertTrue(links.filtered('is_driving'))
        for link in links.filtered(lambda l: l.link_type == 'fs' and not l.lag_value):
            with self.subTest(link=link.display_name):
                self.assertGreaterEqual(link.successor_task_id.tk_start, link.predecessor_task_id.tk_end)

    def test_demo_users_log_in_with_their_groups(self):
        self.assertTrue(self.env.ref('tk_gantt_neo.demo_user_aarav').has_group('tk_gantt_neo.group_gantt_manager'))
        viewer = self.env.ref('tk_gantt_neo.demo_user_meera')
        self.assertTrue(viewer.has_group('tk_gantt_neo.group_gantt_viewer'))
        self.assertFalse(viewer.has_group('tk_gantt_neo.group_gantt_planner'))
