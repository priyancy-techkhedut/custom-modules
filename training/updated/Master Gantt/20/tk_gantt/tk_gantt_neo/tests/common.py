# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import datetime

from odoo import Command
from odoo.tests import TransactionCase, new_test_user

from ..models.engine.service import QUEUE_KEY



def office_week(days=5):
    """Attendances Mon–Fri 08:00–12:00 and 13:00–17:00 (one command list for resource.calendar).

    Odoo 19 gave a new calendar exactly these; Odoo 20 copies the company's, which is duration based
    ("8 hours a day", laid out 08:00–16:00), so the tests say what they mean."""
    return [Command.clear()] + [Command.create({'dayofweek': str(day), 'hour_from': hour_from, 'hour_to': hour_to})
                                for day in range(days) for hour_from, hour_to in ((8, 12), (13, 17))]

class GanttNeoCase(TransactionCase):
    """A 40 h/week UTC calendar (Mon–Fri 8–12, 13–17), one project, four tasks, users per group."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.calendar = cls.env['resource.calendar'].create({
            'name': 'Test 40h UTC',
            'tz': 'UTC',
            'company_id': cls.company.id,
            'attendance_ids': office_week(),
        })
        cls.project = cls.env['project.project'].create({
            'name': 'Gantt Test Project',
            'tk_calendar_id': cls.calendar.id,
            'privacy_visibility': 'employees',
        })
        cls.user_viewer = new_test_user(cls.env, login='tkg_viewer', groups='tk_gantt_neo.group_gantt_viewer')
        cls.user_planner = new_test_user(cls.env, login='tkg_planner', groups='tk_gantt_neo.group_gantt_planner')
        cls.user_manager = new_test_user(cls.env, login='tkg_manager', groups='tk_gantt_neo.group_gantt_manager')
        cls.user_project = new_test_user(cls.env, login='tkg_project_user', groups='project.group_project_user')
        Task = cls.env['project.task']
        cls.task_a, cls.task_b, cls.task_c, cls.task_d = [
            # explicit empty assignees: core makes the creator the default assignee
            Task.create({'name': name, 'project_id': cls.project.id, 'user_ids': [Command.clear()]})
            for name in ('Task A', 'Task B', 'Task C', 'Task D')
        ]

    def setUp(self):
        super().setUp()
        # writes made while setting the class up queued a reschedule "for the commit";
        # savepoints do not roll that queue back, so each test starts without it
        self.env.cr.precommit.data.pop(QUEUE_KEY, None)

    def render_pdf_offline(self):
        """Real PDFs in tests (force_report_rendering) without fetching the report stylesheets: the server
        at web.base.url may be stopped, and the test server cannot answer while modules load; the macOS
        wkhtmltopdf then waits forever. Relative links are refused at once (--disable-local-file-access)."""
        self.patch(type(self.env['ir.actions.report']), '_get_report_url', lambda report, layout=None: '')

    @classmethod
    def link(cls, predecessor, successor, **values):
        return cls.env['tk.gantt.link'].create(dict(
            predecessor_task_id=predecessor.id, successor_task_id=successor.id, **values))

    @staticmethod
    def dt(text):
        """'2026-10-05 08:00' -> naive UTC datetime (5 Oct 2026 is a Monday)."""
        return datetime.strptime(text, '%Y-%m-%d %H:%M')
