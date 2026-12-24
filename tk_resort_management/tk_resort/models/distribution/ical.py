# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Just enough iCalendar (RFC 5545) for availability calendars: all-day VEVENTs with a UID, a start and an
(exclusive) end. No library needed (plan P7): OTAs publish nothing more in their availability calendars."""
import re
from datetime import date, datetime, timedelta, timezone

_UNFOLD = re.compile(r'\r?\n[ \t]')


def _unescape(value):
    return value.replace('\\n', '\n').replace('\\N', '\n').replace('\\,', ',').replace('\\;', ';').replace('\\\\', '\\')


def _escape(value):
    return (value or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def _to_date(value):
    """DTSTART / DTEND value as a date: `20270301`, `20270301T140000Z`, `20270301T140000`."""
    value = value.strip()
    if len(value) >= 8 and value[:8].isdigit():
        return date(int(value[:4]), int(value[4:6]), int(value[6:8]))
    raise ValueError(f"not an iCalendar date: {value!r}")


def parse(text):
    """[{'uid', 'start', 'end', 'summary', 'status'}] of the VEVENTs of an iCalendar text; `end` is exclusive
    (a missing DTEND means one day). Events without a start are skipped."""
    text = _UNFOLD.sub('', text or '')
    events, current = [], None
    for raw in text.splitlines():
        line = raw.rstrip('\r')
        if line == 'BEGIN:VEVENT':
            current = {}
            continue
        if line == 'END:VEVENT':
            if current is not None and current.get('start'):
                current.setdefault('end', current['start'] + timedelta(days=1))
                if current['end'] <= current['start']:
                    current['end'] = current['start'] + timedelta(days=1)
                current.setdefault('uid', f"{current['start']}-{current['end']}")
                current.setdefault('summary', '')
                current.setdefault('status', 'CONFIRMED')
                events.append(current)
            current = None
            continue
        if current is None or ':' not in line:
            continue
        name, value = line.split(':', 1)
        key = name.split(';', 1)[0].upper()
        try:
            if key == 'DTSTART':
                current['start'] = _to_date(value)
            elif key == 'DTEND':
                current['end'] = _to_date(value)
            elif key == 'UID':
                current['uid'] = _unescape(value.strip())
            elif key == 'SUMMARY':
                current['summary'] = _unescape(value.strip())
            elif key == 'STATUS':
                current['status'] = value.strip().upper()
        except ValueError:
            current['start'] = None
    return events


def _fold(line):
    """Lines longer than 75 octets are folded (RFC 5545 3.1)."""
    data = line.encode('utf-8')
    if len(data) <= 75:
        return line
    parts, chunk = [], b''
    for char in line:
        encoded = char.encode('utf-8')
        if len(chunk) + len(encoded) > (75 if not parts else 74):
            parts.append(chunk.decode('utf-8'))
            chunk = b''
        chunk += encoded
    parts.append(chunk.decode('utf-8'))
    return '\r\n '.join(parts)


def build(events, prodid, name=None, now=None):
    """An iCalendar text of all-day events ({'uid', 'start', 'end', 'summary'}), CRLF lines, folded."""
    stamp = (now or datetime.now(timezone.utc)).strftime('%Y%m%dT%H%M%SZ')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', f'PRODID:{_escape(prodid)}', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
    if name:
        lines.append(f'X-WR-CALNAME:{_escape(name)}')
    for event in events:
        lines += [
            'BEGIN:VEVENT',
            f"UID:{_escape(event['uid'])}",
            f'DTSTAMP:{stamp}',
            f"DTSTART;VALUE=DATE:{event['start'].strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{event['end'].strftime('%Y%m%d')}",
            f"SUMMARY:{_escape(event.get('summary') or 'Not available')}",
            'TRANSP:OPAQUE',
            'END:VEVENT',
        ]
    lines.append('END:VCALENDAR')
    return '\r\n'.join(_fold(line) for line in lines) + '\r\n'


def runs(days):
    """Consecutive dates grouped into [start, end) runs: [d1, d2, d3, d7] → [(d1, d4), (d7, d8)]."""
    result = []
    for day in sorted(set(days)):
        if result and result[-1][1] == day:
            result[-1][1] = day + timedelta(days=1)
        else:
            result.append([day, day + timedelta(days=1)])
    return [tuple(run) for run in result]
