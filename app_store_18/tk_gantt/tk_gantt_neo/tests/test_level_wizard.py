# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date

from odoo.tests import tagged

from ..models.engine.calendar import epoch
from .common import GanttNeoCase


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestLevelWizard(GanttNeoCase):
    """Levelling from Odoo: preview, apply, keep, clear (plan 5.3)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].set_param('tk_gantt_neo.auto_reschedule', 'True')
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 12, 31)})
        cls.welder = cls.env['resource.resource'].create({
            'name': 'Welder', 'resource_type': 'user', 'calendar_id': cls.calendar.id, 'tz': 'UTC',
            'company_id': cls.company.id})
        # A (3 d) and B (2 d) both need the welder all day; C (1 d) follows B
        cls.task_a.write({'tk_duration': 3})
        cls.task_b.write({'tk_duration': 2})
        cls.task_c.write({'tk_duration': 1})
        cls.link(cls.task_b, cls.task_c)
        cls.env['tk.gantt.assignment'].create([
            {'task_id': cls.task_a.id, 'resource_id': cls.welder.id},
            {'task_id': cls.task_b.id, 'resource_id': cls.welder.id}])
        cls.env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)

    def wizard(self, **values):
        wizard = self.env['tk.gantt.level.wizard'].create(dict(values, project_id=self.project.id))
        wizard.action_preview()
        return wizard

    def test_preview_then_apply(self):
        self.assertEqual(self.task_a.tk_start, self.task_b.tk_start, "unlevelled: both on Monday")
        wizard = self.wizard()
        self.assertEqual(wizard.moved_count, 1)
        line = wizard.line_ids
        self.assertEqual((line.reason, line.resource_names), ('moved', 'Welder'))
        # B and C chain for 3 days, A takes 3: same float; the longer (A) goes first, B waits
        self.assertEqual(line.task_id, self.task_b)
        self.assertEqual(line.new_start, self.dt('2026-10-08 08:00'))
        self.assertGreater(wizard.slip_days, 0)
        self.assertFalse(self.task_b.tk_level_start, "a preview writes nothing")
        wizard.action_apply()
        self.assertEqual(self.task_b.tk_level_start, self.dt('2026-10-08 08:00'))
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-08 08:00'))
        self.assertEqual(self.task_c.tk_start, self.dt('2026-10-12 08:00'), "its successor follows")
        log = self.env['tk.gantt.change.log'].search([('task_id', '=', self.task_b.id), ('command', '=', 'level')])
        self.assertTrue(log)

    def test_reopened_after_apply_lists_nothing_again(self):
        """User report: after Apply, the same tasks came back in the preview. Applied delays are not changes."""
        self.wizard().action_apply()
        again = self.wizard()
        self.assertEqual((again.moved_count, again.kept_count, again.cleared_count, again.unresolved_count),
                         (0, 1, 0, 0))
        self.assertFalse(again.line_ids, "B already waits: nothing to list")
        self.assertEqual(again.slip_days, 0, "the finish does not move again")
        self.assertEqual(epoch(again.finish_before), epoch(again.finish_after))
        # the welder is no longer needed on A: B's delay can go, and it says so
        self.env['tk.gantt.assignment'].search([('task_id', '=', self.task_a.id)]).unlink()
        freed = self.wizard()
        self.assertEqual((freed.moved_count, freed.cleared_count, freed.kept_count), (0, 1, 0))
        self.assertEqual((freed.line_ids.task_id, freed.line_ids.reason), (self.task_b, 'cleared'))
        self.assertEqual(freed.line_ids.new_start, self.dt('2026-10-05 08:00'))
        self.assertLess(freed.line_ids.wait_days, 0, "it moves earlier")

    def test_the_delay_survives_a_reschedule_and_can_be_cleared(self):
        self.wizard().action_apply()
        self.task_a.tk_progress = 10  # any change: the scheduler runs again
        self.env['tk.gantt.scheduler']._tk_schedule_projects(self.project)
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-08 08:00'), "levelling is not undone")
        self.wizard().action_clear()
        self.assertFalse(self.task_b.tk_level_start)
        self.assertEqual(self.task_b.tk_start, self.dt('2026-10-05 08:00'))

    def test_moving_a_task_yourself_drops_its_delay(self):
        self.wizard().action_apply()
        self.task_b.tk_start = self.dt('2026-10-12 08:00')
        self.assertFalse(self.task_b.tk_level_start)
        self.assertEqual(self.task_b.tk_constraint_type, 'snet')

    def test_within_float_keeps_the_finish(self):
        wizard = self.wizard(within_float=True)
        self.assertEqual(wizard.slip_days, 0)
        self.assertEqual(wizard.unresolved_count, 1)
        self.assertEqual(wizard.line_ids.reason, 'float')

    def test_nothing_to_level(self):
        self.env['tk.gantt.assignment'].search([('task_id', '=', self.task_a.id)]).unlink()
        wizard = self.wizard()
        self.assertEqual((wizard.moved_count, wizard.unresolved_count), (0, 0))
        self.assertFalse(wizard.line_ids)

    def test_project_button_opens_the_preview(self):
        action = self.project.with_user(self.user_manager).action_tk_level()
        self.assertEqual(action['res_model'], 'tk.gantt.level.wizard')
        self.assertEqual(action['views'], [[False, 'form']], "the Gantt opens it with doAction: views needed")
        self.assertEqual(self.project.action_tk_reschedule()['views'], [[False, 'form']])
        wizard = self.env['tk.gantt.level.wizard'].browse(action['res_id'])
        self.assertTrue(wizard.previewed)
        self.assertEqual(epoch(wizard.finish_before), epoch(self.dt('2026-10-07 17:00')))
