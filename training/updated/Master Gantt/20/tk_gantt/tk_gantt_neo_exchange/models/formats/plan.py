# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""A project plan as the exchange formats see it: plain Python, no Odoo.

Readers (MS Project XML, Primavera XER, Excel) produce a Plan; the importer turns it
into records. The exporter builds a Plan from a project; writers (MS Project XML,
iCalendar) serialise it.

Dates are naive wall-clock times of the plan's time zone. Durations are working
hours (elapsed hours when the task says so). Weekdays count from Monday = 0, like
Python and Odoo.
"""
from dataclasses import dataclass, field
from datetime import date, datetime

MAX_TASKS = 50000


class ExchangeError(Exception):
    """The file cannot be read. `code` names the problem, `values` fill the message."""

    def __init__(self, code, **values):
        super().__init__(code)
        self.code = code
        self.values = values


@dataclass(slots=True)
class CalendarException:
    start: date
    end: date                          # inclusive
    name: str = ''
    periods: tuple = ()                # working periods ((from minute, to minute), ...); () = not working


@dataclass(slots=True)
class Calendar:
    key: str
    name: str
    week: dict = field(default_factory=dict)        # weekday -> ((from minute, to minute), ...)
    exceptions: list = field(default_factory=list)
    base: str | None = None                          # resource calendars: the calendar they derive from

    def hours_per_week(self):
        return sum(end - start for periods in self.week.values() for start, end in periods) / 60.0

    def working_days(self):
        return [day for day in range(7) if self.week.get(day)]

    def hours_per_day(self):
        days = self.working_days()
        return self.hours_per_week() / len(days) if days else 0.0


@dataclass(slots=True)
class Resource:
    key: str
    name: str
    kind: str = 'work'                 # work (people) | equipment | material | cost
    email: str = ''
    initials: str = ''
    calendar: str | None = None
    rate: float | None = None          # cost per working hour
    max_units: float = 100.0


@dataclass(slots=True)
class Baseline:
    start: datetime | None = None
    finish: datetime | None = None
    duration_hours: float = 0.0
    work_hours: float = 0.0
    cost: float = 0.0


@dataclass(slots=True)
class Task:
    key: str
    name: str
    parent: str | None = None
    code: str = ''                     # the file's own number: WBS, activity ID
    summary: bool = False
    milestone: bool = False
    manual: bool = False
    start: datetime | None = None
    finish: datetime | None = None
    duration_hours: float = 0.0        # working hours (elapsed hours when `elapsed`)
    duration_uom: str = 'day'          # how the file shows it: hour | day | week
    elapsed: bool = False
    constraint: str = 'asap'
    constraint_date: datetime | None = None
    deadline: datetime | None = None
    progress: float = 0.0
    actual_start: datetime | None = None
    actual_finish: datetime | None = None
    calendar: str | None = None
    notes: str = ''
    effort_driven: bool = False
    fixed_cost: float = 0.0
    baseline: Baseline | None = None


@dataclass(slots=True)
class Link:
    predecessor: str
    successor: str
    type: str = 'fs'                   # fs | ss | ff | sf
    lag: float = 0.0                   # working hours (elapsed hours when `elapsed`); percent when lag_uom is percent
    lag_uom: str = 'day'               # how the file shows it: hour | day | week | percent
    elapsed: bool = False


@dataclass(slots=True)
class Assignment:
    task: str
    resource: str
    units: float = 100.0               # percent of the resource's time
    work_hours: float | None = None


@dataclass(slots=True)
class Plan:
    name: str = ''
    start: datetime | None = None
    finish: datetime | None = None
    status_date: datetime | None = None
    calendar: str | None = None        # key of the project calendar
    currency: str = ''
    hours_per_day: float = 8.0         # how the file turns days into hours (MS Project: Minutes per Day)
    hours_per_week: float = 40.0
    calendars: dict = field(default_factory=dict)    # key -> Calendar
    resources: dict = field(default_factory=dict)    # key -> Resource
    tasks: list = field(default_factory=list)        # outline order: a parent before its children
    links: list = field(default_factory=list)
    assignments: list = field(default_factory=list)
    notes: list = field(default_factory=list)        # [(code, {values})]: what did not come across as is
    projects: list = field(default_factory=list)     # Primavera: [(key, name, activity count)] in the file
    project_key: str | None = None                   # Primavera: the project read

    def note(self, code, **values):
        self.notes.append((code, values))

    def task_map(self):
        return {task.key: task for task in self.tasks}

    def lag_hours(self, link, tasks=None):
        """A link's lag in hours, to compare links (percent: of the predecessor's duration)."""
        if link.lag_uom == 'percent':
            predecessor = (tasks or self.task_map()).get(link.predecessor)
            return link.lag / 100.0 * (predecessor.duration_hours if predecessor else 0.0)
        return link.lag

    def clean_links(self):
        """One link per task pair, both ends in the plan, never between a task and its parent.

        The links that go are noted. Several links between the same two tasks (Primavera
        allows it): the one with the largest lag stays (plan 4.4).
        """
        tasks = self.task_map()
        ancestors = {}

        def ancestors_of(key):
            if key not in ancestors:
                found, parent = set(), tasks[key].parent
                while parent and parent not in found:
                    found.add(parent)
                    parent = tasks[parent].parent if parent in tasks else None
                ancestors[key] = found
            return ancestors[key]

        kept = {}
        for link in self.links:
            if link.predecessor not in tasks or link.successor not in tasks:
                self.note('link_outside', predecessor=link.predecessor, successor=link.successor)
                continue
            if link.predecessor == link.successor:
                self.note('link_self', task=tasks[link.successor].name)
                continue
            if link.predecessor in ancestors_of(link.successor) or link.successor in ancestors_of(link.predecessor):
                self.note('link_parent', predecessor=tasks[link.predecessor].name,
                          successor=tasks[link.successor].name)
                continue
            pair = (link.predecessor, link.successor)
            other = kept.get(pair)
            if other is None:
                kept[pair] = link
                continue
            stay, drop = (link, other) if self.lag_hours(link, tasks) > self.lag_hours(other, tasks) else (other, link)
            kept[pair] = stay
            self.note('link_duplicate', predecessor=tasks[link.predecessor].name,
                      successor=tasks[link.successor].name, kept=stay.type.upper(), dropped=drop.type.upper())
        self.links = list(kept.values())

    def links_in_order(self):
        """The links, a link after every link into its predecessor (dependency order); the
        tasks of a loop, if any, in outline order at the end."""
        position = {task.key: index for index, task in enumerate(self.tasks)}
        incoming, outgoing = {}, {}
        for link in self.links:
            incoming[link.successor] = incoming.get(link.successor, 0) + 1
            outgoing.setdefault(link.predecessor, []).append(link.successor)
        ready = sorted((key for key in position if not incoming.get(key)), key=position.get, reverse=True)
        rank = {}
        while ready:
            key = ready.pop()
            rank[key] = len(rank)
            for successor in outgoing.get(key, ()):
                incoming[successor] -= 1
                if not incoming[successor]:
                    ready.append(successor)
        for key in sorted(position, key=position.get):
            rank.setdefault(key, len(rank) + position[key])
        return sorted(self.links, key=lambda link: (rank.get(link.successor, 0), rank.get(link.predecessor, 0)))

    def clean_assignments(self):
        """One assignment per task and resource (the first), on known tasks and resources."""
        tasks, seen, kept = self.task_map(), set(), []
        for assignment in self.assignments:
            if assignment.task not in tasks or assignment.resource not in self.resources:
                continue
            pair = (assignment.task, assignment.resource)
            if pair in seen:
                continue
            seen.add(pair)
            kept.append(assignment)
        self.assignments = kept

    def finish_outline(self):
        """Summary flags from the outline; leaves of zero duration are milestones."""
        parents = {task.parent for task in self.tasks if task.parent}
        for task in self.tasks:
            task.summary = task.key in parents
            if task.summary:
                task.milestone = False
            elif task.duration_hours <= 0 and not task.elapsed:
                task.milestone = True
        if len(self.tasks) > MAX_TASKS:
            raise ExchangeError('too_many_tasks', count=len(self.tasks), limit=MAX_TASKS)


def outline_parents(levels):
    """Parent index of each row from outline levels (1 = top), None for top rows."""
    stack, parents = [], []
    for index, level in enumerate(levels):
        while stack and stack[-1][0] >= level:
            stack.pop()
        parents.append(stack[-1][1] if stack else None)
        stack.append((level, index))
    return parents
