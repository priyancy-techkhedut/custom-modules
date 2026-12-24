import { _t } from "@web/core/l10n/translation";
import { localization } from "@web/core/l10n/localization";
import { useBus } from "@web/core/utils/hooks";
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, onWillUpdateProps, useRef, useState } from "@odoo/owl";

import { AssignResource, MoveTask, RemoveAssignment, RemoveLink, ResizeTask, SetProgress, SetTask, UpdateAssignment,
         UpdateLink } from "@tk_gantt_neo/core/commands";
import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { userLocale } from "@tk_gantt_neo/utils/locale";
import { GanttDateTimeInput } from "./date_time_input";

const { DateTime } = luxon;

export const CONSTRAINTS = [
    ["asap", _t("As Soon As Possible")],
    ["alap", _t("As Late As Possible")],
    ["snet", _t("Start No Earlier Than")],
    ["snlt", _t("Start No Later Than")],
    ["fnet", _t("Finish No Earlier Than")],
    ["fnlt", _t("Finish No Later Than")],
    ["mso", _t("Must Start On")],
    ["mfo", _t("Must Finish On")],
];
const DATED = new Set(["snet", "snlt", "fnet", "fnlt", "mso", "mfo"]);
let nextId = 0;  // ids for <label for>: one set per panel
export const LINK_TYPES = [
    ["fs", _t("Finish to Start")],
    ["ss", _t("Start to Start")],
    ["ff", _t("Finish to Finish")],
    ["sf", _t("Start to Finish")],
];
export const DURATION_UNITS = [["hour", _t("Hours")], ["day", _t("Days")], ["week", _t("Weeks")]];
export const LAG_UNITS = [...DURATION_UNITS, ["percent", _t("% of predecessor")]];

/**
 * The inspector (plan 12, Phase 4 item 8): the selected task or link, with
 * inline editors. Every change is a command, so it is previewed at once,
 * saved, and can be undone like a drag.
 */
export class GanttNeoInspector extends Component {
    static template = "tk_gantt_neo.GanttNeoInspector";
    static components = { DateTimeInput: GanttDateTimeInput };
    static props = ["gantt", "revision", "selectedId", "selectedLinkId", "canPlan"];

    setup() {
        this.uid = `o_gantt_neo_inspector_${++nextId}`;
        this.constraints = CONSTRAINTS;
        this.linkTypes = LINK_TYPES;
        this.durationUnits = DURATION_UNITS;
        this.lagUnits = LAG_UNITS;
        // the user's date format, to the minute (planning has no use for seconds)
        this.dateTimeFormat = localization.dateTimeFormat.replace(/:ss/, "");
        this.nameRef = useRef("name");
        this.choices = useState({ list: [] });
        this.history = useState({ taskId: null, entries: [] });
        this.orm = useService("orm");
        onWillStart(async () => {
            if (this.props.canPlan) {
                this.choices.list = await this.props.gantt.loadResourceChoices();
            }
            this.loadHistory(this.props);
        });
        onWillUpdateProps((next) => {
            if (next.selectedId !== this.props.selectedId || next.revision !== this.props.revision) {
                this.loadHistory(next);
            }
        });
        useBus(this.props.gantt.bus, "inspect", () => {
            // Enter on the chart: straight to the first field
            requestAnimationFrame(() => this.nameRef.el?.focus());
        });
    }

    get store() {
        return this.props.gantt.store;
    }

    get currentTask() {
        return this.store.byId.get(this.props.selectedId) || null;
    }

    get currentLink() {
        const link = this.store.linkById.get(this.props.selectedLinkId);
        return link ? { ...link, from: this.store.byId.get(link.pred), to: this.store.byId.get(link.succ) } : null;
    }

    get readonly() {
        return !this.props.canPlan || !!this.props.gantt.state.conflict;
    }

    can(what) {
        return !this.readonly && this.props.gantt.can(this.currentTask, what);
    }

    get isSummary() {
        return !!(this.currentTask?.flags & FLAGS.SUMMARY);
    }

    /** Done or locked: the scheduler keeps it where it is. */
    get isFixed() {
        return !!(this.currentTask?.flags & (FLAGS.DONE | FLAGS.LOCKED));
    }

    get isMilestone() {
        return !!(this.currentTask?.flags & FLAGS.MILESTONE);
    }

    get mode() {
        return this.currentTask?.flags & FLAGS.MANUAL ? "manual" : "auto";
    }

    get isDated() {
        return DATED.has(this.currentTask?.constraint);
    }

    get badges() {
        const flags = this.currentTask?.flags || 0;
        return [
            [FLAGS.CRITICAL, _t("Critical"), "text-bg-danger"],
            [FLAGS.NEGATIVE, _t("Negative float"), "text-bg-danger"],
            [FLAGS.LATE, _t("Late"), "text-bg-warning"],
            [FLAGS.DONE, _t("Done"), "text-bg-success"],
            [FLAGS.STARTED, _t("Started"), "text-bg-info"],
            [FLAGS.LOCKED, _t("Locked"), "text-bg-secondary"],
            [FLAGS.UNSCHEDULED, _t("Unscheduled"), "text-bg-light"],
        ].filter(([flag]) => flags & flag).map(([, label, css]) => ({ label, css }));
    }

    date(ts) {
        return ts ? DateTime.fromSeconds(ts) : false;
    }

    get isEffort() {
        return !!(this.currentTask?.flags & FLAGS.EFFORT);
    }

    /** The people and equipment on the task. */
    assignments() {
        const store = this.store;
        return (store.assignmentsByTask.get(this.props.selectedId) || []).map((assignment) => ({
            ...assignment, resource: store.resources.get(assignment.resource) || { name: "?", type: "user" },
        })).sort((a, b) => a.resource.name.localeCompare(b.resource.name));
    }

    /** Who can still be added. */
    get freeResources() {
        const taken = new Set((this.store.assignmentsByTask.get(this.props.selectedId) || []).map((a) => a.resource));
        return this.choices.list.filter((resource) => !taken.has(resource.id));
    }

    onAssign(ev) {
        const resourceId = Number(ev.target.value);
        ev.target.value = "";
        if (resourceId) {
            const choice = this.choices.list.find((resource) => resource.id === resourceId);
            if (choice && !this.store.resources.has(resourceId)) {
                // known to the store before the server answers (the workload shows it at once)
                this.store.resources.set(resourceId, { id: resourceId, name: choice.name, type: choice.resource_type,
                                                       user: false, calendar: false });
            }
            this.execute([new AssignResource({ task: this.currentTask.id, resource: resourceId, units: 100 })]);
        }
    }

    onUnits(assignment, ev) {
        const units = parseFloat(ev.target.value);
        if (Number.isFinite(units) && units > 0 && units !== assignment.units) {
            this.execute([new UpdateAssignment(assignment.id, units)]);
        }
    }

    unassign(assignment) {
        this.execute([new RemoveAssignment(assignment.id)]);
    }

    onEffort(ev) {
        this.execute([new SetTask(this.currentTask.id, { effort_driven: ev.target.checked }, { label: _t("Effort driven") })]);
    }

    /** The task's last changes (planners read the change log). */
    async loadHistory({ selectedId, canPlan }) {
        if (!canPlan || !selectedId) {
            this.history.taskId = null;
            this.history.entries = [];
            return;
        }
        const entries = await this.orm.silent.call("tk.gantt.payload", "gantt_neo_history", [selectedId, 6])
            .catch(() => []);
        if (this.props.selectedId === selectedId || this.history.taskId === null) {
            this.history.taskId = selectedId;
            this.history.entries = entries;
        }
    }

    when(ts) {
        return new Date(ts * 1000).toLocaleString(userLocale(), { day: "numeric", month: "short", hour: "2-digit",
                                                                minute: "2-digit" });
    }

    predecessors() {
        return (this.store.incoming.get(this.props.selectedId) || [])
            .map((link) => ({ ...link, other: this.store.byId.get(link.pred) }));
    }

    successors() {
        return (this.store.outgoing.get(this.props.selectedId) || [])
            .map((link) => ({ ...link, other: this.store.byId.get(link.succ) }));
    }

    // --- edits -----------------------------------------------------------

    execute(commands) {
        this.props.gantt.execute(commands);
    }

    onName(ev) {
        const name = ev.target.value.trim();
        if (name && name !== this.currentTask.name) {
            this.execute([new SetTask(this.currentTask.id, { name }, { label: _t("Rename") })]);
        }
    }

    onMode(ev) {
        this.execute([new SetTask(this.currentTask.id, { mode: ev.target.value }, { label: _t("Schedule mode") })]);
    }

    onStart(value) {
        const start = value ? Math.round(value.toSeconds()) : null;
        if (start && start !== this.currentTask.start) {
            this.execute([new MoveTask(this.currentTask.id, start)]);
        }
    }

    onFinish(value) {
        const end = value ? Math.round(value.toSeconds()) : null;
        if (end && end !== this.currentTask.end && (!this.currentTask.start || end >= this.currentTask.start)) {
            this.execute([new ResizeTask(this.currentTask.id, end)]);
        }
    }

    onDuration(ev) {
        const duration = parseFloat(ev.target.value);
        if (Number.isFinite(duration) && duration >= 0 && duration !== this.currentTask.duration) {
            this.execute([new SetTask(this.currentTask.id, { duration }, { label: _t("Duration") })]);
        }
    }

    onUom(ev) {
        this.execute([new SetTask(this.currentTask.id, { uom: ev.target.value }, { label: _t("Duration unit") })]);
    }

    onProgress(ev) {
        const value = parseFloat(ev.target.value);
        if (Number.isFinite(value) && value !== this.currentTask.progress) {
            this.execute([new SetProgress(this.currentTask.id, value)]);
        }
    }

    onConstraint(ev) {
        const constraint = ev.target.value;
        const values = { constraint };
        if (DATED.has(constraint)) {
            values.constraint_date = this.currentTask.constraintDate || this.currentTask.start || this.store.meta.now;
        } else {
            values.constraint_date = false;
        }
        this.execute([new SetTask(this.currentTask.id, values, { label: _t("Constraint") })]);
    }

    onConstraintDate(value) {
        if (value) {
            this.execute([new SetTask(this.currentTask.id, { constraint_date: Math.round(value.toSeconds()) },
                                      { label: _t("Constraint date") })]);
        }
    }

    onDeadline(value) {
        this.execute([new SetTask(this.currentTask.id, { deadline: value ? Math.round(value.toSeconds()) : false },
                                  { label: _t("Deadline") })]);
    }

    onLinkValue(link, key, ev) {
        let value = ev.target.value;
        if (key === "lag") {
            value = parseFloat(value);
            if (!Number.isFinite(value)) {
                return;
            }
        }
        if (value !== link[key]) {
            this.execute([new UpdateLink(link.id, { [key]: value })]);
        }
    }

    removeLink(link) {
        this.execute([new RemoveLink(link.id)]);
    }

    selectTask(task) {
        if (task) {
            this.props.gantt.select(task.id, { reveal: true });
        }
    }

    open() {
        this.props.gantt.openTask(this.currentTask.id);
    }
}
