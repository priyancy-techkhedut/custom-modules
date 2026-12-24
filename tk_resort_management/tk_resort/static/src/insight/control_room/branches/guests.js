/**
 * The Guests branch of the Control Room: four tiles (review score over 4 weeks, reviews answered in 48 h, guests
 * who came back, upgrades accepted), how guests leave (average review by week against the target, the low scores),
 * loyalty points earned and used, and the reviews still to answer. Figures from `_tk_cr_guests`
 * (models/insight/control_room/guests.py). Every figure opens the records behind it: a tile, a week of a chart.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCanvas, ChartCard } from "../components/charts";
import { CR_COMPONENTS } from "../components/components";
import { QueueCard } from "../components/queue";

export class TkControlRoomGuests extends Component {
    static template = "tk_resort.CrGuests";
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

    get moodSpec() {
        const mood = this.p.mood;
        return {
            type: "line", labels: mood.labels, dates: true, opens: mood.opens,
            y: { min: mood.y_min, max: 5, step: 0.5 },
            y1: { min: 0, max: mood.y1_max, precision: 0 },
            datasets: [
                { label: _t("Average review"), data: mood.means, color: "violet", fill: true, points: true, width: 2.4 },
                { label: _t("Target"), data: mood.labels.map(() => mood.target), color: "faint", dash: true, width: 1.4 },
                {
                    type: "bar", label: _t("Low scores (1–2)"), data: mood.low, color: "coralSoft", axis: "y1",
                    thickness: 14, radius: 4,
                },
            ],
        };
    }

    get moodLegend() {
        return [
            { label: _t("Average review"), color: "violet" },
            { label: _t("Low scores (1–2)"), color: "coralSoft" },
            { label: _t("Target"), dash: true },
        ];
    }

    get loyaltySpec() {
        const loyalty = this.p.loyalty;
        return {
            type: "bar", labels: loyalty.labels, format: "int", opens: loyalty.opens,
            y: { beginAtZero: true },
            datasets: [
                { label: _t("Points earned"), data: loyalty.earned, color: "violet", radius: 8, thickness: 26 },
                { label: _t("Points used"), data: loyalty.used, color: "chartLime", radius: 8, thickness: 26 },
                {
                    type: "line", label: _t("Weekly mean earned"), data: loyalty.labels.map(() => loyalty.mean),
                    color: "ly", dash: true, width: 1.4,
                },
            ],
        };
    }

    get loyaltyLegend() {
        return [
            { label: _t("Earned"), color: "violet" },
            { label: _t("Used"), color: "chartLime" },
            { label: _t("Weekly mean earned"), dash: true },
        ];
    }

    get queueEmpty() {
        return _t("Every review has its answer.");
    }
}

registry.category("tk_resort.control_room_branches").add("guests", { component: TkControlRoomGuests });
