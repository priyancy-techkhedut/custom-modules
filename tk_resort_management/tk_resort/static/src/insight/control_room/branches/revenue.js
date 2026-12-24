/**
 * The Control Room's Revenue branch: the month's ADR, RevPAR (the Overview's) and net ADR after commission, the
 * pace of the next 30 nights (the Overview's); will we fill the next 30 nights (on the books, last year at the same
 * lead, the forecast); what each channel leaves us; how far ahead guests book and who cancels; can we trust the
 * forecast and the rates; the branch's rows needing attention. Figures come from `_tk_cr_revenue` (revenue.py).
 * Every figure opens the records behind it: a tile, a night of the pace, a seller, a lead time, a forecast error.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCard } from "../components/charts";
import { CR_COMPONENTS, openLabel } from "../components/components";
import { QueueCard } from "../components/queue";

export class TkControlRoomRevenue extends Component {
    static template = "tk_resort.CrRevenue";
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

    get emptyText() {
        return _t("The revenue figures could not be read: they come back with the next refresh.");
    }

    get paceSpec() {
        const pace = this.p.pace;
        return {
            type: "bar", labels: pace.labels, dates: true, format: "pct", opens: pace.opens,
            y: { min: 0, max: 100, step: 25, suffix: "%" },
            datasets: [
                { label: _t("On the books"), data: pace.books, colors: pace.colors, thickness: 16, order: 3 },
                { type: "line", label: _t("Forecast"), data: pace.forecast, color: "violet", width: 2.2, order: 1 },
                { type: "line", label: _t("Last year, same days before"), data: pace.last_year, color: "faint",
                  dash: true, width: 1.6, order: 2 },
            ],
        };
    }

    get paceLegend() {
        return [
            { label: _t("On the books"), color: "lilac" },
            { label: _t("Above 95%"), color: "amber" },
            { label: _t("10+ points behind"), color: "coralSoft" },
            { label: _t("Forecast"), color: "violet" },
            { label: _t("Last year"), dash: true },
        ];
    }

    get cancelSpec() {
        const cancel = this.p.cancel;
        const top = Math.max(35, ...cancel.rates.filter((rate) => rate !== null).map((rate) => Math.ceil(rate / 5) * 5 + 5));
        const format = this.env.tkCr.format;
        return {
            type: "bar", labels: cancel.labels, format: "int", opens: cancel.opens,
            y: { beginAtZero: true, precision: 0 },
            y1: { min: 0, max: top, suffix: "%" },
            datasets: [
                { label: _t("Bookings"), data: cancel.made, color: "lilac", thickness: 46, radius: 8 },
                { type: "line", label: _t("Cancelled"), data: cancel.rates, color: "coral", axis: "y1", points: true,
                  width: 2.4, tension: 0 },
                { type: "line", label: _t("Cancellation limit"), data: cancel.labels.map(() => cancel.limit),
                  color: "faint", dash: true, axis: "y1", width: 1.4 },
            ],
            // bookings are counts, the two lines are percentages
            configure: (config) => {
                config.options.plugins.tooltip.callbacks.label = (c) => c.parsed.y === null || c.parsed.y === undefined
                    ? null : ` ${c.dataset.label}: ${format(c.parsed.y, c.datasetIndex ? "pct" : "int")}`;
            },
        };
    }

    get cancelLegend() {
        return [
            { label: _t("Bookings"), color: "lilac" },
            { label: _t("Cancelled"), color: "coral" },
            { label: _t("Limit"), dash: true },
        ];
    }

    get gapsMore() {
        const count = this.p.trust?.more || 0;
        return count === 1 ? _t("and 1 more gap in the next 90 nights") : _t("and %(count)s more gaps in the next 90 nights", { count });
    }

    get channelsMore() {
        const count = this.p.channels?.more || 0;
        return count === 1 ? _t("and 1 more seller") : _t("and %(count)s more sellers", { count });
    }

    span(row) {
        return `left: ${Math.min(row.from, row.to)}%; width: ${Math.abs(row.from - row.to)}%`;
    }

    open(spec) {
        if (spec) {
            this.env.tkCr.open(spec);
        }
    }

    openLabel(figure) {
        return openLabel(figure);
    }
}

registry.category("tk_resort.control_room_branches").add("revenue", { component: TkControlRoomRevenue });
