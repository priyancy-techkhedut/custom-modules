# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The file formats on their own (no database): MS Project XML in and out, Primavera XER in, iCalendar out.

The fixtures are described in test_import.py, with the dates worked out by hand.
"""
from datetime import date, datetime

from lxml import etree

from odoo.tests import BaseCase, tagged

from ..models.formats import compare, ical, mspdi, xer
from ..models.formats.plan import ExchangeError, Link, Plan, Task, outline_parents
from .common import fixture


def at(text):
    return datetime.strptime(text, '%Y-%m-%d %H:%M')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestMspdiRead(BaseCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plan = mspdi.read(fixture('office_fitout.xml'))
        cls.tasks = {task.name: task for task in cls.plan.tasks}

    def test_project(self):
        plan = self.plan
        self.assertEqual(plan.name, 'Office Fit-Out', "the title, not the file name")
        self.assertEqual((plan.start, plan.finish), (at('2026-11-02 08:00'), at('2026-11-30 17:00')))
        self.assertEqual(plan.status_date, at('2026-11-05 12:00'))
        self.assertEqual((plan.hours_per_day, plan.hours_per_week, plan.currency), (8.0, 40.0, 'EUR'))
        self.assertEqual(plan.calendar, '1')

    def test_outline(self):
        names = [task.name for task in self.plan.tasks]
        self.assertNotIn('Office Fit-Out', names, "the project summary task (UID 0) is the project itself")
        self.assertNotIn('Old idea', names, "inactive tasks are left out")
        self.assertEqual(len(names), 15)
        tasks = self.tasks
        self.assertEqual(tasks['Survey site'].parent, tasks['Design'].key)
        self.assertIsNone(tasks['Move in'].parent)
        self.assertEqual([task.name for task in self.plan.tasks if task.summary], ['Design', 'Procurement', 'Build'])
        self.assertEqual([task.name for task in self.plan.tasks if task.milestone], ['Design approved', 'Move in'])
        self.assertEqual(tasks['Electrical'].code, '3.3')

    def test_tasks(self):
        tasks = self.tasks
        self.assertEqual(tasks['Order furniture'].duration_hours, 40.0)
        self.assertEqual(tasks['Order furniture'].fixed_cost, 25000.0, "MS Project writes costs in cents")
        self.assertEqual((tasks['Partition walls'].constraint, tasks['Partition walls'].constraint_date),
                         ('snet', at('2026-11-11 08:00')))
        self.assertTrue(tasks['Partition walls'].effort_driven)
        self.assertEqual(tasks['Move in'].deadline, at('2026-11-30 17:00'))
        self.assertTrue(tasks['Snag list'].manual)
        self.assertEqual(tasks['Demolition'].calendar, '2')
        self.assertEqual(tasks['Survey site'].notes, 'Measure every room.\nCheck the sockets.')
        survey = tasks['Survey site']
        self.assertEqual((survey.progress, survey.actual_start, survey.actual_finish),
                         (100.0, at('2026-11-02 08:00'), at('2026-11-03 17:00')))
        self.assertEqual(survey.baseline.cost, 1200.0)
        self.assertEqual(tasks['Order furniture'].baseline.start, at('2026-11-09 08:00'))

    def test_links(self):
        tasks = self.tasks
        links = {(link.predecessor, link.successor): link for link in self.plan.links}
        self.assertEqual(len(links), 15)
        lag_day = links[(tasks['Design approved'].key, tasks['Order furniture'].key)]
        self.assertEqual((lag_day.type, lag_day.lag, lag_day.lag_uom), ('fs', 8.0, 'day'),
                         "LinkLag is in tenths of a minute: 4800 = 8 h, shown in days")
        percent = links[(tasks['Partition walls'].key, tasks['Electrical'].key)]
        self.assertEqual((percent.type, percent.lag, percent.lag_uom), ('ss', 40.0, 'percent'))
        elapsed = links[(tasks['Order furniture'].key, tasks['Install furniture'].key)]
        self.assertEqual((elapsed.lag, elapsed.elapsed), (48.0, True), "2 elapsed days")
        self.assertEqual(links[(tasks['Draw layout'].key, tasks['Order IT equipment'].key)].type, 'ff')
        self.assertIn((tasks['Design'].key, tasks['Procurement'].key), links, "links on summary tasks are kept")

    def test_calendars(self):
        calendars = self.plan.calendars
        standard = calendars['1']
        self.assertEqual(standard.week[0], ((480, 720), (780, 1020)))
        self.assertEqual(standard.week[5], ())
        self.assertEqual([(item.start, item.periods, item.name) for item in standard.exceptions], [
            (date(2026, 11, 13), (), 'Founders Day'),
            (date(2026, 11, 20), ((480, 720),), 'Half Day'),
        ], "the yearly New Year is not a date range: left out, and noted")
        self.assertEqual(calendars['2'].hours_per_week(), 48.0)
        ana = calendars['3']
        self.assertEqual((ana.base, ana.week, len(ana.exceptions)), ('1', standard.week, 1),
                         "a resource calendar works its base calendar's week, with its own days off")
        self.assertEqual((ana.exceptions[0].start, ana.exceptions[0].end), (date(2026, 11, 23), date(2026, 11, 24)))

    def test_resources_and_assignments(self):
        resources = {resource.name: resource for resource in self.plan.resources.values()}
        self.assertEqual(sorted(resources), ['Ana Ruiz', 'Bob Stone', 'Paint', 'Scissor Lift'],
                         "the empty resource UID 0 is left out")
        self.assertEqual((resources['Ana Ruiz'].email, resources['Ana Ruiz'].rate), ('ana.ruiz@example.com', 75.0))
        self.assertEqual(resources['Paint'].kind, 'material')
        self.assertEqual(len(self.plan.assignments), 8, "the unassigned row (-65535) is left out")
        half = [item for item in self.plan.assignments if item.units == 50.0]
        self.assertEqual(len(half), 2)

    def test_notes(self):
        self.assertEqual(sorted(code for code, _values in self.plan.notes), ['inactive_task', 'recurring_exception'])

    def test_bad_files(self):
        with self.assertRaises(ExchangeError) as caught:
            mspdi.read(b'<Project><Tasks>')
        self.assertEqual(caught.exception.code, 'bad_xml')
        with self.assertRaises(ExchangeError) as caught:
            mspdi.read(b'<Invoice/>')
        self.assertEqual(caught.exception.code, 'not_mspdi')

    def test_no_entities(self):
        """An uploaded file never reads local files or the network (XXE)."""
        evil = (b'<?xml version="1.0"?><!DOCTYPE p [<!ENTITY secret SYSTEM "file:///etc/passwd">]>'
                b'<Project xmlns="http://schemas.microsoft.com/project"><Title>&secret;</Title></Project>')
        try:
            plan = mspdi.read(evil)
        except ExchangeError:
            return
        self.assertNotIn('root', plan.name)


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestMspdiWrite(BaseCase):

    def test_round_trip(self):
        """Read, write, read again: the same plan."""
        plan = mspdi.read(fixture('office_fitout.xml'))
        again = mspdi.read(mspdi.write(plan, now=at('2026-11-05 12:30')))
        self.assertEqual(compare.compare(plan, again), [])

    def test_schema_order(self):
        """MS Project refuses elements out of the schema's order."""
        plan = mspdi.read(fixture('office_fitout.xml'))
        root = etree.fromstring(mspdi.write(plan))
        self.assertEqual(etree.QName(root).namespace, mspdi.NS)
        order = ['UID', 'ID', 'Name', 'Active', 'Manual', 'Type', 'IsNull', 'WBS', 'OutlineNumber', 'OutlineLevel',
                 'Priority', 'Start', 'Finish', 'Duration', 'ManualStart', 'ManualFinish', 'ManualDuration',
                 'DurationFormat', 'EffortDriven', 'Milestone', 'Summary', 'FixedCost', 'PercentComplete',
                 'ActualStart', 'ActualFinish', 'ConstraintType', 'CalendarUID', 'ConstraintDate', 'Deadline', 'Notes',
                 'PredecessorLink', 'Baseline']
        for task in root.iter('{%s}Task' % mspdi.NS):
            names = [etree.QName(child).localname for child in task]
            positions = [order.index(name) for name in names]
            self.assertEqual(positions, sorted(positions), names)
        top = [etree.QName(child).localname for child in root]
        self.assertEqual(top[-4:], ['Calendars', 'Tasks', 'Resources', 'Assignments'])
        self.assertLess(top.index('StartDate'), top.index('CalendarUID'))
        self.assertLess(top.index('MinutesPerDay'), top.index('StatusDate'))

    def test_numbers(self):
        plan = Plan(name='P', hours_per_day=8.0)
        plan.tasks = [Task(key='a', name='A', duration_hours=12.5), Task(key='b', name='B', duration_hours=8.0)]
        plan.links = [Link('a', 'b', 'ss', 4.0, 'hour'), ]
        root = etree.fromstring(mspdi.write(plan))
        ns = {'p': mspdi.NS}
        self.assertEqual(root.findtext('.//p:Task/p:Duration', namespaces=ns), 'PT12H30M0S')
        self.assertEqual(root.findtext('.//p:PredecessorLink/p:LinkLag', namespaces=ns), '2400',
                         "4 h = 240 minutes = 2400 tenths")
        self.assertEqual(root.findtext('.//p:PredecessorLink/p:Type', namespaces=ns), '3')
        self.assertEqual(root.findtext('.//p:PredecessorLink/p:PredecessorUID', namespaces=ns), '1')

    def test_units(self):
        self.assertEqual(mspdi.unit(7), ('day', False))
        self.assertEqual(mspdi.unit(8), ('day', True))
        self.assertEqual(mspdi.unit(5), ('hour', False))
        self.assertEqual(mspdi.unit(20), ('percent', True))
        self.assertEqual(mspdi.unit(39), ('day', False), "estimated days")
        self.assertEqual(mspdi.hours('PT40H30M0S'), 40.5)
        self.assertEqual(mspdi.hours('P2D', 8.0), 16.0)
        self.assertEqual(mspdi.duration(1.0 / 3), 'PT0H20M0S')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestXerRead(BaseCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plan = xer.read(fixture('pipeline_station.xer'))
        cls.tasks = {task.name: task for task in cls.plan.tasks}

    def test_projects(self):
        plan = self.plan
        self.assertEqual(plan.projects, [('101', 'PS-01 – Pipeline Station', 7),
                                         ('102', 'OTHER – Other Project', 1)])
        self.assertEqual(plan.project_key, '101', "the project with the most activities")
        self.assertEqual(plan.status_date, at('2026-11-06 08:00'), "the data date")
        other = xer.read(fixture('pipeline_station.xer'), project='102')
        self.assertEqual([task.name for task in other.tasks], ['Other work'])

    def test_outline(self):
        self.assertEqual([task.name for task in self.plan.tasks], [
            'Civil', 'Mobilise', 'Excavate', 'Pour foundations', 'Foundations ready',
            'Mechanical', 'Install pumps', 'Pipework', 'Commissioning complete',
        ], "WBS nodes become summary tasks, activities follow by start; the empty WBS node is left out")
        self.assertEqual(self.tasks['Excavate'].parent, self.tasks['Civil'].key)
        self.assertEqual(self.tasks['Excavate'].code, 'A1010')

    def test_activities(self):
        excavate = self.tasks['Excavate']
        self.assertEqual((excavate.duration_hours, excavate.progress), (40.0, 40.0),
                         "original 40 h, 24 h remaining: 40 % by duration, so 24 h of work remain")
        self.assertEqual(excavate.actual_start, at('2026-11-04 08:00'))
        mobilise = self.tasks['Mobilise']
        self.assertEqual((mobilise.progress, mobilise.actual_finish), (100.0, at('2026-11-03 17:00')))
        ready = self.tasks['Foundations ready']
        self.assertTrue(ready.milestone)
        self.assertEqual((ready.start, ready.finish), (at('2026-11-18 17:00'), at('2026-11-18 17:00')))
        pipework = self.tasks['Pipework']
        self.assertEqual((pipework.constraint, pipework.constraint_date), ('snet', at('2026-11-20 08:00')))
        self.assertEqual(self.tasks['Install pumps'].calendar, 'c2')

    def test_links(self):
        tasks = self.tasks
        links = {(link.predecessor, link.successor): link for link in self.plan.links}
        self.assertEqual(len(links), 6)
        kept = links[(tasks['Excavate'].key, tasks['Pour foundations'].key)]
        self.assertEqual(kept.type, 'fs', "FS and FF between the same tasks, same lag: the first stays")
        lagged = links[(tasks['Pour foundations'].key, tasks['Foundations ready'].key)]
        self.assertEqual((lagged.lag, lagged.lag_uom), (16.0, 'day'))
        codes = sorted(code for code, _values in self.plan.notes)
        self.assertEqual(codes, ['empty_wbs', 'link_cross_project', 'link_duplicate', 'physical_percent',
                                 'secondary_constraint'])

    def test_largest_lag_wins(self):
        plan = Plan()
        plan.tasks = [Task(key='a', name='A', duration_hours=8.0), Task(key='b', name='B', duration_hours=8.0)]
        plan.links = [Link('a', 'b', 'fs', 0.0), Link('a', 'b', 'ss', 4.0, 'hour'), Link('a', 'b', 'ff', 2.0)]
        plan.clean_links()
        self.assertEqual([(link.type, link.lag) for link in plan.links], [('ss', 4.0)])
        self.assertEqual(len(plan.notes), 2)

    def test_calendars_and_resources(self):
        calendars = self.plan.calendars
        self.assertEqual(sorted(calendars), ['c1', 'c2'], "only the calendars the project uses")
        self.assertEqual(calendars['c1'].week[0], ((480, 720), (780, 1020)))
        self.assertEqual(calendars['c2'].week[5], ((420, 720), (780, 960)), "s|..|f|.. in any order")
        self.assertEqual([(item.start, item.periods) for item in calendars['c1'].exceptions],
                         [(date(2026, 11, 13), ())])
        resources = {resource.name: resource for resource in self.plan.resources.values()}
        self.assertEqual(sorted(resources), ['Concrete', 'Crane 50t', 'Crew A'], "resources the project uses")
        self.assertEqual((resources['Crew A'].rate, resources['Crane 50t'].kind), (45.0, 'equipment'),
                         "the latest rate")
        crane = [item for item in self.plan.assignments if item.resource == resources['Crane 50t'].key]
        self.assertEqual(crane[0].units, 50.0)

    def test_calendar_data(self):
        week, days = xer.calendar_data('(0||CalendarData()((0||DaysOfWeek()((0||2()((0||0(s|09:00|f|00:00)())))))'
                                       '(0||Exceptions()((0||0(d|46339)())))))')
        self.assertEqual(week, {0: ((540, 1440),)}, "00:00 as an end is midnight")
        self.assertEqual(days, [(date(2026, 11, 13), ())])
        with self.assertRaises(ExchangeError):
            xer.calendar_data('(0||CalendarData()((0||DaysOfWeek(')

    def test_not_a_project(self):
        with self.assertRaises(ExchangeError):
            xer.read(b'ERMHDR\t20.12\n%T\tCURRTYPE\n%F\tcurr_id\n%R\t1\n%E\n')


@tagged('post_install', '-at_install', 'tk_gantt_neo')
class TestSmallParts(BaseCase):

    def test_outline_parents(self):
        self.assertEqual(outline_parents([1, 2, 3, 2, 1, 2]), [None, 0, 1, 0, None, 4])

    def test_links_in_dependency_order(self):
        plan = Plan()
        plan.tasks = [Task(key=key, name=key) for key in 'abcd']
        plan.links = [Link('c', 'd'), Link('b', 'c'), Link('a', 'b'), Link('a', 'd')]
        self.assertEqual([(link.predecessor, link.successor) for link in plan.links_in_order()],
                         [('a', 'b'), ('b', 'c'), ('a', 'd'), ('c', 'd')])

    def test_ical(self):
        events = [ical.Event('a@x', date(2026, 11, 27), 'Move in; keys, badges', 'Project: X\nWBS: 4'),
                  ical.Event('b@x', date(2026, 11, 6), 'Ü' * 60)]
        text = ical.write('Office', events, at('2026-11-05 12:30'))
        self.assertTrue(text.startswith('BEGIN:VCALENDAR\r\n') and text.endswith('END:VCALENDAR\r\n'))
        self.assertIn('DTSTART;VALUE=DATE:20261127\r\nDTEND;VALUE=DATE:20261128', text)
        self.assertIn('SUMMARY:Move in\\; keys\\, badges', text)
        self.assertIn('DESCRIPTION:Project: X\\nWBS: 4', text)
        self.assertIn('DTSTAMP:20261105T123000Z', text)
        for line in text.split('\r\n'):
            self.assertLessEqual(len(line.encode()), 75, "lines folded at 75 octets")

    def test_compare_finds_differences(self):
        plan = mspdi.read(fixture('office_fitout.xml'))
        other = mspdi.read(fixture('office_fitout.xml'))
        other.tasks[1].finish = at('2026-11-04 17:00')
        other.links.pop()
        found = compare.compare(plan, other)
        self.assertEqual(len(found), 2, found)
        self.assertIn('Survey site: finish', found[0])
