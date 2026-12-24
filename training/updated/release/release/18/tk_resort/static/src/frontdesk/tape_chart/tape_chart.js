/**
 * Tape chart: units × dates with every stay as a bar. Drag a bar to move it (other dates, other unit),
 * drag its right edge to extend or shorten, click it to open the reservation, click an empty cell to book.
 * Every edit is checked by the server (`tk.resort.tape.chart.tk_move`); a refused edit is explained and the
 * chart reloaded.
 */
import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { CanvasTarget } from "@tk_resort/frontdesk/tape_chart/canvas_target";
import {
    B, HEADER_H, LABEL_W, LABEL_W_SMALL, ROW_H, STATES, TapeModel, TapeView, buildBody, buildHeader, buildOverlay, dayLabel,
} from "@tk_resort/frontdesk/tape_chart/tape_scene";

const ZOOMS = [
    { days: 14, cellW: 84, label: _t("2 weeks") },
    { days: 31, cellW: 46, label: _t("Month") },
    { days: 62, cellW: 26, label: _t("2 months") },
];
const STATE_LABELS = { hold: _t("On hold"), confirmed: _t("Confirmed"), checked_in: _t("In house"),
                       checked_out: _t("Checked out") };
const DRAG_THRESHOLD = 4;
const RESIZE_EDGE = 7;
const HOLD_MS = 400;   // a finger held this long on a stay picks it up; moved sooner, it scrolls

function addDays(iso, days) {
    const date = new Date(`${iso}T00:00:00Z`);
    date.setUTCDate(date.getUTCDate() + days);
    return date.toISOString().slice(0, 10);
}

export class TkResortTapeChart extends Component {
    static template = "tk_resort.TapeChart";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.dialog = useService("dialog");
        this.notification = useService("notification");
        this.busService = useService("bus_service");
        this.ui = useState(useService("ui"));
        this.zooms = ZOOMS;
        this.rootRef = useRef("root");
        this.scrollRef = useRef("scroll");
        this.bodyRef = useRef("body");
        this.overlayRef = useRef("overlay");
        this.state = useState({ data: null, zoom: 1, propertyId: false, dateFrom: false, busy: false, tooltip: null });
        this.model = null;
        this.pointer = null;   // {booking, mode, x, y, moved}
        this.drag = null;
        this.hover = null;
        this.frame = null;
        onWillStart(() => this.load());
        // a unit cleaned on a phone, a check-out at the desk: the chart follows, without a click
        this.onUnitStatus = (payload) => {
            if ((payload.units || []).some((unit) => unit.property_id === this.state.propertyId)) {
                this.scheduleReload();
            }
        };
        this.busService.subscribe("tk_resort/unit_status", this.onUnitStatus);
        this.busService.start();   // no-op when another app already started it
        onMounted(() => {
            this.targets = {
                body: new CanvasTarget(this.bodyRef.el, { opaque: true }),
                overlay: new CanvasTarget(this.overlayRef.el, { opaque: false }),
            };
            this.resizeObserver = new ResizeObserver(() => this.schedule());
            this.resizeObserver.observe(this.scrollRef.el);
            this.scrollToToday();
            this.schedule();
        });
        onWillUnmount(() => {
            this.resizeObserver?.disconnect();
            cancelAnimationFrame(this.frame);
            clearTimeout(this.reloadTimer);
            clearTimeout(this.holdTimer);
            this.busService.unsubscribe("tk_resort/unit_status", this.onUnitStatus);
        });
    }

    get zoomInfo() {
        return ZOOMS[this.state.zoom];
    }

    get data() {
        return this.state.data;
    }

    // ------------------------------------------------------------------ data

    async load() {
        this.state.busy = true;
        try {
            const data = await this.orm.call("tk.resort.tape.chart", "tk_load", [], {
                property_id: this.state.propertyId || false,
                date_from: this.state.dateFrom || false,
                days: this.zoomInfo.days,
            });
            this.state.data = data;
            if (data.property) {
                this.state.propertyId = data.property.id;
                this.state.dateFrom = data.start;
                this.model = new TapeModel(data);
            }
        } finally {
            this.state.busy = false;
        }
        this.schedule();
    }

    async reload() {
        await this.load();
    }

    /** Several notifications in a row (a whole floor cleaned) make one reload. */
    scheduleReload() {
        clearTimeout(this.reloadTimer);
        this.reloadTimer = setTimeout(() => this.reload(), 250);
    }

    // ------------------------------------------------------------------ drawing

    get theme() {
        if (!this._theme) {
            const style = getComputedStyle(this.rootRef.el);
            const value = (name, fallback) => style.getPropertyValue(name).trim() || fallback;
            const state = (name, fill, edge, text) => ({
                fill: value(`--tk-${name}`, fill), edge: value(`--tk-${name}-edge`, edge), text: value(`--tk-${name}-text`, text),
            });
            this._theme = {
                bg: value("--tk-bg", "#ffffff"), text: value("--tk-text", "#12343b"), muted: value("--tk-muted", "#4f6f75"),
                grid: value("--tk-grid", "#e3eef0"), weekend: value("--tk-weekend", "#f6fafa"),
                typeRow: value("--tk-type-row", "#eef7f7"), unassigned: value("--tk-unassigned", "#fff8e6"),
                ink: value("--tk-ink", "#12343b"), today: value("--tk-today", "#e0a800"),
                todaySoft: value("--tk-today-soft", "rgba(255, 206, 92, 0.16)"), todayChip: value("--tk-today-chip", "#ffce5c"),
                states: {
                    hold: state("hold", "#ffe7a3", "#e0a800", "#5c4300"),
                    confirmed: state("confirmed", "#d3e8fb", "#3b82c4", "#123a5c"),
                    checked_in: state("in", "#c6efd6", "#1f9d6b", "#125636"),
                    checked_out: state("out", "#e4ebec", "#9db0b3", "#3f5a5f"),
                },
                group: value("--tk-group", "#8b7cf6"), due: value("--tk-due", "#e8664d"), vip: value("--tk-vip", "#b88600"),
                hk: { dirty: value("--tk-dirty", "#e8664d"), clean: value("--tk-clean", "#e0a800"),
                      inspected: value("--tk-ready", "#1f9d6b") },
                block: value("--tk-block", "#7d9599"),
                occupancy: [value("--tk-occ-low", "#5cc4cf"), value("--tk-occ-mid", "#f2c14e"), value("--tk-occ-high", "#e8664d")],
            };
        }
        return this._theme;
    }

    schedule() {
        if (!this.frame) {
            this.frame = requestAnimationFrame(() => {
                this.frame = null;
                this.render_();
            });
        }
    }

    view() {
        const el = this.scrollRef.el;
        const view = new TapeView({
            width: el.clientWidth, height: el.clientHeight, cellW: this.zoomInfo.cellW, labelW: this.labelW,
        });
        view.scrollX = el.scrollLeft;
        view.scrollY = el.scrollTop;
        return view;
    }

    render_() {
        if (!this.model || !this.targets || !this.scrollRef.el) {
            return;
        }
        const view = this.view();
        const { body, overlay } = this.targets;
        for (const target of [body, overlay]) {
            target.resize(view.width, view.height);
            target.canvas.style.transform = `translate(${view.scrollX}px, ${view.scrollY}px)`;
        }
        const measure = (text, size, weight) => body.measureText(text, size, weight);
        body.paint(buildBody(this.model, view, this.theme, measure));
        body.paint(buildHeader(this.model, view, this.theme, measure), { clear: false });
        overlay.paint(buildOverlay(this.model, view, this.theme, { drag: this.drag, hover: this.hover }));
    }

    /** The unit column: narrower on a phone, for more days in view. */
    get labelW() {
        return this.ui.isSmall ? LABEL_W_SMALL : LABEL_W;
    }

    get sizerStyle() {
        if (!this.data || !this.data.property) {
            return "";
        }
        const width = this.labelW + this.data.dates.length * this.zoomInfo.cellW;
        const height = HEADER_H + this.data.rows.length * ROW_H;
        return `width: ${width}px; height: ${height}px;`;
    }

    scrollToToday() {
        const el = this.scrollRef.el;
        if (el && this.model && this.model.todayIndex >= 0) {
            el.scrollLeft = Math.max(0, (this.model.todayIndex - 2) * this.zoomInfo.cellW);
        }
    }

    // ------------------------------------------------------------------ toolbar

    onPropertyChange(ev) {
        this.state.propertyId = parseInt(ev.target.value);
        this.state.dateFrom = false;
        this.load().then(() => this.scrollToToday());
    }

    shift(direction) {
        this.state.dateFrom = addDays(this.state.dateFrom, direction * Math.round(this.zoomInfo.days / 2));
        this.load();
    }

    goToday() {
        this.state.dateFrom = false;
        this.load().then(() => this.scrollToToday());
    }

    setZoom(index) {
        this.state.zoom = index;
        this.load().then(() => this.scrollToToday());
    }

    newBooking(context = {}) {
        this.actionService.doAction("tk_resort.tk_resort_booking_wizard_action", {
            additionalContext: { default_property_id: this.state.propertyId, ...context },
            onClose: () => this.reload(),
        });
    }

    // ------------------------------------------------------------------ pointer

    localPoint(ev) {
        const rect = this.scrollRef.el.getBoundingClientRect();
        return { x: ev.clientX - rect.left, y: ev.clientY - rect.top };
    }

    onPointerDown(ev) {
        if (ev.button !== 0 || !this.model) {
            return;
        }
        const { x, y } = this.localPoint(ev);
        const view = this.view();
        const hit = view.hit(x, y);
        // a finger scrolls the chart (touch-action: none), on the units and the dates too
        const touch = ev.pointerType === "touch";
        if (!hit && !touch) {
            return;
        }
        const booking = hit ? this.model.bookingAt(hit.row, hit.day) : null;
        let mode = "click";
        if (booking && this.data.can_edit && STATES[booking[B.state]] !== "checked_out") {
            const barEnd = view.x(booking[B.start] + booking[B.nights]) + view.cellW / 2;
            mode = barEnd - x <= RESIZE_EDGE ? "resize" : "move";
        }
        const el = this.scrollRef.el;
        this.pointer = { booking, mode, x, y, hit, moved: false, touch, scroll: [el.scrollLeft, el.scrollTop] };
        if (touch && mode !== "click") {
            const pointer = this.pointer;
            pointer.mode = "click";
            this.holdTimer = setTimeout(() => {
                if (this.pointer === pointer && !pointer.moved) {
                    pointer.mode = mode;
                    this.hover = booking;
                    this.schedule();
                    navigator.vibrate?.(15);
                }
            }, HOLD_MS);
        }
        try {
            this.scrollRef.el.setPointerCapture(ev.pointerId);   // keep the drag when the pointer leaves the chart
        } catch {
            // no active pointer with this id (synthetic events, some touch screens): dragging still works inside
        }
    }

    onPointerMove(ev) {
        if (!this.model) {
            return;
        }
        const { x, y } = this.localPoint(ev);
        const view = this.view();
        const pointer = this.pointer;
        if (pointer && pointer.touch && pointer.mode === "click") {
            if (!pointer.moved && Math.hypot(x - pointer.x, y - pointer.y) < 2 * DRAG_THRESHOLD) {
                return;
            }
            pointer.moved = true;
            clearTimeout(this.holdTimer);
            this.scrollRef.el.scrollLeft = pointer.scroll[0] - (x - pointer.x);
            this.scrollRef.el.scrollTop = pointer.scroll[1] - (y - pointer.y);
            return;
        }
        if (pointer && pointer.booking && pointer.mode !== "click") {
            if (!pointer.moved && Math.hypot(x - pointer.x, y - pointer.y) < DRAG_THRESHOLD) {
                return;
            }
            pointer.moved = true;
            this.state.tooltip = null;
            this.updateDrag(pointer, x, y, view);
            this.schedule();
            return;
        }
        const hit = view.hit(x, y);
        const booking = hit ? this.model.bookingAt(hit.row, hit.day) : null;
        if (booking !== this.hover) {
            this.hover = booking;
            this.schedule();
        }
        this.scrollRef.el.style.cursor = !booking ? (hit ? "cell" : "default")
            : (view.x(booking[B.start] + booking[B.nights]) + view.cellW / 2 - x <= RESIZE_EDGE && this.data.can_edit
               ? "ew-resize" : "grab");
        this.state.tooltip = booking ? this.tooltipFor(booking, x, y) : null;
    }

    updateDrag(pointer, x, y, view) {
        const booking = pointer.booking;
        const state = STATES[booking[B.state]];
        const deltaDays = Math.round((x - pointer.x) / view.cellW);
        let row = booking[B.row];
        let start = booking[B.start];
        let nights = booking[B.nights];
        if (pointer.mode === "resize") {
            nights = Math.max(1, nights + deltaDays);
        } else {
            const hit = view.hit(Math.max(x, view.labelW), Math.max(y, HEADER_H));
            const target = hit && this.model.row(hit.row);
            if (target && target.kind === "unit") {
                row = hit.row;
            }
            if (state !== "checked_in") {
                start = booking[B.start] + deltaDays;
            }
        }
        const rowInfo = this.model.row(row);
        const conflicts = rowInfo.kind === "unit" ? this.model.overlapping(row, start, start + nights, booking) : [];
        this.drag = { booking, row, start, nights, conflicts, valid: !conflicts.length };
    }

    async onPointerUp(ev) {
        const pointer = this.pointer;
        this.pointer = null;
        clearTimeout(this.holdTimer);
        if (!pointer) {
            return;
        }
        if (pointer.moved && this.drag) {
            const drag = this.drag;
            this.drag = null;
            this.schedule();
            await this.commitDrag(drag);
            return;
        }
        if (pointer.moved) {
            return;   // the finger scrolled
        }
        if (pointer.booking) {
            this.openReservation(pointer.booking);
        } else if (this.data.can_edit && pointer.hit) {
            const row = this.model.row(pointer.hit.row);
            const day = Math.floor(pointer.hit.day);
            if (row && row.kind !== "type" && day >= 0 && day < this.model.days) {
                const type = this.data.types[row.type];
                this.newBooking({
                    default_unit_type_id: type.id,
                    default_date_from: this.data.dates[day],
                    default_date_to: addDays(this.data.dates[day], 1),
                });
            }
        }
    }

    onPointerLeave() {
        if (!this.pointer) {
            this.hover = null;
            this.state.tooltip = null;
            this.schedule();
        }
    }

    onScroll() {
        this.state.tooltip = null;
        this.schedule();
    }

    tooltipFor(booking, x, y) {
        const start = this.data.dates[booking[B.start]] || addDays(this.data.start, booking[B.start]);
        const nights = booking[B.nights];
        const key = STATES[booking[B.state]];
        return {
            x: Math.min(x + 14, this.scrollRef.el.clientWidth - 290),
            y: y + 16,
            guest: this.model.guest(booking),
            reservation: this.model.reservationName(booking),
            dates: `${dayLabel(start)} → ${dayLabel(addDays(start, nights))} · ${
                nights === 1 ? _t("1 night") : _t("%(nights)s nights", { nights })}`,
            state: STATE_LABELS[key], stateKey: key,
            due: booking[B.due],
        };
    }

    // ------------------------------------------------------------------ edits

    async commitDrag(drag) {
        const booking = drag.booking;
        const original = this.model.row(booking[B.row]);
        const target = this.model.row(drag.row);
        const changedRow = drag.row !== booking[B.row];
        const changedDates = drag.start !== booking[B.start] || drag.nights !== booking[B.nights];
        if (!changedRow && !changedDates) {
            return;
        }
        let reprice = false;
        if (changedRow && target.kind === "unit" && original.type !== target.type) {
            const confirmed = await new Promise((resolve) => {
                this.dialog.add(ConfirmationDialog, {
                    title: _t("Another unit type"),
                    body: _t("%(unit)s is a %(type)s: the stay will be priced again at that type's rate.", {
                        unit: target.name, type: this.data.types[target.type].name,
                    }),
                    confirm: () => resolve(true),
                    cancel: () => resolve(false),
                });
            });
            if (!confirmed) {
                return;
            }
            reprice = true;
        }
        this.state.busy = true;
        try {
            await this.orm.call("tk.resort.tape.chart", "tk_move", [booking[B.line]], {
                unit_id: changedRow && target.kind === "unit" ? target.id : false,
                date_from: addDays(this.data.start, drag.start),
                date_to: addDays(this.data.start, drag.start + drag.nights),
                reprice,
            });
            this.notification.add(_t("Moved."), { type: "success" });
        } catch (error) {
            const message = error.data?.message || error.message || String(error);
            this.notification.add(message, { type: "danger", title: _t("Not moved") });
        } finally {
            this.state.busy = false;
            await this.reload();
        }
    }

    openReservation(booking) {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "tk.resort.reservation",
            res_id: booking[B.reservation],
            views: [[false, "form"]],
            target: "new",
        }, { onClose: () => this.reload() });
    }
}

registry.category("actions").add("tk_resort.tape_chart", TkResortTapeChart);
