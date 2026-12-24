import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { useBus } from "@web/core/utils/hooks";
import { Component, onMounted, onPatched, onWillUnmount, useRef, useState } from "@odoo/owl";

import { MoveTask, ResizeTask, SetProgress, SpanTask } from "@tk_gantt_neo/core/commands";
import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { pyRound } from "@tk_gantt_neo/engine/cpm";
import { alignToDevicePixels, CanvasTarget } from "@tk_gantt_neo/render/canvas_target";
import { buildBackground, buildContent, buildOverlay, buildRuler, hitLink, hitTest, RULER_HEIGHT, taskBox, tasksInRect }
    from "@tk_gantt_neo/render/scene_builder";
import { DAY } from "@tk_gantt_neo/utils/time_scale";
import { timeWords, userLocale } from "@tk_gantt_neo/utils/locale";

const UOM = { hour: _t("hours"), day: _t("days"), week: _t("weeks") };
const WHEEL_ZOOM = 0.0015;
const DRAG_THRESHOLD = 3;
const EDGE = 6;        // px at each end of a bar that resize instead of move
const AUTO_SCROLL = 24;

const DATE_OPTIONS = { weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" };

/**
 * The timeline (plan 6.3): a native scroll container sized to the whole plan,
 * with a sticky stage of two canvases repainted for what is visible: the chart
 * (grid, shading, bars, links, labels; opaque, so text gets the sharpest
 * smoothing) and the overlay (hover, selection, drags). The ruler is a third
 * canvas above it.
 *
 * Phase 4: direct manipulation. Drag a bar to move it, its ends to change the
 * start or the finish, the progress handle, or the link handle onto another
 * task; drag on empty space to select with a marquee; hold Space and drag to
 * pan. The selected bar gets DOM handles (bigger targets, keyboard users and
 * tests can reach them). Every change goes through the command bus.
 */
export class GanttNeoTimeline extends Component {
    static template = "tk_gantt_neo.GanttNeoTimeline";
    static props = ["gantt", "revision", "pxPerDay", "showCritical", "showLinks", "showBaseline", "showFloat",
                    "themeCode", "selectedId", "selection", "selectedLinkId", "hoverId", "canPlan", "flash",
                    "linkFrom", "linkTarget", "resourceId", "showDriving"];

    setup() {
        this.rulerHeight = RULER_HEIGHT;
        this.scrollerRef = useRef("scroller");
        this.contentRef = useRef("content");
        this.stageRef = useRef("stage");
        this.rulerRef = useRef("ruler");
        this.chartRef = useRef("chart");
        this.overlayRef = useRef("overlay");
        this.handlesRef = useRef("handles");
        this.tooltip = useState({ task: null, x: 0, y: 0, lines: null, title: "" });
        this.frame = null;
        this.dirty = { base: true, overlay: true };
        this.drawn = {};
        this.drag = null;
        this.interaction = 0;   // bumped on every drag step: the overlay repaints
        this.spaceDown = false;

        const bus = this.props.gantt.bus;
        useBus(bus, "zoom", ({ detail }) => this.zoomTo(detail.pxPerDay));
        useBus(bus, "zoom-step", ({ detail }) => this.zoomTo(null, detail.factor));
        useBus(bus, "scroll-to", ({ detail }) => this.scrollToTime(detail.ts));
        useBus(bus, "scroll-by", ({ detail }) => {
            if (detail.dy) {
                this.scrollerRef.el.scrollTop += detail.dy;
            }
            if (detail.dx) {
                this.scrollerRef.el.scrollLeft += this.viewport.rtl ? -detail.dx : detail.dx;
            }
        });
        useBus(bus, "fit", () => this.fit());
        useBus(bus, "reveal", ({ detail }) => this.reveal(detail.taskId));
        useBus(bus, "focus", () => this.scrollerRef.el?.focus({ preventScroll: true }));
        useBus(bus, "drop-task", ({ detail }) => this.dropTask(detail));

        this.onWindowKey = (ev) => this.onKey(ev);
        onMounted(() => {
            this.targets = {
                ruler: new CanvasTarget(this.rulerRef.el, { opaque: true }),
                chart: new CanvasTarget(this.chartRef.el, { opaque: true }),
                overlay: new CanvasTarget(this.overlayRef.el),
            };
            this.watchPixelRatio();
            this.resizeObserver = new ResizeObserver(() => this.onResize());
            this.resizeObserver.observe(this.scrollerRef.el);
            this.viewport.pxPerDay = this.props.pxPerDay;
            this.onResize();
            this.initialPosition();
            browser.addEventListener("keydown", this.onWindowKey, true);
            browser.addEventListener("keyup", this.onWindowKey, true);
        });
        onPatched(() => this.onPropsChanged());
        onWillUnmount(() => {
            this.resizeObserver?.disconnect();
            this.pixelRatioQuery?.removeEventListener("change", this.onPixelRatio);
            browser.removeEventListener("keydown", this.onWindowKey, true);
            browser.removeEventListener("keyup", this.onWindowKey, true);
            if (this.frame) {
                browser.cancelAnimationFrame(this.frame);
            }
        });
    }

    get viewport() {
        return this.props.gantt.viewport;
    }

    get store() {
        return this.props.gantt.store;
    }

    get selectionSet() {
        return new Set(this.props.selection || []);
    }

    // ------------------------------------------------------------------
    // size and position
    // ------------------------------------------------------------------

    onResize() {
        const scroller = this.scrollerRef.el;
        if (!scroller) {
            return;
        }
        this.viewport.width = scroller.clientWidth;
        this.viewport.height = scroller.clientHeight;
        const dpr = browser.devicePixelRatio || 1;
        const stage = this.stageRef.el;
        stage.style.width = `${this.viewport.width}px`;
        stage.style.height = `${this.viewport.height}px`;
        for (const name of ["chart", "overlay"]) {
            this.targets[name].resize(this.viewport.width, this.viewport.height, dpr);
        }
        this.targets.ruler.resize(this.viewport.width, RULER_HEIGHT, dpr);
        this.applyContentSize();
        this.schedulePaint();
    }

    applyContentSize() {
        const content = this.contentRef.el;
        const height = Math.max(this.store.rows.length * this.viewport.rowHeight + this.viewport.rowHeight,
                                this.viewport.height);
        content.style.width = `${this.viewport.contentWidth}px`;
        content.style.height = `${height}px`;
    }

    /** Write the viewport scroll into the scroll container (it echoes back through onScroll). */
    pushScroll() {
        this.viewport.clampScroll(this.store.rows.length + 1);
        const scroller = this.scrollerRef.el;
        // whole pixels: a fractional scroll puts the sticky canvases between device pixels (blur)
        scroller.scrollLeft = Math.round(this.viewport.toScrollLeft());
        scroller.scrollTop = Math.round(this.viewport.scrollY);
        this.schedulePaint();
    }

    /** A window moved to another screen, or the browser zoom changed: new device pixels. */
    watchPixelRatio() {
        this.pixelRatioQuery?.removeEventListener("change", this.onPixelRatio);
        this.onPixelRatio = () => {
            this.onResize();
            this.watchPixelRatio();
        };
        this.pixelRatioQuery = browser.matchMedia?.(`(resolution: ${browser.devicePixelRatio || 1}dppx)`);
        this.pixelRatioQuery?.addEventListener("change", this.onPixelRatio);
    }

    /** Keep the canvases on whole device pixels wherever the sticky stage lands (sub-pixel scroll, layout). */
    alignToDevicePixels() {
        const dpr = browser.devicePixelRatio || 1;
        alignToDevicePixels(this.stageRef.el, [this.chartRef.el, this.overlayRef.el], dpr);
        alignToDevicePixels(this.rulerRef.el.parentElement, [this.rulerRef.el], dpr);
    }

    initialPosition() {
        const gantt = this.props.gantt;
        const meta = this.store.meta;
        const target = gantt.initialScroll || null;
        if (target) {
            this.viewport.scrollToTime(target, this.viewport.rtl ? this.viewport.width : 0);
        } else {
            const [start] = this.store.span();
            const focus = meta.now > (start ?? meta.now) ? meta.now : start;
            this.viewport.scrollToTime(focus ?? meta.now, this.viewport.width * (this.viewport.rtl ? 0.75 : 0.25));
        }
        this.pushScroll();
    }

    onPropsChanged() {
        if (this.drawn.revision !== this.props.revision) {
            this.applyContentSize();
            this.pushScroll();  // the content may have grown at its start (reload)
        }
        this.schedulePaint();
    }

    // ------------------------------------------------------------------
    // zoom and navigation
    // ------------------------------------------------------------------

    zoomAt(factor, x) {
        this.viewport.zoomAt(factor, x);
        this.applyContentSize();
        this.pushScroll();
        this.props.gantt.onZoomed(this.viewport.pxPerDay);
    }

    /** Toolbar zoom: around the selected task if it is on screen, else the centre; never into emptiness. */
    zoomTo(pxPerDay, factor = null) {
        let anchor = this.viewport.width / 2;
        const selected = this.store.byId.get(this.props.selectedId);
        if (selected?.start) {
            const x = this.viewport.timeToX(selected.start);
            if (x >= 0 && x <= this.viewport.width) {
                anchor = x;
            }
        }
        this.zoomAt(factor ?? pxPerDay / this.viewport.pxPerDay, anchor);
        this.keepInView();
    }

    /** If no bar of the visible rows is on screen, scroll to the earliest one. */
    keepInView() {
        const [first, last] = this.viewport.visibleRows(this.store.rows.length, 0);
        const [from, to] = this.viewport.visibleTimeRange();
        let earliest = null;
        for (let row = first; row <= last; row++) {
            const task = this.store.rows[row];
            if (!task?.start) {
                continue;
            }
            if (task.start <= to && (task.end || task.start) >= from) {
                return;
            }
            earliest = earliest === null ? task.start : Math.min(earliest, task.start);
        }
        if (earliest !== null) {
            const width = this.viewport.width;
            this.viewport.scrollToTime(earliest, this.viewport.rtl ? width * 0.92 : width * 0.08);
            this.pushScroll();
        }
    }

    scrollToTime(ts) {
        if (!ts) {
            return;
        }
        this.viewport.scrollToTime(ts, this.viewport.width * (this.viewport.rtl ? 0.75 : 0.25));
        this.pushScroll();
    }

    fit() {
        const [start, end] = this.store.span();
        if (start === null) {
            return;
        }
        this.viewport.fit(start, end);
        this.applyContentSize();
        this.pushScroll();
        this.props.gantt.onZoomed(this.viewport.pxPerDay);
    }

    /** Bring a task's row and bar into view. */
    reveal(taskId) {
        const row = this.store.rowOf.get(taskId);
        const task = this.store.byId.get(taskId);
        if (row === undefined || !task) {
            return;
        }
        const { rowHeight, height, width } = this.viewport;
        if (row * rowHeight < this.viewport.scrollY || (row + 1) * rowHeight > this.viewport.scrollY + height) {
            this.viewport.scrollY = Math.max(0, row * rowHeight - height / 3);
        }
        if (task.start) {
            const x1 = this.viewport.timeToX(task.start);
            const x2 = this.viewport.timeToX(task.end || task.start);
            if (Math.max(x1, x2) < 0 || Math.min(x1, x2) > width) {
                this.viewport.scrollToTime(task.start, this.viewport.rtl ? width - 80 : 80);
            }
        }
        this.pushScroll();
    }

    // ------------------------------------------------------------------
    // snapping: to working time, by a step that suits the zoom
    // ------------------------------------------------------------------

    get snapStep() {
        const pxPerDay = this.viewport.pxPerDay;
        return pxPerDay >= 200 ? 900 : pxPerDay >= 40 ? 3600 : DAY;
    }

    /** Seconds the pointer moved along time since the drag began. */
    timeDelta(x) {
        const dx = x - this.drag.x0;
        return (this.viewport.rtl ? -dx : dx) / this.viewport.pxPerSecond;
    }

    stepped(from, delta) {
        const step = this.snapStep;
        if (step === DAY) {
            return from + Math.round(delta / DAY) * DAY;  // whole days: the time of day stays
        }
        return Math.round((from + delta) / step) * step;
    }

    snapStart(task, moment) {
        const calendar = this.props.gantt.taskCalendar(task);
        return task.flags & FLAGS.MILESTONE ? calendar.snapInstant(moment) : calendar.snapForward(moment);
    }

    snapEnd(task, moment) {
        return this.props.gantt.taskCalendar(task).snapBackward(moment);
    }

    endAfterMove(task, start) {
        const seconds = task.flags & FLAGS.MILESTONE ? 0 : pyRound((task.hours || 0) * 3600);
        return seconds ? this.props.gantt.taskCalendar(task).addWorking(start, seconds) : start;
    }

    // ------------------------------------------------------------------
    // pointer
    // ------------------------------------------------------------------

    pointer(ev) {
        const rect = this.stageRef.el.getBoundingClientRect();
        const x = ev.clientX - rect.left;
        const y = ev.clientY - rect.top;
        return { x, y, hit: hitTest(this.store, this.viewport, x, y, { withBaseline: this.props.showBaseline }) };
    }

    /** What pressing at x on a bar does: "start" / "end" edge, or "move" (links: the DOM handle, or L). */
    zoneOf(task, row, x) {
        const box = taskBox(this.store, this.viewport, task, row, this.props.showBaseline);
        if (!box) {
            return null;
        }
        const gantt = this.props.gantt;
        const width = Math.abs(box.x2 - box.x1);
        const fromStart = Math.abs(x - box.x1);
        const fromEnd = Math.abs(x - box.x2);
        if (width > 3 * EDGE && fromEnd <= EDGE && gantt.can(task, "end")) {
            return "end";
        }
        if (width > 3 * EDGE && fromStart <= EDGE && gantt.can(task, "start")) {
            return "start";
        }
        return gantt.can(task, "move") ? "move" : null;
    }

    onPointerDown(ev) {
        if (ev.button !== 0 || this.drag) {
            return;
        }
        const gantt = this.props.gantt;
        this.scrollerRef.el.focus({ preventScroll: true });
        const { x, y, hit } = this.pointer(ev);
        const handle = ev.target.closest?.("[data-handle]")?.dataset.handle;
        let mode = null;
        let task = hit?.task || null;
        if (this.spaceDown) {
            mode = "pan";
        } else if (handle && this.props.selectedId) {
            task = this.store.byId.get(this.props.selectedId);
            mode = handle;
        } else if (hit?.onBar) {
            mode = this.zoneOf(hit.task, hit.row, x) || "select";
        } else if (hit && !gantt.state.linkFrom && this.pointerOnLink(x, y)) {
            mode = "link-select";
        } else {
            mode = ev.shiftKey || ev.ctrlKey || ev.metaKey || !hit ? "select" : "marquee";
        }
        this.drag = {
            mode, task, x0: x, y0: y, x, y, moved: false, pointerId: ev.pointerId,
            toggle: ev.ctrlKey || ev.metaKey, range: ev.shiftKey,
            scrollX: this.viewport.scrollX, scrollY: this.viewport.scrollY,
            ghosts: null,
        };
        if (["move", "start", "end", "progress", "link", "pan", "marquee"].includes(mode)) {
            ev.preventDefault();
            this.capture(ev.pointerId, true);
        }
    }

    pointerOnLink(x, y) {
        return this.props.showLinks && hitLink(this.store, this.viewport, x, y, { withBaseline: this.props.showBaseline });
    }

    onPointerMove(ev) {
        const { x, y, hit } = this.pointer(ev);
        const drag = this.drag;
        if (!drag) {
            this.hover(x, y, hit);
            return;
        }
        drag.x = x;
        drag.y = y;
        if (!drag.moved && Math.abs(x - drag.x0) < DRAG_THRESHOLD && Math.abs(y - drag.y0) < DRAG_THRESHOLD) {
            return;
        }
        drag.moved = true;
        this.autoScroll(x, y);
        switch (drag.mode) {
            case "move":
                this.dragMove(drag, x);
                break;
            case "start":
            case "end":
                this.dragEdge(drag, x);
                break;
            case "progress":
                this.dragProgress(drag, x);
                break;
            case "link":
                this.dragLink(drag, x, y, hit);
                break;
            case "marquee":
                drag.marquee = { x1: drag.x0, y1: drag.y0 - (this.viewport.scrollY - drag.scrollY), x2: x, y2: y };
                break;
            case "pan":
                this.scrollerRef.el.scrollLeft = this.viewport.rtl
                    ? -(drag.scrollX + (x - drag.x0)) : drag.scrollX - (x - drag.x0);
                this.scrollerRef.el.scrollTop = drag.scrollY - (y - drag.y0);
                break;
        }
        this.interaction++;
        this.schedulePaint();
    }

    hover(x, y, hit) {
        const gantt = this.props.gantt;
        gantt.setHover(hit ? hit.task.id : null);
        let cursor = "";
        if (this.spaceDown) {
            cursor = "grab";
        } else if (hit?.onBar) {
            const zone = this.zoneOf(hit.task, hit.row, x);
            cursor = zone === "start" || zone === "end" ? "ew-resize" : zone === "move" ? "grab" : "";
        } else if (hit && this.pointerOnLink(x, y)) {
            cursor = "pointer";
        }
        this.scrollerRef.el.style.cursor = cursor;
        if (hit?.onBar) {
            Object.assign(this.tooltip, { task: hit.task, x, y, lines: null, title: "" });
        } else if (this.tooltip.task) {
            this.tooltip.task = null;
        }
    }

    /** Tasks a drag moves: the selection when the pressed bar is part of it. */
    movedTasks(task) {
        const selection = this.selectionSet;
        const ids = selection.has(task.id) && selection.size > 1 ? [...selection] : [task.id];
        return ids.map((id) => this.store.byId.get(id)).filter((one) => this.props.gantt.can(one, "move") && one.start);
    }

    dragMove(drag, x) {
        const delta = this.timeDelta(x);
        drag.ghosts = new Map();
        for (const task of this.movedTasks(drag.task)) {
            const start = this.snapStart(task, this.stepped(task.start, delta));
            drag.ghosts.set(task.id, { start, end: this.endAfterMove(task, start) });
        }
        this.dragTooltip(drag, drag.ghosts.get(drag.task.id));
    }

    dragEdge(drag, x) {
        const task = drag.task;
        const delta = this.timeDelta(x);
        const calendar = this.props.gantt.taskCalendar(task);
        let { start, end } = task;
        if (drag.mode === "end") {
            end = this.snapEnd(task, this.stepped(task.end, delta));
            end = Math.max(end, calendar.addWorking(start, Math.min(3600, this.snapStep)));
        } else {
            start = this.snapStart(task, this.stepped(task.start, delta));
            start = Math.min(start, calendar.subWorking(end, Math.min(3600, this.snapStep)));
        }
        drag.ghosts = new Map([[task.id, { start, end }]]);
        this.dragTooltip(drag, { start, end });
    }

    dragProgress(drag, x) {
        const task = drag.task;
        const x1 = this.viewport.timeToX(task.start);
        const x2 = this.viewport.timeToX(task.end);
        const ratio = (x - x1) / (x2 - x1 || 1);
        const progress = Math.round(Math.min(Math.max(ratio, 0), 1) * 20) * 5;
        drag.ghosts = new Map([[task.id, { start: task.start, end: task.end, progress }]]);
        this.tooltip.task = task;
        Object.assign(this.tooltip, { x, y: drag.y, title: task.name, lines: [[_t("% Complete"), `${progress} %`]] });
    }

    dragLink(drag, x, y, hit) {
        const task = drag.task;
        const row = this.store.rowOf.get(task.id);
        const box = row !== undefined && taskBox(this.store, this.viewport, task, row, this.props.showBaseline);
        if (!box) {
            return;
        }
        drag.rubber = { x1: box.x2, y1: box.y, x2: x, y2: y };
        drag.target = null;
        if (hit && hit.task.id !== task.id) {
            const check = this.props.gantt.checkLink(task.id, hit.task.id);
            drag.target = { id: hit.task.id, ok: check.ok, reason: check.reason, type: this.linkType(drag, hit, x) };
            Object.assign(this.tooltip, {
                task: hit.task, x, y, title: `${task.name} → ${hit.task.name}`,
                lines: [[_t("Link"), check.ok ? drag.target.type.toUpperCase() : check.reason]],
            });
        } else {
            this.tooltip.task = null;
        }
    }

    /** From the finish (link handle) into the start half of a bar: FS; into its finish half: FF. */
    linkType(drag, hit, x) {
        const box = taskBox(this.store, this.viewport, hit.task, hit.row, this.props.showBaseline);
        if (!box || !hit.onBar) {
            return "fs";
        }
        return Math.abs(x - box.x2) < Math.abs(x - box.x1) ? "ff" : "fs";
    }

    dragTooltip(drag, dates) {
        if (!dates) {
            return;
        }
        const format = (ts) => new Date(ts * 1000).toLocaleString(userLocale(), DATE_OPTIONS);
        const lines = [[_t("Start"), format(dates.start)], [_t("Finish"), format(dates.end)]];
        if (drag.ghosts.size > 1) {
            lines.push([_t("Tasks"), String(drag.ghosts.size)]);
        }
        Object.assign(this.tooltip, { task: drag.task, x: drag.x, y: drag.y, title: drag.task.name, lines });
    }

    /** Near the edges while dragging: scroll a little. */
    autoScroll(x, y) {
        if (!["move", "start", "end", "link", "marquee"].includes(this.drag.mode)) {
            return;
        }
        const scroller = this.scrollerRef.el;
        const { width, height } = this.viewport;
        const dx = x < AUTO_SCROLL ? -12 : x > width - AUTO_SCROLL ? 12 : 0;
        const dy = y < AUTO_SCROLL ? -12 : y > height - AUTO_SCROLL ? 12 : 0;
        if (dx) {
            const before = scroller.scrollLeft;
            scroller.scrollLeft += dx;
            this.drag.x0 -= scroller.scrollLeft - before;  // the content moved under the pointer
        }
        if (dy) {
            scroller.scrollTop += dy;
        }
    }

    onPointerUp(ev) {
        const drag = this.drag;
        if (!drag) {
            return;
        }
        this.drag = null;
        this.capture(drag.pointerId, false);
        this.tooltip.task = null;
        const gantt = this.props.gantt;
        if (!drag.moved) {
            this.click(drag, ev);
        } else if (drag.mode === "move" && drag.ghosts?.size) {
            const commands = [...drag.ghosts].filter(([id, dates]) => dates.start !== this.store.byId.get(id).start)
                .map(([id, dates]) => new MoveTask(id, dates.start));
            if (!this.selectionSet.has(drag.task.id)) {
                gantt.select(drag.task.id);
            }
            gantt.execute(commands);
        } else if ((drag.mode === "start" || drag.mode === "end") && drag.ghosts) {
            const task = drag.task;
            const dates = drag.ghosts.get(task.id);
            if (drag.mode === "end" && dates.end !== task.end) {
                gantt.execute([new ResizeTask(task.id, dates.end)]);
            } else if (drag.mode === "start" && dates.start !== task.start) {
                gantt.execute([new SpanTask(task.id, dates.start, task.end)]);
            }
        } else if (drag.mode === "progress" && drag.ghosts) {
            const progress = drag.ghosts.get(drag.task.id).progress;
            if (progress !== drag.task.progress) {
                gantt.execute([new SetProgress(drag.task.id, progress)]);
            }
        } else if (drag.mode === "link") {
            if (drag.target?.ok) {
                gantt.addLink(drag.task.id, drag.target.id, drag.target.type);
            } else if (drag.target) {
                gantt.announce(drag.target.reason);
            }
        } else if (drag.mode === "marquee" && drag.marquee) {
            gantt.selectMany(tasksInRect(this.store, this.viewport, drag.marquee, this.props.showBaseline));
        }
        this.interaction++;
        this.schedulePaint();
    }

    onPointerCancel() {
        this.cancelDrag();
    }

    /** Keep the pointer events while dragging, even outside the chart (synthetic pointers cannot be captured). */
    capture(pointerId, on) {
        try {
            if (on) {
                this.scrollerRef.el.setPointerCapture(pointerId);
            } else {
                this.scrollerRef.el.releasePointerCapture(pointerId);
            }
        } catch {
            // no such active pointer (tests, a pointer already released): events still bubble here
        }
    }

    cancelDrag() {
        if (this.drag) {
            this.capture(this.drag.pointerId, false);
            this.drag = null;
            this.tooltip.task = null;
            this.interaction++;
            this.schedulePaint();
        }
    }

    click(drag, ev) {
        const gantt = this.props.gantt;
        const { x, y, hit } = this.pointer(ev);
        if (drag.mode === "link-select") {
            gantt.selectLink(this.pointerOnLink(x, y)?.id ?? null);
            return;
        }
        gantt.select(hit ? hit.task.id : null, { toggle: drag.toggle, range: drag.range });
    }

    onPointerLeave() {
        if (!this.drag) {
            this.props.gantt.setHover(null);
            this.tooltip.task = null;
        }
    }

    onDblClick(ev) {
        const { hit } = this.pointer(ev);
        if (hit) {
            this.props.gantt.openTask(hit.task.id);
        }
    }

    onScroll() {
        const scroller = this.scrollerRef.el;
        this.viewport.fromScrollLeft(scroller.scrollLeft);
        this.viewport.scrollY = scroller.scrollTop;
        if (!this.drag) {
            this.tooltip.task = null;
        }
        this.schedulePaint();
    }

    onWheel(ev) {
        if (!(ev.ctrlKey || ev.metaKey)) {
            return;  // plain wheel and trackpad: native scrolling
        }
        ev.preventDefault();
        const rect = this.stageRef.el.getBoundingClientRect();
        this.zoomAt(Math.exp(-ev.deltaY * WHEEL_ZOOM), ev.clientX - rect.left);
    }

    /** Space held: drag pans. Escape: drop the drag in progress. */
    onKey(ev) {
        if (ev.key === "Escape" && this.drag && ev.type === "keydown") {
            ev.preventDefault();
            ev.stopPropagation();
            this.cancelDrag();
            return;
        }
        if (ev.key !== " " || ev.target.closest?.("input, textarea, select, button")) {
            return;
        }
        const inside = this.scrollerRef.el?.contains(document.activeElement);
        if (ev.type === "keydown" && inside) {
            ev.preventDefault();
            this.spaceDown = true;
            this.scrollerRef.el.style.cursor = "grab";
        } else if (ev.type === "keyup" && this.spaceDown) {
            this.spaceDown = false;
            this.scrollerRef.el.style.cursor = "";
        }
    }

    /** A task dropped from the unscheduled inbox: scheduled where it lands. */
    dropTask({ taskId, clientX, clientY }) {
        const rect = this.stageRef.el.getBoundingClientRect();
        if (clientX < rect.left || clientX > rect.right || clientY < rect.top || clientY > rect.bottom) {
            return;
        }
        const task = this.store.byId.get(taskId);
        const moment = this.viewport.xToTime(clientX - rect.left);
        this.props.gantt.scheduleTask(taskId, this.snapStart(task, this.stepped(moment, 0)));
    }

    // ------------------------------------------------------------------
    // painting
    // ------------------------------------------------------------------

    get baseSignature() {
        return [this.props.revision, this.props.showCritical, this.props.showLinks, this.props.showBaseline,
                this.props.showFloat, this.props.themeCode, this.viewport.pxPerDay, this.viewport.scrollX,
                this.viewport.scrollY, this.viewport.width, this.viewport.height].join("|");
    }

    get overlaySignature() {
        return [this.baseSignature, this.props.hoverId, this.props.selectedId, (this.props.selection || []).join(","),
                this.props.selectedLinkId, this.props.flash, this.props.linkFrom, this.props.linkTarget,
                this.props.resourceId, this.props.showDriving, this.interaction].join("|");
    }

    schedulePaint() {
        if (this.baseSignature !== this.drawn.signature) {
            this.dirty.base = true;
        }
        if (this.overlaySignature !== this.drawn.overlay) {
            this.dirty.overlay = true;
        }
        if ((this.dirty.base || this.dirty.overlay) && !this.frame) {
            this.frame = browser.requestAnimationFrame(() => this.draw());
        }
    }

    draw() {
        this.frame = null;
        if (!this.targets || !this.viewport.width) {
            return;
        }
        const theme = this.props.gantt.theme;
        const measureText = (text, size, weight) => this.targets.chart.measureText(text, size, weight);
        const options = {
            measureText,
            showCritical: this.props.showCritical,
            showLinks: this.props.showLinks,
            showBaseline: this.props.showBaseline,
            showFloat: this.props.showFloat,
            calendarKey: this.store.meta.calendar,
            now: this.store.meta.now,
            locale: userLocale(),
            words: timeWords(),
        };
        if (this.dirty.base) {
            const ruler = buildRuler(this.viewport, theme, options);
            this.targets.ruler.paint(ruler.list);
            this.targets.chart.paint(buildBackground(this.store, this.viewport, theme, { ...options, ticks: ruler.ticks }));
            this.targets.chart.paint(buildContent(this.store, this.viewport, theme, options), { clear: false });
            this.dirty.base = false;
        }
        this.alignToDevicePixels();
        this.targets.overlay.paint(buildOverlay(this.store, this.viewport, theme, this.overlayOptions()));
        this.dirty.overlay = false;
        this.drawn = { revision: this.props.revision, signature: this.baseSignature, overlay: this.overlaySignature };
        this.placeHandles();
        this.props.gantt.onTimelineScroll(this.viewport.scrollY, this.viewport.height);
        this.props.gantt.bus.trigger("timeline-drawn");  // the workload heatmap follows the scroll and zoom
    }

    overlayOptions() {
        const drag = this.drag;
        const gantt = this.props.gantt;
        const options = {
            hoverId: this.props.hoverId,
            selectedId: this.props.selectedId,
            selection: this.selectionSet,
            linkId: this.props.selectedLinkId,
            showBaseline: this.props.showBaseline,
            flash: gantt.flashIds,
            highlight: this.props.resourceId ? gantt.resourceTasks : null,
            driving: this.props.showDriving ? gantt.drivingPath : null,
        };
        if (drag?.moved) {
            options.ghosts = drag.ghosts;
            options.marquee = drag.marquee;
            if (drag.mode === "link") {
                options.rubber = drag.rubber;
                options.targetId = drag.target?.id ?? null;
                options.targetValid = drag.target?.ok ?? true;
            }
        }
        if (this.props.linkFrom && this.props.linkTarget) {
            const check = gantt.checkLink(this.props.linkFrom, this.props.linkTarget);
            options.targetId = this.props.linkTarget;
            options.targetValid = check.ok;
        }
        return options;
    }

    /** DOM handles over the selected bar (plan 6.3: selection handles are DOM). */
    placeHandles() {
        const el = this.handlesRef.el;
        if (!el) {
            return;
        }
        const task = this.store.byId.get(this.props.selectedId);
        const row = task ? this.store.rowOf.get(task.id) : undefined;
        const box = row !== undefined && !this.drag?.moved && taskBox(this.store, this.viewport, task, row, this.props.showBaseline);
        if (!box || !this.props.canPlan || this.props.linkFrom) {
            el.style.display = "none";
            return;
        }
        const geometry = box.geometry;
        const left = Math.min(box.x1, box.x2);
        const right = Math.max(box.x1, box.x2);
        const gantt = this.props.gantt;
        el.style.display = "";
        el.style.left = `${left}px`;
        el.style.top = `${geometry.barTop}px`;
        el.style.width = `${Math.max(right - left, 2)}px`;
        el.style.height = `${geometry.barHeight}px`;
        el.style.setProperty("--progress", `${task.flags & FLAGS.DONE ? 100 : task.progress}%`);
        for (const handle of el.querySelectorAll("[data-handle]")) {
            handle.hidden = !gantt.can(task, handle.dataset.handle === "move" ? "move" : handle.dataset.handle);
        }
    }

    // ------------------------------------------------------------------
    // tooltip
    // ------------------------------------------------------------------

    get tooltipStyle() {
        const width = 260;
        const { x, y } = this.tooltip;
        let left = x + 14;
        if (left + width > this.viewport.width) {
            left = Math.max(4, x - width - 14);
        }
        const top = Math.min(y + 16, Math.max(4, this.viewport.height - 150));
        return `left: ${left}px; top: ${top}px; width: ${width}px`;
    }

    get tooltipTitle() {
        return this.tooltip.title || this.tooltip.task?.name || "";
    }

    get tooltipLines() {
        if (this.tooltip.lines) {
            return this.tooltip.lines;
        }
        const task = this.tooltip.task;
        if (!task) {
            return [];
        }
        const date = (ts) => (ts ? new Date(ts * 1000).toLocaleString(userLocale(), DATE_OPTIONS) : "—");
        const lines = [
            [_t("Start"), date(task.start)],
            [_t("Finish"), date(task.end)],
        ];
        if (!(task.flags & FLAGS.SUMMARY) && !(task.flags & FLAGS.MILESTONE)) {
            lines.push([_t("Duration"), `${task.duration} ${UOM[task.uom] || ""}`]);
        }
        lines.push([_t("% Complete"), `${Math.round(task.flags & FLAGS.DONE ? 100 : task.progress)} %`]);
        lines.push([_t("Total Float"), `${task.tf} ${UOM.day}`]);
        if (task.deadline) {
            lines.push([_t("Deadline"), date(task.deadline)]);
        }
        return lines;
    }

    get tooltipBadges() {
        const task = this.tooltip.task;
        if (!task || this.tooltip.lines) {
            return [];
        }
        const badges = [];
        if (task.flags & FLAGS.CRITICAL) {
            badges.push({ label: _t("Critical"), css: "text-bg-danger" });
        }
        if (task.flags & FLAGS.NEGATIVE) {
            badges.push({ label: _t("Negative float"), css: "text-bg-danger" });
        }
        if (task.flags & FLAGS.LATE) {
            badges.push({ label: _t("Late"), css: "text-bg-warning" });
        }
        if (task.flags & FLAGS.MANUAL) {
            badges.push({ label: _t("Manual"), css: "text-bg-secondary" });
        }
        if (task.flags & FLAGS.DONE) {
            badges.push({ label: _t("Done"), css: "text-bg-success" });
        }
        return badges;
    }
}
