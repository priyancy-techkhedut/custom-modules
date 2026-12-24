/**
 * The resort map: the property's site plan with each unit drawn on it, live, seen three ways: the front desk's
 * (in house, arriving, leaving, free), housekeeping's (dirty, to inspect, ready) and maintenance's (blocked, open
 * repairs). The plan zooms and pans (wheel, pinch, drag, + − Fit); a search finds a unit or a guest and flies to it.
 * The day's numbers, the legend and the chosen unit float over the plan on frosted glass (a bottom sheet on a
 * phone). Click a unit: the guest, the arrival, and what to do. Managers draw the units (click around a unit).
 */
import { Component, onMounted, onPatched, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { deserializeDate } from "@web/core/l10n/dates";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const SCALE = 1000;
const MIN_ZOOM = 0.8;
const MAX_ZOOM = 4;
const DRAG = 5;  // pixels before a press becomes a pan (a tap stays a click)
const ICONS = {
    o_tk_map_occupied: "fa-bed", o_tk_map_arriving: "fa-sign-in", o_tk_map_arriving_dirty: "fa-sign-in",
    o_tk_map_departing: "fa-sign-out", o_tk_map_vacant: "fa-check", o_tk_map_dirty: "fa-bath",
    o_tk_map_blocked: "fa-wrench", o_tk_map_hk_dirty: "fa-bath", o_tk_map_hk_clean: "fa-eye",
    o_tk_map_hk_ready: "fa-check", o_tk_map_ooo: "fa-wrench", o_tk_map_oos: "fa-ban", o_tk_map_repair: "fa-wrench",
    o_tk_map_fine: "fa-check", o_tk_map_unlinked: "fa-question",
};

export class TkResortMap extends Component {
    static template = "tk_resort.ResortMap";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.notification = useService("notification");
        this.busService = useService("bus_service");
        this.ui = useState(useService("ui"));
        this.stageRef = useRef("stage");
        this.viewportRef = useRef("viewport");
        this.sideRef = useRef("side");
        this.state = useState({
            data: null, selected: null, editing: false, draft: [], drafts: [], unitToLink: "", issue: "",
            filter: null, mode: "desk", query: "", searching: false, hover: null, legendOpen: !this.ui.isSmall,
            tier: 0, base: 0,
        });
        // the plan's place on screen: kept out of the state (a pan moves it 60 times a second), applied to the DOM
        this.view = { base: 0, k: 1, tx: 0, ty: 0 };
        this.pointers = new Map();
        onWillStart(() => this.load(this.props.action?.params?.map_id));
        this.onUnitStatus = () => this.scheduleReload();
        this.busService.subscribe("tk_resort/unit_status", this.onUnitStatus);
        this.busService.start();
        this.timer = setInterval(() => !this.state.editing && this.load(this.mapId, true), 60000);
        onMounted(() => {
            this.resizeObserver = new ResizeObserver(() => this.fit(false));
            this.observe();
            this.fit(true);
        });
        onPatched(() => {
            this.observe();
            this.applyView();
        });
        onWillUnmount(() => {
            this.busService.unsubscribe("tk_resort/unit_status", this.onUnitStatus);
            this.resizeObserver?.disconnect();
            clearInterval(this.timer);
            clearTimeout(this.reloadTimer);
            clearTimeout(this.flyTimer);
        });
    }

    get mapId() {
        return this.state.data?.map?.id;
    }

    async load(mapId, quiet = false) {
        const data = await this.orm.call("tk.resort.map", "tk_map_data", [mapId || false]);
        const changed = data.map?.id !== this.state.data?.map?.id;
        this.state.data = data;
        this.unitsById = Object.fromEntries((data.units || []).map((unit) => [unit.id, unit]));
        if (!quiet) {
            this.state.selected = null;
        } else if (this.state.selected) {
            this.state.selected = this.unitsById[this.state.selected.id] || null;
        }
        if (changed && this.viewportRef.el) {
            this.view.base = 0;  // another plan: fit it once it is drawn
        }
    }

    /** The switcher: another plan (templates have no `Number`, hence a method). */
    onSwitchMap(ev) {
        this.state.filter = null;
        this.load(parseInt(ev.target.value));
    }

    scheduleReload() {
        clearTimeout(this.reloadTimer);
        this.reloadTimer = setTimeout(() => !this.state.editing && this.load(this.mapId, true), 400);
    }

    // ------------------------------------------------------------------ colours: three views

    get modes() {
        return [
            { key: "desk", label: _t("Front desk"), icon: "fa-bell" },
            { key: "hk", label: _t("Housekeeping"), icon: "fa-bath" },
            { key: "maint", label: _t("Maintenance"), icon: "fa-wrench" },
        ];
    }

    setMode(mode) {
        this.state.mode = mode;
        this.state.hover = null;
    }

    statusClass(unit) {
        if (!unit) {
            return "o_tk_map_unlinked";
        }
        const mode = this.state.mode;
        if (mode === "maint") {
            if (unit.block) {
                return unit.block === "out_of_order" ? "o_tk_map_ooo" : "o_tk_map_oos";
            }
            return unit.repairs?.length ? "o_tk_map_repair" : "o_tk_map_fine";
        }
        if (unit.block) {
            return "o_tk_map_blocked";
        }
        if (mode === "hk") {
            return unit.ready ? "o_tk_map_hk_ready" : unit.hk_state === "clean" ? "o_tk_map_hk_clean" : "o_tk_map_hk_dirty";
        }
        if (unit.occupancy === "arriving" || unit.occupancy === "turnover") {
            return unit.ready ? "o_tk_map_arriving" : "o_tk_map_arriving_dirty";
        }
        if (unit.occupancy === "departing") {
            return "o_tk_map_departing";
        }
        if (unit.occupancy === "occupied") {
            return "o_tk_map_occupied";
        }
        return unit.ready ? "o_tk_map_vacant" : "o_tk_map_dirty";
    }

    iconOf(unit) {
        return ICONS[this.statusClass(unit)] || "fa-circle";
    }

    /** Out of order (any view) and out of service (the front desk's and housekeeping's): hatched. */
    hatched(unit) {
        return ["o_tk_map_blocked", "o_tk_map_ooo"].includes(this.statusClass(unit));
    }

    statusLabel(unit) {
        const row = this.legendRows.find((r) => r.cls === this.statusClass(unit));
        return row ? row.label : "";
    }

    /** What the current view's colours mean, with how many units have each. */
    get legend() {
        const count = {};
        for (const unit of this.state.data.units) {
            const cls = this.statusClass(unit);
            count[cls] = (count[cls] || 0) + 1;
        }
        return this.legendRows.map((row) => ({ ...row, count: count[row.cls] || 0 }));
    }

    get legendRows() {
        return {
            desk: [
                { cls: "o_tk_map_occupied", label: _t("In house") },
                { cls: "o_tk_map_arriving", label: _t("Arriving, ready") },
                { cls: "o_tk_map_arriving_dirty", label: _t("Arriving, not ready") },
                { cls: "o_tk_map_departing", label: _t("Leaving today") },
                { cls: "o_tk_map_vacant", label: _t("Free and ready") },
                { cls: "o_tk_map_dirty", label: _t("Free, to clean") },
                { cls: "o_tk_map_blocked", label: _t("Out of order or service") },
            ],
            hk: [
                { cls: "o_tk_map_hk_dirty", label: _t("Dirty") },
                { cls: "o_tk_map_hk_clean", label: _t("To inspect") },
                { cls: "o_tk_map_hk_ready", label: _t("Ready") },
                { cls: "o_tk_map_blocked", label: _t("Out of order or service") },
            ],
            maint: [
                { cls: "o_tk_map_ooo", label: _t("Out of order") },
                { cls: "o_tk_map_oos", label: _t("Out of service") },
                { cls: "o_tk_map_repair", label: _t("Repair open") },
                { cls: "o_tk_map_fine", label: _t("No issue") },
            ],
        }[this.state.mode];
    }

    // ------------------------------------------------------------------ the day's numbers (they filter too)

    get kpis() {
        const units = this.state.data.units;
        const count = (test) => units.filter(test).length;
        const inHouse = count((u) => ["occupied", "departing", "turnover"].includes(u.occupancy));
        const sellable = count((u) => u.block !== "out_of_order") || 1;
        return {
            occupancy: Math.round((100 * inHouse) / sellable),
            chips: [
                { key: "occupied", label: _t("In house"), count: inHouse, icon: "fa-bed" },
                { key: "arriving", label: _t("Arrivals"), icon: "fa-sign-in",
                  count: count((u) => ["arriving", "turnover"].includes(u.occupancy)) },
                { key: "departing", label: _t("Departures"), icon: "fa-sign-out",
                  count: count((u) => ["departing", "turnover"].includes(u.occupancy)) },
                { key: "dirty", label: _t("To clean"), icon: "fa-bath", count: count((u) => !u.ready) },
                { key: "blocked", label: _t("Blocked"), icon: "fa-ban", count: count((u) => u.block) },
                { key: "repairs", label: _t("Repairs"), icon: "fa-wrench", count: count((u) => u.repairs?.length) },
            ],
        };
    }

    toggleFilter(key) {
        this.state.filter = this.state.filter === key ? null : key;
    }

    isDimmed(unit) {
        const filter = this.state.filter;
        if (!filter || !unit) {
            return false;
        }
        return !{
            occupied: ["occupied", "departing", "turnover"].includes(unit.occupancy),
            arriving: ["arriving", "turnover"].includes(unit.occupancy),
            departing: ["departing", "turnover"].includes(unit.occupancy),
            dirty: !unit.ready,
            blocked: Boolean(unit.block),
            repairs: Boolean(unit.repairs?.length),
        }[filter];
    }

    // ------------------------------------------------------------------ the plan: shapes and their markers

    get viewHeight() {
        return Math.round(SCALE * (this.state.data.map?.ratio || 1));
    }

    polygon(points) {
        const h = this.viewHeight;
        return points.map(([x, y]) => `${(x * SCALE).toFixed(1)},${(y * h).toFixed(1)}`).join(" ");
    }

    get shapes() {
        const shapes = this.state.editing ? this.state.drafts : this.state.data.shapes;
        return shapes.map((shape) => ({ ...shape, unit: this.unitsById[shape.unit_id] }));
    }

    /** A marker per unit: a pin with its icon, the name and the guest's initials as the unit grows on screen. */
    get markers() {
        const ratio = this.state.data.map?.ratio || 1;
        const k = Math.pow(1.4, this.state.tier);
        return this.shapes.map((shape) => {
            const xs = shape.points.map(([x]) => x);
            const ys = shape.points.map(([, y]) => y);
            const n = shape.points.length || 1;
            const side = Math.min(Math.max(...xs) - Math.min(...xs), (Math.max(...ys) - Math.min(...ys)) * ratio);
            const size = side * (this.state.base || 600) * k;
            const unit = shape.unit;
            const guest = unit && (unit.stay?.guest || unit.arrival?.guest);
            const cls = this.statusClass(unit);
            return {
                key: shape.unit_id, unit, cls, icon: ICONS[cls] || "fa-circle",
                x: (xs.reduce((a, b) => a + b, 0) / n) * 100, y: (ys.reduce((a, b) => a + b, 0) / n) * 100,
                name: size >= 40, initials: size >= 86 && guest ? this.initials(guest) : "",
                dot: size < 22,
                pulse: Boolean(unit && unit.arrival && !unit.ready && !unit.block),
            };
        });
    }

    isSelected(unit) {
        return Boolean(unit && this.state.selected && this.state.selected.id === unit.id);
    }

    // ------------------------------------------------------------------ zoom and pan

    observe() {
        const el = this.viewportRef.el;
        if (el && el !== this.observed) {
            this.resizeObserver?.disconnect();
            this.resizeObserver?.observe(el);
            this.observed = el;
            this.view.base = 0;
        }
        if (el && !this.view.base) {
            this.fit(true);
        }
    }

    /** The plan as large as the screen allows below the floating bar; a phone starts closer. */
    fit(reset) {
        const el = this.viewportRef.el;
        if (!el || !this.state.data?.map) {
            return;
        }
        const ratio = this.state.data.map.ratio || 1;
        const small = this.ui.isSmall;
        const top = small ? 172 : 140;  // under the bar and the numbers
        const bottom = small ? 16 : 76;  // above the legend's strip
        const width = el.clientWidth - (small ? 24 : 48);
        const height = el.clientHeight - top - bottom;
        const base = Math.max(240, Math.min(width, height / ratio));
        const first = !this.view.base;
        this.view.base = base;
        if (Math.round(base) !== this.state.base) {
            this.state.base = Math.round(base);  // the markers' sizes
        }
        if (reset || first) {
            const k = small ? Math.max(1, 640 / base) : 1;
            this.view.k = k;
            this.view.tx = (el.clientWidth - base * k) / 2;
            // a phone: the plan from under the numbers (the middle of it in view); else centred
            this.view.ty = top + (small ? 0 : Math.max(0, (height - base * ratio * k) / 2));
        }
        this.applyView();
        this.syncTier();
    }

    applyView() {
        const stage = this.stageRef.el;
        if (!stage || !this.view.base) {
            return;
        }
        // laid out at its zoomed size (sharp shapes and pins), only moved by a transform
        const { base, k, tx, ty } = this.view;
        stage.style.width = `${base * k}px`;
        stage.style.height = `${base * (this.state.data.map?.ratio || 1) * k}px`;
        stage.style.transform = `translate(${tx}px, ${ty}px)`;
    }

    /** The markers change with the zoom in steps (a render per step, not per frame). */
    syncTier() {
        const tier = Math.round(Math.log(this.view.k) / Math.log(1.4));
        if (tier !== this.state.tier) {
            this.state.tier = tier;
        }
    }

    zoomAt(factor, cx, cy) {
        const view = this.view;
        const k = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, view.k * factor));
        view.tx = cx - ((cx - view.tx) * k) / view.k;
        view.ty = cy - ((cy - view.ty) * k) / view.k;
        view.k = k;
        this.clampView();
        this.applyView();
        this.syncTier();
    }

    zoomButton(factor) {
        const el = this.viewportRef.el;
        this.animate();
        this.zoomAt(factor, el.clientWidth / 2, el.clientHeight / 2);
    }

    fitButton() {
        this.animate();
        this.fit(true);
    }

    /** Keep part of the plan on screen. */
    clampView() {
        const el = this.viewportRef.el;
        const view = this.view;
        const w = view.base * view.k;
        const h = view.base * (this.state.data.map?.ratio || 1) * view.k;
        view.tx = Math.min(el.clientWidth - 80, Math.max(80 - w, view.tx));
        view.ty = Math.min(el.clientHeight - 80, Math.max(80 - h, view.ty));
    }

    animate() {
        const stage = this.stageRef.el;
        if (!stage) {
            return;
        }
        stage.classList.add("o_tk_map_flying");
        clearTimeout(this.flyTimer);
        this.flyTimer = setTimeout(() => stage.classList.remove("o_tk_map_flying"), 500);
    }

    /** Center a unit (beside the card on a wide screen), zoomed in. */
    flyTo(unit) {
        const shape = this.state.data.shapes.find((s) => s.unit_id === unit.id);
        const el = this.viewportRef.el;
        if (!shape || !el) {
            return;
        }
        const n = shape.points.length;
        const cx = (shape.points.reduce((sum, [x]) => sum + x, 0) / n) * this.view.base;
        const cy = (shape.points.reduce((sum, [, y]) => sum + y, 0) / n) * this.view.base * (this.state.data.map.ratio || 1);
        const k = Math.max(this.view.k, 2.2);
        const small = this.ui.isSmall;
        const width = small ? el.clientWidth : el.clientWidth - 380;
        const height = small ? el.clientHeight * 0.42 : el.clientHeight;
        this.view.k = k;
        this.view.tx = width / 2 - cx * k;
        this.view.ty = (small ? 160 : 70) + height / 2 - cy * k;
        this.animate();
        this.applyView();
        this.syncTier();
    }

    onWheel(ev) {
        ev.preventDefault();
        const box = this.viewportRef.el.getBoundingClientRect();
        // a mouse wheel or a trackpad pinch (ctrlKey): zoom where the pointer is
        const factor = Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0015));
        this.zoomAt(factor, ev.clientX - box.left, ev.clientY - box.top);
    }

    onPointerDown(ev) {
        if (ev.target.closest(".o_tk_glass")) {
            return;
        }
        this.pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
        const view = this.view;
        if (this.pointers.size === 1) {
            this.gesture = { kind: "press", x: ev.clientX, y: ev.clientY, tx: view.tx, ty: view.ty, id: ev.pointerId };
        } else if (this.pointers.size === 2) {
            const [a, b] = [...this.pointers.values()];
            const box = this.viewportRef.el.getBoundingClientRect();
            this.gesture = {
                kind: "pinch", dist: Math.hypot(a.x - b.x, a.y - b.y), k: view.k, tx: view.tx, ty: view.ty,
                cx: (a.x + b.x) / 2 - box.left, cy: (a.y + b.y) / 2 - box.top,
            };
            this.capture(ev);
        }
    }

    onPointerMove(ev) {
        if (!this.pointers.has(ev.pointerId)) {
            return;
        }
        this.pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
        const gesture = this.gesture;
        if (!gesture) {
            return;
        }
        if (gesture.kind === "press" && Math.hypot(ev.clientX - gesture.x, ev.clientY - gesture.y) > DRAG) {
            gesture.kind = "pan";
            this.state.hover = null;
            this.capture(ev);
        }
        if (gesture.kind === "pan") {
            this.view.tx = gesture.tx + ev.clientX - gesture.x;
            this.view.ty = gesture.ty + ev.clientY - gesture.y;
            this.clampView();
            this.applyView();
        } else if (gesture.kind === "pinch" && this.pointers.size === 2) {
            const [a, b] = [...this.pointers.values()];
            const k = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, (gesture.k * Math.hypot(a.x - b.x, a.y - b.y)) / gesture.dist));
            this.view.tx = gesture.cx - ((gesture.cx - gesture.tx) * k) / gesture.k;
            this.view.ty = gesture.cy - ((gesture.cy - gesture.ty) * k) / gesture.k;
            this.view.k = k;
            this.clampView();
            this.applyView();
        }
    }

    onPointerUp(ev) {
        this.pointers.delete(ev.pointerId);
        if (this.gesture?.kind === "pinch") {
            this.syncTier();
        }
        if (!this.pointers.size) {
            this.gesture = null;
        }
    }

    /** Once it pans, the press is not a click on a unit any more (the click goes to the map). */
    capture(ev) {
        try {
            this.viewportRef.el.setPointerCapture(ev.pointerId);
        } catch {
            // no active pointer (synthetic events)
        }
    }

    // ------------------------------------------------------------------ search

    get results() {
        const query = this.state.query.trim().toLowerCase();
        if (!query) {
            return [];
        }
        const rows = [];
        for (const shape of this.state.data.shapes) {
            const unit = this.unitsById[shape.unit_id];
            if (!unit) {
                continue;
            }
            const guests = [unit.stay?.guest, unit.arrival?.guest].filter(Boolean);
            const guest = guests.find((name) => name.toLowerCase().includes(query));
            if (unit.name.toLowerCase().includes(query) || guest) {
                rows.push({ unit, guest: guest || guests[0] || "", cls: this.statusClass(unit) });
            }
        }
        return rows.slice(0, 8);
    }

    pick(unit) {
        this.state.query = "";
        this.state.searching = false;
        this.select({ unit });
        this.flyTo(unit);
    }

    onSearchBlur() {
        // a click on a result lands first (mousedown)
        setTimeout(() => (this.state.searching = false), 150);
    }

    onSearchKey(ev) {
        if (ev.key === "Enter" && this.results.length) {
            this.pick(this.results[0].unit);
        } else if (ev.key === "Escape") {
            this.state.query = "";
            ev.target.blur();
        }
    }

    // ------------------------------------------------------------------ hover card (a mouse)

    onShapeEnter(shape, ev) {
        if (ev.pointerType !== "mouse" || this.gesture?.kind === "pan" || !shape.unit || this.state.editing) {
            return;
        }
        const box = this.viewportRef.el.getBoundingClientRect();
        const target = ev.currentTarget.getBoundingClientRect();
        this.state.hover = {
            unit: shape.unit,
            x: Math.min(box.width - 250, Math.max(10, target.left - box.left + target.width / 2 - 120)),
            y: target.top - box.top > 170 ? target.top - box.top - 8 : target.bottom - box.top + 8,
            above: target.top - box.top > 170,
        };
    }

    onShapeLeave() {
        this.state.hover = null;
    }

    // ------------------------------------------------------------------ words

    label(kind, value) {
        return {
            occupancy: {
                vacant: _t("Vacant"), arriving: _t("Arriving"), occupied: _t("In house"), departing: _t("Leaving"),
                turnover: _t("Leaving and arriving"),
            },
            hk_state: { dirty: _t("To clean"), clean: _t("Cleaned"), inspected: _t("Inspected"), ready: _t("Ready") },
            block: { out_of_order: _t("Out of order"), out_of_service: _t("Out of service") },
        }[kind][value] || value;
    }

    /** "Thu 15 Oct" in the user's language. */
    day(iso) {
        return iso ? deserializeDate(iso).toLocaleString({ weekday: "short", day: "numeric", month: "short" }) : "";
    }

    stayHeading(unit) {
        const dates = this.stayDates(unit.stay);
        return ["departing", "turnover"].includes(unit.occupancy)
            ? _t("Leaving today · %(dates)s", { dates })
            : _t("In house · %(dates)s", { dates });
    }

    stayDates(stay) {
        return _t("%(from)s → %(to)s", { from: this.day(stay.date_from), to: this.day(stay.date_to) });
    }

    get todayLabel() {
        return _t("Today · %(day)s", { day: this.day(this.state.data.map.business_date) });
    }

    initials(name) {
        return (name || "").split(/\s+/).filter(Boolean).slice(0, 2).map((word) => word[0].toUpperCase()).join("");
    }

    // ------------------------------------------------------------------ view mode: a unit

    select(shape) {
        if (this.state.editing) {
            return;
        }
        this.state.selected = shape.unit || null;
        this.state.issue = "";
        this.state.hover = null;
    }

    closeCard() {
        this.state.selected = null;
    }

    openForm(model, id) {
        return this.actionService.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id,
                                            views: [[false, "form"]] });
    }

    async guest360(partnerId) {
        const action = await this.orm.call("res.partner", "action_tk_guest360", [[partnerId]]);
        return this.actionService.doAction(action);
    }

    async markClean(unit) {
        await this.orm.call("tk.resort.unit", "action_mark_clean", [[unit.id]]);
        await this.load(this.mapId, true);
    }

    async reportIssue(unit) {
        if (!this.state.issue.trim()) {
            return;
        }
        await this.orm.call("tk.resort.map", "tk_report_issue", [unit.id, this.state.issue]);
        this.state.issue = "";
        this.notification.add(_t("Reported: maintenance has it."), { type: "success" });
        await this.load(this.mapId, true);
    }

    // ------------------------------------------------------------------ edit mode

    startEditing() {
        this.state.drafts = this.state.data.shapes.map((shape) => ({ ...shape, points: [...shape.points] }));
        this.state.draft = [];
        this.state.selected = null;
        this.state.editing = true;
    }

    get unlinkedUnits() {
        const used = new Set(this.state.drafts.map((shape) => shape.unit_id));
        return this.state.data.units.filter((unit) => !used.has(unit.id));
    }

    onStageClick(ev) {
        if (!this.state.editing) {
            return;
        }
        const box = this.stageRef.el.getBoundingClientRect();  // the zoom included
        const x = Math.min(1, Math.max(0, (ev.clientX - box.left) / box.width));
        const y = Math.min(1, Math.max(0, (ev.clientY - box.top) / box.height));
        this.state.draft.push([Number(x.toFixed(4)), Number(y.toFixed(4))]);
    }

    undoPoint() {
        this.state.draft.pop();
    }

    linkDraft() {
        const unitId = Number(this.state.unitToLink);
        if (this.state.draft.length < 3 || !unitId) {
            this.notification.add(_t("Click at least three points around the unit, then choose the unit."), { type: "warning" });
            return;
        }
        this.state.drafts.push({ id: false, unit_id: unitId, points: this.state.draft });
        this.state.draft = [];
        this.state.unitToLink = "";
    }

    removeShape(shape) {
        this.state.drafts = this.state.drafts.filter((draft) => draft.unit_id !== shape.unit_id);
    }

    async save() {
        await this.orm.call("tk.resort.map", "tk_save_shapes", [[this.mapId], this.state.drafts]);
        this.state.editing = false;
        await this.load(this.mapId);
        this.notification.add(_t("The map is saved."), { type: "success" });
    }

    cancelEditing() {
        this.state.editing = false;
        this.state.draft = [];
    }

    newMap() {
        return this.actionService.doAction("tk_resort.tk_resort_map_action");
    }
}

registry.category("actions").add("tk_resort.resort_map", TkResortMap);
