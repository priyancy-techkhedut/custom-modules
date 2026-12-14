/**
 * Rates & Availability grid: unit types × dates. The property's occupancy per day on top; per type its free units,
 * stop-sell and minimum stay, and the price of every rate plan, edited in place (plans with their own prices; the
 * derived ones follow and fold under their type). Drag across days (or Shift+click) to change several at once from
 * a bar; while typing, Tab and the arrows move like a spreadsheet. Data and edits go through `tk.resort.rate.grid`
 * (tk_load / tk_write).
 */
import { Component, onWillStart, useExternalListener, proxy, signal } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useAutofocus, useService } from "@web/core/utils/hooks";

const DAY_CHOICES = [7, 14, 30];

function addDays(iso, days) {
    const date = new Date(`${iso}T00:00:00Z`);
    date.setUTCDate(date.getUTCDate() + days);
    return date.toISOString().slice(0, 10);
}

export class TkResortRateGrid extends Component {
    static template = "tk_resort.RateGrid";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.notification = useService("notification");
        this.dayChoices = DAY_CHOICES;
        this.state = proxy({
            data: null,
            propertyId: false,
            dateFrom: false,
            days: 14,
            editing: null, // {key, kind: 'price' | 'min', typeId, planId, index, value}
            busy: false,
            sel: null, // {typeId, row: 'price' | 'min' | 'stop' | 'free', planId, anchor, from, to}
            bulk: { price: "", percent: "", minStay: "" },
            derivedAll: false,
            unfolded: {}, // type id: its derived plans shown
            folded: {}, // type id: the whole type folded
        });
        this.drag = null;
        this.autofocus = signal.ref();
        useAutofocus({ ref: this.autofocus });
        useExternalListener(window, "pointerup", () => this.endDrag());
        onWillStart(() => this.load());
    }

    get data() {
        return this.state.data;
    }

    async load() {
        this.state.busy = true;
        try {
            this.state.data = await this.orm.call("tk.resort.rate.grid", "tk_load", [], {
                property_id: this.state.propertyId || false,
                date_from: this.state.dateFrom || false,
                days: this.state.days,
            });
            if (this.state.data.property) {
                this.state.propertyId = this.state.data.property.id;
                this.state.dateFrom = this.state.data.dates[0];
            }
        } finally {
            this.state.busy = false;
        }
    }

    async write(changes) {
        this.state.busy = true;
        try {
            this.state.data = await this.orm.call("tk.resort.rate.grid", "tk_write", [this.state.propertyId, changes], {
                date_from: this.state.dateFrom,
                days: this.state.days,
            });
        } finally {
            this.state.busy = false;
            this.state.editing = null;
        }
    }

    // ------------------------------------------------------------------ navigation

    onPropertyChange(ev) {
        this.state.propertyId = parseInt(ev.target.value);
        this.state.dateFrom = false;
        this.clearSelection();
        this.load();
    }

    shift(direction) {
        this.state.dateFrom = addDays(this.state.dateFrom, direction * this.state.days);
        this.clearSelection();
        this.load();
    }

    goToday() {
        this.state.dateFrom = this.data.today;
        this.clearSelection();
        this.load();
    }

    setDays(days) {
        this.state.days = days;
        this.clearSelection();
        this.load();
    }

    // ------------------------------------------------------------------ display

    dayInfo(iso) {
        const date = new Date(`${iso}T00:00:00Z`);
        const lang = document.documentElement.lang || undefined;
        const day = date.getUTCDay();
        return {
            weekday: date.toLocaleDateString(lang, { weekday: "short", timeZone: "UTC" }),
            day: date.getUTCDate(),
            month: date.toLocaleDateString(lang, { month: "short", timeZone: "UTC" }),
            weekend: day === 0 || day === 6,
            today: iso === this.data.today,
            firstOfMonth: date.getUTCDate() === 1,
        };
    }

    get todayLabel() {
        const date = new Date(`${this.data.today}T00:00:00Z`);
        const day = date.toLocaleDateString(document.documentElement.lang || undefined,
                                            { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
        return _t("Business date %(day)s", { day });
    }

    /** The property's occupancy per night: units taken (or blocked) out of all units, every type together. */
    get occupancy() {
        const types = this.data.types;
        const total = types.reduce((sum, type) => sum + type.total, 0);
        return this.data.dates.map((iso, index) => {
            const free = types.reduce((sum, type) => sum + Math.max(type.free[index] || 0, 0), 0);
            return total ? Math.round(((total - free) / total) * 100) : 0;
        });
    }

    occClass(percent) {
        return percent >= 90 ? "o_tk_occ_full" : percent >= 70 ? "o_tk_occ_high" : percent >= 40 ? "o_tk_occ_mid" : "o_tk_occ_low";
    }

    freeClass(type, index) {
        const free = type.free[index];
        if (type.stop_sell[index]) {
            return "o_tk_free_stopped";
        }
        if (free <= 0) {
            return "o_tk_free_none";
        }
        if (free <= Math.max(1, Math.round(type.total * 0.2))) {
            return "o_tk_free_low";
        }
        return "o_tk_free_ok";
    }

    formatPrice(value) {
        if (value === null || value === undefined) {
            return "—";
        }
        const { symbol, position, digits } = this.data.currency;
        const amount = value.toLocaleString(undefined, {
            minimumFractionDigits: digits > 0 && value % 1 ? digits : 0,
            maximumFractionDigits: digits,
        });
        return position === "before" ? `${symbol}${amount}` : `${amount} ${symbol}`;
    }

    stopTitle(type, index) {
        return type.stop_sell[index] ? _t("Stop-sell: closed for sale") : _t("Open for sale");
    }

    /** A derived plan's rule: "−10 %", "+$50". */
    rule(plan) {
        const adjustment = plan.adjustment;
        if (!adjustment) {
            return "";
        }
        const sign = adjustment.value < 0 ? "−" : "+";
        const value = Math.abs(adjustment.value);
        return adjustment.type === "percent" ? `${sign}${value} %` : `${sign}${this.formatPrice(value)}`;
    }

    basePlans(type) {
        return type.plans.filter((plan) => !plan.derived);
    }

    derivedPlans(type) {
        return type.plans.filter((plan) => plan.derived);
    }

    showsDerived(type) {
        return this.state.derivedAll || Boolean(this.state.unfolded[type.id]);
    }

    toggleDerived(type) {
        this.state.unfolded[type.id] = !this.showsDerived(type);
    }

    toggleType(type) {
        this.state.folded[type.id] = !this.state.folded[type.id];
    }

    derivedLabel(type) {
        const count = this.derivedPlans(type).length;
        return count === 1 ? _t("1 derived plan") : _t("%(count)s derived plans", { count });
    }

    unitsLabel(type) {
        return type.total === 1 ? _t("1 unit") : _t("%(count)s units", { count: type.total });
    }

    // ------------------------------------------------------------------ editing one cell

    key(...parts) {
        return parts.join(":");
    }

    isEditing(key) {
        return this.state.editing && this.state.editing.key === key;
    }

    startPrice(type, plan, index) {
        if (!this.data.can_edit || plan.derived) {
            return;
        }
        this.state.editing = {
            key: this.key("price", type.id, plan.id, index), kind: "price", typeId: type.id, planId: plan.id, index,
            value: plan.prices[index] ?? "",
        };
    }

    startMinStay(type, index) {
        if (!this.data.can_edit) {
            return;
        }
        this.state.editing = {
            key: this.key("min", type.id, index), kind: "min", typeId: type.id, index,
            value: type.min_stay[index] || "",
        };
    }

    /** Enter saves, Esc cancels; Tab / Shift+Tab, ↑ ↓ (and ← → before typing) save and move, as a spreadsheet. */
    async onEditKeydown(ev) {
        const editing = this.state.editing;
        if (!editing) {
            return;
        }
        const moves = { Tab: ev.shiftKey ? [0, -1] : [0, 1], ArrowDown: [1, 0], ArrowUp: [-1, 0] };
        if (String(ev.target.value) === String(editing.value)) {
            Object.assign(moves, { ArrowRight: [0, 1], ArrowLeft: [0, -1] });
        }
        if (ev.key === "Enter") {
            ev.preventDefault();
            await this.commit(ev.target.value);
        } else if (ev.key === "Escape") {
            this.state.editing = null;
        } else if (moves[ev.key]) {
            ev.preventDefault();
            const target = this.neighbour(editing, ...moves[ev.key]);
            await this.commit(ev.target.value);
            if (target) {
                target.start();
            }
        }
    }

    onEditBlur(ev, key) {
        if (this.isEditing(key)) {
            this.commit(ev.target.value);
        }
    }

    /** The editable rows in the order shown: each type's minimum stay, then its plans with their own prices. */
    get editableRows() {
        const rows = [];
        for (const type of this.data.types) {
            if (this.state.folded[type.id]) {
                continue;
            }
            rows.push({ kind: "min", type });
            for (const plan of this.basePlans(type)) {
                rows.push({ kind: "price", type, plan });
            }
        }
        return rows;
    }

    neighbour(editing, rowStep, dayStep) {
        const rows = this.editableRows;
        const current = rows.findIndex((row) => row.kind === editing.kind && row.type.id === editing.typeId
                                        && (row.kind === "min" || row.plan.id === editing.planId));
        const row = rows[current + rowStep];
        const index = editing.index + dayStep;
        if (!row || index < 0 || index >= this.data.dates.length) {
            return null;
        }
        return {
            start: () => (row.kind === "min" ? this.startMinStay(row.type, index) : this.startPrice(row.type, row.plan, index)),
        };
    }

    async commit(raw) {
        const editing = this.state.editing;
        if (!editing) {
            return;
        }
        const type = this.data.types.find((t) => t.id === editing.typeId);
        const date = this.data.dates[editing.index];
        if (editing.kind === "price") {
            const plan = type.plans.find((p) => p.id === editing.planId);
            const value = parseFloat(String(raw).replace(",", "."));
            if (isNaN(value) || value < 0) {
                this.notification.add(_t("Enter a price of 0 or more."), { type: "warning" });
                this.state.editing = null;
                return;
            }
            if (value === plan.prices[editing.index]) {
                this.state.editing = null;
                return;
            }
            await this.write([{ kind: "price", plan_id: plan.id, type_id: type.id, date, value }]);
        } else {
            const value = parseInt(raw || "0");
            if (isNaN(value) || value < 0 || value === (type.min_stay[editing.index] || 0)) {
                this.state.editing = null;
                return;
            }
            await this.write([{ kind: "min_stay", type_id: type.id, date, value }]);
        }
    }

    async toggleStopSell(type, index) {
        if (!this.data.can_edit || this.dragged) {
            return;
        }
        if (type.stop_sell[index] && !type.own_stop_sell[index]) {
            this.notification.add(
                _t("This stop-sell applies to every unit type: change it in Restrictions."),
                { type: "info" }
            );
            return;
        }
        await this.write([
            { kind: "stop_sell", type_id: type.id, date: this.data.dates[index], value: !type.stop_sell[index] },
        ]);
    }

    // ------------------------------------------------------------------ several days at once

    /** A press on a cell: the start of a selection (a drag), or with Shift its end. A press without a drag is a
     * click (edit, book, stop-sell). */
    onCellDown(ev, type, row, index, plan = null) {
        if (!this.data.can_edit || this.state.editing || ev.button !== 0) {
            return;
        }
        const planId = plan ? plan.id : false;
        const sel = this.state.sel;
        if (ev.shiftKey && sel && sel.typeId === type.id && sel.row === row && sel.planId === planId) {
            ev.preventDefault();
            sel.from = Math.min(sel.anchor, index);
            sel.to = Math.max(sel.anchor, index);
            sel.shown = true;
            this.dragged = true;
            return;
        }
        // the anchor of a drag or of a later Shift+click (no bar until then)
        this.state.sel = { typeId: type.id, row, planId, anchor: index, from: index, to: index, shown: false };
        this.drag = { typeId: type.id, row, planId, anchor: index };
        this.dragged = false;
    }

    onCellEnter(type, row, index, plan = null) {
        const drag = this.drag;
        if (!drag || drag.typeId !== type.id || drag.row !== row || drag.planId !== (plan ? plan.id : false)) {
            return;
        }
        if (index !== drag.anchor) {
            this.dragged = true;
        }
        this.state.sel = {
            typeId: type.id, row, planId: drag.planId, anchor: drag.anchor,
            from: Math.min(drag.anchor, index), to: Math.max(drag.anchor, index), shown: this.dragged,
        };
    }

    endDrag() {
        this.drag = null;
        // the click that follows the press reads `dragged`; reset after it
        setTimeout(() => (this.dragged = false));
    }

    /** A click on a cell, unless it ended a drag or a Shift+click: edit it (or book, on the free units). */
    onCellClick(callback) {
        if (!this.dragged) {
            callback();
        }
    }

    isSelected(type, row, index, plan = null) {
        const sel = this.state.sel;
        return Boolean(sel && sel.shown && sel.typeId === type.id && sel.row === row
                       && sel.planId === (plan ? plan.id : false) && index >= sel.from && index <= sel.to);
    }

    clearSelection() {
        this.state.sel = null;
        this.state.bulk = { price: "", percent: "", minStay: "" };
    }

    get selection() {
        const sel = this.state.sel;
        if (!sel || !sel.shown) {
            return null;
        }
        const type = this.data.types.find((t) => t.id === sel.typeId);
        const plan = sel.planId ? type.plans.find((p) => p.id === sel.planId) : null;
        const days = sel.to - sel.from + 1;
        const first = this.dayInfo(this.data.dates[sel.from]);
        const last = this.dayInfo(this.data.dates[sel.to]);
        return {
            type, plan, days,
            priceable: Boolean(plan && !plan.derived),
            title: days === 1 ? _t("1 day") : _t("%(count)s days", { count: days }),
            range: _t("%(from)s → %(to)s", { from: `${first.weekday} ${first.day} ${first.month}`,
                                              to: `${last.weekday} ${last.day} ${last.month}` }),
            what: plan ? `${type.name} · ${plan.name}` : type.name,
        };
    }

    indexes() {
        const sel = this.state.sel;
        return Array.from({ length: sel.to - sel.from + 1 }, (_, i) => sel.from + i);
    }

    async applyBulk(kind) {
        const sel = this.state.sel;
        const { type, plan } = this.selection;
        const dates = this.data.dates;
        let changes;
        if (kind === "price" || kind === "percent") {
            const raw = parseFloat(String(this.state.bulk[kind]).replace(",", "."));
            if (isNaN(raw) || (kind === "price" && raw < 0)) {
                this.notification.add(_t("Enter a number first."), { type: "warning" });
                return;
            }
            changes = this.indexes().map((index) => {
                const current = plan.prices[index] ?? 0;
                const value = kind === "price" ? raw : Math.max(0, Math.round(current * (1 + raw / 100) * 100) / 100);
                return { kind: "price", plan_id: plan.id, type_id: type.id, date: dates[index], value };
            });
        } else if (kind === "min_stay") {
            const value = parseInt(this.state.bulk.minStay || "0");
            if (isNaN(value) || value < 0) {
                this.notification.add(_t("Enter a number of nights."), { type: "warning" });
                return;
            }
            changes = this.indexes().map((index) => ({ kind: "min_stay", type_id: type.id, date: dates[index], value }));
        } else {
            const value = kind === "close";
            changes = this.indexes()
                .filter((index) => value || type.own_stop_sell[index])
                .map((index) => ({ kind: "stop_sell", type_id: type.id, date: dates[index], value }));
        }
        if (!changes.length) {
            this.clearSelection();
            return;
        }
        await this.write(changes);
        this.notification.add(_t("%(count)s days changed.", { count: sel.to - sel.from + 1 }), { type: "success" });
        this.clearSelection();
    }

    onBulkKeydown(ev, kind) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.applyBulk(kind);
        } else if (ev.key === "Escape") {
            this.clearSelection();
        }
    }

    // ------------------------------------------------------------------ actions

    openBooking(type, index) {
        const dateFrom = this.data.dates[index];
        this.actionService.doAction("tk_resort.tk_resort_booking_wizard_action", {
            additionalContext: {
                default_property_id: this.state.propertyId,
                default_date_from: dateFrom,
                default_date_to: addDays(dateFrom, 1),
                default_unit_type_id: type.id,
            },
            onClose: () => this.load(),
        });
    }

    openUpdateWizard() {
        this.actionService.doAction("tk_resort.tk_resort_rate_update_wizard_action", {
            additionalContext: {
                default_property_id: this.state.propertyId,
                default_date_from: this.state.dateFrom,
                default_date_to: addDays(this.state.dateFrom, this.state.days - 1),
            },
            onClose: () => this.load(),
        });
    }
}

registry.category("actions").add("tk_resort.rate_grid", TkResortRateGrid);
