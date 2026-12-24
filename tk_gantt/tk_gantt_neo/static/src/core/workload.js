/**
 * Workload in the browser (plan 4.5): capacity and demand of each resource per local day,
 * computed from the store so it follows every edit at once (the preview moves a task, its
 * hours move with it). The same definitions as the server (tk_gantt_resources.py):
 *
 *   capacity(r, d) = working time of r's calendar on day d, minus its time off (gaps);
 *   demand(r, d)   = SUM units % x working time of the task's calendar on day d, inside
 *                    the task's dates, plus its work in other projects.
 *
 * Seconds per day are kept in typed arrays, recomputed when the plan or the staffing
 * changes; weeks and months are sums of days.
 */
import { bisectRight, CalendarIntervals, ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { addUnit, DAY, floorTo, localDays } from "@tk_gantt_neo/utils/time_scale";

const HOUR = 3600;
const MARGIN = 45 * DAY;

/** intervals - holes, both sorted and merged. */
export function minus(intervals, holes) {
    const out = [];
    let j = 0;
    for (const [start, end] of intervals) {
        let cursor = start;
        while (j < holes.length && holes[j][1] <= cursor) {
            j++;
        }
        for (let k = j; k < holes.length && holes[k][0] < end; k++) {
            if (holes[k][0] > cursor) {
                out.push([cursor, holes[k][0]]);
            }
            cursor = Math.max(cursor, holes[k][1]);
        }
        if (cursor < end) {
            out.push([cursor, end]);
        }
    }
    return out;
}

export class Workload {
    /**
     * @param {import("@tk_gantt_neo/core/gantt_store").GanttStore} store
     * @param {object} calendars {calendar(key) -> CalendarIntervals | null (no fallback), taskCalendar(task)}
     */
    constructor(store, { calendar, taskCalendar }) {
        this.store = store;
        this.calendar = calendar;
        this.taskCalendar = taskCalendar;
        this.range = null;
        this.days = [];
        this.dayStarts = [];
        this.capacityCache = new Map();
        this.demandCache = new Map();
        this.demandKey = null;
        this.resourceCalendars = new Map();
        this.loadKey = null;
    }

    /** Days around [lo, hi] (with a margin, so scrolling does not recompute). */
    cover(lo, hi) {
        const loadKey = `${this.store.loadId}/${this.store.resourcesVersion}`;
        if (this.loadKey !== loadKey) {
            // a new payload or new resources: other calendars and time off
            this.loadKey = loadKey;
            this.resourceCalendars.clear();
            this.capacityCache.clear();
            this.demandKey = null;
        }
        if (this.range && lo >= this.range[0] && hi <= this.range[1]) {
            return;
        }
        this.range = [lo - MARGIN, hi + MARGIN];
        this.days = localDays(this.range[0], this.range[1]);
        this.dayStarts = this.days.map((day) => day.ts);
        this.capacityCache.clear();
        this.demandKey = null;
    }

    dayIndex(moment) {
        return bisectRight(this.dayStarts, moment) - 1;
    }

    /** People first, then equipment, by name: the resources staffed on this plan. */
    rows() {
        const store = this.store;
        return [...store.resources.values()]
            .filter((resource) => store.assignmentsByResource.get(resource.id)?.length)
            .sort((a, b) => (a.type === "user" ? 0 : 1) - (b.type === "user" ? 0 : 1) || a.name.localeCompare(b.name));
    }

    /** The resource's own working time: its calendar minus its time off (or sent whole). Null: no limit. */
    resourceCalendar(resourceId) {
        if (!this.resourceCalendars.has(resourceId)) {
            const resource = this.store.resources.get(resourceId);
            const entry = this.store.calendars[resource?.calendar];
            const times = this.store.resourceTimes[resourceId] || {};
            let calendar = null;
            if (resource?.calendar && entry) {
                const options = { hoursPerWeek: entry.hours_per_week, lo: entry.lo, hi: entry.hi };
                if (times.intervals) {
                    calendar = new CalendarIntervals(times.intervals, entry.hours_per_day, options);
                } else if (times.gaps?.length) {
                    calendar = new CalendarIntervals(minus(entry.intervals, times.gaps), entry.hours_per_day, options);
                } else {
                    calendar = this.calendar(resource.calendar);
                }
            }
            this.resourceCalendars.set(resourceId, calendar);
        }
        return this.resourceCalendars.get(resourceId);
    }

    /** Working seconds per day (NaN: no calendar, no limit). */
    capacity(resourceId) {
        let series = this.capacityCache.get(resourceId);
        if (!series) {
            const calendar = this.resourceCalendar(resourceId);
            series = new Float64Array(this.days.length);
            for (let i = 0; i < this.days.length; i++) {
                series[i] = calendar ? calendar.workingBetween(this.days[i].ts, this.days[i].end) : NaN;
            }
            this.capacityCache.set(resourceId, series);
        }
        return series;
    }

    /** {total, other}: seconds of work per day (this plan plus other projects; other projects alone). */
    demand(resourceId) {
        const key = `${this.store.revision}/${this.store.staffing}`;
        if (this.demandKey !== key) {
            this.demandKey = key;
            this.demandCache.clear();
        }
        let series = this.demandCache.get(resourceId);
        if (!series) {
            const total = new Float64Array(this.days.length);
            const other = new Float64Array(this.days.length);
            for (const assignment of this.store.assignmentsByResource.get(resourceId) || []) {
                const task = this.store.byId.get(assignment.task);
                if (task?.start && task.end && task.end > task.start) {
                    this.spread(total, task.start, task.end, assignment.units, this.taskCalendar(task));
                }
            }
            for (const [start, end, units, calendarKey] of this.store.otherLoad[resourceId] || []) {
                // a task without a calendar works around the clock (as on the server)
                const calendar = (calendarKey && this.calendar(calendarKey)) || ELAPSED;
                this.spread(other, start, end, units, calendar);
            }
            for (let i = 0; i < total.length; i++) {
                total[i] += other[i];
            }
            series = { total, other };
            this.demandCache.set(resourceId, series);
        }
        return series;
    }

    spread(series, start, end, units, calendar) {
        for (let i = Math.max(0, this.dayIndex(start)); i < this.days.length && this.days[i].ts < end; i++) {
            const from = Math.max(start, this.days[i].ts);
            const to = Math.min(end, this.days[i].end);
            if (to > from) {
                series[i] += calendar.workingBetween(from, to) * units / 100;
            }
        }
    }

    /** Hours of each of the resource's tasks over days [from, to). */
    tasksOn(resourceId, from, to) {
        const lo = this.days[from]?.ts;
        const hi = this.days[to - 1]?.end;
        const tasks = [];
        for (const assignment of this.store.assignmentsByResource.get(resourceId) || []) {
            const task = this.store.byId.get(assignment.task);
            if (!task?.start || !task.end || task.end <= lo || task.start >= hi) {
                continue;
            }
            const seconds = this.taskCalendar(task).workingBetween(Math.max(task.start, lo), Math.min(task.end, hi))
                * assignment.units / 100;
            if (seconds > 0) {
                tasks.push({ task, units: assignment.units, hours: seconds / HOUR });
            }
        }
        return tasks.sort((a, b) => b.hours - a.hours);
    }

    /** Sums over days [from, to): {capacity, demand, other} in hours (capacity null: no limit). */
    sum(resourceId, from, to) {
        const capacity = this.capacity(resourceId);
        const { total, other } = this.demand(resourceId);
        let cap = 0;
        let need = 0;
        let elsewhere = 0;
        let limited = true;
        for (let i = Math.max(0, from); i < Math.min(to, this.days.length); i++) {
            if (Number.isNaN(capacity[i])) {
                limited = false;
            } else {
                cap += capacity[i];
            }
            need += total[i];
            elsewhere += other[i];
        }
        return { capacity: limited ? cap / HOUR : null, demand: need / HOUR, other: elsewhere / HOUR };
    }

    /** Over-allocated hours over days [from, to): the sum of each day's excess. */
    over(resourceId, from, to) {
        const capacity = this.capacity(resourceId);
        const { total } = this.demand(resourceId);
        let excess = 0;
        for (let i = Math.max(0, from); i < Math.min(to, this.days.length); i++) {
            if (!Number.isNaN(capacity[i]) && total[i] > capacity[i] + 60) {
                excess += total[i] - capacity[i];
            }
        }
        return excess / HOUR;
    }

    /** Periods to draw between two moments: days, ISO weeks or months, as day index ranges. */
    buckets(unit, start, end) {
        const out = [];
        let moment = floorTo(unit, 1, new Date(start * 1000));
        for (let guard = 0; moment.getTime() / 1000 < end && guard < 5000; guard++) {
            const next = addUnit(unit, 1, moment);
            const ts = Math.round(moment.getTime() / 1000);
            const until = Math.round(next.getTime() / 1000);
            const from = Math.max(0, this.dayIndex(ts));
            const to = Math.max(from, this.dayIndex(until - 1) + 1);
            if (from < this.days.length) {
                out.push({ start: ts, end: until, from, to });
            }
            moment = next;
        }
        return out;
    }
}
