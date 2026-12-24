/**
 * Services, a branch of the Control Room: tiles for the spa, the activities, the outlets and package leakage, the
 * spa's hours booked by weekday, today's activities, outlet spend per occupied night, the events of the next 30
 * days, and the rows needing attention. A part whose feature is switched off is not drawn: a calm card says so.
 * Every figure comes from the server (`_tk_cr_services`, models/insight/control_room/services.py), with what a click
 * on it opens (`open`): a tile, a weekday of the spa, an activity, an outlet's bar, the events.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCard } from "../components/charts";
import { CR_COMPONENTS } from "../components/components";
import { QueueCard } from "../components/queue";

/** The colour of a bar by its state: on track in the spa's pink, as the preview draws it. */
const SPA_COLOR = { good: "pink", warn: "warn", bad: "bad" };
const CARDS = ["spa", "activities", "outlets", "events", "off"];

/**
 * A chart of two series on one axis (the spa's weeks past and days ahead, an outlet's two months): a click opens
 * the bar or the point under the pointer first, else what its column opens.
 */
function openUnderPointerFirst(config) {
    const open = config.options.onClick;
    if (open) {
        config.options.onClick = (event, elements, chart) => {
            const under = chart.getElementsAtEventForMode(event, "nearest", { intersect: true }, true);
            open(event, [...under, ...elements], chart);
        };
    }
}

export class TkControlRoomServices extends Component {
    static template = "tk_resort.CrServices";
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

    get unavailableText() {
        return _t("The figures of Services could not be read just now: they show again at the next refresh.");
    }

    get nothingText() {
        return _t("None of the services is in use at this property yet.");
    }

    /** The span of each tile: four on a row, fewer share it. */
    get tileClass() {
        const count = this.p.tiles.length;
        return count >= 4 ? "cr-s3" : count === 3 ? "cr-s4" : count === 2 ? "cr-s6" : "cr-s12";
    }

    /** Cards two by two; the last one alone takes the whole row. */
    cardClass(key) {
        const shown = CARDS.filter((card) => (card === "off" ? this.p.off.length : this.p[card]));
        const index = shown.indexOf(key);
        return index === shown.length - 1 && shown.length % 2 ? "cr-s12" : "cr-s6";
    }

    // ------------------------------------------------------------------ the spa

    /** The last 4 weeks have a booking (else only the days ahead are drawn). */
    get spaHasPast() {
        return this.p.spa.past.some((value) => value !== null && value !== undefined);
    }

    get spaSpec() {
        const spa = this.p.spa;
        const datasets = [
            { type: "line", label: _t("Next 7 days, on the books"), data: spa.ahead, color: "violet", points: true,
              tension: 0.3, order: 1, opens: spa.opens_ahead },
            { type: "line", label: _t("Limit"), data: spa.labels.map(() => spa.limit), color: "faint", dash: true,
              width: 1.4, order: 0 },
        ];
        if (this.spaHasPast) {
            datasets.unshift({ label: _t("Last 4 weeks"), data: spa.past, thickness: 38, radius: 8, order: 2,
                               colors: spa.past_states.map((s) => SPA_COLOR[s] || "pink"), opens: spa.opens_past });
        }
        return { type: "bar", labels: spa.labels, format: "pct", y: { min: 0, max: 100, step: 25, suffix: "%" }, datasets,
                 opens: spa.opens, configure: openUnderPointerFirst };
    }

    get spaLegend() {
        const legend = [
            { label: _t("Next 7 days, on the books"), color: "violet" },
            { label: _t("Limit %(limit)s", { limit: `${this.p.spa.limit}%` }), dash: true },
        ];
        if (this.spaHasPast) {
            legend.unshift({ label: _t("Last 4 weeks"), color: "pink" });
        }
        return legend;
    }

    // ------------------------------------------------------------------ outlets

    get outletsSpec() {
        const outlets = this.p.outlets;
        const datasets = [{ label: _t("This month"), data: outlets.bars.map((b) => b.now), color: "violet",
                            thickness: 16, radius: 8, opens: outlets.bars.map((b) => b.open_now) }];
        if (outlets.has_before) {
            datasets.push({ label: _t("Last month"), data: outlets.bars.map((b) => b.before), color: "lilac",
                            thickness: 16, radius: 8, opens: outlets.bars.map((b) => b.open_before) });
        }
        const currency = this.props.data.property?.currency || {};
        const symbol = currency.symbol || "";
        const x = currency.position === "after" ? { beginAtZero: true, suffix: ` ${symbol}` }
            : { beginAtZero: true, prefix: symbol };
        // spend per night is often a few units: the tooltip keeps the cents (the console's money format drops them)
        const money = (value) => (currency.position === "after" ? `${value.toFixed(2)} ${symbol}` : `${symbol} ${value.toFixed(2)}`);
        const configure = (config) => {
            config.options.plugins.tooltip.callbacks.label = (c) =>
                (c.parsed.x === null || c.parsed.x === undefined ? null : ` ${c.dataset.label}: ${money(c.parsed.x)}`);
            openUnderPointerFirst(config);
        };
        return { type: "bar", indexAxis: "y", labels: outlets.bars.map((b) => b.name), x, datasets, configure };
    }

    get outletsLegend() {
        const legend = [{ label: _t("This month"), color: "violet" }];
        if (this.p.outlets.has_before) {
            legend.push({ label: _t("Last month"), color: "lilac" });
        }
        return legend;
    }

    get outletsHeight() {
        return Math.max(140, 44 * this.p.outlets.bars.length + 40);
    }

    // ------------------------------------------------------------------ events

    get eventsMore() {
        const count = this.p.events.more || 0;
        return count ? _t("%(count)s more events", { count }) : "";
    }

    openSettings() {
        this.env.tkCr.open({ xmlid: "tk_resort.tk_resort_config_settings_action" });
    }
}

registry.category("tk_resort.control_room_branches").add("services", { component: TkControlRoomServices });
