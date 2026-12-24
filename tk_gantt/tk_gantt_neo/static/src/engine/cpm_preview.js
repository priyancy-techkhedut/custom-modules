/**
 * What the scheduler will do with an edit, computed in the browser (plan 6.4,
 * step 5): the store is turned into the same input the server builds
 * (service._tk_build), the browser engine runs, and the predicted dates,
 * float and critical path are written back to the store. The server's answer
 * then corrects any difference (and the bar flashes amber).
 *
 * Up to FULL_LIMIT tasks the whole project is scheduled (exact, a few ms).
 * Above, only the successors of what changed get new dates (forward pass);
 * float and critical path wait for the server.
 */
import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { newResult, pyRound, Run } from "@tk_gantt_neo/engine/cpm";
import { Network } from "@tk_gantt_neo/engine/network";

export const FULL_LIMIT = 3000;
const HOUR = 3600;

const round2 = (value) => Math.round(value * 100) / 100 || 0;  // never -0

export class SchedulePreview {
    /**
     * @param {import("@tk_gantt_neo/core/gantt_store").GanttStore} store
     * @param {(key) => object} calendarOf calendar of a payload key (CalendarIntervals), null if unknown
     */
    constructor(store, calendarOf) {
        this.store = store;
        this.calendarOf = calendarOf;
        this.cache = null;  // {key, network, input}
        this.fullLimit = FULL_LIMIT;
    }

    calendar(key) {
        return this.calendarOf(key || this.store.meta.calendar) || this.calendarOf(this.store.meta.calendar) || ELAPSED;
    }

    // ------------------------------------------------------------------
    // input, as service._tk_build makes it
    // ------------------------------------------------------------------

    /** Ids of the tasks the server schedules (service._tk_scope). */
    scope() {
        const store = this.store;
        const hasChildren = new Set();
        for (const task of store.tasks) {
            if (task.parent && store.byId.has(task.parent)) {
                hasChildren.add(task.parent);
            }
        }
        const dated = (task) => !!(task.start || task.duration || task.flags & FLAGS.MILESTONE);
        const scheduled = new Set();
        for (const task of store.tasks) {
            if (!hasChildren.has(task.id) && dated(task)) {
                scheduled.add(task.id);
            }
        }
        for (const taskId of [...scheduled]) {
            let parent = store.byId.get(taskId).parent;
            while (parent && store.byId.has(parent) && !scheduled.has(parent)) {
                scheduled.add(parent);
                parent = store.byId.get(parent).parent;
            }
        }
        for (const taskId of hasChildren) {
            if (!scheduled.has(taskId) && dated(store.byId.get(taskId))) {
                scheduled.add(taskId);
            }
        }
        return scheduled;
    }

    node(task, scope) {
        const flags = task.flags;
        return {
            id: task.id,
            duration: flags & FLAGS.MILESTONE ? 0 : pyRound((task.hours || 0) * HOUR),
            calendar: task.calendar || false,
            mode: flags & FLAGS.MANUAL ? "manual" : "auto",
            constraint: task.constraint || "asap",
            constraintDate: task.constraintDate ?? null,
            start: task.start ?? null,
            finish: task.end ?? null,
            actualStart: task.actualStart ?? null,
            actualFinish: task.actualFinish ?? null,
            progress: task.progress || 0,
            milestone: !!(flags & FLAGS.MILESTONE),
            locked: !!(flags & FLAGS.LOCKED),
            done: !!(flags & FLAGS.DONE),
            deadline: task.deadline ?? null,
            parent: task.parent && scope.has(task.parent) ? task.parent : null,
            external: false,
            levelStart: task.levelStart ?? null,
        };
    }

    input() {
        const store = this.store;
        const meta = store.meta;
        const scope = this.scope();
        const tasks = new Map();
        for (const task of store.tasks) {
            if (scope.has(task.id)) {
                tasks.set(task.id, this.node(task, scope));
            }
        }
        for (const other of store.externals.values()) {
            tasks.set(other.id, {
                id: other.id, calendar: other.calendar || false, start: other.start, finish: other.end, external: true,
                duration: 0, progress: 0, constraint: "asap", parent: null,
            });
        }
        const links = [];
        for (const link of [...store.links, ...store.externalLinks]) {
            if (tasks.has(link.pred) && tasks.has(link.succ)) {
                links.push({
                    id: link.id, predecessor: link.pred, successor: link.succ, type: link.type, lag: link.lag,
                    lagUom: link.uom, lagMode: link.mode,
                });
            }
        }
        const calendars = {};
        const keys = new Set([meta.calendar, ...[...tasks.values()].map((node) => node.calendar)]);
        for (const key of keys) {
            const calendar = key ? this.calendarOf(key) : null;
            if (calendar) {
                calendars[key] = calendar;
            }
        }
        let projectStart = meta.schedule_start ?? null;
        if (projectStart === null) {
            // no project start date: the earliest start of the scheduled tasks (service._tk_project_start)
            for (const taskId of scope) {
                const start = store.byId.get(taskId).start;
                if (start && (projectStart === null || start < projectStart)) {
                    projectStart = start;
                }
            }
            projectStart = projectStart ?? meta.status_date ?? meta.now;
        }
        return {
            tasks, links, calendars, projectStart,
            projectCalendar: meta.calendar || false,
            statusDate: meta.status_date ?? null,
            lagCalendar: meta.lag_calendar || "successor",
            criticalFloatDays: meta.critical_float_days || 0,
            deadlinesDriveFloat: meta.deadlines_drive_float ?? true,
            honorConstraints: meta.honor_constraints ?? true,
        };
    }

    // ------------------------------------------------------------------
    // run
    // ------------------------------------------------------------------

    /**
     * Schedule after an edit and write the result into the store.
     * @param {Set<number>} seeds tasks the edit changed (for the partial run on big projects)
     * @returns {Set<number>} ids of the tasks whose dates, float or flags changed
     */
    run(seeds = new Set()) {
        if (this.store.meta.auto_reschedule === false) {
            return new Set();
        }
        const data = this.input();
        if (data.tasks.size <= this.fullLimit) {
            const run = new Run(data);
            const result = run.run();
            return this.apply(result, data, run, true);
        }
        return this.runPartial(data, seeds);
    }

    runPartial(data, seeds) {
        const key = this.store.structure;
        if (!this.cache || this.cache.key !== key || this.cache.size !== data.tasks.size) {
            this.cache = { key, size: data.tasks.size, network: new Network(data.tasks, data.links) };
        }
        const network = this.cache.network;
        network.tasks = data.tasks;
        const run = new Run(data, network);
        // the leaves that can move: what the edit touched, then everything downstream
        const only = new Set();
        const stack = [];
        for (const seed of seeds) {
            for (const leaf of network.summaries.has(seed) ? network.leavesOf(seed) : [seed]) {
                if (data.tasks.has(leaf) && !only.has(leaf)) {
                    only.add(leaf);
                    stack.push(leaf);
                }
            }
        }
        while (stack.length) {
            for (const edge of network.outgoing.get(stack.pop()) || []) {
                if (!only.has(edge.successor)) {
                    only.add(edge.successor);
                    stack.push(edge.successor);
                }
            }
        }
        const seed = new Map();
        for (const taskId of network.leaves) {
            if (!only.has(taskId)) {
                const node = data.tasks.get(taskId);
                seed.set(taskId, newResult(taskId, { earlyStart: node.start, earlyFinish: node.finish }));
            }
        }
        const result = run.run({ seed, only });
        // summaries above what moved: rolled up from their children's dates
        const summaries = new Set();
        for (const taskId of only) {
            let parent = data.tasks.get(taskId).parent;
            while (parent !== null && parent !== undefined && data.tasks.has(parent) && !summaries.has(parent)) {
                summaries.add(parent);
                parent = data.tasks.get(parent).parent;
            }
        }
        for (const summary of network.summariesBottomUp()) {
            if (!summaries.has(summary)) {
                continue;
            }
            let start = null;
            let finish = null;
            for (const child of network.children.get(summary) || []) {
                const childResult = result.tasks.get(child);
                const childTask = this.store.byId.get(child);
                const childStart = childResult ? childResult.earlyStart : childTask?.start;
                const childFinish = childResult ? childResult.earlyFinish : childTask?.end;
                if (childStart) {
                    start = start === null ? childStart : Math.min(start, childStart);
                }
                if (childFinish) {
                    finish = finish === null ? childFinish : Math.max(finish, childFinish);
                }
            }
            if (start !== null) {
                result.tasks.set(summary, newResult(summary, { earlyStart: start, earlyFinish: finish, kind: "summary" }));
            }
        }
        for (const taskId of [...result.tasks.keys()]) {
            if (!only.has(taskId) && !summaries.has(taskId)) {
                result.tasks.delete(taskId);
            }
        }
        return this.apply(result, data, run, false);
    }

    /** Write a result into the store the way the server writes and sends it (payload._tk_task_row). */
    apply(result, data, run, full) {
        const store = this.store;
        const changed = new Set();
        for (const [taskId, taskResult] of result.tasks) {
            const task = store.byId.get(taskId);
            if (!task) {
                continue;  // a task of another project
            }
            const before = [task.start, task.end, task.flags, task.tf, task.ff];
            if (["auto", "started", "done", "summary"].includes(taskResult.kind)) {
                task.start = taskResult.earlyStart;
                task.end = taskResult.earlyFinish;
            }
            if (full) {
                const calendar = run.calendar(taskId);
                const perDay = calendar.hoursPerDay || store.meta.hours_per_day || 8;
                const totalHours = round2(taskResult.totalFloat / HOUR);
                task.es = taskResult.earlyStart;
                task.lf = taskResult.lateFinish;
                task.tf = round2(totalHours / perDay);
                task.ff = round2(round2(taskResult.freeFloat / HOUR) / perDay);
                task.flags = setFlag(task.flags, FLAGS.CRITICAL, taskResult.critical);
                task.flags = setFlag(task.flags, FLAGS.NEGATIVE, totalHours < 0);
                if (taskResult.summary) {
                    const perUnit = task.uom === "hour" ? 1 : task.uom === "week" ? calendar.hoursPerWeek : perDay;
                    task.duration = round2(taskResult.duration / HOUR / perUnit);
                }
            } else if (taskResult.kind !== "summary") {
                task.es = task.start;
            }
            task.flags = setFlag(task.flags, FLAGS.LATE, !!(task.deadline && task.end && task.end > task.deadline));
            const after = [task.start, task.end, task.flags, task.tf, task.ff];
            if (before.some((value, index) => value !== after[index])) {
                changed.add(taskId);
            }
        }
        if (full) {
            for (const link of store.links) {
                if (data.tasks.has(link.pred) && data.tasks.has(link.succ)) {
                    link.driving = result.driving.has(link.id);
                }
            }
        }
        store.refreshSpan();
        store.revision++;
        return changed;
    }
}

function setFlag(flags, flag, on) {
    return on ? flags | flag : flags & ~flag;
}
