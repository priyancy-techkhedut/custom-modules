# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Critical path method: forward pass, backward pass, ALAP placement, floats, roll-up.

O(V + E) per pass. Moments are compared as integers (epoch seconds); time
zones only exist inside the calendars.
"""
from .calendar import HOUR, ElapsedCalendar
from .constraints import apply_backward, apply_forward
from .network import Network
from .types import ScheduleResult, TaskResult

ELAPSED = ElapsedCalendar()


def shift(edge, moment, sign):
    """Apply an edge's lag forward (sign 1) or backward (sign -1)."""
    seconds = edge.seconds
    return edge.calendar.shift(moment, sign * seconds) if seconds else moment


def schedule(data):
    """ScheduleInput -> ScheduleResult. Raises CycleError on a dependency loop."""
    return _Run(data).run()


class _Run:

    def __init__(self, data):
        self.data = data
        self.tasks = data.tasks
        self.net = Network(data.tasks, data.links)
        self.project_calendar = data.calendars.get(data.project_calendar) or ELAPSED
        self.results = {}
        self.driving = set()
        self.kinds = {}
        self.level = {}               # task id -> levelling delay set during a levelling run (leveller.py)
        self.project_finish = data.project_start
        self._calendars = {}
        for edge in self.net.edges:
            edge.seconds, edge.calendar = self._resolve_lag(edge)

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def calendar(self, task_id):
        calendar = self._calendars.get(task_id)
        if calendar is None:
            calendar = self.data.calendars.get(self.tasks[task_id].calendar) or self.project_calendar
            self._calendars[task_id] = calendar
        return calendar

    def _resolve_lag(self, edge):
        """(seconds, calendar) of an edge's lag."""
        link = edge.link
        if link.lag_mode == 'elapsed' or self.data.lag_calendar == '24h':
            calendar = ELAPSED
        elif self.data.lag_calendar == 'predecessor':
            calendar = self.calendar(edge.predecessor)
        elif self.data.lag_calendar == 'project':
            calendar = self.project_calendar
        else:
            calendar = self.calendar(edge.successor)
        value = link.lag or 0.0
        if link.lag_uom == 'hour':
            seconds = value * HOUR
        elif link.lag_uom == 'week':
            seconds = value * calendar.hours_per_week * HOUR
        elif link.lag_uom == 'percent':
            seconds = value / 100.0 * self.tasks[edge.predecessor].duration
        else:
            seconds = value * calendar.hours_per_day * HOUR
        return int(round(seconds)), calendar

    @staticmethod
    def _kind(task):
        if task.external:
            return 'external'
        if task.done or task.actual_finish is not None:
            return 'done'
        if (task.mode == 'manual' or task.locked) and task.start is not None and task.finish is not None:
            return 'fixed'
        if task.actual_start is not None:
            return 'started'
        return 'auto'

    # ------------------------------------------------------------------
    # passes
    # ------------------------------------------------------------------

    def run(self):
        self.init_kinds()
        self.forward()
        self.backward()
        self.place_alap()
        self.floats()
        self.rollup()
        return ScheduleResult(tasks=self.results, driving=self.driving, project_finish=self.project_finish)

    def init_kinds(self):
        self.kinds = {task_id: self._kind(self.tasks[task_id]) for task_id in self.net.leaves}

    def forward(self):
        for task_id in self.net.order:
            self.forward_task(task_id)

    def forward_task(self, task_id):
        """Early dates of one leaf from the results of its predecessors (already computed)."""
        base, status = self.data.project_start, self.data.status_date
        honor = self.data.honor_constraints
        task, kind, calendar = self.tasks[task_id], self.kinds[task_id], self.calendar(task_id)
        duration = 0 if task.milestone else max(task.duration, 0)
        result = self.results[task_id] = TaskResult(task_id, duration=duration, kind=kind)
        if kind in ('external', 'fixed'):
            result.early_start, result.early_finish, result.fixed = task.start, task.finish, True
            return
        if kind == 'done':
            start = task.actual_start if task.actual_start is not None else task.start
            finish = task.actual_finish if task.actual_finish is not None else task.finish
            if start is None:
                start = calendar.sub_working(finish, duration)
            if finish is None:
                finish = calendar.add_working(start, duration)
            result.early_start, result.early_finish, result.fixed = start, finish, True
            return

        snap = calendar.snap_instant if task.milestone else calendar.snap_forward
        best, best_edges = None, []
        for edge in self.net.incoming.get(task_id, ()):
            predecessor = self.results[edge.predecessor]
            if edge.type == 'fs':
                candidate = shift(edge, predecessor.early_finish, 1)
            elif edge.type == 'ss':
                candidate = shift(edge, predecessor.early_start, 1)
            elif edge.type == 'ff':
                candidate = calendar.sub_working(shift(edge, predecessor.early_finish, 1), duration)
            else:
                candidate = calendar.sub_working(shift(edge, predecessor.early_start, 1), duration)
            candidate = snap(candidate)
            if best is None or candidate > best:
                best, best_edges = candidate, [edge]
            elif candidate == best:
                best_edges.append(edge)

        if kind == 'started':
            # retained logic: the remaining work waits for the predecessors and the status date
            completed = int(round(duration * min(max(task.progress, 0.0), 100.0) / 100.0))
            remaining = duration - completed
            resume = calendar.add_working(task.actual_start, completed)
            for bound in (best, status):
                if bound is not None and bound > resume:
                    resume = bound
            if remaining:
                resume = calendar.snap_forward(resume)
            result.early_start = task.actual_start
            result.early_finish = calendar.add_working(resume, remaining) if remaining else resume
            if best is not None and best == resume:
                self.driving.update(edge.link.id for edge in best_edges)
            return

        start = base if status is None or status < base else status
        start = snap(start)
        links_win = best is not None and best >= start
        if links_win:
            start = best
        level_start = self.level.get(task_id, task.level_start)
        if level_start is not None and level_start > start:
            # delayed by resource levelling: links no longer drive it; constraints still apply
            start = snap(level_start)
        start, constraint_won = apply_forward(task, start, calendar, honor)
        start = snap(start)
        result.early_start = start
        result.early_finish = calendar.add_working(start, duration) if duration else start
        if links_win and not constraint_won and best == start:
            self.driving.update(edge.link.id for edge in best_edges)

    def backward(self):
        finishes = [result.early_finish for task_id, result in self.results.items()
                    if self.kinds[task_id] != 'external']
        project_finish = self.project_finish = max(finishes) if finishes else self.data.project_start
        drive_deadlines = self.data.deadlines_drive_float
        for task_id in reversed(self.net.order):
            task, result, calendar = self.tasks[task_id], self.results[task_id], self.calendar(task_id)
            if self.kinds[task_id] == 'external':
                result.late_start, result.late_finish = result.early_start, result.early_finish
                continue
            duration = result.duration
            late_finish = project_finish
            for edge in self.net.outgoing.get(task_id, ()):
                successor = self.results[edge.successor]
                if edge.type == 'fs':
                    bound = shift(edge, successor.late_start, -1)
                elif edge.type == 'ff':
                    bound = shift(edge, successor.late_finish, -1)
                elif edge.type == 'ss':
                    bound = calendar.add_working(shift(edge, successor.late_start, -1), duration)
                else:
                    bound = calendar.add_working(shift(edge, successor.late_finish, -1), duration)
                if bound < late_finish:
                    late_finish = bound
            if drive_deadlines and task.deadline is not None and task.deadline < late_finish:
                late_finish = task.deadline
            late_finish = calendar.snap_backward(apply_backward(task, late_finish, calendar))
            result.late_finish = late_finish
            result.late_start = calendar.sub_working(late_finish, duration) if duration else late_finish

    def place_alap(self):
        """As late as possible without delaying any successor (MS Project), successors first."""
        for task_id in reversed(self.net.order):
            task = self.tasks[task_id]
            if task.constraint != 'alap' or self.kinds[task_id] != 'auto':
                continue
            result, calendar = self.results[task_id], self.calendar(task_id)
            duration = result.duration
            bound = result.late_finish
            for edge in self.net.outgoing.get(task_id, ()):
                successor = self.results[edge.successor]
                if edge.type == 'fs':
                    candidate = shift(edge, successor.early_start, -1)
                elif edge.type == 'ff':
                    candidate = shift(edge, successor.early_finish, -1)
                elif edge.type == 'ss':
                    candidate = calendar.add_working(shift(edge, successor.early_start, -1), duration)
                else:
                    candidate = calendar.add_working(shift(edge, successor.early_finish, -1), duration)
                bound = min(bound, candidate)
            finish = calendar.snap_backward(bound)
            start = calendar.sub_working(finish, duration) if duration else finish
            if start > result.early_start:
                result.early_start, result.early_finish = start, finish
                self.driving.difference_update(edge.link.id for edge in self.net.incoming.get(task_id, ()))

    def floats(self):
        project_finish = self.project_finish
        threshold_days = self.data.critical_float_days
        for task_id in self.net.order:
            result, kind, calendar = self.results[task_id], self.kinds[task_id], self.calendar(task_id)
            if kind in ('external', 'done'):
                result.total_float = result.free_float = 0
                result.critical = False
                continue
            if kind == 'started':
                total = calendar.working_between(result.early_finish, result.late_finish)
            else:
                total = min(calendar.working_between(result.early_start, result.late_start),
                            calendar.working_between(result.early_finish, result.late_finish))
            gaps = []
            for edge in self.net.outgoing.get(task_id, ()):
                successor = self.results[edge.successor]
                anchor = result.early_finish if edge.type in ('fs', 'ff') else result.early_start
                target = successor.early_start if edge.type in ('fs', 'ss') else successor.early_finish
                gaps.append(calendar.working_between(shift(edge, anchor, 1), target))
            if not gaps:
                gaps.append(calendar.working_between(result.early_finish, project_finish))
            result.total_float = total
            result.free_float = max(0, min(min(gaps), total))
            result.critical = total <= threshold_days * calendar.hours_per_day * HOUR

    def rollup(self):
        """Summary tasks: dates, floats, criticality and progress from their children."""
        for summary in self.net.summaries_bottom_up():
            children = [self.results[child] for child in self.net.children[summary] if child in self.results]
            if not children:
                continue
            result = TaskResult(summary, summary=True, kind='summary')
            result.early_start = min(child.early_start for child in children)
            result.early_finish = max(child.early_finish for child in children)
            result.late_start = min(child.late_start for child in children)
            result.late_finish = max(child.late_finish for child in children)
            result.total_float = min(child.total_float for child in children)
            result.free_float = min(child.free_float for child in children)
            result.critical = any(child.critical for child in children)
            leaves = [self.results[leaf] for leaf in self.net.leaves_of(summary) if leaf in self.results]
            weight = sum(leaf.duration for leaf in leaves)
            if weight:
                result.progress = sum(self._progress(leaf.id) * leaf.duration for leaf in leaves) / weight
            elif leaves:
                result.progress = sum(self._progress(leaf.id) for leaf in leaves) / len(leaves)
            result.duration = self.calendar(summary).working_between(result.early_start, result.early_finish)
            self.results[summary] = result

    def _progress(self, task_id):
        return 100.0 if self.kinds.get(task_id) == 'done' else min(max(self.tasks[task_id].progress, 0.0), 100.0)
