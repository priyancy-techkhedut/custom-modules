import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { mockTimeZone } from "@odoo/hoot-mock";

import { CommandBus } from "@tk_gantt_neo/core/command_bus";
import { AddLink, MoveTask, RemoveLink, ResizeTask, SetProgress, SetTask } from "@tk_gantt_neo/core/commands";
import { FLAGS, GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { calendarFromPayload, ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { SchedulePreview } from "@tk_gantt_neo/engine/cpm_preview";
import { LINK_COLUMNS, syntheticPayload, TASK_COLUMNS, taskRow, weekdayIntervals }
    from "@tk_gantt_neo/../tests/helpers/synthetic";

describe.current.tags("tk_gantt_neo");

const DAY = 86400;
const HOUR = 3600;
const MONDAY = Date.parse("2026-10-05T00:00:00Z") / 1000;
const at = (day, hour) => MONDAY + day * DAY + hour * HOUR;
const iso = (ts) => new Date(ts * 1000).toISOString().slice(0, 16);

/** Phase {A (2 d) -> B (1 d)} -> milestone M; D is not scheduled. Mon-Fri 08-12 / 13-17 (UTC). */
function smallPayload() {
    const calendar = { hours_per_day: 8, hours_per_week: 40, lo: MONDAY - 30 * DAY, hi: MONDAY + 200 * DAY,
                       intervals: weekdayIntervals(MONDAY - 30 * DAY, 230) };
    return {
        schema: 1,
        task_columns: TASK_COLUMNS,
        tasks: [
            taskRow({ id: 1, wbs: "1", name: "Phase", flags: FLAGS.SUMMARY, start: at(0, 8), end: at(2, 17) }),
            taskRow({ id: 2, parent: 1, wbs: "1.1", name: "A", duration: 2, hours: 16, start: at(0, 8), end: at(1, 17) }),
            taskRow({ id: 3, parent: 1, wbs: "1.2", name: "B", duration: 1, hours: 8, start: at(2, 8), end: at(2, 17) }),
            taskRow({ id: 4, wbs: "2", name: "M", flags: FLAGS.MILESTONE, start: at(2, 17), end: at(2, 17) }),
            taskRow({ id: 5, wbs: "3", name: "D", flags: FLAGS.UNSCHEDULED }),
        ],
        link_columns: LINK_COLUMNS,
        links: [[10, 2, 3, "fs", 0, "day", true, "working"], [11, 3, 4, "fs", 0, "day", true, "working"]],
        calendars: { 1: calendar },
        meta: { calendar: 1, schedule_start: MONDAY, now: at(0, 9), auto_reschedule: true, lag_calendar: "successor",
                honor_constraints: true, deadlines_drive_float: true, critical_float_days: 0, hours_per_day: 8 },
    };
}

function setup(payload = smallPayload()) {
    const store = new GanttStore().load(payload);
    const calendars = new Map();
    const calendarOf = (key) => {
        if (!calendars.has(key)) {
            calendars.set(key, calendarFromPayload(store.calendars[key], key));
        }
        return calendars.get(key);
    };
    const preview = new SchedulePreview(store, calendarOf);
    const context = {
        calendar: (task) => calendarOf(task.calendar || store.meta.calendar) || ELAPSED,
        perUnit: (task, uom) => (uom === "hour" ? 1 : uom === "week" ? 40 : 8),
    };
    return { store, preview, context, ctx: { store, ...context, resolveLink: (id) => id } };
}

function deferred() {
    let resolve;
    let reject;
    const promise = new Promise((ok, ko) => {
        resolve = ok;
        reject = ko;
    });
    return { promise, resolve, reject };
}

/** A fake server: records the calls, answers when told to. */
function fakeServer() {
    const calls = [];
    return {
        calls,
        send(commands, options) {
            const call = { commands, options, ...deferred() };
            calls.push(call);
            return call.promise;
        },
    };
}

/** Let the promise callbacks of an answer run. */
async function flush() {
    for (let i = 0; i < 10; i++) {
        await Promise.resolve();
    }
}

function row(store, id, values = {}) {
    const task = store.byId.get(id);
    return taskRow({ ...task, constraint_date: task.constraintDate, actual_start: task.actualStart,
                     actual_finish: task.actualFinish, wbs: null, ...values });
}

describe("editing", () => {
    beforeEach(() => mockTimeZone(0));

    test("a move of an auto task: Start No Earlier Than, the finish follows, successors cascade", () => {
        const { store, preview, ctx } = setup();
        const move = new MoveTask(2, at(2, 8));
        move.apply(ctx);
        expect([store.byId.get(2).constraint, store.byId.get(2).constraintDate]).toEqual(["snet", at(2, 8)]);
        const changed = preview.run(new Set([2]));
        expect(iso(store.byId.get(2).end)).toBe("2026-10-08T17:00");
        expect(iso(store.byId.get(3).start)).toBe("2026-10-09T08:00");
        expect(iso(store.byId.get(4).start)).toBe("2026-10-09T17:00");
        expect(iso(store.byId.get(1).end)).toBe("2026-10-09T17:00");  // the summary rolls up
        expect([...changed].sort()).toEqual([1, 2, 3, 4]);
        expect(store.byId.get(2).flags & FLAGS.CRITICAL).toBe(FLAGS.CRITICAL);
        // undo: the values from before, as they were
        const undo = move.inverse();
        undo.apply(ctx);
        preview.run(new Set([2]));
        expect([iso(store.byId.get(2).start), store.byId.get(2).constraint]).toEqual(["2026-10-05T08:00", "asap"]);
        expect(iso(store.byId.get(4).start)).toBe("2026-10-07T17:00");
        expect(undo.toRpc()).toEqual({ op: "set", task: 2, raw: true, values: {
            start: at(0, 8), end: at(1, 17), duration: 2, uom: "day", constraint: "asap", constraint_date: null,
            level_start: null } });
    });

    test("a new finish is a new duration (4 decimals, as the server)", () => {
        const { store, ctx } = setup();
        new ResizeTask(2, at(1, 9)).apply(ctx);  // Monday 8 h + Tuesday 1 h
        expect([store.byId.get(2).duration, store.byId.get(2).hours]).toEqual([1.125, 9]);
    });

    test("links: a new link pushes its successor; removing it lets it back", () => {
        const { store, preview, ctx } = setup();
        const link = new AddLink({ pred: 2, succ: 4, type: "ss", lag: 4 });
        expect(link.link.mode).toBe("working");
        link.apply(ctx);
        preview.run(new Set([4]));
        // 4 working days after A's start (end semantics: Thursday 17:00), a milestone keeps that instant
        expect(iso(store.byId.get(4).start)).toBe("2026-10-08T17:00");
        expect(link.id).toBeLessThan(0);
        link.inverse().apply(ctx);
        preview.run(new Set([4]));
        expect(iso(store.byId.get(4).start)).toBe("2026-10-07T17:00");
    });

    test("scheduling from the inbox and progress", () => {
        const { store, preview, ctx } = setup();
        const task = store.byId.get(5);
        expect(task.flags & FLAGS.UNSCHEDULED).toBe(FLAGS.UNSCHEDULED);
        new SetProgress(3, 40).apply(ctx);
        expect(store.byId.get(3).progress).toBe(40);
        new SetTask(5, { start: at(3, 8), end: at(3, 17), duration: 1 }).apply(ctx);
        preview.run(new Set([5]));
        expect(task.flags & FLAGS.UNSCHEDULED).toBe(0);
        expect(store.byId.get(5).hours).toBe(8);
    });

    test("the partial preview (big projects) gives the same dates as the full one", () => {
        const payload = syntheticPayload({ tasks: 400, links: 700, seed: 7 });
        payload.meta.schedule_start = payload.meta.project_start;
        const full = setup(structuredClone(payload));
        const partial = setup(structuredClone(payload));
        full.preview.run();
        partial.preview.run();  // both settled on the scheduler's dates
        partial.preview.fullLimit = 0;
        const leaf = full.store.tasks.find((task) => task.parent && full.store.outgoing.get(task.id)?.length >= 2
            && !(task.flags & (FLAGS.MILESTONE | FLAGS.DONE)));
        for (const { store, preview, ctx } of [full, partial]) {
            new MoveTask(leaf.id, store.byId.get(leaf.id).start + 5 * DAY).apply(ctx);
            preview.run(new Set([leaf.id]));
        }
        const differences = full.store.tasks.filter((task) => {
            const other = partial.store.byId.get(task.id);
            return task.start !== other.start || task.end !== other.end;
        }).map((task) => task.name);
        expect(differences).toEqual([]);
        const moved = full.store.tasks.filter((task, i) => task.start !== payload.tasks[i][TASK_COLUMNS.indexOf("start")]);
        expect(moved.length).toBeGreaterThan(1);
    });
});

describe("command bus", () => {
    beforeEach(() => mockTimeZone(0));

    function bus() {
        const { store, preview, context } = setup();
        const server = fakeServer();
        const events = { conflicts: [], failures: [], saved: [] };
        const commandBus = new CommandBus({
            store, preview, context, send: (commands, options) => server.send(commands, options),
            hooks: {
                conflict: (result) => events.conflicts.push(result),
                failed: (error) => events.failures.push(error),
                saved: (result) => events.saved.push(result),
            },
        });
        return { store, server, events, commandBus };
    }

    test("optimistic at once, one call at a time, the answer corrects the guess", async () => {
        const { store, server, events, commandBus } = bus();
        commandBus.execute([new MoveTask(2, at(1, 8))]);
        expect(iso(store.byId.get(4).start)).toBe("2026-10-08T17:00");  // before any answer
        commandBus.execute([new SetProgress(3, 20)]);
        expect(server.calls.length).toBe(1);   // the second edit waits for the first answer
        expect(server.calls[0].options.versions).toEqual({ 2: 1 });
        expect(server.calls[0].options.touched).toInclude(4);
        // the server moved M one hour later than the guess, and bumped A's version
        server.calls[0].resolve({ tasks: [row(store, 2, { version: 2 }), row(store, 4, { start: at(3, 18), end: at(3, 18) })],
                                  links: [], removed_links: [], link_refs: {}, versions: { 1: 5 } });
        await flush();
        expect(store.byId.get(2).version).toBe(2);
        expect(events.saved[0].corrected).toEqual([4]);
        expect(commandBus.stats).toEqual({ writes: 1, exact: 0 });
        expect(server.calls.length).toBe(2);  // then the waiting edit goes
        expect(server.calls[1].commands).toEqual([{ op: "progress", task: 3, value: 20 }]);
        server.calls[1].resolve({ tasks: [], links: [], removed_links: [], link_refs: {}, versions: { 1: 6 } });
        await commandBus.idle();
        expect(commandBus.pending).toBe(0);
        expect(commandBus.stats).toEqual({ writes: 2, exact: 1 });
    });

    test("undo and redo go through the server too; quick repeats are one step", async () => {
        const { store, server, commandBus } = bus();
        const answer = () => server.calls[server.calls.length - 1]
            .resolve({ tasks: [], links: [], removed_links: [], link_refs: {}, versions: {} });
        commandBus.execute([new MoveTask(2, at(1, 8))]);
        answer();
        await commandBus.idle();
        commandBus.execute([new MoveTask(2, at(2, 8))]);  // within a second: merged with the first
        answer();
        await commandBus.idle();
        expect(commandBus.undoStack.length).toBe(1);
        commandBus.undo();
        expect(iso(store.byId.get(2).start)).toBe("2026-10-05T08:00");
        expect(server.calls[2].commands[0]).toEqual({ op: "set", task: 2, raw: true, values: {
            start: at(0, 8), end: at(1, 17), duration: 2, uom: "day", constraint: "asap", constraint_date: null,
            level_start: null } });
        answer();
        await commandBus.idle();
        expect(commandBus.canRedo).toBe(true);
        commandBus.redo();
        expect(iso(store.byId.get(2).start)).toBe("2026-10-07T08:00");
        answer();
        await commandBus.idle();
        expect([commandBus.undoStack.length, commandBus.redoStack.length]).toEqual([1, 0]);
    });

    test("a link made in the browser takes the server's id; undo removes that one", async () => {
        const { store, server, commandBus } = bus();
        const add = new AddLink({ pred: 2, succ: 4 });
        commandBus.execute([add]);
        const temporary = add.id;
        expect(server.calls[0].commands[0].ref).toBe(temporary);
        server.calls[0].resolve({ tasks: [], links: [[77, 2, 4, "fs", 0, "day", false, "working"]], removed_links: [],
                                  link_refs: { [temporary]: 77 }, versions: {} });
        await commandBus.idle();
        expect(store.linkById.has(77)).toBe(true);
        expect(store.linkById.has(temporary)).toBe(false);
        commandBus.undo();
        expect(server.calls[1].commands).toEqual([{ op: "link_remove", link: 77 }]);
        server.calls[1].resolve({ tasks: [], links: [], removed_links: [77], link_refs: {}, versions: {} });
        await commandBus.idle();
        commandBus.redo();  // made again: a new id, and the old one points to it
        const again = server.calls[2].commands[0];
        server.calls[2].resolve({ tasks: [], links: [], removed_links: [], link_refs: { [again.ref]: 78 }, versions: {} });
        await commandBus.idle();
        expect(commandBus.resolveLink(77)).toBe(78);
        commandBus.execute([new RemoveLink(77)]);
        expect(server.calls[3].commands).toEqual([{ op: "link_remove", link: 78 }]);
    });

    test("a conflict pauses; keep mine sends the same batch forced; reload drops it", async () => {
        const { store, server, events, commandBus } = bus();
        commandBus.execute([new MoveTask(2, at(1, 8))]);
        server.calls[0].resolve({ conflict: { tasks: [2], gone: [], gone_links: [], users: ["Rahul"] }, tasks: [] });
        await flush();
        expect(events.conflicts.length).toBe(1);
        expect(commandBus.execute([new SetProgress(3, 10)])).toBe(null);  // nothing new while paused
        commandBus.keepMine();
        expect(server.calls[1].options.force).toBe(true);
        expect(server.calls[1].commands).toEqual(server.calls[0].commands);
        server.calls[1].resolve({ tasks: [], links: [], removed_links: [], link_refs: {}, versions: {} });
        await commandBus.idle();
        commandBus.execute([new MoveTask(2, at(2, 8))]);
        server.calls[2].resolve({ conflict: { tasks: [2], gone: [], gone_links: [], users: [] }, tasks: [] });
        await flush();
        const before = commandBus.undoStack.length;
        commandBus.discard();
        expect(commandBus.undoStack.length).toBe(before - 1);
        expect(commandBus.pending).toBe(0);
        expect(store.byId.get(2)).not.toBe(undefined);
    });

    test("an error drops the edit from the undo stack and says so", async () => {
        const { server, events, commandBus } = bus();
        commandBus.execute([new MoveTask(2, at(1, 8))]);
        server.calls[0].reject(new Error("finish before start"));
        await commandBus.idle();
        expect(events.failures.map((error) => error.message)).toEqual(["finish before start"]);
        expect(commandBus.canUndo).toBe(false);
    });
});
