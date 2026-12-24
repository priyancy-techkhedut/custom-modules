# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Exports: the MS Project round trip (import a file, export the project, compare) and iCalendar."""
import base64

from odoo.exceptions import AccessError
from odoo.tests import new_test_user, tagged

from ..models.formats import compare, mspdi
from .common import ExchangeCase, fixture
from odoo.addons.tk_gantt_neo.tests.common import office_week


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestExport(ExchangeCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.viewer = new_test_user(cls.env, login='tkx_viewer', groups='tk_gantt_neo.group_gantt_viewer')

    def imported(self):
        """The fixture imported with every person as a new resource (their days off and rates come too)."""
        job = self.job('office_fitout.xml')
        for line in job.resource_ids.filtered(lambda item: item.action == 'user'):
            line.write({'action': 'create', 'user_id': False})
        job.action_preview()
        job.action_import()
        project = job.project_id
        project.privacy_visibility = 'employees'
        return project

    def test_round_trip(self):
        """MS Project file -> Gantt Master -> MS Project file: the same plan, but for what the import
        leaves out on purpose (the material and its assignment) and rates without the cost add-on."""
        project = self.imported()
        exported = self.env['tk.gantt.exchange'].with_user(self.importer).gantt_neo_export_mspdi(project.id)
        self.assertTrue(exported['filename'].endswith('.xml'))
        original = mspdi.read(fixture('office_fitout.xml'))
        again = mspdi.read(base64.b64decode(exported['data']))
        differences = compare.compare(original, again)
        expected = [line for line in differences if 'Paint' in line]
        self.assertEqual(len(expected), 2, differences)
        unexpected = [line for line in differences if 'Paint' not in line]
        self.assertEqual(unexpected, [])

    def test_export_writes_calendars_and_days_off(self):
        project = self.imported()
        plan = self.env['tk.gantt.exchange']._tk_plan(project)
        calendars = {calendar.name: calendar for calendar in plan.calendars.values()}
        standard = calendars['Standard']
        self.assertEqual([(str(item.start), item.periods) for item in standard.exceptions],
                         [('2026-11-13', ()), ('2026-11-20', ((480, 720),))])
        ana = calendars['Ana Ruiz']
        self.assertEqual(plan.calendars[ana.base].name, 'Standard')
        self.assertEqual([(str(item.start), str(item.end), item.name) for item in ana.exceptions],
                         [('2026-11-23', '2026-11-24', 'Vacation')], "the resource's own days off, merged")

    def test_export_of_a_plan_made_in_odoo(self):
        """A project planned in Gantt Master opens in MS Project: a valid file, every task, link and person."""
        calendar = self.env['resource.calendar'].create({'name': 'Plant 40h', 'tz': 'UTC', 'attendance_ids': office_week()})
        project = self.env['project.project'].create({'name': 'Plant', 'tk_calendar_id': calendar.id,
                                                      'privacy_visibility': 'employees'})
        Task = self.env['project.task']
        a = Task.create({'name': 'Dig', 'project_id': project.id, 'tk_duration': 2, 'user_ids': [(5,)]})
        b = Task.create({'name': 'Pour', 'project_id': project.id, 'tk_duration': 1, 'user_ids': [(5,)]})
        m = Task.create({'name': 'Done', 'project_id': project.id, 'tk_is_milestone': True, 'user_ids': [(5,)]})
        self.env['tk.gantt.link'].create([
            {'predecessor_task_id': a.id, 'successor_task_id': b.id, 'lag_value': 4, 'lag_uom': 'hour'},
            {'predecessor_task_id': b.id, 'successor_task_id': m.id},
        ])
        self.env['tk.gantt.assignment'].create({'task_id': a.id, 'resource_id': self.env['tk.gantt.assignment']
                                                ._tk_resource_for_user(self.ana, self.env.company).id})
        self.env['tk.gantt.scheduler']._tk_schedule_projects(project)
        exported = self.env['tk.gantt.exchange'].gantt_neo_export_mspdi(project.id)
        plan = mspdi.read(base64.b64decode(exported['data']))
        self.assertEqual([task.name for task in plan.tasks], ['Dig', 'Pour', 'Done'])
        self.assertEqual([(link.type, link.lag) for link in plan.links], [('fs', 4.0), ('fs', 0.0)])
        self.assertEqual([resource.email for resource in plan.resources.values()], ['ana.ruiz@example.com'])
        tasks = {task.name: task for task in plan.tasks}
        self.assertEqual(tasks['Done'].start, tasks['Pour'].finish)
        self.assertEqual(tasks['Dig'].duration_hours, 16.0)
        log = self.env['tk.gantt.exchange.job'].search([('project_id', '=', project.id), ('direction', '=', 'export')])
        self.assertEqual((log.file_format, log.state, log.task_count), ('mspdi', 'done', 3), "exports are logged")

    def test_viewers_export(self):
        project = self.imported()
        exchange = self.env['tk.gantt.exchange'].with_user(self.viewer)
        self.assertTrue(exchange.gantt_neo_export_mspdi(project.id)['data'])
        self.assertTrue(exchange.gantt_neo_export_ical(project.id)['data'])
        with self.assertRaises(AccessError):
            self.env['tk.gantt.exchange.job'].with_user(self.viewer).search([])
        nobody = new_test_user(self.env, login='tkx_nobody', groups='project.group_project_user')
        with self.assertRaises(AccessError):
            self.env['tk.gantt.exchange'].with_user(nobody).gantt_neo_export_mspdi(project.id)

    def test_ical(self):
        project = self.imported()
        exported = self.env['tk.gantt.exchange'].gantt_neo_export_ical(project.id)
        self.assertTrue(exported['filename'].endswith('.ics'))
        text = base64.b64decode(exported['data']).decode()
        self.assertEqual(text.count('BEGIN:VEVENT'), 2, "the two milestones")
        self.assertIn('SUMMARY:Design approved', text)
        self.assertIn('DTSTART;VALUE=DATE:20261106', text)
        self.assertIn('SUMMARY:Move in', text)
        self.assertIn('DTSTART;VALUE=DATE:20261127', text)
        self.assertIn('X-WR-CALNAME:Office Fit-Out – Milestones', text)

    def test_feed_rights(self):
        project = self.imported()
        with self.assertRaises(AccessError):
            project.with_user(self.viewer).action_tk_ical_enable()
        project.with_user(self.importer).action_tk_ical_enable()
        url = project.with_user(self.importer).tk_ical_url
        self.assertIn('/gantt_neo/milestones/%s/' % project.id, url)
        project.with_user(self.importer).action_tk_ical_enable()
        self.assertNotEqual(project.with_user(self.importer).tk_ical_url, url, "a new address each time")
        project.with_user(self.importer).action_tk_ical_disable()
        self.assertFalse(project.with_user(self.importer).tk_ical_url)
