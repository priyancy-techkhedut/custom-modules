import { describe, expect, test } from "@odoo/hoot";

import { CalendarIntervals, ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { CycleError, pyRound, schedule } from "@tk_gantt_neo/engine/cpm";
import { CPM_FIXTURES } from "@tk_gantt_neo/../tests/helpers/cpm_fixtures";

describe.current.tags("tk_gantt_neo");

const DAY = 86400;
const HOUR = 3600;

/** Engine input of a generated fixture (see models/engine/fixtures.py, export_js). */
function fixtureInput(fixture) {
    const input = fixture.input;
    const calendars = {};
    for (const [key, spec] of Object.entries(input.calendars)) {
        calendars[key] = spec.elapsed ? ELAPSED : new CalendarIntervals(spec.intervals, spec.hours_per_day, {
            hoursPerWeek: spec.hours_per_week, lo: spec.lo, hi: spec.hi, key,
        });
    }
    return { ...input, tasks: new Map(input.tasks.map((task) => [task.id, task])), calendars };
}

/** Mismatches against the known answers, as readable strings (empty = parity with the server engine). */
function check(fixture) {
    const data = fixtureInput(fixture);
    let result;
    try {
        result = schedule(data);
    } catch (error) {
        if (!(error instanceof CycleError)) {
            throw error;
        }
        if (fixture.error !== "cycle") {
            return [`unexpected loop ${error.path}`];
        }
        const loop = error.path;
        const problems = [];
        if (loop[0] !== loop[loop.length - 1] || JSON.stringify([...new Set(loop)].sort()) !== JSON.stringify(fixture.cycle)) {
            problems.push(`loop path ${loop}`);
        }
        const pairs = new Set(data.links.map((link) => `${link.predecessor}>${link.successor}`));
        for (let i = 0; i < loop.length - 1; i++) {
            if (!pairs.has(`${loop[i]}>${loop[i + 1]}`)) {
                problems.push(`loop path does not follow links: ${loop}`);
            }
        }
        return problems;
    }
    if (fixture.error) {
        return [`expected a ${fixture.error} error`];
    }
    const problems = [];
    for (const [id, expected] of Object.entries(fixture.expect)) {
        const task = result.tasks.get(Number(id));
        if (!task) {
            problems.push(`${id}: no result`);
            continue;
        }
        const calendar = data.calendars[data.tasks.get(Number(id)).calendar] || ELAPSED;
        const days = (seconds) => Math.round(seconds / (calendar.hoursPerDay * HOUR) * 1e6) / 1e6;
        const got = {
            es: task.earlyStart, ef: task.earlyFinish, ls: task.lateStart, lf: task.lateFinish,
            tf: days(task.totalFloat), ff: days(task.freeFloat), crit: task.critical,
        };
        for (const [key, value] of Object.entries(expected)) {
            if (got[key] !== value) {
                problems.push(`${id}.${key}: expected ${value}, got ${got[key]}`);
            }
        }
    }
    if (fixture.driving) {
        const links = new Map(data.links.map((link) => [link.id, [link.predecessor, link.successor]]));
        const driving = [...result.driving].map((id) => links.get(id)).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        const wanted = [...fixture.driving].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        if (JSON.stringify(driving) !== JSON.stringify(wanted)) {
            problems.push(`driving: expected ${JSON.stringify(wanted)}, got ${JSON.stringify(driving)}`);
        }
    }
    if (fixture.projectFinish !== undefined && result.projectFinish !== fixture.projectFinish) {
        problems.push(`project finish: expected ${fixture.projectFinish}, got ${result.projectFinish}`);
    }
    return problems;
}

describe("browser scheduler", () => {
    test("the fixture corpus gives the server's answers (plan 6.1: one corpus, two engines)", () => {
        expect(CPM_FIXTURES.length).toBeGreaterThan(40);
        const failures = CPM_FIXTURES.map((fixture) => [fixture.name, check(fixture)])
            .filter(([, problems]) => problems.length);
        expect(failures).toEqual([]);
    });

    test("Python rounding: halves go to the even neighbour", () => {
        expect([0.5, 1.5, 2.5, -0.5, -1.5, -2.5, 2.4, 2.6].map(pyRound)).toEqual([0, 2, 2, 0, -2, -2, 2, 3]);
    });

    test("past the known weeks the calendar repeats them", () => {
        const monday = Date.parse("2026-10-05T00:00:00Z") / 1000;
        const intervals = [];
        for (let day = 0; day < 28; day++) {
            if (day % 7 < 5) {
                intervals.push([monday + day * DAY + 8 * HOUR, monday + day * DAY + 17 * HOUR]);
            }
        }
        const calendar = new CalendarIntervals(intervals, 9, { lo: monday, hi: monday + 28 * DAY });
        // 10 weeks of work from the first Monday: 50 working days later, a Friday 17:00
        const finish = calendar.addWorking(monday + 8 * HOUR, 50 * 9 * HOUR);
        expect(new Date(finish * 1000).toISOString()).toBe("2026-12-11T17:00:00.000Z");
        expect(calendar.workingBetween(monday + 8 * HOUR, finish)).toBe(50 * 9 * HOUR);
        // and before them
        const start = calendar.subWorking(monday + 8 * HOUR, 5 * 9 * HOUR);
        expect(new Date(start * 1000).toISOString()).toBe("2026-09-28T08:00:00.000Z");
        expect(calendar.snapForward(monday + 40 * DAY)).toBe(monday + 42 * DAY + 8 * HOUR);  // Sat -> Mon
    });
});
