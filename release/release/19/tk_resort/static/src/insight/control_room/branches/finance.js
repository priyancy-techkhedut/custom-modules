/**
 * The Finance branch of the Control Room: what guests in house owe, the city ledger over 60 days, the arrivals
 * secured by deposits and the days to collect (tiles); the spend beyond the room by week; who still owes us (the
 * city ledger by age, shown with the Invoicing rights); the deposit ring; commissions and fees; the money rows
 * needing attention. Figures come from `_tk_cr_finance` (models/insight/control_room/finance.py).
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCard } from "../components/charts";
import { CR_COMPONENTS, openLabel, stateVar } from "../components/components";
import { QueueCard } from "../components/queue";

export class TkControlRoomFinance extends Component {
    static template = "tk_resort.CrFinance";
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

    /** The spend card is wider when the city ledger is not shown (no Invoicing rights). */
    get spendSpan() {
        return this.p.ledger ? "cr-s5" : "cr-s8";
    }

    get depositSpan() {
        return this.p.ledger ? "cr-s3" : "cr-s4";
    }

    get spendSpec() {
        const s = this.p.spend;
        const currency = this.props.data.property.currency || {};
        const before = currency.position !== "after";
        return {
            type: "bar", labels: s.labels, dates: true, format: "money", opens: s.opens,
            x: { stacked: true },
            y: { stacked: true, beginAtZero: true, prefix: before ? currency.symbol : "",
                 suffix: before ? "" : ` ${currency.symbol}` },
            datasets: [
                { label: _t("Outlets"), data: s.series.outlet, color: "violet", stack: "s", thickness: 28, radius: 4 },
                { label: _t("Spa"), data: s.series.spa, color: "pink", stack: "s", thickness: 28, radius: 4 },
                { label: _t("Activities"), data: s.series.activity, color: "amber", stack: "s", thickness: 28, radius: 4 },
                { label: _t("Extras and fees"), data: s.series.extra, color: "peri", stack: "s", thickness: 28, radius: 4 },
                { type: "line", label: _t("7-week mean"), data: s.labels.map(() => s.mean), color: "ink", dash: true,
                  width: 1.4, tension: 0 },
            ],
        };
    }

    get spendLegend() {
        return [
            { label: _t("Outlets"), color: "violet" }, { label: _t("Spa"), color: "pink" },
            { label: _t("Activities"), color: "amber" }, { label: _t("Extras and fees"), color: "peri" },
            { label: _t("7-week mean"), dash: true },
        ];
    }

    debtorStyle(debtor) {
        return `width: ${Math.max(2, Math.min(100, debtor.bar))}%; background: var(${debtor.color === "lilac"
            ? "--cr-accent-soft" : "--cr-c-coral-soft"})`;
    }

    dayStyle(day) {
        if (day.value === null || day.value === undefined) {
            return "height: 0";
        }
        const color = day.state === "good" ? "var(--cr-accent-soft)" : stateVar(day.state);
        return `height: ${Math.max(4, Math.min(100, day.value))}%; background: ${color}`;
    }

    get ledgerButton() {
        return _t("Open the city ledger");
    }

    openLabel(figure) {
        return openLabel(figure);
    }

    open(spec) {
        if (spec) {
            this.env.tkCr.open(spec);
        }
    }
}

registry.category("tk_resort.control_room_branches").add("finance", { component: TkControlRoomFinance });
