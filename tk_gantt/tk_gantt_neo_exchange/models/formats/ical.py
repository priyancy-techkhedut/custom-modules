# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""iCalendar (RFC 5545): milestones as all-day events, for Outlook, Google and Apple calendars."""
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(slots=True)
class Event:
    uid: str
    day: date
    summary: str
    description: str = ''
    url: str = ''


def _escape(text):
    return (text or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,') \
        .replace('\r\n', '\\n').replace('\n', '\\n')


def _fold(line):
    """At most 75 octets per line, continued on the next after a space (RFC 5545, 3.1)."""
    if len(line.encode('utf-8')) <= 75:
        return line
    parts, current, size = [], [], 0
    for char in line:
        width = len(char.encode('utf-8'))
        if size + width > (75 if not parts else 74):
            parts.append(''.join(current))
            current, size = [], 0
        current.append(char)
        size += width
    parts.append(''.join(current))
    return '\r\n '.join(parts)


def write(name, events, now):
    """The calendar (str) of `events` [Event]; `now`: naive UTC datetime of the export."""
    stamp = now.strftime('%Y%m%dT%H%M%SZ')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//TechKhedut//Gantt Master//EN', 'CALSCALE:GREGORIAN',
             'METHOD:PUBLISH', 'X-WR-CALNAME:%s' % _escape(name)]
    for event in events:
        lines += [
            'BEGIN:VEVENT',
            'UID:%s' % event.uid,
            'DTSTAMP:%s' % stamp,
            'DTSTART;VALUE=DATE:%s' % event.day.strftime('%Y%m%d'),
            'DTEND;VALUE=DATE:%s' % (event.day + timedelta(days=1)).strftime('%Y%m%d'),
            'SUMMARY:%s' % _escape(event.summary),
        ]
        if event.description:
            lines.append('DESCRIPTION:%s' % _escape(event.description))
        if event.url:
            lines.append('URL:%s' % event.url)
        lines += ['TRANSP:TRANSPARENT', 'END:VEVENT']
    lines.append('END:VCALENDAR')
    return '\r\n'.join(_fold(line) for line in lines) + '\r\n'
