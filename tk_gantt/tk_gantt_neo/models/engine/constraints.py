# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The eight constraint types.

"Honor constraints" is on by default, as in MS Project: a hard or
"no later than" constraint wins over a link, the link is violated, and the
path into the task gets negative float. Negative float is shown, never hidden.
"""


def apply_forward(task, early_start, calendar, honor=True):
    """Early start after the constraint. Returns (early_start, constraint_won)."""
    kind, date, duration = task.constraint, task.constraint_date, task.duration
    if date is None or kind in ('asap', 'alap'):
        return early_start, False
    if kind == 'snet':
        bound = date
        return (bound, True) if bound > early_start else (early_start, False)
    if kind == 'fnet':
        bound = calendar.sub_working(date, duration)
        return (bound, True) if bound > early_start else (early_start, False)
    if kind == 'mso':
        if honor or date > early_start:
            return date, date != early_start
        return early_start, False
    if kind == 'mfo':
        bound = calendar.sub_working(date, duration)
        if honor or bound > early_start:
            return bound, bound != early_start
        return early_start, False
    if kind == 'snlt':
        if honor and early_start > date:
            return date, True
        return early_start, False
    if kind == 'fnlt':
        if honor and calendar.add_working(early_start, duration) > date:
            return calendar.sub_working(date, duration), True
        return early_start, False
    return early_start, False


def apply_backward(task, late_finish, calendar):
    """Late finish after the constraint."""
    kind, date, duration = task.constraint, task.constraint_date, task.duration
    if date is None:
        return late_finish
    if kind in ('fnlt', 'mfo'):
        return min(late_finish, date)
    if kind in ('snlt', 'mso'):
        return min(late_finish, calendar.add_working(date, duration))
    return late_finish
