# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Named test networks (tests/fixtures/*.json) with known answers.

The same files will feed the JavaScript preview in Phase 4, so the format is
plain JSON:

* ``calendar``: ``"24h"`` (times and durations in days, as in textbooks) or
  ``{"days": [0..6], "hours": [[8, 12], [13, 17]], "tz": "UTC", "holidays": []}``
  (times as local ``"YYYY-MM-DD HH:MM"``, floats in working days);
* ``tasks``: ``{"A": {"d": 3 | "h": 16, "constraint": [type, time], "mode", "start",
  "finish", "actual_start", "actual_finish", "progress", "milestone", "locked",
  "done", "deadline", "parent", "external", "cal", "level"}}`` (``level``: a
  levelling delay, the task does not start before it);
* ``links``: ``[pred, succ, type, lag, uom="day", mode="working"]``;
* ``expect``: ``{"A": {"es", "ef", "ls", "lf", "tf", "ff", "crit"}}``, plus optional
  ``driving``, ``project_finish``, ``error`` / ``cycle``.
"""
import json
import os
from datetime import datetime, timezone

from .calendar import DAY, HOUR, CalendarIndex, ElapsedCalendar
from .cpm import schedule
from .types import CycleError, LinkEdge, ScheduleInput, TaskNode

BASE = int(datetime(2026, 10, 5, tzinfo=timezone.utc).timestamp())  # day 0 of 24 h fixtures
SETTINGS = ('lag_calendar', 'critical_float_days', 'deadlines_drive_float', 'honor_constraints')


def load(directory):
    fixtures = []
    for filename in sorted(os.listdir(directory)):
        if filename.endswith('.json'):
            with open(os.path.join(directory, filename), encoding='utf-8') as handle:
                fixtures.append(json.load(handle))
    return fixtures


class FixtureCase:

    def __init__(self, data):
        self.data = data
        self.elapsed = data['calendar'] == '24h'
        self.calendars = {'main': self._calendar(data['calendar'], 'main')}
        for name, spec in data.get('calendars', {}).items():
            self.calendars[name] = self._calendar(spec, name)
        self.zone = None
        if not self.elapsed:
            from zoneinfo import ZoneInfo
            self.zone = ZoneInfo(data['calendar'].get('tz', 'UTC'))
        self.ids = {name: index for index, name in enumerate(data['tasks'], start=1)}
        self.names = {index: name for name, index in self.ids.items()}

    @staticmethod
    def _calendar(spec, key):
        if spec == '24h':
            return ElapsedCalendar()
        return CalendarIndex.from_weekly(spec['days'], [tuple(pair) for pair in spec['hours']],
                                         tz=spec.get('tz', 'UTC'), holidays=spec.get('holidays', ()), key=key)

    # --- conversions ----------------------------------------------------

    def moment(self, value):
        if value is None:
            return None
        if self.elapsed:
            return BASE + int(round(value * DAY))
        local = datetime.strptime(value, '%Y-%m-%d %H:%M').replace(tzinfo=self.zone)
        return int(local.timestamp())

    def show(self, moment):
        if self.elapsed:
            return round((moment - BASE) / DAY, 6)
        return datetime.fromtimestamp(moment, self.zone).strftime('%Y-%m-%d %H:%M')

    def days(self, seconds, calendar):
        return round(seconds / (calendar.hours_per_day * HOUR), 6)

    def _duration(self, spec, calendar):
        if 'h' in spec:
            return int(spec['h'] * HOUR)
        return int(round(spec.get('d', 0) * calendar.hours_per_day * HOUR))

    # --- build and check ---------------------------------------------------

    def build(self):
        tasks = {}
        for name, spec in self.data['tasks'].items():
            calendar_key = spec.get('cal', 'main')
            calendar = self.calendars[calendar_key]
            constraint = spec.get('constraint') or ['asap']
            tasks[self.ids[name]] = TaskNode(
                id=self.ids[name],
                duration=self._duration(spec, calendar),
                calendar=calendar_key,
                mode=spec.get('mode', 'auto'),
                constraint=constraint[0],
                constraint_date=self.moment(constraint[1]) if len(constraint) > 1 else None,
                start=self.moment(spec.get('start')),
                finish=self.moment(spec.get('finish')),
                actual_start=self.moment(spec.get('actual_start')),
                actual_finish=self.moment(spec.get('actual_finish')),
                progress=spec.get('progress', 0.0),
                milestone=spec.get('milestone', False),
                locked=spec.get('locked', False),
                done=spec.get('done', False),
                deadline=self.moment(spec.get('deadline')),
                parent=self.ids.get(spec.get('parent')),
                external=spec.get('external', False),
                level_start=self.moment(spec.get('level')),
            )
        links = []
        for index, row in enumerate(self.data['links'], start=1):
            predecessor, successor, link_type, lag = row[:4]
            links.append(LinkEdge(id=index, predecessor=self.ids[predecessor], successor=self.ids[successor],
                                  type=link_type, lag=lag, lag_uom=row[4] if len(row) > 4 else 'day',
                                  lag_mode=row[5] if len(row) > 5 else 'working'))
        settings = {key: value for key, value in self.data.get('settings', {}).items() if key in SETTINGS}
        return ScheduleInput(tasks=tasks, links=links, calendars=self.calendars,
                             project_start=self.moment(self.data['start']), project_calendar='main',
                             status_date=self.moment(self.data.get('status_date')), **settings)

    def run(self):
        """Mismatches as readable strings; empty when the engine gives the known answers."""
        data = self.build()
        try:
            result = schedule(data)
        except CycleError as error:
            if self.data.get('error') != 'cycle':
                return ['unexpected loop: %s' % [self.names[task_id] for task_id in error.path]]
            loop = [self.names[task_id] for task_id in error.path]
            problems = []
            if loop[0] != loop[-1] or set(loop) != set(self.data.get('cycle', loop)):
                problems.append('loop path %s' % loop)
            pairs = {(row[0], row[1]) for row in self.data['links']}
            if not all((loop[i], loop[i + 1]) in pairs for i in range(len(loop) - 1)):
                problems.append('loop path does not follow links: %s' % loop)
            return problems
        if self.data.get('error'):
            return ['expected a %s error' % self.data['error']]
        problems = []
        for name, expected in self.data['expect'].items():
            task_result = result.tasks.get(self.ids[name])
            if task_result is None:
                problems.append('%s: no result' % name)
                continue
            calendar = self.calendars[self.data['tasks'][name].get('cal', 'main')]
            got = {
                'es': self.show(task_result.early_start), 'ef': self.show(task_result.early_finish),
                'ls': self.show(task_result.late_start), 'lf': self.show(task_result.late_finish),
                'tf': self.days(task_result.total_float, calendar), 'ff': self.days(task_result.free_float, calendar),
                'crit': task_result.critical,
            }
            for key, value in expected.items():
                if key in ('es', 'ef', 'ls', 'lf') and value is not None and self.elapsed:
                    value = round(value, 6)
                if value is not None and got[key] != value:
                    problems.append('%s.%s: expected %s, got %s' % (name, key, value, got[key]))
        if 'driving' in self.data:
            links = {link.id: (self.names[link.predecessor], self.names[link.successor]) for link in data.links}
            got_driving = sorted(list(links[link_id]) for link_id in result.driving)
            if got_driving != sorted(self.data['driving']):
                problems.append('driving: expected %s, got %s' % (sorted(self.data['driving']), got_driving))
        if 'project_finish' in self.data:
            expected_finish = self.data['project_finish']
            if self.show(result.project_finish) != (round(expected_finish, 6) if self.elapsed else expected_finish):
                problems.append('project finish: expected %s, got %s' % (expected_finish, self.show(result.project_finish)))
        return problems


# ----------------------------------------------------------------------
# the same corpus for the browser engine (static/src/engine/cpm.js)
# ----------------------------------------------------------------------

JS_FIXTURES = 'static/tests/helpers/cpm_fixtures.js'
JS_MARGIN = (30 * DAY, 120 * DAY)   # working intervals exported around each fixture's start


def _camel(name):
    head, *rest = name.split('_')
    return head + ''.join(word.title() for word in rest)


def export_js(fixtures):
    """The fixtures as a JS module: engine input with epochs and interval lists (the browser gets
    calendars as intervals, as from the payload), expected answers as epochs (tf / ff in days)."""
    cases = []
    for fixture in fixtures:
        case = FixtureCase(fixture)
        data = case.build()
        start = data.project_start
        calendars = {}
        for key, calendar in case.calendars.items():
            if isinstance(calendar, ElapsedCalendar):
                calendars[key] = {'elapsed': True}
            else:
                lo, hi = start - JS_MARGIN[0], start + JS_MARGIN[1]
                calendars[key] = {'hours_per_day': calendar.hours_per_day, 'hours_per_week': calendar.hours_per_week,
                                  'lo': lo, 'hi': hi, 'intervals': calendar.intervals_between(lo, hi)}
        tasks = [{_camel(key): value for key, value in (
            ('id', node.id), ('duration', node.duration), ('calendar', node.calendar), ('mode', node.mode),
            ('constraint', node.constraint), ('constraint_date', node.constraint_date), ('start', node.start),
            ('finish', node.finish), ('actual_start', node.actual_start), ('actual_finish', node.actual_finish),
            ('progress', node.progress), ('milestone', node.milestone), ('locked', node.locked), ('done', node.done),
            ('deadline', node.deadline), ('parent', node.parent), ('external', node.external),
            ('level_start', node.level_start),
        )} for node in data.tasks.values()]
        links = [{'id': link.id, 'predecessor': link.predecessor, 'successor': link.successor, 'type': link.type,
                  'lag': link.lag, 'lagUom': link.lag_uom, 'lagMode': link.lag_mode} for link in data.links]
        expect = {}
        for name, values in fixture['expect'].items():
            row = {}
            for key, value in values.items():
                if value is None:
                    continue
                row[key] = case.moment(value) if key in ('es', 'ef', 'ls', 'lf') else value
            expect[case.ids[name]] = row
        out = {
            'name': fixture['name'],
            'description': fixture['description'],
            'input': {
                'tasks': tasks, 'links': links, 'calendars': calendars, 'projectStart': start,
                'projectCalendar': 'main', 'statusDate': data.status_date, 'lagCalendar': data.lag_calendar,
                'criticalFloatDays': data.critical_float_days, 'deadlinesDriveFloat': data.deadlines_drive_float,
                'honorConstraints': data.honor_constraints,
            },
            'expect': expect,
        }
        if 'driving' in fixture:
            out['driving'] = sorted([case.ids[pred], case.ids[succ]] for pred, succ in fixture['driving'])
        if 'project_finish' in fixture:
            out['projectFinish'] = case.moment(fixture['project_finish'])
        if fixture.get('error'):
            out['error'] = fixture['error']
            out['cycle'] = sorted(case.ids[name] for name in fixture.get('cycle', []))
        cases.append(out)
    return ("// Generated from tests/fixtures/*.json by models/engine/fixtures.py (export_js): do not edit.\n"
            "// Regenerate in an Odoo shell: from odoo.addons.tk_gantt_neo.models.engine import fixtures; fixtures.write_js()\n"
            "export const CPM_FIXTURES = %s;\n" % json.dumps(cases, separators=(',', ':'), sort_keys=True))


def write_js():
    """Regenerate static/tests/helpers/cpm_fixtures.js after changing tests/fixtures."""
    module = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    text = export_js(load(os.path.join(module, 'tests', 'fixtures')))
    with open(os.path.join(module, JS_FIXTURES), 'w', encoding='utf-8') as handle:
        handle.write(text)
    return len(text)
