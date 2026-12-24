/**
 * Rooms & upkeep, a branch of the Control Room: four tiles (ready to sell, departure clean against the standard,
 * inspections failed, out of order), the units by housekeeping state, the cleaning time by kind against the
 * standard, the housekeepers' week, the units out of order and the repairs by age, and the rows needing attention.
 * Every figure comes from the server (`_tk_cr_rooms`, models/insight/control_room/rooms.py), with what a click on it
 * opens (`open`): a tile, a part of the ring, a kind of cleaning, a housekeeper, a part of the repairs bar.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCanvas, ChartCard } from "../components/charts";
import { CR_COMPONENTS, openLabel } from "../components/components";
import { QueueCard } from "../components/queue";

/** The colour of a bar by its state: on track in the theme's accent. */
const STATE_COLOR = { good: "violet", warn: "warn", bad: "bad" };

export class TkControlRoomRooms extends Component {
    static template = "tk_resort.CrRooms";
    static components = { ...CR_COMPONENTS, ChartCanvas, ChartCard, QueueCard };
    static props = {
        payload: { type: [Object, Boolean], optional: true },
        queue: Array,
        data: Object,
        branch: { optional: true },
    };

    get p() {
        return this.props.payload || {};
    }

    get unavailableText() {
        return _t("The figures of Rooms & upkeep could not be read just now: they show again at the next refresh.");
    }

    // ------------------------------------------------------------------ units right now

    get unitsSpec() {
        const segments = this.p.units.segments;
        return {
            type: "doughnut", labels: segments.map((s) => s.label), format: "int", cutout: "68%",
            datasets: [{ label: _t("Units"), data: segments.map((s) => s.value), colors: segments.map((s) => s.color),
                         opens: segments.map((s) => s.open) }],
        };
    }

    get unitsLabel() {
        return _t("Units by housekeeping state: %(states)s", {
            states: this.p.units.segments.map((s) => s.text).join(", "),
        });
    }

    get unitsLegend() {
        return this.p.units.segments.map((s) => ({ label: s.text, color: s.color }));
    }

    get readyText() {
        return _t("ready to sell");
    }

    // ------------------------------------------------------------------ cleaning time

    get cleanSpec() {
        const bars = this.p.clean.bars;
        return {
            type: "bar", labels: bars.map((b) => b.label), format: "int", opens: bars.map((b) => b.open),
            y: { beginAtZero: true, suffix: " min" },
            datasets: [
                { label: _t("Today, minutes"), data: bars.map((b) => b.today),
                  colors: bars.map((b) => STATE_COLOR[b.state] || "violet"), thickness: 30, radius: 8 },
                { label: _t("Standard, minutes"), data: bars.map((b) => b.standard), color: "barMuted",
                  thickness: 30, radius: 8 },
            ],
        };
    }

    get cleanLegend() {
        return [{ label: _t("Today"), color: "violet" }, { label: _t("Standard"), color: "barMuted" }];
    }

    // ------------------------------------------------------------------ housekeepers, out of order

    get keepersQuestion() {
        return this.p.keepers.question || _t("Rooms today, minutes a room, inspections failed");
    }

    get repairsLabel() {
        return _t("Open repairs by age: %(ages)s", { ages: this.p.ooo.repairs.aria });
    }

    // ------------------------------------------------------------------ what a click opens

    open(spec) {
        if (spec) {
            this.env.tkCr.open(spec);
        }
    }

    openLabel(figure) {
        return openLabel(figure);
    }
}

registry.category("tk_resort.control_room_branches").add("rooms", { component: TkControlRoomRooms });
