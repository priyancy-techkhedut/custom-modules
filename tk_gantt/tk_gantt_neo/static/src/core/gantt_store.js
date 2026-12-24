/**
 * The schedule in the browser: decoded payload (plan 6.5), outline rows,
 * expand/collapse. Plain JS on purpose: 10,000 tasks must not become reactive
 * proxies. Components watch a small revision counter instead.
 */

/** Task flags (payload bitmask). Keep in sync with models/tk_gantt_payload.py. */
export const FLAGS = {
    SUMMARY: 1,
    MILESTONE: 2,
    CRITICAL: 4,
    LATE: 8,
    UNSCHEDULED: 16,
    LOCKED: 32,
    MANUAL: 64,
    DONE: 128,
    STARTED: 256,
    NEGATIVE: 512,
    EFFORT: 1024,
};

export const SCHEMA = 1;

export class GanttStore {
    constructor() {
        this.loadId = 0;  // one per payload: caches built from it (calendars, time off) start again
        this.reset();
    }

    reset() {
        this.tasks = [];            // outline order
        this.byId = new Map();
        this.links = [];
        this.linkById = new Map();
        this.outgoing = new Map();  // task id -> links
        this.incoming = new Map();
        this.externals = new Map(); // tasks of other projects linked to these (fixed for the scheduler)
        this.externalLinks = [];
        this.structure = 0;         // bumped when links change: the scheduler preview rebuilds its graph
        // workload (Phase 5)
        this.resources = new Map();       // id -> {id, name, type, user, calendar}
        this.assignments = new Map();     // id -> {id, task, resource, units}
        this.assignmentsByTask = new Map();
        this.assignmentsByResource = new Map();
        this.resourceTimes = {};          // resource id -> {gaps: [[s, e]]} | {intervals: [[s, e]]}
        this.otherLoad = {};              // resource id -> [[start, end, units, calendar]]
        this.staffing = 0;                // bumped when assignments change: the workload recomputes
        this.baseline = new Map();  // task id -> [start, end]
        this.calendars = {};
        this.users = {};
        this.meta = {};
        this.columns = [];
        this.extraIndex = {};
        this.collapsed = new Set();
        this.rows = [];             // visible tasks, in order
        this.rowOf = new Map();     // task id -> row index
        this.revision = 0;
    }

    /** Decode a payload of positional arrays. */
    load(payload) {
        if (payload.schema !== SCHEMA) {
            throw new Error(`Gantt Master payload schema ${payload.schema} is not ${SCHEMA}: reload the page.`);
        }
        const collapsed = this.collapsed;
        const structure = this.structure;
        this.loadId++;
        this.reset();
        this.collapsed = collapsed;
        this.structure = structure + 1;
        this.taskColumns = indexOf(payload.task_columns);
        this.linkColumns = indexOf(payload.link_columns);
        for (const row of payload.tasks) {
            const task = { ...decodeTask(row, this.taskColumns), depth: 0, children: [] };
            this.tasks.push(task);
            this.byId.set(task.id, task);
        }
        for (const task of this.tasks) {
            const parent = task.parent && this.byId.get(task.parent);
            if (parent) {
                parent.children.push(task.id);
                task.depth = parent.depth + 1;  // parents come first in outline order
            } else {
                task.parent = false;
            }
        }
        for (const row of payload.links) {
            const link = decodeLink(row, this.linkColumns);
            if (this.byId.has(link.pred) && this.byId.has(link.succ)) {
                this.links.push(link);
            }
        }
        const ec = indexOf(payload.external_columns || []);
        for (const row of payload.externals || []) {
            this.externals.set(row[ec.id], {
                id: row[ec.id], start: row[ec.start], end: row[ec.end], calendar: row[ec.calendar] || false,
                name: row[ec.name],
            });
        }
        for (const row of payload.external_links || []) {
            this.externalLinks.push(decodeLink(row, this.linkColumns));
        }
        this.indexLinks();
        this.resourceColumns = indexOf(payload.resource_columns || []);
        this.assignmentColumns = indexOf(payload.assignment_columns || []);
        this.applyResourceRows(payload.resources || []);
        for (const row of payload.assignments || []) {
            const assignment = decodeAssignment(row, this.assignmentColumns);
            this.assignments.set(assignment.id, assignment);
        }
        this.indexAssignments();
        this.resourceTimes = payload.resource_times || {};
        this.otherLoad = payload.other_load || {};
        for (const [taskId, start, end] of payload.baseline || []) {
            this.baseline.set(taskId, [start, end]);
        }
        this.calendars = payload.calendars || {};
        this.users = payload.users || {};
        this.meta = payload.meta || {};
        this.columns = payload.columns || [];
        this.extraIndex = Object.fromEntries((payload.extra_columns || []).map((code, index) => [code, index]));
        this.rebuildRows();
        return this;
    }

    // ------------------------------------------------------------------
    // edits (Phase 4): optimistic changes, then the server's rows
    // ------------------------------------------------------------------

    indexLinks() {
        this.outgoing = new Map();
        this.incoming = new Map();
        this.linkById = new Map();
        for (const link of this.links) {
            this.linkById.set(link.id, link);
            push(this.outgoing, link.pred, link);
            push(this.incoming, link.succ, link);
        }
    }

    addLink(link) {
        this.links.push({ driving: false, lag: 0, uom: "day", mode: "working", type: "fs", ...link });
        this.indexLinks();
        this.structure++;
    }

    removeLink(linkId) {
        const index = this.links.findIndex((link) => link.id === linkId);
        if (index < 0) {
            return null;
        }
        const [link] = this.links.splice(index, 1);
        this.indexLinks();
        this.structure++;
        return link;
    }

    updateLink(linkId, values) {
        const link = this.linkById.get(linkId);
        if (link) {
            Object.assign(link, values);
            this.structure++;
        }
        return link;
    }

    /** A link created in the browser got its id from the server. */
    renameLink(oldId, newId) {
        const link = this.linkById.get(oldId);
        if (link && !this.linkById.has(newId)) {
            link.id = newId;
            this.indexLinks();
        }
    }

    /** Link rows from the server (created, or driving changed). */
    applyLinkRows(rows) {
        for (const row of rows) {
            const link = decodeLink(row, this.linkColumns);
            const current = this.linkById.get(link.id);
            if (current) {
                Object.assign(current, link);
            } else if (this.byId.has(link.pred) && this.byId.has(link.succ)) {
                this.links.push(link);
                this.structure++;
            }
        }
        this.indexLinks();
    }

    removeLinks(ids) {
        const gone = new Set(ids);
        const before = this.links.length;
        this.links = this.links.filter((link) => !gone.has(link.id));
        if (this.links.length !== before) {
            this.indexLinks();
            this.structure++;
        }
    }

    /**
     * Task rows from the server (TASK_COLUMNS). `keep`: ids whose dates the browser must keep for now
     * (a later edit is still on its way); their version is taken anyway.
     * Returns the ids of tasks the store does not know (a reload is needed).
     */
    applyRows(rows, { keep = new Set() } = {}) {
        const unknown = [];
        for (const row of rows) {
            const values = decodeTask(row, this.taskColumns);
            const task = this.byId.get(values.id);
            if (!task) {
                unknown.push(values.id);
                continue;
            }
            if (values.wbs === null || values.wbs === undefined) {
                delete values.wbs;
            }
            if ((values.parent || false) !== (task.parent || false)) {
                unknown.push(values.id);  // moved in the outline: only a reload places it
            }
            delete values.parent;
            if (keep.has(values.id)) {
                task.version = values.version;
                continue;
            }
            Object.assign(task, values);
        }
        this.revision++;
        return unknown;
    }

    /** Project start / finish guides after dates moved. */
    refreshSpan() {
        const [start, end] = this.span();
        if (start !== null) {
            this.meta.project_finish = end;
            this.meta.project_start = Math.min(this.meta.project_start ?? start, start);
        }
    }

    // ------------------------------------------------------------------
    // assignments (Phase 5)
    // ------------------------------------------------------------------

    indexAssignments() {
        this.assignmentsByTask = new Map();
        this.assignmentsByResource = new Map();
        for (const assignment of this.assignments.values()) {
            push(this.assignmentsByTask, assignment.task, assignment);
            push(this.assignmentsByResource, assignment.resource, assignment);
        }
        this.staffing++;
    }

    applyResourceRows(rows) {
        this.resourcesVersion = (this.resourcesVersion || 0) + 1;
        const rc = this.resourceColumns;
        for (const row of rows) {
            this.resources.set(row[rc.id], {
                id: row[rc.id], name: row[rc.name], type: row[rc.type] || "user", user: row[rc.user] || false,
                calendar: row[rc.calendar] || false,
            });
        }
    }

    /** Total units % on a task (effort-driven work = duration x units). */
    unitsOf(taskId) {
        return (this.assignmentsByTask.get(taskId) || []).reduce((total, assignment) => total + assignment.units, 0);
    }

    addAssignment(assignment) {
        this.assignments.set(assignment.id, { units: 100, ...assignment });
        this.indexAssignments();
    }

    removeAssignment(assignmentId) {
        const assignment = this.assignments.get(assignmentId);
        if (assignment) {
            this.assignments.delete(assignmentId);
            this.indexAssignments();
        }
        return assignment || null;
    }

    updateAssignment(assignmentId, values) {
        const assignment = this.assignments.get(assignmentId);
        if (assignment) {
            Object.assign(assignment, values);
            this.indexAssignments();
        }
        return assignment || null;
    }

    renameAssignment(oldId, newId) {
        const assignment = this.assignments.get(oldId);
        if (assignment && !this.assignments.has(newId)) {
            this.assignments.delete(oldId);
            assignment.id = newId;
            this.assignments.set(newId, assignment);
            this.indexAssignments();
        }
    }

    /** The server's assignments of these tasks replace the browser's (rows: ASSIGNMENT_COLUMNS). */
    replaceAssignments(taskIds, rows, { keep = new Set() } = {}) {
        const tasks = new Set(taskIds.filter((id) => !keep.has(id)));
        for (const [id, assignment] of [...this.assignments]) {
            if (tasks.has(assignment.task)) {
                this.assignments.delete(id);
            }
        }
        for (const row of rows) {
            const assignment = decodeAssignment(row, this.assignmentColumns);
            if (tasks.has(assignment.task)) {
                this.assignments.set(assignment.id, assignment);
            }
        }
        this.indexAssignments();
    }

    /** Value of a grid column sent in the task's extra values (by column code). */
    extra(task, code) {
        const index = this.extraIndex[code];
        return index === undefined ? null : task.extra[index] ?? null;
    }

    has(task, flag) {
        return (task.flags & flag) !== 0;
    }

    /** Visible rows: the outline, without the children of collapsed tasks. */
    rebuildRows() {
        const rows = [];
        const hiddenUnder = new Set();
        for (const task of this.tasks) {
            if (task.parent && hiddenUnder.has(task.parent)) {
                hiddenUnder.add(task.id);
                continue;
            }
            rows.push(task);
            if (this.collapsed.has(task.id) && task.children.length) {
                hiddenUnder.add(task.id);
            }
        }
        this.rows = rows;
        this.rowOf = new Map(rows.map((task, index) => [task.id, index]));
        this.revision++;
    }

    toggle(taskId) {
        if (this.collapsed.has(taskId)) {
            this.collapsed.delete(taskId);
        } else if (this.byId.get(taskId)?.children.length) {
            this.collapsed.add(taskId);
        }
        this.rebuildRows();
    }

    expandAll() {
        this.collapsed.clear();
        this.rebuildRows();
    }

    /** Collapse every task deeper than `level` (0 = show top-level tasks only). */
    collapseTo(level = 0) {
        this.collapsed = new Set(this.tasks.filter((t) => t.children.length && t.depth >= level).map((t) => t.id));
        this.rebuildRows();
    }

    /** [earliest start, latest finish] of scheduled tasks. */
    span() {
        let start = Infinity;
        let end = -Infinity;
        for (const task of this.tasks) {
            if (task.start) {
                start = Math.min(start, task.start);
            }
            if (task.end) {
                end = Math.max(end, task.end);
            }
        }
        return start <= end ? [start, end] : [null, null];
    }
}

function decodeTask(row, tc) {
    return {
        id: row[tc.id],
        parent: row[tc.parent] || false,
        wbs: row[tc.wbs],
        name: row[tc.name],
        start: row[tc.start] || null,
        end: row[tc.end] || null,
        duration: row[tc.duration] || 0,
        uom: row[tc.uom] || "day",
        hours: row[tc.hours] || 0,
        progress: row[tc.progress] || 0,
        flags: row[tc.flags] || 0,
        color: row[tc.color] || "",
        users: row[tc.users] || [],
        tf: row[tc.tf] || 0,
        ff: row[tc.ff] || 0,
        deadline: row[tc.deadline] || null,
        calendar: row[tc.calendar] || false,
        project: row[tc.project] || false,
        es: row[tc.es] || null,
        lf: row[tc.lf] || null,
        constraint: row[tc.constraint] || "asap",
        constraintDate: row[tc.constraint_date] || null,
        actualStart: row[tc.actual_start] || null,
        actualFinish: row[tc.actual_finish] || null,
        version: row[tc.version] || 0,
        levelStart: row[tc.level_start] || null,
        extra: row[tc.extra] || [],
    };
}

function decodeAssignment(row, ac) {
    return { id: row[ac.id], task: row[ac.task], resource: row[ac.resource], units: row[ac.units] ?? 100 };
}

function decodeLink(row, lc) {
    return {
        id: row[lc.id], pred: row[lc.pred], succ: row[lc.succ], type: row[lc.type] || "fs",
        lag: row[lc.lag] || 0, uom: row[lc.uom] || "day", driving: !!row[lc.driving], mode: row[lc.mode] || "working",
    };
}

function indexOf(columns) {
    const index = {};
    columns.forEach((name, position) => {
        index[name] = position;
    });
    return new Proxy(index, { get: (target, name) => (name in target ? target[name] : -1) });
}

function push(map, key, value) {
    const list = map.get(key);
    if (list) {
        list.push(value);
    } else {
        map.set(key, [value]);
    }
}
