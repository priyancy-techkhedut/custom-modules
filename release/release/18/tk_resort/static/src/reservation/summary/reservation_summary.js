/**
 * The top of the reservation form: where the stay stands (its journey, the moment: arrives in 3 days, in house night
 * 2 of 4, leaves today), the stay as a ticket (guest, dates, guests, units, plan, source), the money (total, paid,
 * balance due) and what the team must know (allergies, likes, special requests, open requests), with the next step
 * as one button. The rest of the form stays Odoo's (and every add-on's buttons and pages with it).
 */
import { Component, onPatched, onWillStart, status, useState } from "@odoo/owl";
import { formatCurrency } from "@web/core/currency";
import { deserializeDate } from "@web/core/l10n/dates";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

const JOURNEY = ["draft", "confirmed", "checked_in", "checked_out"];

export class TkReservationSummary extends Component {
    static template = "tk_resort.ReservationSummary";
    static props = { ...standardWidgetProps };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.state = useState({ summary: null, busy: false });
        onWillStart(() => this.load());
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                this.load();
            }
        });
    }

    get record() {
        return this.props.record;
    }

    /** The saved stay: when it changes (a save, a button), the panel follows. */
    signature() {
        const data = this.record.data;
        return JSON.stringify([this.record.resId, data.state, data.amount_total, data.unit_names, data.partner_id?.id,
                               String(data.date_from), String(data.date_to)]);
    }

    async load() {
        this.loaded = this.signature();
        if (!this.record.resId) {
            this.state.summary = null;
            return;
        }
        this.state.summary = await this.orm.call("tk.resort.reservation", "tk_summary", [[this.record.resId]]);
    }

    // ------------------------------------------------------------------ words

    money(amount) {
        return formatCurrency(amount || 0, this.state.summary.money.currency_id);
    }

    day(value) {
        if (!value) {
            return "";
        }
        const date = typeof value === "string" ? deserializeDate(value) : value;
        return date.toLocaleString({ weekday: "short", day: "numeric", month: "short" });
    }

    get journey() {
        const s = this.state.summary;
        const labels = {
            draft: _t("Quotation"), confirmed: _t("Confirmed"), checked_in: _t("In house"), checked_out: _t("Checked out"),
        };
        const at = s.state === "hold" ? 0 : JOURNEY.indexOf(s.state);
        return JOURNEY.map((key, index) => ({
            key, label: key === "draft" && s.state === "hold" ? _t("On hold") : labels[key],
            done: at >= 0 && index < at, now: index === at,
        }));
    }

    get stopped() {
        return ["cancelled", "no_show"].includes(this.state.summary.state);
    }

    get momentLabel() {
        const { moment, days, nights, state, state_label } = this.state.summary;
        if (moment === "in_house") {
            return _t("In house · night %(night)s of %(nights)s", { night: days, nights });
        }
        if (moment === "leaving") {
            return _t("Leaves today");
        }
        if (moment === "arriving") {
            return _t("Arrives today");
        }
        if (moment === "later") {
            return days === 1 ? _t("Arrives tomorrow") : _t("Arrives in %(days)s days", { days });
        }
        return state === "checked_out" ? _t("Stay over") : state_label;
    }

    get guestsLabel() {
        const { adults, children } = this.record.data;
        const a = adults === 1 ? _t("1 adult") : _t("%(count)s adults", { count: adults });
        if (!children) {
            return a;
        }
        const c = children === 1 ? _t("1 child") : _t("%(count)s children", { count: children });
        return `${a} · ${c}`;
    }

    get nightsLabel() {
        const nights = this.record.data.nights;
        return nights === 1 ? _t("1 night") : _t("%(nights)s nights", { nights });
    }

    get units() {
        return (this.record.data.unit_names || "").split(",").map((name) => name.trim()).filter(Boolean);
    }

    get unassignedLabel() {
        const count = this.state.summary.unassigned;
        return count === 1 ? _t("1 unit to assign") : _t("%(count)s units to assign", { count });
    }

    get paidPercent() {
        const { total, paid } = this.state.summary.money;
        return total ? Math.min(100, Math.round((paid / total) * 100)) : 0;
    }

    get requestsLabel() {
        const { open, late } = this.state.summary.requests;
        const text = open === 1 ? _t("1 open request") : _t("%(count)s open requests", { count: open });
        return late ? _t("%(text)s, %(late)s late", { text, late }) : text;
    }

    get step() {
        const step = this.state.summary.step;
        const labels = {
            action_confirm: [_t("Confirm the booking"), "fa-check"],
            action_check_in: [_t("Check in"), "fa-sign-in"],
            action_check_out: [_t("Check out"), "fa-sign-out"],
            action_assign_units: [_t("Assign the units"), "fa-key"],
        };
        return step && labels[step] ? { name: step, label: labels[step][0], icon: labels[step][1] } : null;
    }

    initials(name) {
        return (name || "").split(/\s+/).filter(Boolean).slice(0, 2).map((word) => word[0].toUpperCase()).join("");
    }

    // ------------------------------------------------------------------ doing

    /** A method of the record run as the form's own buttons run it (`call_button`: the action it returns is
     * completed by the server, a wizard opens). The record is reloaded after, unless the action left the form
     * (the folio opened in its place). */
    async button(name, resModel = "tk.resort.reservation", resId = this.record.resId) {
        const reload = () => status(this) === "mounted" && this.record.load();
        await this.actionService.doActionButton({ type: "object", name, resModel, resId, onClose: reload });
        await reload();
    }

    /** The next step: saved first, then the same method as the header's button. */
    async runStep() {
        const step = this.step;
        if (!step || this.state.busy) {
            return;
        }
        this.state.busy = true;
        try {
            if (await this.record.save()) {
                await this.button(step.name);
            }
        } finally {
            this.state.busy = false;
        }
    }

    openGuest360() {
        return this.button("action_tk_guest360", "res.partner", this.state.summary.guest.id);
    }

    async openFolio() {
        if (await this.record.save()) {
            await this.button("action_open_folios");
        }
    }

    openRequests() {
        return this.button("action_open_requests");
    }
}

registry.category("view_widgets").add("tk_reservation_summary", {
    component: TkReservationSummary,
    fieldDependencies: [
        { name: "state", type: "selection" },
        { name: "date_from", type: "date" },
        { name: "date_to", type: "date" },
        { name: "nights", type: "integer" },
        { name: "adults", type: "integer" },
        { name: "children", type: "integer" },
        { name: "unit_names", type: "char" },
        { name: "amount_total", type: "monetary" },
        { name: "partner_id", type: "many2one", relation: "res.partner" },
        { name: "rate_plan_id", type: "many2one", relation: "tk.resort.rate.plan" },
        { name: "source_id", type: "many2one", relation: "tk.resort.booking.source" },
    ],
});
