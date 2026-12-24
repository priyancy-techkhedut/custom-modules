# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Resource levelling (plan 5.3): a heuristic, not an optimiser. Plain Python: no Odoo import.

Serial placement: tasks are placed one at a time, a task only after all its predecessors,
and among the tasks that are ready the most urgent goes first: higher priority, then less
total float, then earlier start, then longer, then lower id. A task starts as early as its
links and constraints allow; when one of its resources has no room left on a day the task
would work there (the resource's own working time, time off included, minus what is already
placed on that day, other projects included), the task waits until the next working moment
after that day and tries again.

A task that overloads a resource on its own (200 % units, or more hours than the person
works, or work on a day the person never works: a site calendar with Saturdays for an
office worker) cannot be helped by waiting: it is placed and reported. Time off is
different: the task waits until the person is back. A task a constraint holds in place
is reported too. "Within float" refuses delays past a task's late start, so the project
finish never moves.

The result is a levelling delay per task that had to wait (TaskNode.level_start): the
scheduler keeps it, so the next reschedule does not undo the levelling.
"""
import heapq
from collections import defaultdict
from dataclasses import dataclass, field, replace

from .cpm import _Run, schedule

EPSILON = 60            # seconds of slack when comparing load to capacity
MAX_WAIT = 3 * 365 * 86400   # a task never waits more than this: reported instead


@dataclass(slots=True)
class LevelResult:
    level_starts: dict = field(default_factory=dict)   # task id -> levelling delay (tasks that wait)
    result: object = None                              # ScheduleResult with the delays
    reference: object = None                           # ScheduleResult without any delay
    unresolved: dict = field(default_factory=dict)     # task id -> 'alone' | 'constraint' | 'float' | 'horizon'
    blocking: dict = field(default_factory=dict)       # task id -> resource ids that made it wait


def level(data, assignments, resources, days, other_load=(), priorities=None, within_float=False, bases=None):
    """Level a ScheduleInput.

    assignments: {task id: [(resource id, units %)]}
    resources:   {resource id: CalendarIndex of the resource (its time off included) or None (no limit)}
    days:        LocalDays (the day boundaries used to compare load and capacity)
    other_load:  [(resource id, start, finish, units %, CalendarIndex)] fixed work elsewhere
    priorities:  {task id: int}, higher first
    bases:       {resource id: CalendarIndex of its calendar without its time off}: a day without
                 work there is a day the resource never works (waiting does not help), unlike time off
    """
    priorities = priorities or {}
    # from scratch: the delays of a previous levelling are not kept
    tasks = {task_id: replace(node, level_start=None) if node.level_start is not None else node
             for task_id, node in data.tasks.items()}
    base = replace(data, tasks=tasks)
    reference = schedule(base)
    leveller = _Leveller(base, reference, assignments, resources, days, priorities, within_float, bases or {})
    for resource_id, start, finish, units, calendar in other_load:
        leveller.commit(resource_id, start, finish, units, calendar)
    leveller.run()
    final = replace(base, tasks={task_id: replace(node, level_start=leveller.run_.level[task_id])
                                 if task_id in leveller.run_.level else node
                                 for task_id, node in tasks.items()})
    return LevelResult(level_starts=dict(leveller.run_.level), result=schedule(final), reference=reference,
                       unresolved=leveller.unresolved, blocking=leveller.blocking)


class _Leveller:

    def __init__(self, data, reference, assignments, resources, days, priorities, within_float, bases):
        self.bases = bases
        self.data = data
        self.reference = reference
        self.assignments = assignments
        self.resources = resources
        self.days = days
        self.priorities = priorities
        self.within_float = within_float
        self.run_ = _Run(data)
        self.run_.init_kinds()
        self.used = defaultdict(lambda: defaultdict(float))   # resource -> day start -> seconds placed
        self.unresolved = {}
        self.blocking = {}

    def priority(self, task_id):
        result = self.reference.tasks[task_id]
        return (-self.priorities.get(task_id, 0), result.total_float, result.early_start, -result.duration, task_id)

    def run(self):
        net, run = self.run_.net, self.run_
        waiting = {leaf: 0 for leaf in net.leaves}
        for edge in net.edges:
            waiting[edge.successor] += 1
        ready = [(self.priority(leaf), leaf) for leaf in net.leaves if not waiting[leaf]]
        heapq.heapify(ready)
        while ready:
            _key, task_id = heapq.heappop(ready)
            run.forward_task(task_id)
            if run.kinds[task_id] == 'auto' and self.assignments.get(task_id) and run.results[task_id].duration:
                self.place(task_id)
            result = run.results[task_id]
            for resource_id, units in self.assignments.get(task_id, ()):
                self.commit(resource_id, result.early_start, result.early_finish, units, run.calendar(task_id))
            for edge in net.outgoing.get(task_id, ()):
                waiting[edge.successor] -= 1
                if not waiting[edge.successor]:
                    heapq.heappush(ready, (self.priority(edge.successor), edge.successor))

    def place(self, task_id):
        """Wait until every resource of the task has room on every day it works."""
        run = self.run_
        calendar = run.calendar(task_id)
        first = run.results[task_id].early_start
        late_start = self.reference.tasks[task_id].late_start
        while True:
            result = run.results[task_id]
            conflict, resource_ids = self.conflict(task_id, result.early_start, result.early_finish, calendar)
            if conflict is None:
                return
            if conflict == 'alone':
                self.unresolved[task_id] = 'alone'
                return
            wait = calendar.snap_forward(conflict)
            if wait - first > MAX_WAIT:
                self.unresolved[task_id] = 'horizon'
                self.release(task_id)
                return
            if self.within_float and wait > late_start:
                self.unresolved[task_id] = 'float'
                self.release(task_id)
                return
            run.level[task_id] = wait
            self.blocking.setdefault(task_id, set()).update(resource_ids)
            run.forward_task(task_id)
            if run.results[task_id].early_start < wait:
                # a constraint holds the task where it is: waiting does not help
                self.unresolved[task_id] = 'constraint'
                self.release(task_id)
                return

    def release(self, task_id):
        """Give up on delaying a task: back to its first place."""
        if task_id in self.run_.level:
            del self.run_.level[task_id]
            self.blocking.pop(task_id, None)
            self.run_.forward_task(task_id)

    def conflict(self, task_id, start, finish, calendar):
        """(end of the first day without room, resource ids short) or (None, ()) or ('alone', ())."""
        first_day = None
        short = set()
        alone = False
        for day_start, day_end in self.days.between(start, finish):
            if first_day is not None and day_start >= first_day:
                break
            work = calendar.working_between(max(start, day_start), min(finish, day_end))
            if work <= 0:
                continue
            for resource_id, units in self.assignments[task_id]:
                capacity_calendar = self.resources.get(resource_id)
                if capacity_calendar is None:
                    continue
                need = work * units / 100.0
                capacity = capacity_calendar.working_between(day_start, day_end)
                used = self.used[resource_id][day_start]
                if used + need <= capacity + EPSILON:
                    continue
                base = self.bases.get(resource_id)
                never = capacity <= EPSILON and base is not None and base.working_between(day_start, day_end) <= EPSILON
                if never or (capacity > EPSILON and used <= EPSILON):
                    # the resource never works that day, or this task alone is more than it works:
                    # waiting does not help
                    alone = True
                    continue
                first_day = day_start
                short.add(resource_id)
            if first_day is not None:
                return self.days.bounds(first_day)[1], short
        if alone:
            return 'alone', ()
        return None, ()

    def commit(self, resource_id, start, finish, units, calendar):
        if start is None or finish is None or finish <= start:
            return
        for day_start, day_end in self.days.between(start, finish):
            work = calendar.working_between(max(start, day_start), min(finish, day_end))
            if work > 0:
                self.used[resource_id][day_start] += work * units / 100.0
