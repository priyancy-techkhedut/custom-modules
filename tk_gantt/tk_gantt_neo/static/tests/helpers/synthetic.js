/**
 * A synthetic project in payload format (schema 1), for the render benchmark and
 * unit tests: groups of ten tasks under a summary, random links within a window
 * of 60 tasks (mostly finish-to-start), Mon-Fri 08-12 / 13-17 working time.
 * Deterministic (seeded) so runs compare.
 */

// keep in sync with TASK_COLUMNS in models/tk_gantt_payload.py
export const TASK_COLUMNS = ["id", "parent", "wbs", "name", "start", "end", "duration", "uom", "hours", "progress",
    "flags", "color", "users", "tf", "ff", "deadline", "calendar", "project", "es", "lf", "constraint",
    "constraint_date", "actual_start", "actual_finish", "version", "level_start", "extra"];
export const LINK_COLUMNS = ["id", "pred", "succ", "type", "lag", "uom", "driving", "mode"];

const TASK_DEFAULTS = {
    parent: false, duration: 0, uom: "day", hours: 0, progress: 0, flags: 0, color: "", users: [], tf: 0, ff: 0,
    deadline: null, calendar: 1, project: 1, es: null, lf: null, constraint: "asap", constraint_date: null,
    actual_start: null, actual_finish: null, version: 1, level_start: null, extra: [],
};

/** A payload task row from named values. */
export function taskRow(values) {
    const row = { ...TASK_DEFAULTS, ...values };
    return TASK_COLUMNS.map((column) => row[column] ?? null);
}

function rng(seed) {
    return () => {
        seed = (seed * 1664525 + 1013904223) % 4294967296;
        return seed / 4294967296;
    };
}

/** Working intervals Mon-Fri 08-12 / 13-17 in the browser's local time. */
export function weekdayIntervals(start, days) {
    const intervals = [];
    const day = new Date(start * 1000);
    day.setHours(0, 0, 0, 0);
    for (let i = 0; i < days; i++) {
        const weekday = day.getDay();
        if (weekday !== 0 && weekday !== 6) {
            for (const [from, to] of [[8, 12], [13, 17]]) {
                const a = new Date(day); a.setHours(from, 0, 0, 0);
                const b = new Date(day); b.setHours(to, 0, 0, 0);
                intervals.push([a.getTime() / 1000, b.getTime() / 1000]);
            }
        }
        day.setDate(day.getDate() + 1);
    }
    return intervals;
}

export function syntheticPayload({ tasks: count = 10000, links: linkCount = 25000, seed = 42,
                                   start = Date.UTC(2026, 9, 5, 8) / 1000 } = {}) {
    const random = rng(seed);
    const DAY = 86400;
    const tasks = [];
    const leaves = [];
    let id = 1;
    let cursor = start;
    const groups = Math.ceil(count / 11);
    for (let g = 0; g < groups && tasks.length < count; g++) {
        const summaryId = id++;
        const summary = { id: summaryId, wbs: `${g + 1}`, name: `Phase ${g + 1}`, flags: 1 };
        tasks.push(summary);
        let groupStart = Infinity;
        let groupEnd = -Infinity;
        for (let c = 0; c < 10 && tasks.length < count; c++) {
            const duration = 1 + Math.floor(random() * 10);
            const s = cursor + Math.floor(random() * 6) * DAY;
            const e = s + duration * 1.4 * DAY;
            const critical = random() < 0.08;
            const milestone = random() < 0.04;
            let flags = (critical ? 4 : 0) | (milestone ? 2 : 0);
            const progress = s < start + 120 * DAY ? Math.floor(random() * 100) : 0;
            if (progress === 100) {
                flags |= 128;
            }
            const taskId = id++;
            const end = milestone ? s : e;
            tasks.push({
                id: taskId, parent: summaryId, wbs: `${g + 1}.${c + 1}`,
                name: `Task ${g + 1}.${c + 1} – ${["Design", "Build", "Review", "Install", "Test"][c % 5]}`,
                start: s, end, duration: milestone ? 0 : duration, hours: milestone ? 0 : duration * 8, progress, flags,
                tf: critical ? 0 : +(random() * 8).toFixed(1), deadline: random() < 0.05 ? end + 2 * DAY : null,
                es: s, lf: end + (critical ? 0 : 3 * DAY),
            });
            leaves.push(taskId);
            groupStart = Math.min(groupStart, s);
            groupEnd = Math.max(groupEnd, end);
        }
        summary.start = groupStart;
        summary.end = groupEnd;
        cursor += 3 * DAY;
    }
    const links = [];
    const seen = new Set();
    let guard = 0;
    while (links.length < linkCount && guard++ < linkCount * 20) {
        const j = 1 + Math.floor(random() * (leaves.length - 1));
        const i = Math.max(0, j - 1 - Math.floor(random() * 60));
        const key = `${leaves[i]}-${leaves[j]}`;
        if (seen.has(key)) {
            continue;
        }
        seen.add(key);
        const draw = random();
        const type = draw < 0.8 ? "fs" : draw < 0.9 ? "ss" : draw < 0.97 ? "ff" : "sf";
        links.push([links.length + 1, leaves[i], leaves[j], type, 0, "day", random() < 0.3, "working"]);
    }
    const last = Math.max(...tasks.map((t) => t.end || 0));
    return {
        schema: 1,
        task_columns: TASK_COLUMNS,
        tasks: tasks.map(taskRow),
        link_columns: LINK_COLUMNS,
        links,
        baseline: [],
        calendars: { 1: { tz: "local", hours_per_day: 8, hours_per_week: 40, lo: start - 30 * DAY, hi: last + 60 * DAY,
                          intervals: weekdayIntervals(start - 30 * DAY, (last - start) / DAY + 90) } },
        users: {},
        meta: { now: start + 60 * DAY, project_start: start, project_finish: last, status_date: start + 59 * DAY, calendar: 1 },
    };
}
