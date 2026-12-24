/**
 * Critical path method in the browser: the mirror of models/engine/cpm.py and
 * constraints.py, run on the same fixture corpus (tests/fixtures) so the two
 * cannot drift. The browser uses it to show the result of an edit at once;
 * the server's answer is the truth and corrects it (plan 6.4).
 *
 * Input (plain objects, camelCase of engine/types.py):
 *  tasks: Map id -> {id, duration, calendar, mode, constraint, constraintDate, start, finish,
 *                    actualStart, actualFinish, progress, milestone, locked, done, deadline,
 *                    parent, external, levelStart}
 *  links: [{id, predecessor, successor, type, lag, lagUom, lagMode}]
 *  calendars: {key: CalendarIntervals}, projectStart, projectCalendar, statusDate,
 *  lagCalendar, criticalFloatDays, deadlinesDriveFloat, honorConstraints
 */
import { ELAPSED } from "@tk_gantt_neo/engine/calendar_index";
import { Network } from "@tk_gantt_neo/engine/network";

export { CycleError } from "@tk_gantt_neo/engine/network";

const HOUR = 3600;

/** Python's round(): halves go to the even neighbour. */
export function pyRound(value) {
    const floor = Math.floor(value);
    if (value - floor === 0.5) {
        return floor % 2 === 0 ? floor : floor + 1;
    }
    return Math.round(value);
}

const clampProgress = (value) => Math.min(Math.max(value || 0, 0), 100);
const given = (value) => value !== null && value !== undefined;

function shift(edge, moment, sign) {
    return edge.seconds ? edge.calendar.shift(moment, sign * edge.seconds) : moment;
}

// ---------------------------------------------------------------------------
// constraints (constraints.py)
// ---------------------------------------------------------------------------

/** Early start after the constraint: [earlyStart, constraintWon]. */
export function applyForward(task, earlyStart, calendar, honor = true) {
    const kind = task.constraint || "asap";
    const date = task.constraintDate;
    const duration = task.duration || 0;
    if (!given(date) || kind === "asap" || kind === "alap") {
        return [earlyStart, false];
    }
    if (kind === "snet") {
        return date > earlyStart ? [date, true] : [earlyStart, false];
    }
    if (kind === "fnet") {
        const bound = calendar.subWorking(date, duration);
        return bound > earlyStart ? [bound, true] : [earlyStart, false];
    }
    if (kind === "mso") {
        if (honor || date > earlyStart) {
            return [date, date !== earlyStart];
        }
        return [earlyStart, false];
    }
    if (kind === "mfo") {
        const bound = calendar.subWorking(date, duration);
        if (honor || bound > earlyStart) {
            return [bound, bound !== earlyStart];
        }
        return [earlyStart, false];
    }
    if (kind === "snlt") {
        return honor && earlyStart > date ? [date, true] : [earlyStart, false];
    }
    if (kind === "fnlt") {
        if (honor && calendar.addWorking(earlyStart, duration) > date) {
            return [calendar.subWorking(date, duration), true];
        }
        return [earlyStart, false];
    }
    return [earlyStart, false];
}

/** Late finish after the constraint. */
export function applyBackward(task, lateFinish, calendar) {
    const kind = task.constraint;
    const date = task.constraintDate;
    if (!given(date)) {
        return lateFinish;
    }
    if (kind === "fnlt" || kind === "mfo") {
        return Math.min(lateFinish, date);
    }
    if (kind === "snlt" || kind === "mso") {
        return Math.min(lateFinish, calendar.addWorking(date, task.duration || 0));
    }
    return lateFinish;
}

// ---------------------------------------------------------------------------
// schedule (cpm.py)
// ---------------------------------------------------------------------------

/**
 * @returns {{tasks: Map<number, object>, driving: Set<number>, projectFinish: number}}
 * @throws {CycleError} on a dependency loop
 */
export function schedule(data, { network = null, seed = null, only = null } = {}) {
    return new Run(data, network).run({ seed, only });
}

export function newResult(id, fields = {}) {
    return {
        id, earlyStart: 0, earlyFinish: 0, lateStart: 0, lateFinish: 0, totalFloat: 0, freeFloat: 0,
        critical: false, summary: false, fixed: false, kind: "", progress: null, duration: 0, ...fields,
    };
}

export class Run {
    constructor(data, network = null) {
        this.data = data;
        this.tasks = data.tasks;
        this.net = network || new Network(data.tasks, data.links);
        this.projectCalendar = data.calendars[data.projectCalendar] || ELAPSED;
        this.results = new Map();
        this.driving = new Set();
        this.kinds = new Map();
        this.projectFinish = data.projectStart;
        this.calendarCache = new Map();
        for (const edge of this.net.edges) {
            [edge.seconds, edge.calendar] = this.resolveLag(edge);
        }
    }

    calendar(taskId) {
        let calendar = this.calendarCache.get(taskId);
        if (!calendar) {
            calendar = this.data.calendars[this.tasks.get(taskId).calendar] || this.projectCalendar;
            this.calendarCache.set(taskId, calendar);
        }
        return calendar;
    }

    /** [seconds, calendar] of an edge's lag. */
    resolveLag(edge) {
        const link = edge.link;
        const setting = this.data.lagCalendar || "successor";
        let calendar;
        if (link.lagMode === "elapsed" || setting === "24h") {
            calendar = ELAPSED;
        } else if (setting === "predecessor") {
            calendar = this.calendar(edge.predecessor);
        } else if (setting === "project") {
            calendar = this.projectCalendar;
        } else {
            calendar = this.calendar(edge.successor);
        }
        const value = link.lag || 0;
        let seconds;
        if (link.lagUom === "hour") {
            seconds = value * HOUR;
        } else if (link.lagUom === "week") {
            seconds = value * calendar.hoursPerWeek * HOUR;
        } else if (link.lagUom === "percent") {
            seconds = value / 100 * this.tasks.get(edge.predecessor).duration;
        } else {
            seconds = value * calendar.hoursPerDay * HOUR;
        }
        return [pyRound(seconds), calendar];
    }

    static kind(task) {
        if (task.external) {
            return "external";
        }
        if (task.done || given(task.actualFinish)) {
            return "done";
        }
        if ((task.mode === "manual" || task.locked) && given(task.start) && given(task.finish)) {
            return "fixed";
        }
        if (given(task.actualStart)) {
            return "started";
        }
        return "auto";
    }

    /**
     * seed: Map id -> result for tasks that keep their current dates (preview of a part of the graph);
     * only: Set of the leaves to compute (forward pass only, in topological order).
     */
    run({ seed = null, only = null } = {}) {
        for (const taskId of this.net.leaves) {
            this.kinds.set(taskId, Run.kind(this.tasks.get(taskId)));
        }
        if (only) {
            for (const [taskId, result] of seed || []) {
                this.results.set(taskId, result);
            }
            this.forward(only);
            return { tasks: this.results, driving: this.driving, projectFinish: this.projectFinish };
        }
        this.forward();
        this.backward();
        this.placeAlap();
        this.floats();
        this.rollup();
        return { tasks: this.results, driving: this.driving, projectFinish: this.projectFinish };
    }

    forward(only = null) {
        const base = this.data.projectStart;
        const status = this.data.statusDate;
        const honor = this.data.honorConstraints ?? true;
        for (const taskId of this.net.order) {
            if (only && !only.has(taskId)) {
                continue;
            }
            const task = this.tasks.get(taskId);
            const kind = this.kinds.get(taskId);
            const calendar = this.calendar(taskId);
            const duration = task.milestone ? 0 : Math.max(task.duration || 0, 0);
            const result = newResult(taskId, { duration, kind });
            this.results.set(taskId, result);
            if (kind === "external" || kind === "fixed") {
                result.earlyStart = task.start;
                result.earlyFinish = task.finish;
                result.fixed = true;
                continue;
            }
            if (kind === "done") {
                let start = given(task.actualStart) ? task.actualStart : task.start;
                let finish = given(task.actualFinish) ? task.actualFinish : task.finish;
                if (!given(start)) {
                    start = calendar.subWorking(finish, duration);
                }
                if (!given(finish)) {
                    finish = calendar.addWorking(start, duration);
                }
                result.earlyStart = start;
                result.earlyFinish = finish;
                result.fixed = true;
                continue;
            }

            const snap = task.milestone ? (m) => calendar.snapInstant(m) : (m) => calendar.snapForward(m);
            let best = null;
            let bestEdges = [];
            for (const edge of this.net.incoming.get(taskId) || []) {
                const predecessor = this.results.get(edge.predecessor);
                let candidate;
                if (edge.type === "fs") {
                    candidate = shift(edge, predecessor.earlyFinish, 1);
                } else if (edge.type === "ss") {
                    candidate = shift(edge, predecessor.earlyStart, 1);
                } else if (edge.type === "ff") {
                    candidate = calendar.subWorking(shift(edge, predecessor.earlyFinish, 1), duration);
                } else {
                    candidate = calendar.subWorking(shift(edge, predecessor.earlyStart, 1), duration);
                }
                candidate = snap(candidate);
                if (best === null || candidate > best) {
                    best = candidate;
                    bestEdges = [edge];
                } else if (candidate === best) {
                    bestEdges.push(edge);
                }
            }

            if (kind === "started") {
                // retained logic: the remaining work waits for the predecessors and the status date
                const completed = pyRound(duration * clampProgress(task.progress) / 100);
                const remaining = duration - completed;
                let resume = calendar.addWorking(task.actualStart, completed);
                for (const bound of [best, status]) {
                    if (given(bound) && bound > resume) {
                        resume = bound;
                    }
                }
                if (remaining) {
                    resume = calendar.snapForward(resume);
                }
                result.earlyStart = task.actualStart;
                result.earlyFinish = remaining ? calendar.addWorking(resume, remaining) : resume;
                if (best !== null && best === resume) {
                    for (const edge of bestEdges) {
                        this.driving.add(edge.link.id);
                    }
                }
                continue;
            }

            let start = !given(status) || status < base ? base : status;
            start = snap(start);
            const linksWin = best !== null && best >= start;
            if (linksWin) {
                start = best;
            }
            if (given(task.levelStart) && task.levelStart > start) {
                // delayed by resource levelling: links no longer drive it; constraints still apply
                start = snap(task.levelStart);
            }
            let constraintWon;
            [start, constraintWon] = applyForward(task, start, calendar, honor);
            start = snap(start);
            result.earlyStart = start;
            result.earlyFinish = duration ? calendar.addWorking(start, duration) : start;
            if (linksWin && !constraintWon && best === start) {
                for (const edge of bestEdges) {
                    this.driving.add(edge.link.id);
                }
            }
        }
    }

    backward() {
        let projectFinish = null;
        for (const [taskId, result] of this.results) {
            if (this.kinds.get(taskId) !== "external") {
                projectFinish = projectFinish === null ? result.earlyFinish : Math.max(projectFinish, result.earlyFinish);
            }
        }
        projectFinish = projectFinish ?? this.data.projectStart;
        this.projectFinish = projectFinish;
        const driveDeadlines = this.data.deadlinesDriveFloat ?? true;
        for (let i = this.net.order.length - 1; i >= 0; i--) {
            const taskId = this.net.order[i];
            const task = this.tasks.get(taskId);
            const result = this.results.get(taskId);
            const calendar = this.calendar(taskId);
            if (this.kinds.get(taskId) === "external") {
                result.lateStart = result.earlyStart;
                result.lateFinish = result.earlyFinish;
                continue;
            }
            const duration = result.duration;
            let lateFinish = projectFinish;
            for (const edge of this.net.outgoing.get(taskId) || []) {
                const successor = this.results.get(edge.successor);
                let bound;
                if (edge.type === "fs") {
                    bound = shift(edge, successor.lateStart, -1);
                } else if (edge.type === "ff") {
                    bound = shift(edge, successor.lateFinish, -1);
                } else if (edge.type === "ss") {
                    bound = calendar.addWorking(shift(edge, successor.lateStart, -1), duration);
                } else {
                    bound = calendar.addWorking(shift(edge, successor.lateFinish, -1), duration);
                }
                if (bound < lateFinish) {
                    lateFinish = bound;
                }
            }
            if (driveDeadlines && given(task.deadline) && task.deadline < lateFinish) {
                lateFinish = task.deadline;
            }
            lateFinish = calendar.snapBackward(applyBackward(task, lateFinish, calendar));
            result.lateFinish = lateFinish;
            result.lateStart = duration ? calendar.subWorking(lateFinish, duration) : lateFinish;
        }
    }

    /** As late as possible without delaying any successor (MS Project), successors first. */
    placeAlap() {
        for (let i = this.net.order.length - 1; i >= 0; i--) {
            const taskId = this.net.order[i];
            const task = this.tasks.get(taskId);
            if (task.constraint !== "alap" || this.kinds.get(taskId) !== "auto") {
                continue;
            }
            const result = this.results.get(taskId);
            const calendar = this.calendar(taskId);
            const duration = result.duration;
            let bound = result.lateFinish;
            for (const edge of this.net.outgoing.get(taskId) || []) {
                const successor = this.results.get(edge.successor);
                let candidate;
                if (edge.type === "fs") {
                    candidate = shift(edge, successor.earlyStart, -1);
                } else if (edge.type === "ff") {
                    candidate = shift(edge, successor.earlyFinish, -1);
                } else if (edge.type === "ss") {
                    candidate = calendar.addWorking(shift(edge, successor.earlyStart, -1), duration);
                } else {
                    candidate = calendar.addWorking(shift(edge, successor.earlyFinish, -1), duration);
                }
                bound = Math.min(bound, candidate);
            }
            const finish = calendar.snapBackward(bound);
            const start = duration ? calendar.subWorking(finish, duration) : finish;
            if (start > result.earlyStart) {
                result.earlyStart = start;
                result.earlyFinish = finish;
                for (const edge of this.net.incoming.get(taskId) || []) {
                    this.driving.delete(edge.link.id);
                }
            }
        }
    }

    floats() {
        const projectFinish = this.projectFinish;
        const thresholdDays = this.data.criticalFloatDays || 0;
        for (const taskId of this.net.order) {
            const result = this.results.get(taskId);
            const kind = this.kinds.get(taskId);
            const calendar = this.calendar(taskId);
            if (kind === "external" || kind === "done") {
                result.totalFloat = 0;
                result.freeFloat = 0;
                result.critical = false;
                continue;
            }
            let total;
            if (kind === "started") {
                total = calendar.workingBetween(result.earlyFinish, result.lateFinish);
            } else {
                total = Math.min(calendar.workingBetween(result.earlyStart, result.lateStart),
                                 calendar.workingBetween(result.earlyFinish, result.lateFinish));
            }
            const gaps = [];
            for (const edge of this.net.outgoing.get(taskId) || []) {
                const successor = this.results.get(edge.successor);
                const anchor = edge.type === "fs" || edge.type === "ff" ? result.earlyFinish : result.earlyStart;
                const target = edge.type === "fs" || edge.type === "ss" ? successor.earlyStart : successor.earlyFinish;
                gaps.push(calendar.workingBetween(shift(edge, anchor, 1), target));
            }
            if (!gaps.length) {
                gaps.push(calendar.workingBetween(result.earlyFinish, projectFinish));
            }
            result.totalFloat = total;
            result.freeFloat = Math.max(0, Math.min(Math.min(...gaps), total));
            result.critical = total <= thresholdDays * calendar.hoursPerDay * HOUR;
        }
    }

    /** Summary tasks: dates, floats, criticality and progress from their children. */
    rollup() {
        for (const summary of this.net.summariesBottomUp()) {
            const children = (this.net.children.get(summary) || [])
                .filter((child) => this.results.has(child)).map((child) => this.results.get(child));
            if (!children.length) {
                continue;
            }
            const result = newResult(summary, { summary: true, kind: "summary" });
            result.earlyStart = Math.min(...children.map((child) => child.earlyStart));
            result.earlyFinish = Math.max(...children.map((child) => child.earlyFinish));
            result.lateStart = Math.min(...children.map((child) => child.lateStart));
            result.lateFinish = Math.max(...children.map((child) => child.lateFinish));
            result.totalFloat = Math.min(...children.map((child) => child.totalFloat));
            result.freeFloat = Math.min(...children.map((child) => child.freeFloat));
            result.critical = children.some((child) => child.critical);
            const leaves = this.net.leavesOf(summary).filter((leaf) => this.results.has(leaf))
                .map((leaf) => this.results.get(leaf));
            const weight = leaves.reduce((total, leaf) => total + leaf.duration, 0);
            if (weight) {
                result.progress = leaves.reduce((total, leaf) => total + this.progress(leaf.id) * leaf.duration, 0) / weight;
            } else if (leaves.length) {
                result.progress = leaves.reduce((total, leaf) => total + this.progress(leaf.id), 0) / leaves.length;
            }
            result.duration = this.calendar(summary).workingBetween(result.earlyStart, result.earlyFinish);
            this.results.set(summary, result);
        }
    }

    progress(taskId) {
        return this.kinds.get(taskId) === "done" ? 100 : clampProgress(this.tasks.get(taskId).progress);
    }
}
