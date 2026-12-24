# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Primavera P6 XER: read one project of a file into a Plan. Import only (plan 8).

An XER file is tab-separated tables: "%T" names a table, "%F" its fields, "%R" a row.
WBS nodes become summary tasks, activities their sub-tasks. Durations and lags are
working hours. The data date becomes the status date: like P6, Gantt Master does not
start remaining work before it.
"""
import re
from datetime import date, datetime, timedelta

from .plan import Assignment, Calendar, CalendarException, ExchangeError, Link, Plan, Resource, Task

DAY_ZERO = date(1899, 12, 30)           # calendar exceptions count days from here (spreadsheet serials)
CONSTRAINTS = {
    'CS_ALAP': 'alap', 'CS_MSO': 'mso', 'CS_MEO': 'mfo', 'CS_MSOA': 'snet', 'CS_MSOB': 'snlt',
    'CS_MEOA': 'fnet', 'CS_MEOB': 'fnlt', 'CS_MANDSTART': 'mso', 'CS_MANDFIN': 'mfo',
}
LINK_TYPES = {'PR_FS': 'fs', 'PR_SS': 'ss', 'PR_FF': 'ff', 'PR_SF': 'sf'}
RESOURCE_KINDS = {'RT_Labor': 'work', 'RT_Equip': 'equipment', 'RT_Mat': 'material'}
MILESTONES = ('TT_Mile', 'TT_FinMile')


def is_xer(data):
    return data.lstrip(b'\xef\xbb\xbf')[:6] == b'ERMHDR'


def tables(data):
    """{table: [{field: value}]} of an XER file (bytes)."""
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = data.decode('cp1252', errors='replace')
    out, current, names = {}, None, None
    # split on new lines only: calendar data holds other control characters
    for line in text.split('\n'):
        parts = line.rstrip('\r').split('\t')
        tag = parts[0]
        if tag == '%T' and len(parts) > 1:
            current, names = parts[1].strip(), None
            out.setdefault(current, [])
        elif tag == '%F':
            names = [name.strip() for name in parts[1:]]
        elif tag == '%R' and current and names:
            out[current].append(dict(zip(names, parts[1:])))
    return out


def _moment(value):
    value = (value or '').strip()
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).replace(tzinfo=None, microsecond=0)
    except ValueError:
        return None


def _number(value, default=0.0):
    try:
        return float(value) if value not in (None, '') else default
    except ValueError:
        return default


def _minutes(value):
    try:
        hours, minutes = (int(part) for part in value.split(':')[:2])
    except (AttributeError, ValueError):
        return None
    return hours * 60 + minutes


# ----------------------------------------------------------------------
# calendars: "(0||CalendarData()((0||DaysOfWeek()((0||2()((0||0(s|08:00|f|12:00)())...)))...))"
# ----------------------------------------------------------------------

def _node(text, pos, depth=0):
    """(name, {attr: value}, [children]) of the node at `pos`, and the position after it."""
    if depth > 32 or text[pos] != '(':
        raise ValueError('calendar data')
    open_attrs = text.index('(', pos + 1)
    name = text[pos + 1:open_attrs].split('||', 1)[-1]
    close_attrs = text.index(')', open_attrs)
    attrs = text[open_attrs + 1:close_attrs].split('|')
    pos = close_attrs + 1
    if text[pos] != '(':
        raise ValueError('calendar data')
    pos += 1
    children = []
    while text[pos] == '(':
        child, pos = _node(text, pos, depth + 1)
        children.append(child)
    if text[pos] != ')' or text[pos + 1] != ')':
        raise ValueError('calendar data')
    return (name, dict(zip(attrs[0::2], attrs[1::2])), children), pos + 2


def _find(node, name):
    stack = [node]
    while stack:
        current = stack.pop()
        if current[0] == name:
            return current
        stack.extend(current[2])
    return None


def _periods(children):
    out = []
    for _name, attrs, _children in children:
        start, end = _minutes(attrs.get('s')), _minutes(attrs.get('f'))
        if start is None or end is None:
            continue
        if end <= start:
            end = 1440 if end == 0 else end
        if end > start:
            out.append((start, end))
    return tuple(sorted(out))


def calendar_data(text):
    """(week {weekday: periods}, [(day, periods)]) of a P6 calendar's clndr_data."""
    text = re.sub(r'[\s\x7f]', '', text or '')
    if not text:
        return {}, []
    try:
        root, _end = _node(text, 0)
    except (ValueError, IndexError) as error:
        raise ExchangeError('bad_calendar') from error
    week = {}
    days = _find(root, 'DaysOfWeek')
    for name, _attrs, children in (days[2] if days else ()):
        if name.isdigit() and 1 <= int(name) <= 7:
            week[(int(name) + 5) % 7] = _periods(children)      # 1 = Sunday
    exceptions = []
    found = _find(root, 'Exceptions')
    for _name, attrs, children in (found[2] if found else ()):
        serial = attrs.get('d')
        if serial and serial.isdigit():
            exceptions.append((DAY_ZERO + timedelta(days=int(serial)), _periods(children)))
    return week, exceptions


def _exceptions(days):
    """Days off and changed days as ranges of consecutive days with the same working time."""
    out = []
    for day, periods in sorted(days):
        last = out[-1] if out else None
        if last and last.periods == periods and last.end + timedelta(days=1) == day:
            last.end = day
        else:
            out.append(CalendarException(day, day, '', periods))
    return out


# ----------------------------------------------------------------------

def read(data, project=None):
    """Plan of one project of an XER file (bytes): `project` (proj_id), else the largest."""
    found = tables(data)
    projects = found.get('PROJECT') or []
    if not projects:
        raise ExchangeError('no_project')
    activities = found.get('TASK') or []
    counts = {}
    for row in activities:
        counts[row.get('proj_id')] = counts.get(row.get('proj_id'), 0) + 1
    wbs_rows = found.get('PROJWBS') or []
    roots = {row.get('proj_id'): row for row in wbs_rows if row.get('proj_node_flag') == 'Y'}

    def project_name(row):
        """"ID – Name", as P6 lists projects."""
        long_name = (roots.get(row.get('proj_id')) or {}).get('wbs_name', '').strip()
        short_name = row.get('proj_short_name', '').strip()
        if long_name and short_name and long_name != short_name:
            return '%s – %s' % (short_name, long_name)
        return long_name or short_name

    plan = Plan()
    plan.projects = [(row.get('proj_id'), project_name(row), counts.get(row.get('proj_id'), 0)) for row in projects]
    chosen = next((row for row in projects if row.get('proj_id') == project), None)
    if chosen is None:
        chosen = max(projects, key=lambda row: counts.get(row.get('proj_id'), 0))
    proj_id = chosen.get('proj_id')
    plan.project_key = proj_id
    plan.name = project_name(chosen)
    plan.start = _moment(chosen.get('plan_start_date'))
    plan.finish = _moment(chosen.get('scd_end_date')) or _moment(chosen.get('plan_end_date'))
    plan.status_date = _moment(chosen.get('last_recalc_date'))

    activities = [row for row in activities if row.get('proj_id') == proj_id]
    activity_ids = {row.get('task_id') for row in activities}
    assignments = [row for row in found.get('TASKRSRC') or [] if row.get('task_id') in activity_ids]
    resource_rows = {row.get('rsrc_id'): row for row in found.get('RSRC') or []}
    used_resources = {row.get('rsrc_id') for row in assignments if row.get('rsrc_id') in resource_rows}

    # calendars: the project's, its activities' and its resources'
    calendar_rows = {row.get('clndr_id'): row for row in found.get('CALENDAR') or []}
    used_calendars = {chosen.get('clndr_id')} | {row.get('clndr_id') for row in activities}
    used_calendars |= {resource_rows[key].get('clndr_id') for key in used_resources}
    for clndr_id in sorted(key for key in used_calendars if key in calendar_rows):
        row = calendar_rows[clndr_id]
        week, days = calendar_data(row.get('clndr_data'))
        calendar = Calendar(key='c%s' % clndr_id,
                            name=(row.get('clndr_name') or '').strip() or 'Calendar %s' % clndr_id)
        calendar.week = {day: week.get(day, ()) for day in range(7)}
        calendar.exceptions = _exceptions(days)
        plan.calendars[calendar.key] = calendar
    if 'c%s' % chosen.get('clndr_id') in plan.calendars:
        plan.calendar = 'c%s' % chosen.get('clndr_id')
        default_row = calendar_rows[chosen.get('clndr_id')]
        plan.hours_per_day = (_number(default_row.get('day_hr_cnt'), 0.0)
                              or plan.calendars[plan.calendar].hours_per_day() or 8.0)
        plan.hours_per_week = _number(default_row.get('week_hr_cnt'), 0.0) or plan.hours_per_day * 5

    # WBS nodes (summary tasks) and activities, in outline order
    nodes = {row.get('wbs_id'): row for row in wbs_rows if row.get('proj_id') == proj_id}
    root_ids = {key for key, row in nodes.items() if row.get('proj_node_flag') == 'Y'}
    child_nodes, node_activities = {}, {}
    for key, row in nodes.items():
        if key in root_ids:
            continue
        parent = row.get('parent_wbs_id')
        child_nodes.setdefault(parent if parent in nodes and parent not in root_ids else None, []).append(key)
    for row in activities:
        wbs = row.get('wbs_id')
        node_activities.setdefault(wbs if wbs in nodes and wbs not in root_ids else None, []).append(row)
    node_order = lambda key: (int(_number(nodes[key].get('seq_num'), 0)), nodes[key].get('wbs_short_name') or '')
    activity_order = lambda row: (_activity_start(row) or datetime.max, row.get('task_code') or '')
    for children in child_nodes.values():
        children.sort(key=node_order)
    for rows in node_activities.values():
        rows.sort(key=activity_order)

    def has_activities(key, seen=()):
        if node_activities.get(key):
            return True
        return any(has_activities(child, seen + (key,)) for child in child_nodes.get(key, ()) if child not in seen)

    empty = 0
    stack = [('activity', row, None) for row in reversed(node_activities.get(None, []))]
    stack += [('wbs', key, None) for key in reversed(child_nodes.get(None, []))]
    seen_nodes = set()
    while stack:
        kind, item, parent = stack.pop()
        if kind == 'activity':
            plan.tasks.append(_activity(plan, item, parent))
            continue
        if item in seen_nodes:
            continue
        seen_nodes.add(item)
        if not has_activities(item):
            empty += 1
            continue
        row = nodes[item]
        key = 'w%s' % item
        plan.tasks.append(Task(key=key, name=(row.get('wbs_name') or row.get('wbs_short_name') or '').strip() or key,
                               parent=parent, code=(row.get('wbs_short_name') or '').strip(), summary=True))
        # activities first, then the sub-nodes (pushed in reverse: the stack pops the first first)
        stack += [('wbs', child, key) for child in reversed(child_nodes.get(item, []))]
        stack += [('activity', activity, key) for activity in reversed(node_activities.get(item, []))]
    if empty:
        plan.note('empty_wbs', count=empty)

    # links
    names = {row.get('task_id'): (row.get('task_name') or '').strip() or row.get('task_code') for row in activities}
    for row in found.get('TASKPRED') or []:
        successor, predecessor = row.get('task_id'), row.get('pred_task_id')
        if successor not in activity_ids:
            continue
        if predecessor not in activity_ids:
            plan.note('link_cross_project', task=names.get(successor) or successor)
            continue
        lag = _number(row.get('lag_hr_cnt'))
        days = lag / plan.hours_per_day if plan.hours_per_day else 0.0
        plan.links.append(Link(
            predecessor='t%s' % predecessor, successor='t%s' % successor,
            type=LINK_TYPES.get(row.get('pred_type'), 'fs'), lag=lag,
            lag_uom='day' if abs(days * 4 - round(days * 4)) < 1e-6 else 'hour',
        ))

    # resources and assignments
    rates = {}
    for row in found.get('RSRCRATE') or []:
        key = row.get('rsrc_id')
        moment = _moment(row.get('start_date')) or datetime.min
        if key in used_resources and (key not in rates or moment >= rates[key][0]):
            rates[key] = (moment, _number(row.get('cost_per_qty')))
    for key in sorted(used_resources):
        row = resource_rows[key]
        calendar = 'c%s' % row.get('clndr_id')
        plan.resources['r%s' % key] = Resource(
            key='r%s' % key,
            name=(row.get('rsrc_name') or row.get('rsrc_short_name') or '').strip() or 'r%s' % key,
            kind=RESOURCE_KINDS.get(row.get('rsrc_type'), 'work'),
            email=(row.get('email_addr') or '').strip(),
            initials=(row.get('rsrc_short_name') or '').strip(),
            calendar=calendar if calendar in plan.calendars else None,
            rate=rates.get(key, (None, 0.0))[1] or None,
        )
    for row in assignments:
        if row.get('rsrc_id') not in used_resources:
            continue
        per_hour = _number(row.get('target_qty_per_hr')) or _number(row.get('remain_qty_per_hr'))
        plan.assignments.append(Assignment(
            task='t%s' % row.get('task_id'), resource='r%s' % row.get('rsrc_id'),
            units=per_hour * 100.0 if per_hour > 0 else 100.0,
            work_hours=_number(row.get('target_qty'), None),
        ))

    plan.finish_outline()
    plan.clean_links()
    plan.clean_assignments()
    return plan


def _activity_start(row):
    return _moment(row.get('act_start_date')) or _moment(row.get('early_start_date')) \
        or _moment(row.get('restart_date')) or _moment(row.get('target_start_date'))


def _activity(plan, row, parent):
    name = (row.get('task_name') or '').strip() or row.get('task_code') or row.get('task_id')
    kind = row.get('task_type')
    status = row.get('status_code')
    original = _number(row.get('target_drtn_hr_cnt'))
    remaining = _number(row.get('remain_drtn_hr_cnt'), original)
    act_start, act_finish = _moment(row.get('act_start_date')), _moment(row.get('act_end_date'))
    start = _activity_start(row)
    finish = act_finish or _moment(row.get('early_end_date')) or _moment(row.get('reend_date')) \
        or _moment(row.get('target_end_date'))
    # Gantt Master plans the remaining work as duration x (1 - % complete): with the original
    # duration and the duration % complete, that is P6's remaining duration
    if status == 'TK_Complete':
        hours, progress = original, 100.0
    elif status == 'TK_Active' and original > remaining:
        hours, progress = original, 100.0 * (original - remaining) / original
    elif status == 'TK_Active':
        hours, progress = remaining, 0.0
    else:
        hours, progress = remaining or original, 0.0
    if row.get('complete_pct_type') == 'CP_Phys' and status == 'TK_Active':
        physical = _number(row.get('phys_complete_pct'))
        if abs(physical - progress) > 0.5:
            plan.note('physical_percent', task=name)
    constraint = CONSTRAINTS.get(row.get('cstr_type'), 'asap')
    constraint_date = _moment(row.get('cstr_date')) if constraint not in ('asap', 'alap') else None
    if constraint not in ('asap', 'alap') and not constraint_date:
        constraint = 'asap'
    if row.get('cstr_type2'):
        plan.note('secondary_constraint', task=name)
    if row.get('cstr_type') in ('CS_MANDSTART', 'CS_MANDFIN'):
        plan.note('mandatory_constraint', task=name)
    if kind in ('TT_LOE', 'TT_WBS'):
        plan.note('level_of_effort', task=name)
    calendar = 'c%s' % row.get('clndr_id')
    milestone = kind in MILESTONES
    if milestone and kind == 'TT_FinMile':
        start = finish or start
    return Task(
        key='t%s' % row.get('task_id'),
        name=name,
        parent=parent,
        code=(row.get('task_code') or '').strip(),
        milestone=milestone,
        start=start,
        finish=start if milestone else finish,
        duration_hours=0.0 if milestone else hours,
        duration_uom='day',
        constraint=constraint,
        constraint_date=constraint_date,
        progress=progress,
        actual_start=act_start,
        actual_finish=act_finish if status == 'TK_Complete' else None,
        calendar=calendar if calendar in plan.calendars else None,
    )
