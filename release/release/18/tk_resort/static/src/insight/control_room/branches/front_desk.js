/**
 * The Front desk of the Control Room: four tiles (rooms ready when due, online check-in, what today's departures
 * owe, requests answered late), will rooms be ready when guests arrive (arrivals by expected hour against rooms
 * ready, projected from the day's cleaning pace), requests against their promise by team, the desk's rows needing
 * attention and what guests ask for. Figures from `_tk_cr_front_desk` (models/insight/control_room/front_desk.py).
 * Every figure opens the records behind it: a tile, an hour of the arrivals chart, a team, a kind of request.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCard } from "../components/charts";
import { CR_COMPONENTS, colorVar, stateVar } from "../components/components";
import { QueueCard } from "../components/queue";

export class TkControlRoomFrontDesk extends Component {
    static template = "tk_resort.CrFrontDesk";
    static components = { ...CR_COMPONENTS, ChartCard, QueueCard };
    static props = {
        payload: { type: [Object, Boolean], optional: true },
        queue: Array,
        data: Object,
        branch: { optional: true },
    };

    get p() {
        return this.props.payload || {};
    }

    get readySpec() {
        const ready = this.p.ready;
        const spec = {
            type: "line", labels: ready.labels, format: "int", opens: ready.opens,
            y: { beginAtZero: true, precision: 0 },
            datasets: [
                { type: "bar", label: _t("Arrivals in the hour"), data: ready.arrivals, color: "lilac", order: 3 },
                { label: _t("Arrived or due"), data: ready.due, color: "violet", stepped: true, width: 2.4, tension: 0 },
                { label: _t("Rooms ready"), data: ready.actual, color: "mint", stepped: true, width: 2.4, tension: 0 },
                {
                    label: _t("Rooms ready, projected"), data: ready.projected, color: "mint", stepped: true, dash: true,
                    width: 2.4, tension: 0,
                },
            ],
        };
        if (ready.now !== null && ready.now !== undefined) {
            spec.mark = { index: ready.now, label: _t("now") };
        }
        return spec;
    }

    get readyLegend() {
        const legend = [
            { label: _t("Arrivals per hour"), color: "lilac" },
            { label: _t("Arrived or due"), color: "violet" },
            { label: _t("Rooms ready"), color: "mint" },
        ];
        if ((this.p.ready.projected || []).some((value) => value !== null)) {
            legend.push({ label: _t("Projected"), dash: true });
        }
        return legend;
    }

    get asksLegend() {
        const legend = [{ label: _t("Last 30 days"), color: "lilac" }];
        if (this.p.asks.baseline) {
            legend.push({ label: _t("The 30 days before (tick)"), dash: true });
        }
        return legend;
    }

    get queueEmpty() {
        return _t("Every arrival has a room on time and no request is late.");
    }

    barStyle(row) {
        const color = row.color ? colorVar(row.color) : stateVar(row.state || "good");
        return `width: ${Math.max(2, Math.min(100, row.bar || 0))}%; background: ${color}`;
    }

    open(spec) {
        this.env.tkCr.open(spec);
    }
}

registry.category("tk_resort.control_room_branches").add("front_desk", { component: TkControlRoomFrontDesk });
