/**
 * Every edit is a command (plan 6.4). A command:
 *  - apply(ctx): changes the store at once, the way the server will write it
 *    (models/project_task.py, _tk_date_vals: what a typed date means), and
 *    returns the ids of the tasks it touched (the preview starts from them);
 *  - toRpc(ctx): the command for gantt_neo_write;
 *  - inverse(): the command that puts things back (undo);
 *  - merge(next): one undo step for quick repeats on the same task.
 *
 * ctx = {store, calendar(task) -> calendar, perUnit(task, uom) -> hours, resolveLink(id) -> id}
 */
import { _t } from "@web/core/l10n/translation";

import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { pyRound } from "@tk_gantt_neo/engine/cpm";

const HOUR = 3600;
const COALESCE_MS = 400;

const round4 = (value) => Math.round(value * 10000) / 10000;

/** Fields of a task an undo puts back, by the names gantt_neo_write knows ("set"). */
const RESTORE = {
    start: (task) => task.start,
    end: (task) => task.end,
    duration: (task) => task.duration,
    uom: (task) => task.uom,
    constraint: (task) => task.constraint,
    constraint_date: (task) => task.constraintDate,
    progress: (task) => task.progress,
    name: (task) => task.name,
    mode: (task) => (task.flags & FLAGS.MANUAL ? "manual" : "auto"),
    milestone: (task) => !!(task.flags & FLAGS.MILESTONE),
    deadline: (task) => task.deadline,
    level_start: (task) => task.levelStart,
    effort_driven: (task) => !!(task.flags & FLAGS.EFFORT),
};

/** Apply "set" values (browser names) to a task in the store. */
export function setTaskValues(ctx, task, values) {
    for (const [key, value] of Object.entries(values)) {
        switch (key) {
            case "constraint_date":
                task.constraintDate = value || null;
                break;
            case "level_start":
                task.levelStart = value || null;
                break;
            case "mode":
                task.flags = value === "manual" ? task.flags | FLAGS.MANUAL : task.flags & ~FLAGS.MANUAL;
                break;
            case "milestone":
                task.flags = value ? task.flags | FLAGS.MILESTONE : task.flags & ~FLAGS.MILESTONE;
                break;
            case "effort_driven":
                task.flags = value ? task.flags | FLAGS.EFFORT : task.flags & ~FLAGS.EFFORT;
                break;
            case "start":
            case "end":
            case "deadline":
                task[key] = value || null;
                break;
            default:
                task[key] = value;
        }
    }
    if ("duration" in values || "uom" in values || "milestone" in values) {
        task.hours = task.flags & FLAGS.MILESTONE ? 0 : (task.duration || 0) * ctx.perUnit(task, task.uom);
    }
    if (!task.children?.length) {
        const unscheduled = !(task.start && task.end);
        task.flags = unscheduled ? task.flags | FLAGS.UNSCHEDULED : task.flags & ~FLAGS.UNSCHEDULED;
    }
}

class TaskCommand {
    /** @param {number} taskId */
    constructor(taskId) {
        this.taskId = taskId;
        this.before = null;
        this.time = Date.now();
    }

    /** Names (RESTORE keys) of what this command can change. */
    get fields() {
        return ["start", "end", "duration", "uom", "constraint", "constraint_date", "level_start"];
    }

    capture(ctx) {
        const task = ctx.store.byId.get(this.taskId);
        this.before = Object.fromEntries(this.fields.map((key) => [key, RESTORE[key](task)]));
        return task;
    }

    inverse() {
        return new SetTask(this.taskId, this.before, { raw: true, label: _t("Undo") });
    }

    merge(next) {
        if (next.constructor === this.constructor && next.taskId === this.taskId
                && next.time - this.time < COALESCE_MS) {
            next.before = this.before;
            return next;
        }
        return null;
    }

    /** Typed start on a task (MS Project): auto tasks get "Start No Earlier Than"; a levelling delay goes. */
    placeStart(ctx, task, start) {
        task.start = start;
        task.levelStart = null;
        if (!(task.flags & FLAGS.MANUAL)) {
            task.constraint = "snet";
            task.constraintDate = start;
        }
    }
}

/** Drag a bar: the start moves, the duration stays. */
export class MoveTask extends TaskCommand {
    constructor(taskId, start) {
        super(taskId);
        this.start = start;
        this.label = _t("Move");
    }

    apply(ctx) {
        const task = this.capture(ctx);
        this.placeStart(ctx, task, this.start);
        const seconds = task.flags & FLAGS.MILESTONE ? 0 : pyRound((task.hours || 0) * HOUR);
        task.end = seconds ? ctx.calendar(task).addWorking(this.start, seconds) : this.start;
        return [this.taskId];
    }

    toRpc() {
        return { op: "move", task: this.taskId, start: this.start };
    }
}

/** Drag the finish of a bar: a new duration. */
export class ResizeTask extends TaskCommand {
    constructor(taskId, end) {
        super(taskId);
        this.end = end;
        this.label = _t("Change the duration");
    }

    get fields() {
        return ["end", "duration", "uom"];
    }

    apply(ctx) {
        const task = this.capture(ctx);
        durationTo(ctx, task, task.start, this.end);
        task.end = this.end;
        return [this.taskId];
    }

    toRpc() {
        return { op: "resize", task: this.taskId, end: this.end };
    }
}

/** Drag the start of a bar: the finish stays, the duration changes. */
export class SpanTask extends TaskCommand {
    constructor(taskId, start, end) {
        super(taskId);
        this.start = start;
        this.end = end;
        this.label = _t("Change the start");
    }

    apply(ctx) {
        const task = this.capture(ctx);
        this.placeStart(ctx, task, this.start);
        durationTo(ctx, task, this.start, this.end);
        task.end = this.end;
        return [this.taskId];
    }

    toRpc() {
        return { op: "span", task: this.taskId, start: this.start, end: this.end };
    }
}

export class SetProgress extends TaskCommand {
    constructor(taskId, value) {
        super(taskId);
        this.value = Math.min(Math.max(value, 0), 100);
        this.label = _t("Progress");
    }

    get fields() {
        return ["progress"];
    }

    apply(ctx) {
        this.capture(ctx).progress = this.value;
        return [this.taskId];
    }

    toRpc() {
        return { op: "progress", task: this.taskId, value: this.value };
    }
}

/** A task from the unscheduled inbox gets a start (and one day of work if it had none). */
export class ScheduleTask extends TaskCommand {
    constructor(taskId, start, duration = null) {
        super(taskId);
        this.start = start;
        this.duration = duration;
        this.label = _t("Schedule");
    }

    apply(ctx) {
        const task = this.capture(ctx);
        if (this.duration) {
            task.duration = this.duration;
            task.hours = this.duration * ctx.perUnit(task, task.uom);
        }
        this.placeStart(ctx, task, this.start);
        const seconds = task.flags & FLAGS.MILESTONE ? 0 : pyRound((task.hours || 0) * HOUR);
        task.end = seconds ? ctx.calendar(task).addWorking(this.start, seconds) : this.start;
        task.flags &= ~FLAGS.UNSCHEDULED;
        return [this.taskId];
    }

    toRpc() {
        return { op: "schedule", task: this.taskId, start: this.start, duration: this.duration || undefined };
    }
}

/**
 * Plain values (inspector edits, and every undo with raw = true: written as they are,
 * without the "typed date" meaning).
 */
export class SetTask extends TaskCommand {
    constructor(taskId, values, { raw = false, label = null } = {}) {
        super(taskId);
        this.values = { ...values };
        this.raw = raw;
        this.label = label || _t("Edit");
    }

    get fields() {
        return Object.keys(this.values);
    }

    apply(ctx) {
        const task = this.capture(ctx);
        setTaskValues(ctx, task, this.values);
        return [this.taskId];
    }

    toRpc() {
        return { op: "set", task: this.taskId, values: this.values, raw: this.raw || undefined };
    }

    merge(next) {
        if (next instanceof SetTask && !next.raw && !this.raw && next.taskId === this.taskId
                && next.time - this.time < COALESCE_MS
                && JSON.stringify(Object.keys(next.values)) === JSON.stringify(Object.keys(this.values))) {
            next.before = this.before;
            return next;
        }
        return null;
    }
}

/** New duration from a start and a finish (project_task._tk_date_vals: 4 decimals). */
function durationTo(ctx, task, start, end) {
    if (task.flags & FLAGS.MILESTONE || !start || end < start) {
        return;
    }
    const perUnit = ctx.perUnit(task, task.uom);
    const hours = ctx.calendar(task).workingBetween(start, end) / HOUR;
    task.duration = round4(hours / perUnit);
    task.hours = task.duration * perUnit;
}

// ---------------------------------------------------------------------------
// links
// ---------------------------------------------------------------------------

let nextTemporaryId = -1;

/** Links made in the browser have a negative id until the server answers. */
export function temporaryLinkId() {
    return nextTemporaryId--;
}

export class AddLink {
    /** @param {object} link {pred, succ, type, lag, uom, mode}; `replaces`: the id this link comes back as (undo) */
    constructor(link, { replaces = null } = {}) {
        this.link = { type: "fs", lag: 0, uom: "day", mode: "working", ...link };
        this.replaces = replaces;
        this.id = null;
        this.label = _t("Link");
        this.time = Date.now();
    }

    apply(ctx) {
        if (this.id !== null) {
            // done again (redo): the link the server made last time is the one this new one replaces
            this.replaces = ctx.resolveLink(this.id);
        }
        this.id = temporaryLinkId();
        ctx.store.addLink({ ...this.link, id: this.id });
        return [this.link.succ];
    }

    toRpc() {
        const { pred, succ, type, lag, uom, mode } = this.link;
        return { op: "link_add", pred, succ, type, lag, uom, mode, ref: this.id };
    }

    inverse() {
        return new RemoveLink(this.id);
    }

    merge() {
        return null;
    }
}

export class RemoveLink {
    constructor(linkId) {
        this.linkId = linkId;
        this.before = null;
        this.label = _t("Remove the link");
        this.time = Date.now();
    }

    apply(ctx) {
        const id = ctx.resolveLink(this.linkId);
        const link = ctx.store.removeLink(id);
        this.before = link ? { pred: link.pred, succ: link.succ, type: link.type, lag: link.lag, uom: link.uom,
                               mode: link.mode } : this.before;
        return link ? [link.succ] : [];
    }

    toRpc(ctx) {
        return { op: "link_remove", link: ctx.resolveLink(this.linkId) };
    }

    inverse() {
        return new AddLink(this.before, { replaces: this.linkId });
    }

    merge() {
        return null;
    }
}

export class UpdateLink {
    constructor(linkId, values) {
        this.linkId = linkId;
        this.values = { ...values };
        this.before = null;
        this.label = _t("Change the link");
        this.time = Date.now();
    }

    apply(ctx) {
        const link = ctx.store.linkById.get(ctx.resolveLink(this.linkId));
        if (!link) {
            return [];
        }
        this.before = Object.fromEntries(Object.keys(this.values).map((key) => [key, link[key]]));
        ctx.store.updateLink(link.id, this.values);
        return [link.succ];
    }

    toRpc(ctx) {
        return { op: "link_update", link: ctx.resolveLink(this.linkId), values: this.values };
    }

    inverse() {
        return new UpdateLink(this.linkId, this.before);
    }

    merge(next) {
        if (next instanceof UpdateLink && next.linkId === this.linkId && next.time - this.time < COALESCE_MS) {
            next.before = this.before;
            return next;
        }
        return null;
    }
}

// ---------------------------------------------------------------------------
// assignments (Phase 5): who works on a task, and how much
// ---------------------------------------------------------------------------

const round6 = (value) => Math.round(value * 1e6) / 1e6;

/** Effort-driven tasks keep their work (duration x units): more people, shorter task (as the server). */
export function applyEffort(ctx, taskId, unitsBefore) {
    const task = ctx.store.byId.get(taskId);
    if (!task || !(task.flags & FLAGS.EFFORT) || task.flags & (FLAGS.MILESTONE | FLAGS.SUMMARY)) {
        return;
    }
    const unitsAfter = ctx.store.unitsOf(taskId);
    if (!unitsBefore || !unitsAfter || Math.abs(unitsAfter - unitsBefore) < 1e-6) {
        return;
    }
    const perUnit = ctx.perUnit(task, task.uom);
    const work = (task.hours || 0) * unitsBefore / 100;
    task.duration = round6(work / (unitsAfter / 100) / perUnit);
    task.hours = task.duration * perUnit;
}

export class AssignResource {
    /** @param {object} assignment {task, resource, units}; `replaces`: the id it comes back as (undo) */
    constructor(assignment, { replaces = null } = {}) {
        this.assignment = { units: 100, ...assignment };
        this.taskId = this.assignment.task;
        this.replaces = replaces;
        this.id = null;
        this.label = _t("Assign");
        this.time = Date.now();
    }

    apply(ctx) {
        if (this.id !== null) {
            this.replaces = ctx.resolveAssignment(this.id);  // done again: the server makes a new one
        }
        this.id = temporaryLinkId();
        const before = ctx.store.unitsOf(this.taskId);
        ctx.store.addAssignment({ ...this.assignment, id: this.id });
        applyEffort(ctx, this.taskId, before);
        return [this.taskId];
    }

    toRpc() {
        const { task, resource, units } = this.assignment;
        return { op: "assign_add", task, resource, units, ref: this.id };
    }

    inverse() {
        return new RemoveAssignment(this.id);
    }

    merge() {
        return null;
    }
}

export class RemoveAssignment {
    constructor(assignmentId) {
        this.assignmentId = assignmentId;
        this.before = null;
        this.taskId = null;
        this.label = _t("Unassign");
        this.time = Date.now();
    }

    apply(ctx) {
        const assignment = ctx.store.assignments.get(ctx.resolveAssignment(this.assignmentId));
        if (!assignment) {
            return [];
        }
        this.taskId = assignment.task;
        this.before = { task: assignment.task, resource: assignment.resource, units: assignment.units };
        const units = ctx.store.unitsOf(assignment.task);
        ctx.store.removeAssignment(assignment.id);
        applyEffort(ctx, assignment.task, units);
        return [assignment.task];
    }

    toRpc(ctx) {
        return { op: "assign_remove", assignment: ctx.resolveAssignment(this.assignmentId) };
    }

    inverse() {
        return new AssignResource(this.before, { replaces: this.assignmentId });
    }

    merge() {
        return null;
    }
}

export class UpdateAssignment {
    constructor(assignmentId, units) {
        this.assignmentId = assignmentId;
        this.units = units;
        this.before = null;
        this.taskId = null;
        this.label = _t("Units");
        this.time = Date.now();
    }

    apply(ctx) {
        const assignment = ctx.store.assignments.get(ctx.resolveAssignment(this.assignmentId));
        if (!assignment) {
            return [];
        }
        this.taskId = assignment.task;
        this.before = this.before ?? assignment.units;
        const units = ctx.store.unitsOf(assignment.task);
        ctx.store.updateAssignment(assignment.id, { units: this.units });
        applyEffort(ctx, assignment.task, units);
        return [assignment.task];
    }

    toRpc(ctx) {
        return { op: "assign_update", assignment: ctx.resolveAssignment(this.assignmentId), units: this.units };
    }

    inverse() {
        return new UpdateAssignment(this.assignmentId, this.before);
    }

    merge(next) {
        if (next instanceof UpdateAssignment && next.assignmentId === this.assignmentId
                && next.time - this.time < COALESCE_MS) {
            next.before = this.before;
            return next;
        }
        return null;
    }
}
