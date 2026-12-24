# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""A four-task project on the core's 40 h UTC calendar (Mon-Fri 8-12, 13-17), from Mon 5 Oct 2026:

    A (2 d) -> B (3 d) -> C (1 d)      the critical chain: A Mon 5-Tue 6, B Wed 7-Fri 9, C Mon 12
    D (1 d)                            alone: Mon 5, 5 working days of float (near-critical)

Deadline Fri 16 Oct. Status date Mon 5 08:00. No AI provider unless a test adds one.
"""
from datetime import date
from unittest.mock import patch

from .test_client import Scripted
from odoo.addons.tk_gantt_neo.tests.common import GanttNeoCase

CONVERSATIONS = 'odoo.addons.tk_gantt_neo_ai.models.tk_ai_client.CONVERSATIONS'


class AiGanttCase(GanttNeoCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['ir.config_parameter'].set_param('tk_gantt_neo.auto_reschedule', 'False')
        cls.project.write({'date_start': date(2026, 10, 5), 'date': date(2026, 10, 16),
                           'tk_status_date': cls.dt('2026-10-05 08:00')})
        for task, days in ((cls.task_a, 2), (cls.task_b, 3), (cls.task_c, 1), (cls.task_d, 1)):
            task.write({'tk_duration': days, 'tk_duration_uom': 'day'})
        cls.link(cls.task_a, cls.task_b)
        cls.link(cls.task_b, cls.task_c)
        cls.env['tk.gantt.scheduler']._tk_schedule_projects(cls.project)
        cls.env['tk.ai.provider'].with_context(active_test=False).search([]).write({'active': False})
        cls.env['tk.ai.budget'].search([]).write({'active': False})
        cls.ref = staticmethod(lambda task: 'T%d' % task.id)

    def setUp(self):
        super().setUp()
        self.registry.enter_test_mode(self.cr)  # the AI usage log writes through its own cursor
        self.addCleanup(self.registry.leave_test_mode)
        Scripted.script, Scripted.seen = [], []
        patcher = patch.dict(CONVERSATIONS, {'anthropic': Scripted})
        patcher.start()
        self.addCleanup(patcher.stop)

    def provider(self):
        return self.env['tk.ai.provider'].create({'name': 'Test Claude', 'kind': 'anthropic',
                                                  'api_key': 'sk-ant-test-0000000000', 'sequence': 1})
