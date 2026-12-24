/**
 * Working-time arithmetic in the browser: the mirror of CalendarIndex
 * (models/engine/calendar.py), built from the working intervals the payload
 * sends. Same conventions as the server (they are MS Project's):
 *  - a finish lands at the end of work (8 h from Mon 08:00 is Mon 17:00);
 *  - a start lands at the beginning of work (8 h before Tue 17:00 is Tue 08:00).
 *
 * The payload covers the plan plus wide margins ([lo, hi]). Past them the
 * last (or first) four weeks are repeated: good enough for a preview, and the
 * server's answer corrects it.
 *
 * Moments are integers, epoch seconds (UTC).
 */

const WEEK = 7 * 86400;
const REPEAT = 4 * WEEK;
const MAX_EMPTY_EXTENSIONS = 8;

/** First index i with a[i] > x. */
export function bisectRight(a, x) {
    let lo = 0;
    let hi = a.length;
    while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (x < a[mid]) {
            hi = mid;
        } else {
            lo = mid + 1;
        }
    }
    return lo;
}

/** First index i with a[i] >= x. */
export function bisectLeft(a, x) {
    let lo = 0;
    let hi = a.length;
    while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (a[mid] < x) {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    return lo;
}

export class CalendarError extends Error {}

export class CalendarIntervals {
    /**
     * @param {number[][]} intervals sorted, merged [start, end) epoch pairs
     * @param {number} hoursPerDay
     * @param {object} [options] {hoursPerWeek, lo, hi, key}: lo/hi = the range the intervals cover
     */
    constructor(intervals = [], hoursPerDay = 8, { hoursPerWeek = null, lo = null, hi = null, key = null } = {}) {
        this.key = key;
        this.hoursPerDay = hoursPerDay || 8;
        this.hoursPerWeek = hoursPerWeek || this.hoursPerDay * 5;
        const first = intervals.length ? intervals[0][0] : 0;
        const last = intervals.length ? intervals[intervals.length - 1][1] : 0;
        this.lo = lo ?? first;
        this.hi = hi ?? last;
        this.setIntervals(intervals.map((interval) => [interval[0], interval[1]]));
    }

    setIntervals(pairs) {
        this.starts = pairs.map((pair) => pair[0]);
        this.ends = pairs.map((pair) => pair[1]);
        this.cumsum = [0];
        for (let i = 0; i < this.starts.length; i++) {
            this.cumsum.push(this.cumsum[i] + this.ends[i] - this.starts[i]);
        }
    }

    get pairs() {
        return this.starts.map((start, i) => [start, this.ends[i]]);
    }

    // ------------------------------------------------------------------
    // horizon: repeat the known weeks
    // ------------------------------------------------------------------

    extendForward() {
        const count = this.starts.length;
        for (let attempt = 0; attempt < MAX_EMPTY_EXTENSIONS; attempt++) {
            const from = this.hi - REPEAT;
            const repeated = this.pairs.filter(([start, end]) => end > from && start < this.hi)
                .map(([start, end]) => [Math.max(start, from) + REPEAT, end + REPEAT]);
            this.merge(repeated);
            this.hi += REPEAT;
            if (this.starts.length > count) {
                return;
            }
        }
        throw new CalendarError("The working calendar has no working time after the known weeks.");
    }

    extendBackward() {
        const count = this.starts.length;
        for (let attempt = 0; attempt < MAX_EMPTY_EXTENSIONS; attempt++) {
            const to = this.lo + REPEAT;
            const repeated = this.pairs.filter(([start, end]) => start < to && end > this.lo)
                .map(([start, end]) => [start - REPEAT, Math.min(end, to) - REPEAT]);
            this.merge(repeated);
            this.lo -= REPEAT;
            if (this.starts.length > count) {
                return;
            }
        }
        throw new CalendarError("The working calendar has no working time before the known weeks.");
    }

    merge(intervals) {
        const pairs = [...this.pairs, ...intervals.filter(([start, end]) => end > start)]
            .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        const merged = [];
        for (const [start, end] of pairs) {
            const previous = merged[merged.length - 1];
            if (previous && start <= previous[1]) {
                previous[1] = Math.max(previous[1], end);
            } else {
                merged.push([start, end]);
            }
        }
        this.setIntervals(merged);
    }

    cover(moment) {
        while (moment > this.hi) {
            this.extendForward();
        }
        while (moment < this.lo) {
            this.extendBackward();
        }
    }

    // ------------------------------------------------------------------
    // questions (same names and results as calendar.py)
    // ------------------------------------------------------------------

    /** Working seconds from the first known interval to a moment (the moment must be covered). */
    workingAt(moment) {
        const i = bisectRight(this.starts, moment) - 1;
        if (i < 0) {
            return 0;
        }
        const end = this.ends[i];
        return this.cumsum[i] + (moment < end ? moment : end) - this.starts[i];
    }

    isWorking(moment) {
        this.cover(moment);
        const i = bisectRight(this.starts, moment) - 1;
        return i >= 0 && moment < this.ends[i];
    }

    isIntervalEnd(moment) {
        this.cover(moment);
        const i = bisectLeft(this.ends, moment);
        return i < this.ends.length && this.ends[i] === moment;
    }

    /** moment if it is working time, else the start of the next working interval. */
    snapForward(moment) {
        for (;;) {
            this.cover(moment);
            const i = bisectRight(this.starts, moment) - 1;
            if (i >= 0 && moment < this.ends[i]) {
                return moment;
            }
            if (i + 1 < this.starts.length) {
                return this.starts[i + 1];
            }
            this.extendForward();
        }
    }

    /** moment if it is inside or at the end of working time, else the end of the previous interval. */
    snapBackward(moment) {
        for (;;) {
            this.cover(moment);
            const i = bisectLeft(this.ends, moment);
            if (i < this.ends.length && this.starts[i] < moment) {
                return moment;
            }
            if (i > 0) {
                return this.ends[i - 1];
            }
            this.extendBackward();
        }
    }

    /** For milestones: keep the instant when it touches working time, else move forward. */
    snapInstant(moment) {
        if (this.isWorking(moment) || this.isIntervalEnd(moment)) {
            return moment;
        }
        return this.snapForward(moment);
    }

    /** Signed working seconds from start to end. */
    workingBetween(start, end) {
        if (!(this.lo <= start && start <= this.hi)) {
            this.cover(start);
        }
        if (!(this.lo <= end && end <= this.hi)) {
            this.cover(end);
        }
        return this.workingAt(end) - this.workingAt(start);
    }

    /** Signed working days from a to b. */
    workingDays(a, b) {
        return this.workingBetween(a, b) / 3600 / this.hoursPerDay;
    }

    /** The moment after `seconds` of work from moment (end semantics). */
    addWorking(moment, seconds) {
        if (seconds <= 0) {
            return seconds === 0 ? moment : this.subWorking(moment, -seconds);
        }
        this.cover(moment);
        const target = this.workingAt(moment) + seconds;
        while (target > this.cumsum[this.cumsum.length - 1]) {
            this.extendForward();  // never moves the first interval: target stays valid
        }
        const k = bisectLeft(this.cumsum, target);
        return this.starts[k - 1] + target - this.cumsum[k - 1];
    }

    /** The moment `seconds` of work before moment (start semantics). */
    subWorking(moment, seconds) {
        if (seconds <= 0) {
            return seconds === 0 ? moment : this.addWorking(moment, -seconds);
        }
        for (;;) {
            this.cover(moment);
            const target = this.workingAt(moment) - seconds;
            if (target < 0) {
                this.extendBackward();  // moves the first interval: compute the target again
                continue;
            }
            const j = bisectRight(this.cumsum, target) - 1;
            if (j < this.starts.length) {
                return this.starts[j] + target - this.cumsum[j];
            }
            this.extendForward();  // exactly at the last known end: the next start is needed
        }
    }

    /** Apply a lag: positive = later (end semantics), negative = earlier (start semantics). */
    shift(moment, seconds) {
        if (seconds > 0) {
            return this.addWorking(moment, seconds);
        }
        if (seconds < 0) {
            return this.subWorking(moment, -seconds);
        }
        return moment;
    }
}

/** Every second is working time (24 h, 7 days): elapsed lags and tasks with no calendar. */
export class ElapsedCalendar {
    constructor() {
        this.key = null;
        this.hoursPerDay = 24;
        this.hoursPerWeek = 168;
    }

    isWorking() {
        return true;
    }

    isIntervalEnd() {
        return false;
    }

    snapForward(moment) {
        return moment;
    }

    snapBackward(moment) {
        return moment;
    }

    snapInstant(moment) {
        return moment;
    }

    workingBetween(start, end) {
        return end - start;
    }

    workingDays(a, b) {
        return (b - a) / 86400;
    }

    addWorking(moment, seconds) {
        return moment + seconds;
    }

    subWorking(moment, seconds) {
        return moment - seconds;
    }

    shift(moment, seconds) {
        return moment + seconds;
    }
}

export const ELAPSED = new ElapsedCalendar();

/** A calendar from a payload entry ({hours_per_day, hours_per_week, lo, hi, intervals}). */
export function calendarFromPayload(entry, key = null) {
    if (!entry) {
        return null;
    }
    return new CalendarIntervals(entry.intervals || [], entry.hours_per_day, {
        hoursPerWeek: entry.hours_per_week, lo: entry.lo, hi: entry.hi, key,
    });
}
