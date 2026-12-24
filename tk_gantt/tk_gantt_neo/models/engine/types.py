# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Engine data: frozen inputs, plain results. Moments are epoch seconds (UTC),
durations and floats are working seconds."""
from dataclasses import dataclass, field

LINK_TYPES = ('fs', 'ss', 'ff', 'sf')
START_BASED = ('ss', 'sf')      # the predecessor's start is the anchor
FINISH_BASED = ('fs', 'ff')     # the predecessor's finish is the anchor
DATED_CONSTRAINTS = ('snet', 'snlt', 'fnet', 'fnlt', 'mso', 'mfo')


@dataclass(frozen=True, slots=True)
class TaskNode:
    id: int
    duration: int = 0                 # working seconds on the task calendar
    calendar: object = None           # key into ScheduleInput.calendars
    mode: str = 'auto'                # 'auto' | 'manual'
    constraint: str = 'asap'
    constraint_date: int | None = None
    start: int | None = None          # current dates: kept for manual, locked and external tasks
    finish: int | None = None
    actual_start: int | None = None
    actual_finish: int | None = None
    progress: float = 0.0             # % complete
    milestone: bool = False
    locked: bool = False
    done: bool = False                # closed in Odoo: fixed at its dates
    deadline: int | None = None
    parent: int | None = None
    external: bool = False            # outside the scheduled scope (another project): fixed, never written
    level_start: int | None = None    # resource levelling: does not start before (plan 5.3)


@dataclass(frozen=True, slots=True)
class LinkEdge:
    id: int
    predecessor: int
    successor: int
    type: str = 'fs'
    lag: float = 0.0
    lag_uom: str = 'day'              # hour | day | week | percent
    lag_mode: str = 'working'         # working | elapsed


@dataclass(slots=True)
class ScheduleInput:
    tasks: dict                       # id -> TaskNode
    links: list                       # [LinkEdge]
    calendars: dict                   # key -> CalendarIndex
    project_start: int
    project_calendar: object = None
    status_date: int | None = None
    lag_calendar: str = 'successor'   # successor | predecessor | project | 24h
    critical_float_days: float = 0.0
    deadlines_drive_float: bool = True
    honor_constraints: bool = True


@dataclass(slots=True)
class TaskResult:
    id: int
    early_start: int = 0
    early_finish: int = 0
    late_start: int = 0
    late_finish: int = 0
    total_float: int = 0              # working seconds, signed
    free_float: int = 0
    critical: bool = False
    summary: bool = False
    fixed: bool = False               # not moved by the scheduler (manual, locked, done, external)
    kind: str = ''                    # auto | started | done | fixed | external | summary
    progress: float | None = None     # rolled up for summary tasks
    duration: int = 0                 # working seconds (summary: rolled up span)


@dataclass(slots=True)
class ScheduleResult:
    tasks: dict = field(default_factory=dict)       # id -> TaskResult
    driving: set = field(default_factory=set)       # link ids that set a successor's date
    project_finish: int = 0
    warnings: list = field(default_factory=list)


class CycleError(ValueError):
    """The links form a loop. `path` lists the task ids, first == last."""

    def __init__(self, path):
        self.path = path
        super().__init__("Dependency loop: %s" % ' -> '.join(str(task_id) for task_id in path))
