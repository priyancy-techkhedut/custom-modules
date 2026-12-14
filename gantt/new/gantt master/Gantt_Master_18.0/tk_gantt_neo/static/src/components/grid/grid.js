import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { Component, useRef } from "@odoo/owl";

import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { RULER_HEIGHT } from "@tk_gantt_neo/render/scene_builder";
import { userLocale } from "@tk_gantt_neo/utils/locale";

const UOM = { hour: _t("h"), day: _t("d"), week: _t("w") };
const DATE_FORMAT = { day: "2-digit", month: "short", year: "2-digit" };
const DATETIME_FORMAT = { day: "2-digit", month: "short", year: "2-digit", hour: "2-digit", minute: "2-digit" };
const MAX_AVATARS = 3;

/** Values of the built-in columns, by code (other columns come from task.extra). */
const BASE_VALUES = {
    wbs: (task) => task.wbs,
    name: (task) => task.name,
    start: (task) => task.start,
    finish: (task) => task.end,
    duration: (task) => task.duration,
    progress: (task) => task.progress,
    assignees: (task) => task.users,
    total_float: (task) => task.tf,
    free_float: (task) => task.ff,
    critical: (task) => (task.flags & FLAGS.CRITICAL) !== 0,
    constraint_date: (task) => task.constraintDate,
    deadline: (task) => task.deadline,
    early_start: (task) => task.es,
    late_finish: (task) => task.lf,
};

/**
 * The task grid (DOM, plan 6.3): only the visible rows exist, shifted to follow
 * the timeline's vertical scroll. Columns come from tk.gantt.column records.
 */
export class GanttNeoGrid extends Component {
    static template = "tk_gantt_neo.GanttNeoGrid";
    static props = ["gantt", "revision", "scrollY", "viewHeight", "selectedId", "selection", "hoverId", "columnWidths"];

    setup() {
        this.headerHeight = RULER_HEIGHT;
        this.scrollRef = useRef("scroll");
    }

    toggleLabel(task) {
        return this.isCollapsed(task) ? _t("Expand") : _t("Collapse");
    }

    get store() {
        return this.props.gantt.store;
    }

    get rowHeight() {
        return this.props.gantt.viewport.rowHeight;
    }

    get columns() {
        return this.props.gantt.visibleColumns;
    }

    get sheetWidth() {
        return this.columns.reduce((total, column) => total + column.width, 0);
    }

    /** Rows to render and their offset: the same window the timeline draws. */
    get visibleWindow() {
        const total = this.store.rows.length;
        const height = this.props.viewHeight || 600;
        const first = Math.max(0, Math.floor(this.props.scrollY / this.rowHeight) - 2);
        const last = Math.min(total - 1, Math.ceil((this.props.scrollY + height) / this.rowHeight) + 2);
        return {
            rows: this.store.rows.slice(first, last + 1),
            offset: first * this.rowHeight - this.props.scrollY,
        };
    }

    rowClass(task) {
        return {
            o_selected: (this.props.selection || []).includes(task.id),
            o_focused: task.id === this.props.selectedId,
            o_unscheduled: (task.flags & FLAGS.UNSCHEDULED) !== 0,
            o_hover: task.id === this.props.hoverId,
            o_summary: (task.flags & FLAGS.SUMMARY) !== 0,
            o_critical: (task.flags & FLAGS.CRITICAL) !== 0,
            o_done: (task.flags & FLAGS.DONE) !== 0,
        };
    }

    isCollapsed(task) {
        return this.store.collapsed.has(task.id);
    }

    isMilestone(task) {
        return (task.flags & FLAGS.MILESTONE) !== 0;
    }

    indent(task) {
        return `padding-inline-start: ${4 + task.depth * 16}px`;
    }

    value(task, column) {
        if (column.code in BASE_VALUES) {
            return BASE_VALUES[column.code](task);
        }
        if (column.code === "baseline_finish") {
            return this.store.baseline.get(task.id)?.[1] ?? null;
        }
        if (column.code === "finish_variance") {
            const baseline = this.store.baseline.get(task.id);
            const calendar = this.props.gantt.calendar(task.calendar);
            return baseline?.[1] && task.end && calendar ? calendar.workingDays(baseline[1], task.end) : null;
        }
        return this.store.extra(task, column.code);
    }

    /** Text of a cell (avatars and check boxes are drawn by the template). */
    text(task, column) {
        const value = this.value(task, column);
        if (value === null || value === undefined || value === "") {
            return "";
        }
        switch (column.formatter) {
            case "datetime":
                // the time matters when you look at hours and days, not at weeks and months
                return new Date(value * 1000).toLocaleString(userLocale(),
                    ["hour", "day"].includes(this.props.gantt.state.zoom) ? DATETIME_FORMAT : DATE_FORMAT);
            case "date":
                return new Date(value * 1000).toLocaleDateString(userLocale(), DATE_FORMAT);
            case "duration":
                return this.isMilestone(task) ? "0" : `${formatNumber(value)} ${UOM[task.uom] || ""}`;
            case "hours":
                return `${formatNumber(value)} h`;
            case "days":
                return `${formatNumber(value, 1)} ${UOM.day}`;
            case "percent":
                return `${Math.round(value)} %`;
            case "money":
                return formatMoney(value, this.store.meta.currency);
            case "boolean":
                return "";
            default:
                return String(value);
        }
    }

    cellTitle(task, column) {
        if (column.formatter === "datetime" || column.formatter === "date") {
            const value = this.value(task, column);
            return value ? new Date(value * 1000).toLocaleString(userLocale()) : "";
        }
        return this.text(task, column);
    }

    cellClass(task, column) {
        const value = this.value(task, column);
        return {
            [`o_gantt_neo_cell_${column.code}`]: true,
            [`text-${column.align}`]: column.align !== "start",
            // late (days) and over budget or behind (amounts: cost and schedule variances)
            o_negative: ["days", "money"].includes(column.formatter) && typeof value === "number" && value < 0,
        };
    }

    avatars(task) {
        const users = this.value(task, { code: "assignees" }) || [];
        return {
            shown: users.slice(0, MAX_AVATARS).map((id) => ({ id, name: this.store.users[id] || "" })),
            more: Math.max(0, users.length - MAX_AVATARS),
        };
    }

    // --- events --------------------------------------------------------

    onRowClick(ev, task) {
        this.props.gantt.select(task.id, { reveal: true, toggle: ev.ctrlKey || ev.metaKey, range: ev.shiftKey });
        this.props.gantt.focusChart();  // arrow keys, L, Ctrl + Z work from here on
    }

    onRowDblClick(task) {
        this.props.gantt.openTask(task.id);
    }

    onToggle(ev, task) {
        ev.stopPropagation();
        this.props.gantt.toggleRow(task.id);
    }

    onWheel(ev) {
        if (ev.deltaY && !ev.shiftKey) {
            ev.preventDefault();
            this.props.gantt.bus.trigger("scroll-by", { dy: ev.deltaY });
        }
    }

    onResizeStart(ev, column) {
        ev.preventDefault();
        ev.stopPropagation();
        const startX = ev.clientX;
        const startWidth = column.width;
        const sign = this.props.gantt.state.direction === "rtl" ? -1 : 1;
        const move = (event) => this.props.gantt.setColumnWidth(column.code, startWidth + sign * (event.clientX - startX));
        const up = () => {
            browser.removeEventListener("pointermove", move);
            browser.removeEventListener("pointerup", up);
        };
        browser.addEventListener("pointermove", move);
        browser.addEventListener("pointerup", up);
    }
}

const moneyFormats = new Map();
/** An amount in the project's currency, in the user's language ("1 234,50 €", "$1,234.50"). */
function formatMoney(value, currency = {}) {
    const key = `${userLocale()}|${currency.code}|${currency.digits}`;
    if (!moneyFormats.has(key)) {
        let format;
        try {
            format = new Intl.NumberFormat(userLocale(), {
                style: "currency", currency: currency.code || "USD",
                minimumFractionDigits: 0, maximumFractionDigits: currency.digits ?? 2,
            });
        } catch {
            format = new Intl.NumberFormat(userLocale(), { maximumFractionDigits: 2 });
        }
        moneyFormats.set(key, format);
    }
    return moneyFormats.get(key).format(value);
}

function formatNumber(value, digits = 2) {
    return Number(value).toLocaleString(userLocale(), { maximumFractionDigits: digits });
}
