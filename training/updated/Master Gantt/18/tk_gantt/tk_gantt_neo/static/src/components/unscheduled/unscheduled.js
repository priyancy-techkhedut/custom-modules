import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { Component, useState } from "@odoo/owl";

import { FLAGS } from "@tk_gantt_neo/core/gantt_store";

const UOM = { hour: _t("h"), day: _t("d"), week: _t("w") };

/**
 * The unscheduled inbox (plan 12, Phase 4 item 9): tasks without dates.
 * Drag one onto the chart to schedule it where it lands, or press its
 * calendar button to schedule it today.
 */
export class GanttNeoInbox extends Component {
    static template = "tk_gantt_neo.GanttNeoInbox";
    static props = ["gantt", "revision", "canPlan"];

    setup() {
        this.ghost = useState({ task: null, x: 0, y: 0 });
    }

    /** What a screen reader says on the "today" button (translated). */
    scheduleLabel(task) {
        return _t("Schedule %s today", task.name);
    }

    get tasks() {
        return this.props.gantt.store.tasks.filter((task) => task.flags & FLAGS.UNSCHEDULED);
    }

    duration(task) {
        if (task.flags & FLAGS.MILESTONE) {
            return _t("Milestone");
        }
        return task.duration ? `${task.duration} ${UOM[task.uom] || ""}` : _t("no duration");
    }

    schedule(task) {
        this.props.gantt.scheduleTask(task.id);
    }

    select(task) {
        this.props.gantt.select(task.id, { reveal: true });
    }

    onPointerDown(ev, task) {
        if (ev.button !== 0 || !this.props.canPlan || ev.target.closest("button")) {
            return;
        }
        ev.preventDefault();
        const startX = ev.clientX;
        const startY = ev.clientY;
        let dragging = false;
        const move = (event) => {
            if (!dragging && Math.hypot(event.clientX - startX, event.clientY - startY) < 4) {
                return;
            }
            dragging = true;
            Object.assign(this.ghost, { task, x: event.clientX, y: event.clientY });
        };
        const up = (event) => {
            browser.removeEventListener("pointermove", move);
            browser.removeEventListener("pointerup", up);
            this.ghost.task = null;
            if (dragging) {
                this.props.gantt.bus.trigger("drop-task", { taskId: task.id, clientX: event.clientX, clientY: event.clientY });
            } else {
                this.select(task);
            }
        };
        browser.addEventListener("pointermove", move);
        browser.addEventListener("pointerup", up);
    }

    get ghostStyle() {
        return `left: ${this.ghost.x + 8}px; top: ${this.ghost.y + 8}px`;
    }
}
