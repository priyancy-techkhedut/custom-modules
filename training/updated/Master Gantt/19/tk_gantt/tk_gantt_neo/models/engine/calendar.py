# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Working-time arithmetic. Plain Python: no Odoo import.

Every moment is an integer: seconds since the epoch, UTC. A calendar is a
sorted list of merged working intervals [start, end) plus a prefix sum of
working seconds, so every question is a bisect: O(log n).

Two conventions matter (they are the ones MS Project uses):
* a *finish* lands at the end of work: 8 h from Mon 08:00 finishes Mon 17:00,
  not Tue 08:00 ("end semantics");
* a *start* lands at the beginning of work: 8 h before Tue 17:00 starts
  Tue 08:00, not Mon 17:00 ("start semantics").
"""
from bisect import bisect_left, bisect_right
from datetime import date, datetime, time, timedelta

DAY = 86400
HOUR = 3600
# how far the horizon grows when a question falls outside it
EXTEND_STEP = 183 * DAY
# a calendar with no working time in this many extensions is refused
MAX_EMPTY_EXTENSIONS = 8


class CalendarError(ValueError):
    pass


class CalendarIndex:
    """Precomputed working intervals of one calendar (optionally one resource).

    `loader(lo, hi)` returns the (start, end) working intervals between two
    moments; it is called again, lazily, when a question falls outside the
    loaded horizon. In Odoo it wraps resource.calendar._work_intervals_batch
    (see service.py), so attendances, global leaves and time off are Odoo's own.
    """

    __slots__ = ('key', 'hours_per_day', 'hours_per_week', '_loader', '_lo', '_hi',
                 '_starts', '_ends', '_cumsum')

    def __init__(self, loader, lo, hi, hours_per_day=8.0, hours_per_week=40.0, key=None):
        self.key = key
        self.hours_per_day = hours_per_day or 8.0
        self.hours_per_week = hours_per_week or self.hours_per_day * 5
        self._loader = loader
        self._lo, self._hi = int(lo), int(hi)
        self._starts, self._ends, self._cumsum = [], [], [0]
        self._merge(loader(self._lo, self._hi))

    # ------------------------------------------------------------------
    # horizon
    # ------------------------------------------------------------------

    def _merge(self, intervals):
        pairs = sorted(list(zip(self._starts, self._ends)) + [(int(s), int(e)) for s, e in intervals if e > s])
        starts, ends = [], []
        for start, end in pairs:
            if starts and start <= ends[-1]:
                if end > ends[-1]:
                    ends[-1] = end
            else:
                starts.append(start)
                ends.append(end)
        cumsum = [0]
        for start, end in zip(starts, ends):
            cumsum.append(cumsum[-1] + end - start)
        self._starts, self._ends, self._cumsum = starts, ends, cumsum

    def _extend_forward(self):
        count = len(self._starts)
        for _attempt in range(MAX_EMPTY_EXTENSIONS):
            new_hi = self._hi + EXTEND_STEP
            self._merge(self._loader(self._hi, new_hi))
            self._hi = new_hi
            if len(self._starts) > count:
                return
        raise CalendarError("The working calendar has no working time after %s." % self._fmt(self._hi))

    def _extend_backward(self):
        count = len(self._starts)
        for _attempt in range(MAX_EMPTY_EXTENSIONS):
            new_lo = self._lo - EXTEND_STEP
            self._merge(self._loader(new_lo, self._lo))
            self._lo = new_lo
            if len(self._starts) > count:
                return
        raise CalendarError("The working calendar has no working time before %s." % self._fmt(self._lo))

    def _cover(self, moment):
        while moment > self._hi:
            self._extend_forward()
        while moment < self._lo:
            self._extend_backward()

    @staticmethod
    def _fmt(moment):
        return to_datetime(moment).isoformat(sep=' ')

    # ------------------------------------------------------------------
    # questions
    # ------------------------------------------------------------------

    def _working_at(self, moment):
        """Working seconds from the loaded horizon start to moment (moment must be covered)."""
        i = bisect_right(self._starts, moment) - 1
        if i < 0:
            return 0
        end = self._ends[i]
        return self._cumsum[i] + (moment if moment < end else end) - self._starts[i]

    def is_working(self, moment):
        self._cover(moment)
        i = bisect_right(self._starts, moment) - 1
        return i >= 0 and moment < self._ends[i]

    def is_interval_end(self, moment):
        self._cover(moment)
        i = bisect_left(self._ends, moment)
        return i < len(self._ends) and self._ends[i] == moment

    def snap_forward(self, moment):
        """moment if it is working time, else the start of the next working interval."""
        while True:
            self._cover(moment)
            i = bisect_right(self._starts, moment) - 1
            if i >= 0 and moment < self._ends[i]:
                return moment
            if i + 1 < len(self._starts):
                return self._starts[i + 1]
            self._extend_forward()

    def snap_backward(self, moment):
        """moment if it is inside or at the end of working time, else the end of the previous interval."""
        while True:
            self._cover(moment)
            i = bisect_left(self._ends, moment)  # first interval ending at or after moment
            if i < len(self._ends) and self._starts[i] < moment:
                return moment
            if i > 0:
                return self._ends[i - 1]
            self._extend_backward()

    def snap_instant(self, moment):
        """For milestones: keep the instant when it touches working time, else move forward."""
        if self.is_working(moment) or self.is_interval_end(moment):
            return moment
        return self.snap_forward(moment)

    def working_between(self, start, end):
        """Signed working seconds from start to end."""
        if not self._lo <= start <= self._hi:
            self._cover(start)
        if not self._lo <= end <= self._hi:
            self._cover(end)
        return self._working_at(end) - self._working_at(start)

    def add_working(self, moment, seconds):
        """The moment after `seconds` of work from moment (end semantics)."""
        if seconds <= 0:
            return moment if seconds == 0 else self.sub_working(moment, -seconds)
        self._cover(moment)
        target = self._working_at(moment) + seconds
        while target > self._cumsum[-1]:
            self._extend_forward()  # never moves the horizon start: target stays valid
        k = bisect_left(self._cumsum, target)
        return self._starts[k - 1] + target - self._cumsum[k - 1]

    def sub_working(self, moment, seconds):
        """The moment `seconds` of work before moment (start semantics)."""
        if seconds <= 0:
            return moment if seconds == 0 else self.add_working(moment, -seconds)
        while True:
            self._cover(moment)
            target = self._working_at(moment) - seconds
            if target < 0:
                self._extend_backward()  # moves the horizon start: recompute the target
                continue
            j = bisect_right(self._cumsum, target) - 1
            if j < len(self._starts):
                return self._starts[j] + target - self._cumsum[j]
            self._extend_forward()  # exactly at the last loaded end: need the next start

    def shift(self, moment, seconds):
        """Apply a lag: positive = later (end semantics), negative = earlier (start semantics)."""
        if seconds > 0:
            return self.add_working(moment, seconds)
        if seconds < 0:
            return self.sub_working(moment, -seconds)
        return moment

    def intervals_between(self, lo, hi):
        """Merged working intervals [[start, end], ...] clipped to [lo, hi] (for the browser)."""
        self._cover(lo)
        self._cover(hi)
        return [[max(start, lo), min(end, hi)] for start, end in zip(self._starts, self._ends)
                if end > lo and start < hi]

    # ------------------------------------------------------------------
    # builders
    # ------------------------------------------------------------------

    @classmethod
    def from_weekly(cls, days, hours, tz='UTC', holidays=(), lo=None, hi=None, key=None):
        """A calendar from a weekly pattern, for tests and fixtures.

        days: weekdays (0 = Monday); hours: [(from, to), ...] in local hours;
        holidays: 'YYYY-MM-DD' local days off. Uses zoneinfo, so DST is real.
        """
        from zoneinfo import ZoneInfo
        zone = ZoneInfo(tz)
        day_off = set(holidays)

        def loader(start, end):
            day = datetime.fromtimestamp(start, zone).date() - timedelta(days=1)
            last = datetime.fromtimestamp(end, zone).date() + timedelta(days=1)
            intervals = []
            while day <= last:
                if day.weekday() in days and day.isoformat() not in day_off:
                    for hour_from, hour_to in hours:
                        interval_start = _local_ts(day, hour_from, zone)
                        interval_end = _local_ts(day, hour_to, zone)
                        clipped = (max(interval_start, start), min(interval_end, end))
                        if clipped[1] > clipped[0]:
                            intervals.append(clipped)
                day += timedelta(days=1)
            return intervals

        week_hours = sum(to - frm for frm, to in hours) * len(days)
        hours_per_day = week_hours / len(days) if days else 8.0
        lo = lo if lo is not None else int(datetime(2026, 1, 1, tzinfo=zone).timestamp())
        hi = hi if hi is not None else lo + 400 * DAY
        return cls(loader, lo, hi, hours_per_day=hours_per_day, hours_per_week=week_hours, key=key)


def _local_ts(day, hour, zone):
    """Local wall-clock time -> epoch; the UTC offset of that wall time is used (DST)."""
    extra_days, hour = divmod(hour, 24)
    whole = int(hour)
    minutes = int(round((hour - whole) * 60))
    moment = datetime.combine(day + timedelta(days=int(extra_days)), time(whole, minutes), tzinfo=zone)
    return int(moment.timestamp())


class LocalDays:
    """Day boundaries (epoch seconds) in a time zone: workload and levelling count per local day."""

    def __init__(self, tz='UTC'):
        from zoneinfo import ZoneInfo
        self.zone = ZoneInfo(tz or 'UTC')
        self._cache = {}

    def bounds(self, moment):
        """(start, end) of the local day holding this moment."""
        day = datetime.fromtimestamp(moment, self.zone).date()
        found = self._cache.get(day)
        if found is None:
            start = int(datetime.combine(day, time(0, 0), tzinfo=self.zone).timestamp())
            end = int(datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=self.zone).timestamp())
            found = self._cache[day] = (start, end)
        return found

    def between(self, start, end):
        """[(day start, day end), ...] of the local days overlapping [start, end)."""
        days = []
        moment = start
        while moment < end:
            day = self.bounds(moment)
            days.append(day)
            moment = day[1]
        return days

    def date(self, moment):
        return datetime.fromtimestamp(moment, self.zone).date()


class ElapsedCalendar:
    """Every second is working time (24 h, 7 days): elapsed lags and tasks with no calendar."""

    key = None
    hours_per_day = 24.0
    hours_per_week = 168.0

    def is_working(self, moment):
        return True

    def is_interval_end(self, moment):
        return False

    def snap_forward(self, moment):
        return moment

    def snap_backward(self, moment):
        return moment

    def snap_instant(self, moment):
        return moment

    def working_between(self, start, end):
        return end - start

    def add_working(self, moment, seconds):
        return moment + seconds

    def sub_working(self, moment, seconds):
        return moment - seconds

    def shift(self, moment, seconds):
        return moment + seconds


def epoch(value):
    """datetime (naive = UTC) or date -> epoch seconds."""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return int((value - datetime(1970, 1, 1)).total_seconds())
        return int(value.timestamp())
    if isinstance(value, date):
        return int((datetime.combine(value, time(0, 0)) - datetime(1970, 1, 1)).total_seconds())
    return value


def to_datetime(moment):
    """epoch seconds -> naive UTC datetime (the Odoo convention)."""
    return datetime(1970, 1, 1) + timedelta(seconds=moment)
