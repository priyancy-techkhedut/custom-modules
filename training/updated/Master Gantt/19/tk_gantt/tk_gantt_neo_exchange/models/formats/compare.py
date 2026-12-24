# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Differences between two plans: the round trip check (import a file, export it, compare).

Keys differ from one file to the next, so tasks are matched by their place in the
outline, links and assignments through the tasks they join, calendars and
resources by name.
"""
from datetime import timedelta


def _close(first, second, tolerance):
    if first is None or second is None:
        return first is None and second is None
    return abs(first - second) <= tolerance


def compare(first, second, minutes=1):
    """Readable lines, one per difference; [] when the plans match (dates within `minutes`)."""
    out = []
    when = timedelta(minutes=minutes)
    hours = minutes / 60.0
    if (first.name or '') != (second.name or ''):
        out.append('project name: %r != %r' % (first.name, second.name))
    if len(first.tasks) != len(second.tasks):
        out.append('task count: %d != %d' % (len(first.tasks), len(second.tasks)))
    places = [{task.key: index for index, task in enumerate(plan.tasks)} for plan in (first, second)]
    for index, (a, b) in enumerate(zip(first.tasks, second.tasks)):
        label = '%d %s' % (index + 1, a.name)
        checks = [
            ('name', a.name, b.name, None),
            ('parent', places[0].get(a.parent), places[1].get(b.parent), None),
            ('summary', a.summary, b.summary, None),
            ('milestone', a.milestone, b.milestone, None),
            ('manual', a.manual, b.manual, None),
            ('constraint', a.constraint, b.constraint, None),
            ('constraint date', a.constraint_date, b.constraint_date, when),
            ('deadline', a.deadline, b.deadline, when),
            ('start', a.start, b.start, when),
            ('finish', a.finish, b.finish, when),
            ('% complete', a.progress, b.progress, 0.5),
            ('calendar', _calendar_name(first, a.calendar), _calendar_name(second, b.calendar), None),
        ]
        if not a.summary:
            # a summary's duration and actual dates come from its sub-tasks, in every tool
            checks += [
                ('duration (h)', a.duration_hours, b.duration_hours, hours),
                ('actual start', a.actual_start, b.actual_start, when),
                ('actual finish', a.actual_finish, b.actual_finish, when),
            ]
        if a.baseline or b.baseline:
            base_a, base_b = a.baseline, b.baseline
            checks += [
                ('baseline start', base_a and base_a.start, base_b and base_b.start, when),
                ('baseline finish', base_a and base_a.finish, base_b and base_b.finish, when),
            ]
        for name, value_a, value_b, tolerance in checks:
            same = value_a == value_b if tolerance is None else _close(value_a, value_b, tolerance)
            if not same:
                out.append('task %s: %s %r != %r' % (label, name, value_a, value_b))

    def links(plan, place):
        tasks = plan.task_map()
        return {(place.get(link.predecessor), place.get(link.successor), link.type,
                 round(plan.lag_hours(link, tasks) * 60), link.elapsed) for link in plan.links}

    links_a, links_b = links(first, places[0]), links(second, places[1])
    for link in sorted(links_a - links_b, key=str):
        out.append('link only in the first plan: %s' % (link,))
    for link in sorted(links_b - links_a, key=str):
        out.append('link only in the second plan: %s' % (link,))

    def assignments(plan, place):
        return {(place.get(item.task), plan.resources[item.resource].name, round(item.units))
                for item in plan.assignments if item.resource in plan.resources}

    assignments_a, assignments_b = assignments(first, places[0]), assignments(second, places[1])
    for item in sorted(assignments_a ^ assignments_b, key=str):
        out.append('assignment in one plan only: %s' % (item,))

    calendars_b = {calendar.name: calendar for calendar in second.calendars.values()}
    for calendar in first.calendars.values():
        other = calendars_b.get(calendar.name)
        if other is None:
            out.append('calendar only in the first plan: %s' % calendar.name)
            continue
        for day in range(7):
            if tuple(calendar.week.get(day, ())) != tuple(other.week.get(day, ())):
                out.append('calendar %s, weekday %d: %r != %r' % (
                    calendar.name, day, calendar.week.get(day), other.week.get(day)))
        days_a = {(item.start, item.end, tuple(item.periods)) for item in calendar.exceptions}
        days_b = {(item.start, item.end, tuple(item.periods)) for item in other.exceptions}
        for item in sorted(days_a ^ days_b, key=str):
            out.append('calendar %s, exception in one plan only: %s' % (calendar.name, item))

    resources_b = {resource.name: resource for resource in second.resources.values()}
    for resource in first.resources.values():
        other = resources_b.get(resource.name)
        if other is None:
            out.append('resource only in the first plan: %s' % resource.name)
        elif not _close(resource.rate or 0.0, other.rate or 0.0, 0.005):
            out.append('resource %s: rate %r != %r' % (resource.name, resource.rate, other.rate))
    return out


def _calendar_name(plan, key):
    calendar = plan.calendars.get(key) if key else None
    return calendar.name if calendar else None
