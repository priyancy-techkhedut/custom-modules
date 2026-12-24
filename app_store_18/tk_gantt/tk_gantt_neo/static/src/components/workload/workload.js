import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { useBus } from "@web/core/utils/hooks";
import { Component, onMounted, onPatched, onWillUnmount, useRef, useState } from "@odoo/owl";

import { alignToDevicePixels, CanvasTarget } from "@tk_gantt_neo/render/canvas_target";
import { buildWorkload, loadOf, WORKLOAD_ROW, workloadHit, workloadUnit } from "@tk_gantt_neo/render/workload_builder";
import { userLocale } from "@tk_gantt_neo/utils/locale";

const PERIOD = {
    day: { weekday: "short", day: "numeric", month: "short" },
    week: { day: "numeric", month: "short" },
    month: { month: "long", year: "numeric" },
};

/**
 * The workload pane (plan 12, Phase 5 item 2): the resources of the plan on the left, a
 * heatmap under the timeline on the right, scrolled with it. Click a resource to see its
 * tasks on the chart; hover a cell for the hours and the tasks behind them.
 */
export class GanttNeoWorkload extends Component {
    static template = "tk_gantt_neo.GanttNeoWorkload";
    static props = ["gantt", "revision", "themeCode", "resourceId", "height"];

    setup() {
        this.rowHeight = WORKLOAD_ROW;
        this.listRef = useRef("list");
        this.canvasRef = useRef("canvas");
        this.stageRef = useRef("stage");
        this.tooltip = useState({ lines: null, title: "", x: 0, y: 0 });
        this.scrollY = 0;
        this.hover = null;
        this.frame = null;
        useBus(this.props.gantt.bus, "timeline-drawn", () => this.schedulePaint());
        onMounted(() => {
            this.target = new CanvasTarget(this.canvasRef.el, { opaque: true });
            this.resizeObserver = new ResizeObserver(() => this.schedulePaint());
            this.resizeObserver.observe(this.stageRef.el);
            this.schedulePaint();
        });
        onPatched(() => this.schedulePaint());
        onWillUnmount(() => {
            this.resizeObserver?.disconnect();
            if (this.frame) {
                browser.cancelAnimationFrame(this.frame);
            }
        });
    }

    kindLabel(resource) {
        return resource.type === "material" ? _t("Equipment") : _t("Person");
    }

    overLabel(hours) {
        return _t("Over-allocated by %s h in this plan", hours);
    }

    get workload() {
        return this.props.gantt.workload;
    }

    get viewport() {
        return this.props.gantt.viewport;
    }

    get rows() {
        const viewport = this.viewport;
        this.workload.cover(viewport.origin, viewport.end);
        return this.workload.rows();
    }

    /** Over-allocated hours of a resource over the whole plan. */
    over(resource) {
        return Math.round(this.workload.over(resource.id, 0, this.workload.days.length));
    }

    /** Capacity and demand of each resource over the plan's days, for tests: {id: [capacity h, demand h]}. */
    get totals() {
        const meta = this.props.gantt.store.meta;
        const workload = this.workload;
        const rows = this.rows;  // first: it sets the days up
        if (!meta.project_start || !meta.project_finish) {
            return "{}";
        }
        const from = Math.max(0, workload.dayIndex(meta.project_start));
        const to = workload.dayIndex(meta.project_finish - 1) + 1;
        const totals = {};
        for (const resource of rows) {
            const sum = workload.sum(resource.id, from, to);
            totals[resource.id] = [Math.round((sum.capacity ?? -1) * 100) / 100, Math.round(sum.demand * 100) / 100];
        }
        return JSON.stringify(totals);
    }

    schedulePaint() {
        if (!this.frame) {
            this.frame = browser.requestAnimationFrame(() => this.draw());
        }
    }

    draw() {
        this.frame = null;
        const stage = this.stageRef.el;
        if (!stage || !this.target) {
            return;
        }
        const width = this.viewport.width || stage.clientWidth;
        const height = stage.clientHeight;
        this.target.resize(width, height, browser.devicePixelRatio || 1);
        const rows = this.rows;
        this.target.paint(buildWorkload(this.workload, this.viewport, this.props.gantt.theme, {
            rows, scrollY: this.scrollY, height, selectedId: this.props.resourceId, hover: this.hover,
        }));
        alignToDevicePixels(stage, [this.canvasRef.el], browser.devicePixelRatio || 1);
    }

    onListScroll() {
        this.scrollY = this.listRef.el.scrollTop;
        this.schedulePaint();
    }

    onWheel(ev) {
        if (ev.deltaY && !(ev.ctrlKey || ev.metaKey)) {
            ev.preventDefault();
            this.listRef.el.scrollTop += ev.deltaY;
        }
    }

    selectResource(resource) {
        this.props.gantt.selectResource(this.props.resourceId === resource.id ? null : resource.id);
    }

    onPointerMove(ev) {
        const rect = this.stageRef.el.getBoundingClientRect();
        const x = ev.clientX - rect.left;
        const y = ev.clientY - rect.top;
        const hit = workloadHit(this.workload, this.viewport, this.rows, x, y, this.scrollY);
        const key = hit ? { resourceId: hit.resource.id, bucket: hit.bucket.start } : null;
        if (JSON.stringify(key) !== JSON.stringify(this.hover)) {
            this.hover = key;
            this.schedulePaint();
        }
        if (!hit) {
            this.tooltip.lines = null;
            return;
        }
        const { resource, bucket } = hit;
        const sum = this.workload.sum(resource.id, bucket.from, bucket.to);
        const unit = workloadUnit(this.viewport.pxPerDay);
        const format = (value) => `${Math.round(value * 10) / 10} h`;
        const lines = [
            [_t("Available"), sum.capacity === null ? _t("no limit") : format(sum.capacity)],
            [_t("Planned"), format(sum.demand)],
        ];
        const load = loadOf(sum);
        if (load.ratio !== null && !load.empty) {
            lines.push([_t("Load"), `${Math.round(load.ratio * 100)} %`]);
        }
        if (sum.other > 0.01) {
            lines.push([_t("Other projects"), format(sum.other)]);
        }
        for (const { task, hours, units } of this.workload.tasksOn(resource.id, bucket.from, bucket.to).slice(0, 6)) {
            lines.push([task.name, `${format(hours)}${units !== 100 ? ` (${units} %)` : ""}`]);
        }
        const start = new Date(bucket.start * 1000).toLocaleDateString(userLocale(), PERIOD[unit]);
        Object.assign(this.tooltip, {
            title: `${resource.name} · ${unit === "week" ? _t("week of %s", start) : start}`,
            lines, over: load.over, x, y,
        });
    }

    onPointerLeave() {
        this.hover = null;
        this.tooltip.lines = null;
        this.schedulePaint();
    }

    get tooltipStyle() {
        const width = 280;
        const stageWidth = this.stageRef.el?.clientWidth || 800;
        let left = this.tooltip.x + 14;
        if (left + width > stageWidth) {
            left = Math.max(4, this.tooltip.x - width - 14);
        }
        return `left: ${left}px; bottom: 8px; width: ${width}px`;
    }

    onResizeStart(ev) {
        ev.preventDefault();
        const startY = ev.clientY;
        const startHeight = this.props.height;
        const move = (event) => this.props.gantt.setWorkloadHeight(startHeight - (event.clientY - startY));
        const up = () => {
            browser.removeEventListener("pointermove", move);
            browser.removeEventListener("pointerup", up);
        };
        browser.addEventListener("pointermove", move);
        browser.addEventListener("pointerup", up);
    }
}
