# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Importing MS Project and Primavera files: mapping, preview (rolled back), import, undo.

office_fitout.xml (MS Project, Paris time). Standard calendar Mon-Fri 8-12, 13-17 with
Founders Day off (Fri 13 Nov) and a half day (Fri 20 Nov, 8-12); a Six-Day Week calendar
Mon-Sat 7-12, 13-16. Status date Thu 5 Nov 12:00. The dates in the file, worked out by hand
with MS Project's rules, are the dates Gantt Master must find:
* Survey site, done Mon 2 08:00 - Tue 3 17:00; Draw layout (3 d, 50 %) Wed 4 08:00 - Fri 6 17:00:
  12 h done, the rest resumes at the status date Thu 13:00;
* Design approved (milestone) Fri 6 17:00; Order furniture FS+1d: Tue 10 08:00 - Tue 17 17:00
  (Fri 13 off); Order IT equipment SS+2d: Thu 12 08:00 - Wed 18 17:00;
* Demolition (Six-Day Week) Sat 7 07:00 - Tue 10 16:00; Partition walls (Start No Earlier Than
  Wed 11 08:00) to Wed 18 17:00; Electrical SS+40 %: Mon 16 08:00 - Thu 19 17:00;
* Painting Fri 20 08:00 (half day) - Wed 25 12:00; Install furniture Wed 25 13:00 - Fri 27 12:00
  (an elapsed lag of 2 days from Order furniture does not drive); Move in Fri 27 12:00;
  Snag list (manual) Mon 30.

pipeline_station.xer (Primavera P6): data date Fri 6 Nov 08:00; Excavate started Wed 4, 24 h of
its 40 h remain: Fri 6 08:00 - Tue 10 17:00; Pour foundations Wed 11 - Mon 16 (Fri 13 off);
Foundations ready (finish milestone, FS+2d) Wed 18 17:00; Install pumps (6-day calendar)
Thu 19 07:00 - Sat 21 16:00; Pipework SS+1d Fri 20 08:00 - Thu 26 17:00.
"""
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged
from odoo.tools import BinaryBytes

from .common import ExchangeCase, fixture


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestMspdiImport(ExchangeCase):

    def counts(self):
        return tuple(self.env[model].sudo().with_context(active_test=False).search_count([])
                     for model in ('project.project', 'project.task', 'resource.calendar', 'resource.resource',
                                   'resource.calendar.leaves', 'tk.gantt.link', 'tk.gantt.baseline'))

    def test_mapping(self):
        job = self.job('office_fitout.xml')
        self.assertEqual((job.state, job.file_format, job.project_name), ('map', 'mspdi', 'Office Fit-Out'))
        self.assertEqual((job.task_count, job.summary_count, job.milestone_count, job.link_count,
                          job.assignment_count), (15, 3, 2, 15, 8))
        self.assertEqual([(line.name, line.is_project, line.action) for line in job.calendar_ids],
                         [('Standard', True, 'create'), ('Six-Day Week', False, 'create')],
                         "resource calendars are not mapped: their days off go with the resource")
        self.assertIn('Mon–Fri', job.calendar_ids[0].summary)
        lines = {line.name: line for line in job.resource_ids}
        self.assertEqual((lines['Ana Ruiz'].action, lines['Ana Ruiz'].user_id), ('user', self.ana),
                         "matched by e-mail")
        self.assertEqual(lines['Bob Stone'].action, 'create')
        self.assertEqual(lines['Paint'].action, 'skip', "materials are not planned in working time")
        self.assertIn('Old idea', job.log)
        self.assertIn('New Year', job.log)

    def test_existing_calendar_by_name(self):
        calendar = self.env['resource.calendar'].create({'name': 'six-day week', 'tz': 'Europe/Paris'})
        job = self.job('office_fitout.xml')
        line = job.calendar_ids.filtered(lambda item: item.name == 'Six-Day Week')
        self.assertEqual((line.action, line.calendar_id), ('existing', calendar))

    def test_preview_rolls_back(self):
        job = self.job('office_fitout.xml')
        before = self.counts()
        job.action_preview()
        self.assertEqual(self.counts(), before, "the preview saves nothing")
        self.assertEqual((job.state, job.error), ('preview', False))
        report = job.preview_data
        self.assertEqual((report['tasks'], report['links'], report['assignments']), (15, 15, 7))
        self.assertEqual((report['compared'], report['same']), (12, 12),
                         "every task on the dates MS Project gives it")
        self.assertEqual((report['file_finish'], report['finish']), ('2026-11-30 17:00', '2026-11-30 17:00'))
        self.assertEqual(sorted(report['calendars_created']), ['Six-Day Week', 'Standard'])
        self.assertEqual(sorted(report['resources_created']), ['Bob Stone', 'Scissor Lift'])
        self.assertTrue(report['baseline'])
        self.assertEqual(len(report['notes']), 3, report['notes'])
        self.assertIn('12 of 12', job.preview_html.replace('</strong>', '').replace('<strong>', ''))

    def test_import(self):
        job = self.job('office_fitout.xml')
        lines = {line.name: line for line in job.resource_ids}
        lines['Scissor Lift'].resource_type = 'material'
        job.action_preview()
        job.action_import()
        self.assertEqual((job.state, job.error), ('done', False))
        project = job.project_id
        self.assertEqual(project.name, 'Office Fit-Out')
        self.assertEqual(project.tk_status_date, self.utc('2026-11-05 12:00'))
        self.assertEqual((str(project.date_start), str(project.date)), ('2026-11-02', '2026-11-30'))
        self.assertTrue(project.allow_task_dependencies)

        tasks = {task.name: task for task in self.env['project.task'].search([('project_id', '=', project.id)])}
        self.assertEqual(len(tasks), 15)
        self.assertEqual(tasks['Survey site'].parent_id, tasks['Design'])
        self.assertTrue(tasks['Design'].tk_is_summary)
        self.assertEqual(tasks['Design'].tk_progress_mode, 'subtask')
        self.assertEqual((tasks['Order furniture'].tk_duration, tasks['Order furniture'].tk_duration_uom), (5.0, 'day'))
        self.assertTrue(tasks['Move in'].tk_is_milestone)
        self.assertEqual(tasks['Snag list'].tk_schedule_mode, 'manual')
        self.assertEqual((tasks['Partition walls'].tk_constraint_type, tasks['Partition walls'].tk_constraint_date),
                         ('snet', self.utc('2026-11-11 08:00')))
        self.assertTrue(tasks['Partition walls'].tk_effort_driven)
        deadline = self.env['project.task']._tk_gantt_date_fields()['deadline']
        self.assertEqual(tasks['Move in'][deadline], self.utc('2026-11-30 17:00'))
        self.assertEqual((tasks['Survey site'].state, tasks['Survey site'].tk_actual_finish),
                         ('1_done', self.utc('2026-11-03 17:00')))
        self.assertEqual(tasks['Draw layout'].tk_progress, 50.0)
        self.assertIn('Check the sockets', tasks['Survey site'].description)
        self.assertEqual(tasks['Design'].tk_progress, 70.0, "rolled up from the sub-tasks, as in MS Project")
        expected = {
            'Survey site': ('2026-11-02 08:00', '2026-11-03 17:00'),
            'Draw layout': ('2026-11-04 08:00', '2026-11-06 17:00'),
            'Design approved': ('2026-11-06 17:00', '2026-11-06 17:00'),
            'Order furniture': ('2026-11-10 08:00', '2026-11-17 17:00'),
            'Order IT equipment': ('2026-11-12 08:00', '2026-11-18 17:00'),
            'Demolition': ('2026-11-07 07:00', '2026-11-10 16:00'),
            'Partition walls': ('2026-11-11 08:00', '2026-11-18 17:00'),
            'Electrical': ('2026-11-16 08:00', '2026-11-19 17:00'),
            'Painting': ('2026-11-20 08:00', '2026-11-25 12:00'),
            'Install furniture': ('2026-11-25 13:00', '2026-11-27 12:00'),
            'Move in': ('2026-11-27 12:00', '2026-11-27 12:00'),
            'Snag list': ('2026-11-30 08:00', '2026-11-30 17:00'),
            'Build': ('2026-11-07 07:00', '2026-11-27 12:00'),
        }
        found = {name: (self.local(tasks[name].tk_start), self.local(tasks[name].tk_end)) for name in expected}
        self.assertEqual(found, expected)

        links = self.env['tk.gantt.link'].search([('project_id', '=', project.id)])
        self.assertEqual(len(links), 15)
        by_pair = {(link.predecessor_task_id.name, link.successor_task_id.name): link for link in links}
        lag = by_pair[('Design approved', 'Order furniture')]
        self.assertEqual((lag.link_type, lag.lag_value, lag.lag_uom), ('fs', 1.0, 'day'))
        percent = by_pair[('Partition walls', 'Electrical')]
        self.assertEqual((percent.link_type, percent.lag_value, percent.lag_uom), ('ss', 40.0, 'percent'))
        elapsed = by_pair[('Order furniture', 'Install furniture')]
        self.assertEqual((elapsed.lag_value, elapsed.lag_uom, elapsed.lag_calendar_mode), (2.0, 'day', 'elapsed'))
        self.assertIn(('Design', 'Procurement'), by_pair)
        self.assertIn(tasks['Draw layout'], tasks['Design approved'].depend_on_ids, "core Blocked By follows")

        standard = project.tk_calendar_id
        self.assertEqual((standard.name, standard.tz, standard.hours_per_week), ('Standard', 'Europe/Paris', 40.0))
        leaves = standard.global_leave_ids.sorted('date_from')
        self.assertEqual([(leave.name, self.local(leave.date_from), self.local(leave.date_to)) for leave in leaves], [
            ('Founders Day', '2026-11-13 00:00', '2026-11-13 23:59'),
            ('Half Day', '2026-11-20 13:00', '2026-11-20 17:00'),
        ], "the file's days off, not the company's")
        self.assertEqual(tasks['Demolition'].tk_calendar_id.name, 'Six-Day Week')
        self.assertFalse(tasks['Painting'].tk_calendar_id, "the project calendar is not repeated on tasks")

        assignments = self.env['tk.gantt.assignment'].search([('project_id', '=', project.id)])
        self.assertEqual(len(assignments), 7, "Paint (a material) is left out")
        by_task = {(item.task_id.name, item.resource_id.name): item for item in assignments}
        self.assertEqual(by_task[('Order furniture', 'Ana Ruiz')].units, 50.0)
        self.assertEqual(by_task[('Order furniture', 'Ana Ruiz')].user_id, self.ana)
        self.assertIn(self.ana, tasks['Survey site'].user_ids, "assignees follow")
        lift = by_task[('Partition walls', 'Scissor Lift')].resource_id
        self.assertEqual((lift.resource_type, lift.calendar_id), ('material', standard))
        bob = by_task[('Painting', 'Bob Stone')].resource_id
        self.assertFalse(bob.user_id)

        baseline = project.tk_current_baseline_id
        self.assertEqual((baseline.baseline_type, len(baseline.line_ids)), ('full', 5))
        line = baseline.line_ids.filtered(lambda item: item.task_id == tasks['Order furniture'])
        self.assertEqual((self.local(line.bl_start), line.bl_cost), ('2026-11-09 08:00', 26600.0))
        self.assertEqual(tasks['Order furniture'].tk_fixed_cost, 25000.0)
        self.assertEqual(bob.tk_hourly_cost, 48.5)

    def test_resource_days_off(self):
        """A resource created from the file keeps its own days off (MS Project resource calendar)."""
        job = self.job('office_fitout.xml')
        ana = job.resource_ids.filtered(lambda item: item.name == 'Ana Ruiz')
        ana.write({'action': 'create', 'user_id': False})
        job.action_preview()
        job.action_import()
        resource = self.env['resource.resource'].search([('id', 'in', job.created_data['resources']),
                                                         ('name', '=', 'Ana Ruiz')])
        leaves = self.env['resource.calendar.leaves'].search([('resource_id', '=', resource.id)])
        self.assertEqual([(self.local(leave.date_from), self.local(leave.date_to)) for leave in leaves],
                         [('2026-11-23 00:00', '2026-11-24 23:59')])

    def test_undo(self):
        job = self.job('office_fitout.xml')
        before = self.counts()
        with self.assertRaisesRegex(UserError, 'Preview the import first'):
            job.action_import()
        job.action_preview()
        job.action_import()
        project = job.project_id
        self.assertTrue(project)
        job.action_undo()
        self.assertEqual(job.state, 'undone')
        self.assertFalse(project.exists())
        after = list(self.counts())
        after[3] -= 1  # Ana's resource stays: a user's resource, as the HR app makes it
        self.assertEqual(tuple(after), before, "project, tasks, links, calendars, resources and time off gone")
        self.assertTrue(self.env['resource.resource'].search([('user_id', '=', self.ana.id)]))

    def test_undo_keeps_what_is_used(self):
        job = self.job('office_fitout.xml')
        job.action_preview()
        job.action_import()
        standard = job.project_id.tk_calendar_id
        other = self.env['project.project'].create({'name': 'Uses the calendar', 'tk_calendar_id': standard.id})
        job.action_undo()
        self.assertTrue(standard.exists())
        self.assertEqual(len(standard.global_leave_ids), 2)
        self.assertTrue(other.exists())

    def test_failure_rolls_back(self):
        job = self.job('office_fitout.xml')
        job.action_preview()
        before = self.counts()
        Job = type(job)
        with patch.object(Job, '_tk_report', side_effect=UserError("The scheduler ran out of coffee")):
            job.action_import()
        self.assertEqual(job.state, 'failed')
        self.assertIn('coffee', job.error)
        self.assertEqual(self.counts(), before, "nothing of a failed import stays")
        self.assertFalse(job.project_id)
        job.action_back()
        logger = 'odoo.addons.tk_gantt_neo_exchange.models.tk_gantt_exchange_job'
        with patch.object(Job, '_tk_report', side_effect=ZeroDivisionError("division by zero")), \
                self.assertLogs(logger, level='ERROR'):
            job.action_preview()
        self.assertEqual((job.state, job.error), ('map', 'division by zero'))
        job.action_preview()
        self.assertEqual(job.state, 'preview')

    def test_rights(self):
        with self.assertRaises(AccessError):
            self.job('office_fitout.xml', user=self.planner)
        manager_only = self.env['res.users'].create({
            'name': 'Gantt admin, project user', 'login': 'tkx_gantt_admin',
            'group_ids': [(4, self.env.ref('tk_gantt_neo.group_gantt_manager').id)],
        })
        job = self.job('office_fitout.xml', user=manager_only)
        with self.assertRaisesRegex(UserError, 'right to create projects'):
            job.action_preview()

    def test_mapping_checks(self):
        job = self.job('office_fitout.xml')
        job.calendar_ids[0].write({'action': 'existing', 'calendar_id': False})
        with self.assertRaisesRegex(UserError, 'Standard'):
            job.action_preview()

    def test_new_file_starts_over(self):
        job = self.job('office_fitout.xml')
        job.write({'file': BinaryBytes(fixture('pipeline_station.xer')), 'filename': 'pipeline_station.xer'})
        self.assertEqual((job.state, len(job.calendar_ids), len(job.resource_ids)), ('upload', 0, 0))
        job.action_analyse()
        self.assertEqual(job.file_format, 'xer')

    def test_not_a_plan(self):
        Job = self.env['tk.gantt.exchange.job'].with_user(self.importer)
        for data, message in ((b'name,start\nA,2026-11-02\n', 'MS Project XML'),
                              (b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1rest', 'Save As'),
                              (b'<Invoice/>', 'not an MS Project file')):
            job = Job.create({'file': BinaryBytes(data), 'filename': 'plan.bin'})
            with self.assertRaisesRegex(UserError, message):
                job.action_analyse()


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestXerImport(ExchangeCase):

    def test_import(self):
        crew = new_test_user(self.env, login='tkx_crew', name='Crew A', email='crew.a@example.com',
                             groups='base.group_user')
        job = self.job('pipeline_station.xer')
        self.assertEqual(job.source_count, 2)
        self.assertEqual(job.source_id.key, '101')
        lines = {line.name: line for line in job.resource_ids}
        self.assertEqual((lines['Crew A'].action, lines['Crew A'].user_id), ('user', crew))
        self.assertEqual((lines['Crane 50t'].action, lines['Crane 50t'].resource_type), ('create', 'material'))
        self.assertEqual(lines['Concrete'].action, 'skip')
        job.action_preview()
        report = job.preview_data
        self.assertEqual((report['compared'], report['same']), (7, 7), "every activity on P6's dates")
        self.assertEqual(len(report['notes']), 6, report['notes'])
        job.action_import()
        project = job.project_id
        self.assertEqual(project.name, 'PS-01 – Pipeline Station')
        self.assertEqual(project.tk_status_date, self.utc('2026-11-06 08:00'), "the data date")
        tasks = {task.name: task for task in self.env['project.task'].search([('project_id', '=', project.id)])}
        self.assertEqual(len(tasks), 9)
        self.assertEqual(tasks['Excavate'].parent_id, tasks['Civil'])
        self.assertEqual(tasks['Excavate'].tk_progress, 40.0)
        self.assertEqual((self.local(tasks['Excavate'].tk_end), self.local(tasks['Pipework'].tk_end)),
                         ('2026-11-10 17:00', '2026-11-26 17:00'))
        self.assertEqual(tasks['Install pumps'].tk_calendar_id.name, 'Equipment 6 Day')
        crane = self.env['tk.gantt.assignment'].search([('task_id', '=', tasks['Pour foundations'].id),
                                                        ('resource_id.name', '=', 'Crane 50t')])
        self.assertEqual((crane.units, crane.resource_type), (50.0, 'material'))

    def test_choose_the_project(self):
        job = self.job('pipeline_station.xer')
        job.source_id = job.source_ids.filtered(lambda source: source.key == '102')
        job.action_analyse()
        self.assertEqual((job.task_count, job.project_name), (1, 'OTHER – Other Project'))
