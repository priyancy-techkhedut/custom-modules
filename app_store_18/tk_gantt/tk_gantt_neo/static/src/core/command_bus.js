/**
 * Execute, undo, redo (plan 6.4). Nothing changes the schedule except through here.
 *
 *  1. execute: the commands change the store and the preview schedules at once
 *     (optimistic: the screen answers in the same frame);
 *  2. the batch goes to the server (one call at a time; edits made meanwhile wait
 *     and go together in the next call);
 *  3. the answer is the truth: rows replace the guess, differences flash amber;
 *  4. a conflict pauses everything until the user picks Reload or Keep mine;
 *     an error reloads the plan and says why.
 *
 * Undo runs the inverse commands through the same path, so an undo is saved
 * like any edit. Stacks hold 100 steps and are cleared when the project changes.
 */
const LIMIT = 100;
const TOLERANCE = 60;  // seconds: server and browser agree when within a minute

export class CommandBus {
    /**
     * @param {object} options
     * @param {import("@tk_gantt_neo/core/gantt_store").GanttStore} options.store
     * @param {object} options.preview SchedulePreview
     * @param {(commands, options) => Promise<object>} options.send gantt_neo_write for the open project
     * @param {object} options.context {calendar(task), perUnit(task, uom)}
     * @param {object} options.hooks {changed(), saved(result), conflict(info), failed(error), announce(text)}
     */
    constructor({ store, preview, send, context, hooks = {} }) {
        this.store = store;
        this.preview = preview;
        this.send = send;
        this.hooks = hooks;
        this.aliases = new Map();  // link id -> id it became (created on the server, or again by an undo)
        this.assignmentAliases = new Map();  // the same for assignments
        this.ctx = {
            store, ...context,
            resolveLink: (id) => this.resolveLink(id),
            resolveAssignment: (id) => this.resolve(this.assignmentAliases, id),
        };
        this.reset();
    }

    reset() {
        this.undoStack = [];
        this.redoStack = [];
        this.queue = [];
        this.inFlight = null;
        this.paused = null;
        this.stats = { writes: 0, exact: 0 };
        this.idleWaiters = [];
    }

    get pending() {
        return this.queue.length + (this.inFlight ? this.inFlight.length : 0) + (this.paused ? 1 : 0);
    }

    get canUndo() {
        return this.undoStack.length > 0 && !this.paused;
    }

    get canRedo() {
        return this.redoStack.length > 0 && !this.paused;
    }

    resolveLink(id) {
        return this.resolve(this.aliases, id);
    }

    resolve(aliases, id) {
        let current = id;
        for (let guard = 0; aliases.has(current) && guard < 100; guard++) {
            current = aliases.get(current);
        }
        return current;
    }

    // ------------------------------------------------------------------
    // execute / undo / redo
    // ------------------------------------------------------------------

    /**
     * @param {object[]} commands
     * @param {object} [options] {label, record: false for undo/redo}
     */
    execute(commands, { label = null, record = true } = {}) {
        commands = commands.filter(Boolean);
        if (!commands.length || this.paused) {
            return null;
        }
        const entry = { commands, label: label || commands[0].label, time: Date.now() };
        this.applyEntry(entry);
        if (record) {
            this.record(entry);
            this.redoStack = [];
        }
        this.queue.push(entry);
        this.hooks.changed?.();
        this.flush();
        return entry;
    }

    applyEntry(entry) {
        const seeds = new Set();
        for (const command of entry.commands) {
            for (const taskId of command.apply(this.ctx)) {
                seeds.add(taskId);
            }
        }
        const moved = this.preview.run(seeds);
        entry.touched = new Set([...seeds, ...moved]);
        entry.predicted = new Map();
        for (const taskId of entry.touched) {
            const task = this.store.byId.get(taskId);
            if (task) {
                entry.predicted.set(taskId, [task.start, task.end]);
            }
        }
        this.store.revision++;
    }

    /** One undo step for quick repeats (arrow keys, a nudge in a field). */
    record(entry) {
        const last = this.undoStack[this.undoStack.length - 1];
        if (last && last.commands.length === 1 && entry.commands.length === 1 && entry.time - last.time < 1000) {
            const merged = last.commands[0].merge(entry.commands[0]);
            if (merged) {
                this.undoStack[this.undoStack.length - 1] = { ...entry, commands: [merged] };
                return;
            }
        }
        this.undoStack.push(entry);
        if (this.undoStack.length > LIMIT) {
            this.undoStack.shift();
        }
    }

    undo() {
        if (!this.canUndo) {
            return null;
        }
        const entry = this.undoStack.pop();
        const inverse = entry.commands.slice().reverse().filter((command) => command.before || command.id)
            .map((command) => command.inverse());
        this.redoStack.push(entry);
        this.hooks.announce?.(`${entry.label}: undone`);
        return this.execute(inverse, { label: entry.label, record: false });
    }

    redo() {
        if (!this.canRedo) {
            return null;
        }
        const entry = this.redoStack.pop();
        const done = this.execute(entry.commands, { label: entry.label, record: false });
        if (done) {
            this.undoStack.push(entry);
        }
        this.hooks.announce?.(`${entry.label}: done again`);
        return done;
    }

    // ------------------------------------------------------------------
    // server
    // ------------------------------------------------------------------

    async flush({ force = false } = {}) {
        if (this.inFlight || (this.paused && !force) || !this.queue.length) {
            this.settle();
            return;
        }
        const batch = this.queue.splice(0);
        this.inFlight = batch;
        const commands = batch.flatMap((entry) => entry.commands.map((command) => command.toRpc(this.ctx)));
        const versions = {};
        for (const command of commands) {
            if (command.task) {
                versions[command.task] = this.store.byId.get(command.task)?.version ?? 0;
            }
        }
        const touched = [...new Set(batch.flatMap((entry) => [...entry.touched]))].filter((id) => id > 0);
        let result;
        try {
            result = await this.send(commands, { versions, touched, force });
        } catch (error) {
            this.inFlight = null;
            this.drop([...batch, ...this.queue.splice(0)]);
            this.hooks.failed?.(error);
            this.settle();
            return;
        }
        this.inFlight = null;
        if (result.conflict) {
            // nothing was applied: wait for the user (Reload, or Keep mine = the same batch, forced)
            this.paused = { batch, result };
            this.hooks.conflict?.(result);
            return;
        }
        this.reconcile(batch, result);
        this.hooks.saved?.(result);
        if (this.queue.length) {
            this.flush();
        } else {
            this.settle();
        }
    }

    /** Keep mine: send the paused batch again, without the version check. */
    keepMine() {
        if (!this.paused) {
            return;
        }
        const { batch } = this.paused;
        this.paused = null;
        this.queue.unshift(...batch);
        this.flush({ force: true });
    }

    /** Reload: forget the paused batch and what waited behind it. */
    discard() {
        if (!this.paused) {
            return;
        }
        this.drop([...this.paused.batch, ...this.queue.splice(0)]);
        this.paused = null;
        this.settle();
    }

    /** Entries the server never applied leave the undo stack (also when merged into an earlier step). */
    drop(entries) {
        const gone = new Set(entries);
        const commands = new Set(entries.flatMap((entry) => entry.commands));
        this.undoStack = this.undoStack.filter(
            (entry) => !gone.has(entry) && !entry.commands.some((command) => commands.has(command)));
        this.redoStack = [];
    }

    /** Server rows replace the guess; count and flash what the guess got wrong. */
    reconcile(batch, result) {
        const store = this.store;
        for (const [ref, id] of Object.entries(result.link_refs || {})) {
            const temporary = Number(ref);
            this.aliases.set(temporary, id);
            store.renameLink(temporary, id);
            for (const entry of batch) {
                for (const command of entry.commands) {
                    if (command.id === temporary && command.replaces !== null && command.replaces !== undefined) {
                        this.aliases.set(command.replaces, id);
                    }
                }
            }
        }
        for (const [ref, id] of Object.entries(result.assignment_refs || {})) {
            const temporary = Number(ref);
            this.assignmentAliases.set(temporary, id);
            store.renameAssignment(temporary, id);
            for (const entry of batch) {
                for (const command of entry.commands) {
                    if (command.id === temporary && command.replaces !== null && command.replaces !== undefined
                            && command.assignment) {
                        this.assignmentAliases.set(command.replaces, id);
                    }
                }
            }
        }
        if (result.resources?.length) {
            store.applyResourceRows(result.resources);
            if (result.resources.some((row) => row[store.resourceColumns.calendar]
                    && !store.calendars[row[store.resourceColumns.calendar]])) {
                result.reload = true;  // a new resource with a calendar the browser has not got: load it
            }
        }
        if (result.users) {
            Object.assign(store.users, result.users);
        }
        if (result.removed_links?.length) {
            store.removeLinks(result.removed_links);
        }
        if (result.links?.length) {
            store.applyLinkRows(result.links);
        }
        const predicted = new Map();
        for (const entry of batch) {
            for (const [taskId, dates] of entry.predicted) {
                predicted.set(taskId, dates);
            }
        }
        // tasks a waiting edit changed again keep the browser's dates until that edit's answer
        const waiting = new Set(this.queue.flatMap((entry) => [...entry.touched]));
        const tc = store.taskColumns;
        const wrong = [];
        for (const row of result.tasks || []) {
            const taskId = row[tc.id];
            if (waiting.has(taskId)) {
                continue;
            }
            const task = store.byId.get(taskId);
            const guess = predicted.get(taskId) || (task ? [task.start, task.end] : null);
            if (guess && (far(guess[0], row[tc.start]) || far(guess[1], row[tc.end]))) {
                wrong.push(taskId);
            }
        }
        const unknown = store.applyRows(result.tasks || [], { keep: waiting });
        if (result.assignment_tasks?.length) {
            store.replaceAssignments(result.assignment_tasks, result.assignments || [], { keep: waiting });
        }
        store.refreshSpan();
        store.revision++;
        this.stats.writes++;
        if (!wrong.length) {
            this.stats.exact++;
        }
        result.corrected = wrong;
        result.unknown = unknown;
    }

    /** Resolves when nothing is waiting or on its way. */
    idle() {
        if (!this.pending) {
            return Promise.resolve();
        }
        return new Promise((resolve) => this.idleWaiters.push(resolve));
    }

    settle() {
        if (!this.pending) {
            const waiters = this.idleWaiters.splice(0);
            for (const resolve of waiters) {
                resolve();
            }
        }
        this.hooks.changed?.();
    }
}

function far(a, b) {
    return Math.abs((a || 0) - (b || 0)) > TOLERANCE;
}
