# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Microsoft Project XML (MSPDI): read a file into a Plan, write a Plan as a file.

Every MS Project since 2002 saves this format ("Save As > XML"); the binary .mpp is
out of scope (plan 8). MS Project refuses elements out of schema order, so the writer
follows the order of the MSPDI schema (Project 2010, SaveVersion 14).

Units, as MS Project and MPXJ use them: durations are ISO 8601 working time
("PT40H0M0S"), lags are tenths of a minute (a percent lag is the percentage itself),
costs are in hundredths of the currency, hourly rates in the currency.
"""
import re
from datetime import datetime, timedelta

from lxml import etree

from .plan import (Assignment, Baseline, Calendar, CalendarException, ExchangeError, Link, Plan, Resource, Task,
                   outline_parents)

NS = 'http://schemas.microsoft.com/project'
CONSTRAINTS = {0: 'asap', 1: 'alap', 2: 'mso', 3: 'mfo', 4: 'snet', 5: 'snlt', 6: 'fnet', 7: 'fnlt'}
CONSTRAINT_CODES = {value: key for key, value in CONSTRAINTS.items()}
DATED_CONSTRAINTS = ('mso', 'mfo', 'snet', 'snlt', 'fnet', 'fnlt')
LINK_TYPES = {0: 'ff', 1: 'fs', 2: 'sf', 3: 'ss'}
LINK_CODES = {value: key for key, value in LINK_TYPES.items()}
UNIT_CODES = {'hour': 5, 'day': 7, 'week': 9, 'percent': 19}
RESOURCE_KINDS = {0: 'material', 1: 'work', 2: 'cost'}
NULL_RESOURCE = -65535
# MS Project's standard week: Monday to Friday, 08:00-12:00 and 13:00-17:00
STANDARD_DAY = ((480, 720), (780, 1020))
DURATION = re.compile(r'^(-)?P(?:(\d+(?:\.\d*)?)Y)?(?:(\d+(?:\.\d*)?)M)?(?:(\d+(?:\.\d*)?)W)?(?:(\d+(?:\.\d*)?)D)?'
                      r'(?:T(?:(\d+(?:\.\d*)?)H)?(?:(\d+(?:\.\d*)?)M)?(?:(\d+(?:\.\d*)?)S)?)?$')


def _parser():
    # an uploaded file: no entities, no DTD, no network (XXE, "billion laughs")
    return etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, huge_tree=False,
                           remove_comments=True, remove_pis=True)


def is_mspdi(data):
    head = data[:4096].lstrip()
    return head.startswith(b'<') and b'schemas.microsoft.com/project' in head


def unit(code):
    """(uom, elapsed) of a DurationFormat / LagFormat code (3 m, 5 h, 7 d, 9 w, 11 mo, 19 %;
    the next code is the elapsed variant; codes from 35 are the estimated variants)."""
    try:
        code = int(code)
    except (TypeError, ValueError):
        return 'day', False
    if code >= 35:
        code -= 32
    if code in (19, 20):
        return 'percent', code == 20
    elapsed = code in (4, 6, 8, 10, 12)
    base = code - 1 if elapsed else code
    return {3: 'hour', 5: 'hour', 7: 'day', 9: 'week', 11: 'day'}.get(base, 'day'), elapsed


def hours(value, hours_per_day=24.0):
    """Hours of an ISO 8601 duration ("PT40H0M0S"); days count `hours_per_day`."""
    if not value:
        return 0.0
    match = DURATION.match(value.strip())
    if not match:
        return 0.0
    sign, years, months, weeks, days, hrs, minutes, seconds = match.groups()
    total = (float(hrs or 0) + float(minutes or 0) / 60.0 + float(seconds or 0) / 3600.0
             + (float(days or 0) + 7 * float(weeks or 0) + 30 * float(months or 0) + 365 * float(years or 0))
             * hours_per_day)
    return -total if sign else total


def duration(value):
    """ISO 8601 duration of `value` hours, as MS Project writes it."""
    seconds = int(round(max(value or 0.0, 0.0) * 3600))
    return 'PT%dH%dM%dS' % (seconds // 3600, seconds % 3600 // 60, seconds % 60)


def _moment(value):
    if not value:
        return None
    value = value.strip()
    if not value or value.upper() == 'NA':
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment.replace(tzinfo=None, microsecond=0)


def _minutes(value):
    """Minutes since midnight of "08:30:00"; "00:00:00" as an end is midnight at the end of the day."""
    if not value:
        return None
    try:
        parts = [int(part) for part in value.strip().split(':')[:2]]
    except ValueError:
        return None
    return parts[0] * 60 + (parts[1] if len(parts) > 1 else 0)


def _last_day(start, end):
    """The last day an exception covers: an end at midnight belongs to the day before."""
    if end > start and end.time() == datetime.min.time():
        return (end - timedelta(seconds=1)).date()
    return end.date()


# ----------------------------------------------------------------------
# reading
# ----------------------------------------------------------------------

class _Reader:

    def __init__(self, root):
        namespace = etree.QName(root).namespace
        self.ns = '{%s}' % namespace if namespace else ''
        self.root = root
        self.plan = Plan()

    def path(self, path):
        return '/'.join(self.ns + part for part in path.split('/'))

    def all(self, element, path):
        return element.findall(self.path(path))

    def text(self, element, path, default=None):
        child = element.find(self.path(path))
        if child is None or child.text is None:
            return default
        value = child.text.strip()
        return value if value else default

    def integer(self, element, path, default=None):
        value = self.text(element, path)
        try:
            return int(float(value)) if value is not None else default
        except ValueError:
            return default

    def number(self, element, path, default=0.0):
        value = self.text(element, path)
        try:
            return float(value) if value is not None else default
        except ValueError:
            return default

    def flag(self, element, path, default=False):
        value = self.text(element, path)
        if value is None:
            return default
        return value.lower() in ('1', 'true', 'yes')

    def moment(self, element, path):
        return _moment(self.text(element, path))

    def periods(self, element):
        out = []
        for working_time in self.all(element, 'WorkingTimes/WorkingTime'):
            start = _minutes(self.text(working_time, 'FromTime'))
            end = _minutes(self.text(working_time, 'ToTime'))
            if start is None or end is None:
                continue
            if end <= start:
                end = 1440 if end == 0 else end
            if end > start:
                out.append((start, end))
        return tuple(sorted(out))

    # ------------------------------------------------------------------

    def read(self):
        plan, root = self.plan, self.root
        name = self.text(root, 'Title') or self.text(root, 'Name') or ''
        plan.name = re.sub(r'\.(xml|mpp)$', '', name, flags=re.IGNORECASE)
        plan.start = self.moment(root, 'StartDate')
        plan.finish = self.moment(root, 'FinishDate')
        plan.status_date = self.moment(root, 'StatusDate')
        plan.currency = self.text(root, 'CurrencyCode', '')
        plan.hours_per_day = (self.number(root, 'MinutesPerDay', 480.0) or 480.0) / 60.0
        plan.hours_per_week = (self.number(root, 'MinutesPerWeek', 2400.0) or 2400.0) / 60.0
        calendar_uid = self.integer(root, 'CalendarUID')
        if self.text(root, 'ScheduleFromStart') == '0':
            plan.note('from_finish')
        self.read_calendars()
        if calendar_uid is not None and str(calendar_uid) in plan.calendars:
            plan.calendar = str(calendar_uid)
        else:
            plan.calendar = next((key for key, calendar in plan.calendars.items() if not calendar.base), None)
        self.read_tasks()
        self.read_resources()
        self.read_assignments()
        plan.finish_outline()
        plan.clean_links()
        plan.clean_assignments()
        return plan

    def read_calendars(self):
        plan = self.plan
        for element in self.all(self.root, 'Calendars/Calendar'):
            uid = self.integer(element, 'UID')
            if uid is None:
                continue
            base_uid = self.integer(element, 'BaseCalendarUID', -1)
            is_base = self.flag(element, 'IsBaseCalendar', default=base_uid in (None, -1))
            calendar = Calendar(key=str(uid), name=self.text(element, 'Name') or 'Calendar %s' % uid,
                                base=None if is_base or base_uid in (None, -1) else str(base_uid))
            exceptions = {}
            for day in self.all(element, 'WeekDays/WeekDay'):
                day_type = self.integer(day, 'DayType')
                working = self.flag(day, 'DayWorking')
                periods = (self.periods(day) or STANDARD_DAY) if working else ()
                if day_type in range(1, 8):
                    calendar.week[(day_type + 5) % 7] = periods       # 1 = Sunday
                elif day_type == 0:
                    start, end = self.moment(day, 'TimePeriod/FromDate'), self.moment(day, 'TimePeriod/ToDate')
                    if start and end and end >= start:
                        last = _last_day(start, end)
                        exceptions[(start.date(), last)] = CalendarException(start.date(), last, '', periods)
            for exception in self.all(element, 'Exceptions/Exception'):
                start = self.moment(exception, 'TimePeriod/FromDate')
                end = self.moment(exception, 'TimePeriod/ToDate')
                name = self.text(exception, 'Name', '')
                if not (start and end and end >= start):
                    continue
                last = _last_day(start, end)
                kind = self.integer(exception, 'Type', 1)
                if kind not in (None, 1) and last != start.date():
                    # yearly, monthly, weekly...: the period spans every occurrence
                    plan.note('recurring_exception', calendar=calendar.name, name=name)
                    continue
                working = self.flag(exception, 'DayWorking')
                periods = (self.periods(exception) or STANDARD_DAY) if working else ()
                exceptions[(start.date(), last)] = CalendarException(start.date(), last, name, periods)
            if self.all(element, 'WorkWeeks/WorkWeek'):
                plan.note('work_weeks', calendar=calendar.name)
            calendar.exceptions = sorted(exceptions.values(), key=lambda item: (item.start, item.end))
            plan.calendars[calendar.key] = calendar
        # days a calendar does not list: its base calendar's, else MS Project's standard week
        resolved = set()

        def resolve(calendar, seen=()):
            if calendar.key in resolved:
                return
            base = plan.calendars.get(calendar.base) if calendar.base else None
            if base and base.key not in seen:
                resolve(base, seen + (calendar.key,))
                for day in range(7):
                    if day in calendar.week and calendar.week[day] != base.week.get(day, ()):
                        plan.note('resource_week', calendar=calendar.name)
                        break
                calendar.week = {day: base.week.get(day, ()) for day in range(7)}
            else:
                calendar.base = None
                calendar.week = {day: calendar.week.get(day, STANDARD_DAY if day < 5 else ()) for day in range(7)}
            resolved.add(calendar.key)

        for calendar in plan.calendars.values():
            resolve(calendar)

    def read_tasks(self):
        plan = self.plan
        rows = []
        for position, element in enumerate(self.all(self.root, 'Tasks/Task')):
            uid = self.integer(element, 'UID')
            level = self.integer(element, 'OutlineLevel', 1)
            if uid is None or self.flag(element, 'IsNull') or uid == 0 or level == 0:
                continue  # blank rows and the project summary task
            rows.append((self.integer(element, 'ID', position), position, uid, level, element))
        rows.sort(key=lambda row: (row[0], row[1]))
        parents = outline_parents([row[3] for row in rows])
        dropped = set()
        for index, (task_id, _position, uid, _level, element) in enumerate(rows):
            name = self.text(element, 'Name') or '#%s' % task_id
            parent_index = parents[index]
            if parent_index is not None and parent_index in dropped:
                dropped.add(index)
                continue
            if self.text(element, 'Active') == '0':
                plan.note('inactive_task', task=name)
                dropped.add(index)
                continue
            if self.flag(element, 'ExternalTask'):
                plan.note('external_task', task=name)
                dropped.add(index)
                continue
            if self.flag(element, 'IsSubproject'):
                plan.note('subproject', task=name)
            plan.tasks.append(self.read_task(element, uid, name, parent_index is not None and rows[parent_index][2]))

    def read_task(self, element, uid, name, parent_uid):
        plan = self.plan
        uom, elapsed = unit(self.integer(element, 'DurationFormat', 7))
        manual = self.flag(element, 'Manual')
        start, finish = self.moment(element, 'Start'), self.moment(element, 'Finish')
        span = self.text(element, 'Duration')
        if manual:
            start = self.moment(element, 'ManualStart') or start
            finish = self.moment(element, 'ManualFinish') or finish
            span = self.text(element, 'ManualDuration') or span
        constraint = CONSTRAINTS.get(self.integer(element, 'ConstraintType', 0), 'asap')
        constraint_date = self.moment(element, 'ConstraintDate') if constraint in DATED_CONSTRAINTS else None
        if constraint in DATED_CONSTRAINTS and not constraint_date:
            constraint = 'asap'
        calendar_uid = self.integer(element, 'CalendarUID', -1)
        task = Task(
            key=str(uid),
            name=name,
            parent=str(parent_uid) if parent_uid is not False else None,
            code=self.text(element, 'WBS') or self.text(element, 'OutlineNumber') or '',
            manual=manual,
            start=start,
            finish=finish,
            duration_hours=hours(span, 24.0 if elapsed else plan.hours_per_day),
            duration_uom='day' if uom == 'percent' else uom,
            elapsed=elapsed,
            constraint=constraint,
            constraint_date=constraint_date,
            deadline=self.moment(element, 'Deadline'),
            progress=min(max(self.number(element, 'PercentComplete', 0.0), 0.0), 100.0),
            actual_start=self.moment(element, 'ActualStart'),
            actual_finish=self.moment(element, 'ActualFinish'),
            calendar=str(calendar_uid) if calendar_uid not in (None, -1) else None,
            notes=self.text(element, 'Notes', ''),
            effort_driven=self.flag(element, 'EffortDriven'),
            fixed_cost=self.number(element, 'FixedCost', 0.0) / 100.0,
        )
        if self.flag(element, 'Milestone'):
            if task.duration_hours > 0:
                plan.note('milestone_duration', task=name)
            else:
                task.milestone = True
        if task.elapsed:
            plan.note('elapsed_duration', task=name)
        for baseline in self.all(element, 'Baseline'):
            if self.integer(baseline, 'Number', 0) != 0:
                continue
            task.baseline = Baseline(
                start=self.moment(baseline, 'Start'),
                finish=self.moment(baseline, 'Finish'),
                duration_hours=hours(self.text(baseline, 'Duration'), plan.hours_per_day),
                work_hours=hours(self.text(baseline, 'Work'), plan.hours_per_day),
                cost=self.number(baseline, 'Cost', 0.0) / 100.0,
            )
        for link in self.all(element, 'PredecessorLink'):
            predecessor = self.integer(link, 'PredecessorUID')
            if predecessor is None:
                continue
            if self.flag(link, 'CrossProject'):
                plan.note('link_cross_project', task=name)
                continue
            lag_uom, lag_elapsed = unit(self.integer(link, 'LagFormat', 7))
            raw = self.number(link, 'LinkLag', 0.0)
            plan.links.append(Link(
                predecessor=str(predecessor), successor=task.key,
                type=LINK_TYPES.get(self.integer(link, 'Type', 1), 'fs'),
                lag=raw if lag_uom == 'percent' else raw / 600.0,
                lag_uom=lag_uom, elapsed=lag_elapsed,
            ))
        return task

    def read_resources(self):
        plan = self.plan
        for element in self.all(self.root, 'Resources/Resource'):
            uid = self.integer(element, 'UID')
            name = self.text(element, 'Name')
            if uid is None or uid <= 0 or self.flag(element, 'IsNull') or not name:
                continue
            calendar_uid = self.integer(element, 'CalendarUID', -1)
            plan.resources[str(uid)] = Resource(
                key=str(uid),
                name=name,
                kind=RESOURCE_KINDS.get(self.integer(element, 'Type', 1), 'work'),
                email=self.text(element, 'EmailAddress', ''),
                initials=self.text(element, 'Initials', ''),
                calendar=str(calendar_uid) if calendar_uid not in (None, -1) else None,
                rate=self.number(element, 'StandardRate', 0.0) or None,
                max_units=self.number(element, 'MaxUnits', 1.0) * 100.0,
            )

    def read_assignments(self):
        plan = self.plan
        for element in self.all(self.root, 'Assignments/Assignment'):
            task = self.integer(element, 'TaskUID')
            resource = self.integer(element, 'ResourceUID')
            if task is None or resource is None or resource == NULL_RESOURCE or resource <= 0:
                continue
            units = self.number(element, 'Units', 1.0) * 100.0
            if units <= 0:
                continue
            plan.assignments.append(Assignment(
                task=str(task), resource=str(resource), units=units,
                work_hours=(hours(self.text(element, 'Work'), plan.hours_per_day)
                            if self.text(element, 'Work') else None),
            ))


def read(data):
    """Plan of an MS Project XML file (bytes). Raises ExchangeError."""
    try:
        root = etree.fromstring(data, parser=_parser())
    except etree.XMLSyntaxError as error:
        raise ExchangeError('bad_xml', error=str(error)) from error
    if etree.QName(root).localname != 'Project':
        raise ExchangeError('not_mspdi')
    return _Reader(root).read()


# ----------------------------------------------------------------------
# writing
# ----------------------------------------------------------------------

def _value(value):
    if isinstance(value, bool):
        return '1' if value else '0'
    if isinstance(value, datetime):
        return value.replace(microsecond=0).isoformat()
    if isinstance(value, float):
        return ('%.4f' % value).rstrip('0').rstrip('.') or '0'
    return str(value)


def _time(minutes):
    minutes = minutes % 1440
    return '%02d:%02d:00' % (minutes // 60, minutes % 60)


class _Writer:

    def __init__(self, plan, now):
        self.plan = plan
        self.now = now or datetime.now().replace(microsecond=0)
        self.calendar_uids = {key: index for index, key in enumerate(plan.calendars, start=1)}
        self.task_uids = {task.key: index for index, task in enumerate(plan.tasks, start=1)}
        self.resource_uids = {key: index for index, key in enumerate(plan.resources, start=1)}
        self._tasks = plan.task_map()
        self._incoming = {}
        for link in plan.links:
            if link.predecessor in self.task_uids and link.successor in self.task_uids:
                self._incoming.setdefault(link.successor, []).append(link)

    def add(self, parent, name, value=None):
        element = etree.SubElement(parent, '{%s}%s' % (NS, name))
        if value is not None:
            element.text = _value(value)
        return element

    def add_all(self, parent, pairs):
        for name, value in pairs:
            if value is not None and value != '':
                self.add(parent, name, value)

    def write(self):
        plan = self.plan
        root = etree.Element('{%s}Project' % NS, nsmap={None: NS})
        project_calendar = plan.calendars.get(plan.calendar)
        day_start, day_end = 480, 1020
        if project_calendar:
            periods = [period for day in project_calendar.working_days() for period in project_calendar.week[day]]
            if periods:
                day_start, day_end = min(start for start, _end in periods), max(end for _start, end in periods)
        self.add_all(root, [
            ('SaveVersion', 14),
            ('Name', '%s.xml' % plan.name if plan.name else None),
            ('Title', plan.name),
            ('CreationDate', self.now),
            ('LastSaved', self.now),
            ('ScheduleFromStart', True),
            ('StartDate', plan.start),
            ('FinishDate', plan.finish),
            ('CurrencyDigits', 2),
            ('CurrencyCode', plan.currency),
            ('CalendarUID', self.calendar_uids.get(plan.calendar)),
            ('DefaultStartTime', _time(day_start)),
            ('DefaultFinishTime', _time(day_end)),
            ('MinutesPerDay', int(round(plan.hours_per_day * 60))),
            ('MinutesPerWeek', int(round(plan.hours_per_week * 60))),
            ('DaysPerMonth', 20),
            ('StatusDate', plan.status_date),
        ])
        calendars = self.add(root, 'Calendars')
        for calendar in plan.calendars.values():
            self.write_calendar(calendars, calendar)
        tasks = self.add(root, 'Tasks')
        for task in plan.tasks:
            self.write_task(tasks, task)
        resources = self.add(root, 'Resources')
        for resource in plan.resources.values():
            self.write_resource(resources, resource)
        assignments = self.add(root, 'Assignments')
        for index, assignment in enumerate(plan.assignments, start=1):
            self.write_assignment(assignments, index, assignment, self._tasks.get(assignment.task))
        return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True, pretty_print=True)

    def write_calendar(self, parent, calendar):
        element = self.add(parent, 'Calendar')
        derived = bool(calendar.base and calendar.base in self.calendar_uids)
        self.add_all(element, [
            ('UID', self.calendar_uids[calendar.key]),
            ('Name', calendar.name),
            ('IsBaseCalendar', not derived),
            ('BaseCalendarUID', self.calendar_uids[calendar.base] if derived else -1),
        ])
        week = self.add(element, 'WeekDays')
        if not derived:
            for day_type in range(1, 8):
                periods = calendar.week.get((day_type + 5) % 7, ())
                day = self.add(week, 'WeekDay')
                self.add(day, 'DayType', day_type)
                self.add(day, 'DayWorking', bool(periods))
                self.write_periods(day, periods)
        # exceptions twice, as MS Project reads them: in the week (older versions) and on their own
        for exception in calendar.exceptions:
            day = self.add(week, 'WeekDay')
            self.add(day, 'DayType', 0)
            self.add(day, 'DayWorking', bool(exception.periods))
            self.write_period(day, exception)
            self.write_periods(day, exception.periods)
        if calendar.exceptions:
            exceptions = self.add(element, 'Exceptions')
            for exception in calendar.exceptions:
                item = self.add(exceptions, 'Exception')
                self.add(item, 'EnteredByOccurrences', False)
                self.write_period(item, exception)
                self.add(item, 'Occurrences', (exception.end - exception.start).days + 1)
                self.add(item, 'Name', exception.name or 'Exception')
                self.add(item, 'Type', 1)
                self.add(item, 'DayWorking', bool(exception.periods))
                self.write_periods(item, exception.periods)

    def write_period(self, parent, exception):
        period = self.add(parent, 'TimePeriod')
        self.add(period, 'FromDate', datetime.combine(exception.start, datetime.min.time()))
        self.add(period, 'ToDate', datetime.combine(exception.end, datetime.min.time()).replace(hour=23, minute=59))

    def write_periods(self, parent, periods):
        if not periods:
            return
        times = self.add(parent, 'WorkingTimes')
        for start, end in periods:
            item = self.add(times, 'WorkingTime')
            self.add(item, 'FromTime', _time(start))
            self.add(item, 'ToTime', _time(end))

    def write_task(self, parent, task):
        element = self.add(parent, 'Task')
        uid = self.task_uids[task.key]
        level, node = 1, task
        while node.parent and node.parent in self._tasks:
            level += 1
            node = self._tasks[node.parent]
        span = duration(0.0 if task.milestone else task.duration_hours)
        dated = task.constraint in DATED_CONSTRAINTS and task.constraint_date
        self.add_all(element, [
            ('UID', uid),
            ('ID', uid),
            ('Name', task.name),
            ('Active', True),
            ('Manual', task.manual),
            ('Type', 1),  # fixed duration: MS Project keeps the duration when it reads the assignments
            ('IsNull', False),
            ('WBS', task.code),
            ('OutlineNumber', task.code),
            ('OutlineLevel', level),
            ('Priority', 500),
            ('Start', task.start),
            ('Finish', task.finish),
            ('Duration', span),
            ('ManualStart', task.start if task.manual else None),
            ('ManualFinish', task.finish if task.manual else None),
            ('ManualDuration', span if task.manual else None),
            ('DurationFormat', 5 if task.duration_uom == 'hour' else 9 if task.duration_uom == 'week' else 7),
            ('EffortDriven', task.effort_driven),
            ('Milestone', task.milestone),
            ('Summary', task.summary),
            ('FixedCost', round(task.fixed_cost * 100.0, 2) if task.fixed_cost else None),
            ('PercentComplete', int(round(task.progress or 0.0))),
            ('ActualStart', task.actual_start),
            ('ActualFinish', task.actual_finish),
            ('ConstraintType', CONSTRAINT_CODES.get(task.constraint if dated or task.constraint in ('asap', 'alap')
                                                    else 'asap', 0)),
            ('CalendarUID', self.calendar_uids.get(task.calendar) if task.calendar else None),
            ('ConstraintDate', task.constraint_date if dated else None),
            ('Deadline', task.deadline),
            ('Notes', task.notes or None),
        ])
        for link in self._incoming.get(task.key, ()):
            item = self.add(element, 'PredecessorLink')
            lag = link.lag if link.lag_uom == 'percent' else link.lag * 600.0
            self.add_all(item, [
                ('PredecessorUID', self.task_uids[link.predecessor]),
                ('Type', LINK_CODES.get(link.type, 1)),
                ('CrossProject', False),
                ('LinkLag', int(round(lag))),
                ('LagFormat', UNIT_CODES.get(link.lag_uom, 7) + (1 if link.elapsed else 0)),
            ])
        if task.baseline and (task.baseline.start or task.baseline.finish):
            baseline = task.baseline
            item = self.add(element, 'Baseline')
            self.add_all(item, [
                ('Number', 0),
                ('Start', baseline.start),
                ('Finish', baseline.finish),
                ('Duration', duration(baseline.duration_hours)),
                ('DurationFormat', 7),
                ('Work', duration(baseline.work_hours) if baseline.work_hours else None),
                ('Cost', round(baseline.cost * 100.0, 2) if baseline.cost else None),
            ])
        return element

    def write_resource(self, parent, resource):
        element = self.add(parent, 'Resource')
        uid = self.resource_uids[resource.key]
        self.add_all(element, [
            ('UID', uid),
            ('ID', uid),
            ('Name', resource.name),
            ('Type', {'material': 0, 'cost': 2}.get(resource.kind, 1)),
            ('IsNull', False),
            ('Initials', resource.initials),
            ('EmailAddress', resource.email),
            ('MaxUnits', (resource.max_units or 100.0) / 100.0),
            ('StandardRate', resource.rate),
            ('StandardRateFormat', 2 if resource.rate else None),
            ('CalendarUID', self.calendar_uids.get(resource.calendar) if resource.calendar else None),
        ])

    def write_assignment(self, parent, index, assignment, task):
        element = self.add(parent, 'Assignment')
        self.add_all(element, [
            ('UID', index),
            ('TaskUID', self.task_uids[assignment.task]),
            ('ResourceUID', self.resource_uids[assignment.resource]),
            ('Finish', task.finish if task else None),
            ('Start', task.start if task else None),
            ('Units', (assignment.units or 0.0) / 100.0),
            ('Work', duration(assignment.work_hours) if assignment.work_hours is not None else None),
        ])


def write(plan, now=None):
    """MS Project XML (bytes) of a Plan. Keys of tasks, calendars and resources become UIDs 1, 2, 3..."""
    return _Writer(plan, now).write()
