# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Earned value management (plan 12, Phase 8): the numbers. Plain Python, no Odoo import.

Every amount is in the project's currency; every figure is defined here once:

* **BAC**, budget at completion: the cost of all the work in the cost baseline.
* **PV**, planned value at a moment: the budget of the work the baseline plans by then. Each
  task's budget is spread over its baseline working time on its own calendar (holidays and
  weekends earn nothing); a milestone's budget falls on its date.
* **EV**, earned value: each task's budget times its % complete (a finished task: 100 %).
* **AC**, actual cost: what the work cost so far.
* **SV** = EV - PV and **CV** = EV - AC: negative is behind schedule / over budget.
* **SPI** = EV / PV and **CPI** = EV / AC: below 1 is behind / over budget (None without a base).
* **EAC**, estimate at completion = BAC / CPI: the cost efficiency so far holds for the rest
  (BAC while there is no actual cost yet). **ETC** = EAC - AC, **VAC** = BAC - EAC.
* **TCPI** = (BAC - EV) / (BAC - AC): the efficiency the remaining work needs to finish on
  budget (None once the budget is spent).

Moments are integers: seconds since the epoch, UTC (as in the scheduling engine).
"""
from dataclasses import dataclass


@dataclass(slots=True)
class EvmTask:
    id: int
    start: int | None           # baseline start
    finish: int | None          # baseline finish
    budget: float               # baseline cost
    progress: float = 0.0       # % complete now, 0 to 100
    actual_cost: float = 0.0
    calendar: object = None     # anything with working_between(start, end) in seconds; None: elapsed time


@dataclass(slots=True)
class EvmResult:
    bac: float
    pv: float
    ev: float
    ac: float
    sv: float
    cv: float
    spi: float | None
    cpi: float | None
    eac: float
    etc: float
    vac: float
    tcpi: float | None


def _working(task, start, end):
    return task.calendar.working_between(start, end) if task.calendar is not None else end - start


def planned_share(task, moment):
    """Share of the task's budget the baseline plans by this moment, 0 to 1."""
    if task.start is None or task.finish is None:
        return 0.0
    if moment >= task.finish:
        return 1.0
    if moment <= task.start:
        return 0.0
    span = _working(task, task.start, task.finish)
    if span <= 0:
        return 0.0
    return min(1.0, max(0.0, _working(task, task.start, moment) / span))


def planned_value(tasks, moment):
    return sum(task.budget * planned_share(task, moment) for task in tasks)


def earned_value(tasks):
    return sum(task.budget * min(max(task.progress, 0.0), 100.0) / 100.0 for task in tasks)


def _ratio(numerator, denominator):
    return numerator / denominator if abs(denominator) > 1e-9 else None


def measure(tasks, moment):
    """Every figure at this moment (PV) with the progress and costs the tasks carry (EV, AC)."""
    tasks = list(tasks)
    bac = sum(task.budget for task in tasks)
    pv = planned_value(tasks, moment)
    ev = earned_value(tasks)
    ac = sum(task.actual_cost for task in tasks)
    spi = _ratio(ev, pv)
    cpi = _ratio(ev, ac) if ac > 0 else None
    eac = bac / cpi if cpi else bac
    return EvmResult(
        bac=bac, pv=pv, ev=ev, ac=ac, sv=ev - pv, cv=ev - ac, spi=spi, cpi=cpi,
        eac=eac, etc=eac - ac, vac=bac - eac,
        tcpi=_ratio(bac - ev, bac - ac) if bac - ac > 1e-9 else None,
    )


def pv_curve(tasks, moments):
    """[(moment, PV)] of the baseline: the S-curve."""
    tasks = list(tasks)
    return [(moment, planned_value(tasks, moment)) for moment in moments]
