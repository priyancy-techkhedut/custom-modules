# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Schedule risk and what-ifs on Gantt Master's own engine: plain Python, nothing is saved.

Monte Carlo: the remaining work of every open task lasts a little more or less than
planned (a triangular spread, wider when the project runs behind), the whole network is
scheduled again, many times. The finishes give P50 / P80 / P95 and the chance of making a
target; how often each task ends up critical shows what really drives the date — float,
calendars and links included, which a velocity trend cannot see (plan 7, point 3).
"""
import random
import time
from collections import Counter
from dataclasses import replace

from odoo.addons.tk_gantt_neo.models.engine.cpm import schedule

LOW = 0.95                 # the best case: 5 % faster than planned
STEP = 900                 # durations drawn to the quarter hour: finishes read 15:45, not 15:59
MIN_SPREAD, MAX_SPREAD = 0.25, 1.0


def spread_for(performance):
    """How much longer than planned the worst case runs: 25 % on plan, up to 100 % far behind.
    `performance`: the schedule index (or SPI), 1 = on plan; None = unknown (25 %)."""
    if performance is None:
        return MIN_SPREAD
    return min(MAX_SPREAD, max(MIN_SPREAD, MIN_SPREAD + max(0.0, 1.0 - performance)))


def runs_for(task_count, budget=20000, low=30, high=200):
    """Enough runs for stable percentiles, fewer on very large plans."""
    return max(low, min(high, budget // max(1, task_count)))


def monte_carlo(data, varied, runs, seed, spread, target=None, target_task=None, time_limit=20.0):
    """{'runs', 'p50', 'p80', 'p95', 'on_time', 'criticality': {task id: share of runs critical}}.

    data: ScheduleInput; varied: ids of the tasks whose remaining work varies; target: an epoch
    not to pass (None: no on-time share), by the project's finish or by `target_task`'s finish.
    """
    rng = random.Random(seed)
    varied = [task_id for task_id in varied if task_id in data.tasks]
    finishes, critical, on_time = [], Counter(), 0
    started = time.monotonic()
    for _run in range(runs):
        tasks = dict(data.tasks)
        for task_id in varied:
            node = tasks[task_id]
            if node.duration:
                factor = rng.triangular(LOW, 1.0 + spread, 1.0)
                tasks[task_id] = replace(node, duration=int(round(node.duration * factor / STEP)) * STEP)
        result = schedule(replace(data, tasks=tasks))
        finishes.append(result.project_finish)
        measured = result.tasks[target_task].early_finish if target_task in result.tasks else result.project_finish
        if target is not None and measured <= target:
            on_time += 1
        for task_id in varied:
            outcome = result.tasks.get(task_id)
            if outcome is not None and outcome.critical:
                critical[task_id] += 1
        if time.monotonic() - started > time_limit:
            break
    finishes.sort()
    count = len(finishes)
    percentile = lambda share: finishes[min(count - 1, int(share * count))] if count else None
    return {
        'runs': count,
        'p50': percentile(0.5),
        'p80': percentile(0.8),
        'p95': percentile(0.95),
        'on_time': on_time / count if target is not None and count else None,
        'criticality': {task_id: hits / count for task_id, hits in critical.items()} if count else {},
    }
