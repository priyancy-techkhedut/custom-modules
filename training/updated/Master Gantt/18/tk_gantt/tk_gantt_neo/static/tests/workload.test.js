import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { mockTimeZone } from "@odoo/hoot-mock";

import { AssignResource, RemoveAssignment, UpdateAssignment } from "@tk_gantt_neo/core/commands";
import { FLAGS, GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { minus, Workload } from "@tk_gantt_neo/core/workload";
import { calendarFromPayload, ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { loadOf, workloadUnit } from "@tk_gantt_neo/render/workload_builder";
import { LINK_COLUMNS, TASK_COLUMNS, taskRow, weekdayIntervals } from "@tk_gantt_neo/../tests/helpers/synthetic";

describe.current.tags("tk_gantt_neo");

const DAY = 86400;
const HOUR = 3600;
const MONDAY = Date.parse("2026-10-05T00:00:00Z") / 1000;
const at = (day, hour) => MONDAY + day * DAY + hour * HOUR;

/**
 * Two people (Ana works the calendar, Ben is away on Wednesday afternoon), a crane without a
 * calendar; A (Mon-Tue) Ana 100 %, B (Tue-Wed) Ana 50 % + Ben, C (Wed) the crane; Ana also has
 * 4 h of other work on Monday.
 */
function setup() {
    const calendar = { hours_per_day: 8, hours_per_week: 40, lo: MONDAY - 10 * DAY, hi: MONDAY + 60 * DAY,
                       intervals: weekdayIntervals(MONDAY - 10 * DAY, 70) };
    const store = new GanttStore().load({
        schema: 1,
        task_columns: TASK_COLUMNS,
        tasks: [
            taskRow({ id: 1, name: "A", duration: 2, hours: 16, start: at(0, 8), end: at(1, 17) }),
            taskRow({ id: 2, name: "B", duration: 2, hours: 16, start: at(1, 8), end: at(2, 17), flags: FLAGS.EFFORT }),
            taskRow({ id: 3, name: "C", duration: 1, hours: 8, start: at(2, 8), end: at(2, 17) }),
        ],
        link_columns: LINK_COLUMNS,
        links: [],
        calendars: { 1: calendar },
        resource_columns: ["id", "name", "type", "user", "calendar"],
        resources: [[10, "Ana", "user", 5, 1], [11, "Ben", "user", 6, 1], [12, "Crane", "material", false, false]],
        assignment_columns: ["id", "task", "resource", "units"],
        assignments: [[100, 1, 10, 100], [101, 2, 10, 50], [102, 2, 11, 100], [103, 3, 12, 100]],
        resource_times: { 11: { gaps: [[at(2, 13), at(2, 17)]] } },
        other_load: { 10: [[at(0, 8), at(0, 17), 50, 1]] },
        meta: { calendar: 1, now: at(0, 9), hours_per_day: 8 },
    });
    const cache = new Map();
    const calendarOf = (key) => {
        if (!cache.has(key)) {
            cache.set(key, calendarFromPayload(store.calendars[key], key));
        }
        return cache.get(key);
    };
    const workload = new Workload(store, {
        calendar: (key) => (key ? calendarOf(key) : null),
        taskCalendar: (task) => calendarOf(task.calendar) || ELAPSED,
    });
    workload.cover(MONDAY, MONDAY + 7 * DAY);
    const day = (n) => workload.dayIndex(at(n, 12));
    const ctx = { store, perUnit: (task, uom) => (uom === "hour" ? 1 : 8), resolveAssignment: (id) => id };
    return { store, workload, day, ctx };
}

describe("workload", () => {
    beforeEach(() => mockTimeZone(0));

    test("capacity and demand per day, time off and other projects included", () => {
        const { workload, day } = setup();
        const sum = (resource, n) => workload.sum(resource, day(n), day(n) + 1);
        expect(sum(10, 0)).toEqual({ capacity: 8, demand: 12, other: 4 });   // A 8 h + 4 h elsewhere
        expect(sum(10, 1)).toEqual({ capacity: 8, demand: 12, other: 0 });   // A 8 h + B 50 %
        expect(sum(10, 2)).toEqual({ capacity: 8, demand: 4, other: 0 });
        expect(sum(11, 2)).toEqual({ capacity: 4, demand: 8, other: 0 });    // Ben away in the afternoon
        expect(sum(12, 2)).toEqual({ capacity: null, demand: 8, other: 0 }); // no calendar: no limit
        expect(sum(10, 5).capacity).toBe(0);                                  // Saturday
        expect(workload.over(10, day(0), day(5))).toBe(8);                    // 4 h on Monday + 4 h on Tuesday
        expect(workload.tasksOn(10, day(1), day(1) + 1).map(({ task, hours }) => [task.name, hours]))
            .toEqual([["A", 8], ["B", 4]]);
        expect(workload.rows().map((resource) => resource.name)).toEqual(["Ana", "Ben", "Crane"]);
    });

    test("weeks are sums of days; cells say what they are", () => {
        const { workload } = setup();
        const [week] = workload.buckets("week", at(0, 0), at(6, 0));
        expect(workload.sum(10, week.from, week.to)).toEqual({ capacity: 40, demand: 28, other: 4 });
        expect(workloadUnit(22)).toBe("day");
        expect(workloadUnit(6)).toBe("week");
        expect(workloadUnit(1)).toBe("month");
        expect(loadOf({ capacity: 8, demand: 12 })).toEqual({ ratio: 1.5, over: true, empty: false });
        expect(loadOf({ capacity: 0, demand: 0 }).empty).toBe(true);
        expect(loadOf({ capacity: null, demand: 3 })).toEqual({ ratio: null, over: false, empty: false });
    });

    test("time off is the calendar minus its gaps", () => {
        expect(minus([[0, 10], [20, 30]], [[5, 22]])).toEqual([[0, 5], [22, 30]]);
        expect(minus([[0, 10]], [[0, 10]])).toEqual([]);
        expect(minus([[0, 10]], [])).toEqual([[0, 10]]);
    });

    test("the heatmap follows edits at once", () => {
        const { store, workload, day } = setup();
        expect(workload.sum(10, day(3), day(3) + 1).demand).toBe(0);
        store.byId.get(1).start = at(3, 8);   // A moves to Thursday-Friday (as the preview writes it)
        store.byId.get(1).end = at(4, 17);
        store.revision++;
        expect(workload.sum(10, day(3), day(3) + 1).demand).toBe(8);
        expect(workload.sum(10, day(0), day(0) + 1).demand).toBe(4);
    });
});

describe("assignments", () => {
    beforeEach(() => mockTimeZone(0));

    test("effort-driven: a second person halves the duration, the undo puts it back", () => {
        const { store, ctx } = setup();
        const task = store.byId.get(2);  // 16 h on 150 % (Ana 50 + Ben 100): 24 h of work
        const add = new AssignResource({ task: 2, resource: 12, units: 150 });
        add.apply(ctx);
        expect(task.hours).toBe(8);      // 24 h of work on 300 %
        expect(task.duration).toBe(1);
        expect(add.toRpc()).toEqual({ op: "assign_add", task: 2, resource: 12, units: 150, ref: add.id });
        add.inverse().apply(ctx);
        expect(task.duration).toBe(2);
        const update = new UpdateAssignment(102, 50);
        update.apply(ctx);
        expect(task.duration).toBe(3);   // 24 h on 100 %
        update.inverse().apply(ctx);
        expect(task.duration).toBe(2);
    });

    test("a task that is not effort-driven keeps its duration", () => {
        const { store, ctx } = setup();
        const remove = new RemoveAssignment(100);
        remove.apply(ctx);
        expect(store.assignmentsByTask.get(1)).toBe(undefined);
        expect(store.byId.get(1).duration).toBe(2);
        remove.inverse().apply(ctx);
        expect(store.assignmentsByTask.get(1).map((assignment) => assignment.resource)).toEqual([10]);
    });
});
