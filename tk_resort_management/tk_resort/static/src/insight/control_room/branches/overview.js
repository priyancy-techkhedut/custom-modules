/**
 * The Overview of the Control Room (also the example of a branch screen): the property right now, four pastel
 * tiles, the resort's health, "Needs attention" from every branch, tonight's gauge, 60 nights of occupancy, the
 * month's money by source, the guest to welcome, everyday actions and who is on shift.
 *
 * A branch screen is a component registered in `tk_resort.control_room_branches` under its key, given
 * {payload (its `_tk_cr_<key>`), queue (its rows), data (the whole console answer), branch (its menu entry)}.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCanvas, ChartCard } from "../components/charts";
import { CR_COMPONENTS, openLabel, stateVar, stateWord } from "../components/components";
import { QueueCard } from "../components/queue";

export class TkControlRoomOverview extends Component {
    static template = "tk_resort.CrOverview";
    static components = { ...CR_COMPONENTS, ChartCanvas, ChartCard, QueueCard };
    static props = {
        payload: { type: [Object, Boolean], optional: true },
        queue: Array,
        data: Object,
        branch: { optional: true },
    };

    stateColor(state) {
        return stateVar(state);
    }

    get p() {
        return this.props.payload || {};
    }

    get prop() {
        return this.props.data.property;
    }

    get health() {
        return this.props.data.health;
    }

    get photoStyle() {
        return this.prop.photo ? `background-image: url('${this.prop.photo}')` : "";
    }

    get spotStyle() {
        const photo = this.p.spotlight?.photo || this.prop.photo;
        return photo ? `background-image: url('${photo}')` : "";
    }

    get healthWord() {
        return _t("of 100 · %(word)s", { word: stateWord(this.health.state) });
    }

    get healthNote() {
        const h = this.health;
        if (!h.measured) {
            return _t("The score appears once a branch reports its signals.");
        }
        if (h.watch.length > 4) {
            return _t("%(count)s more to look at, marked in the menu", { count: h.watch.length - 4 });
        }
        if (h.watch.length) {
            if (!h.calm) {
                return "";
            }
            return h.calm === 1 ? _t("1 other branch is on track")
                : _t("%(count)s other branches are on track", { count: h.calm });
        }
        return _t("Every branch is on track");
    }

    get queueEmpty() {
        return this.props.data.branches.length
            ? _t("Nothing needs attention right now.")
            : _t("Each branch adds here what is late, at risk or wrong.");
    }

    get tonightLabel() {
        const t = this.p.tonight;
        return [t.text, t.forecast_text, t.last_year_text].filter(Boolean).join(", ");
    }

    get tonightMarks() {
        const t = this.p.tonight;
        return [
            { value: t.last_year, color: "faint", label: t.last_year_text },
            { value: t.forecast, color: "violet", label: t.forecast_text },
        ];
    }

    typeBar(type) {
        const all = type.sellable + type.ooo || 1;
        return {
            sold: `width: ${(100 * type.sold) / all}%`,
            ooo: `width: ${(100 * type.ooo) / all}%`,
            text: type.ooo ? `${type.sold}/${type.sellable} +${type.ooo}` : `${type.sold}/${type.sellable}`,
            label: type.ooo
                ? _t("%(sold)s of %(sellable)s sold, %(ooo)s out of order", { sold: type.sold, sellable: type.sellable, ooo: type.ooo })
                : _t("%(sold)s of %(sellable)s sold", { sold: type.sold, sellable: type.sellable }),
        };
    }

    get nightsSpec() {
        const n = this.p.nights;
        return {
            type: "line", labels: n.labels, dates: true, format: "pct", opens: n.opens,
            mark: { index: n.today, label: _t("today") },
            y: { min: 0, max: 100, step: 20, suffix: "%" },
            datasets: [
                { label: _t("Occupancy"), data: n.actual, color: "violet", fill: true, width: 2.4 },
                { label: _t("On the books"), data: n.books, color: "mint", width: 2.4 },
                { label: _t("Forecast"), data: n.forecast, color: "orange", dash: true },
                { label: _t("Last year"), data: n.last_year, color: "ly", width: 1.6 },
            ],
        };
    }

    get nightsLegend() {
        return [
            { label: _t("Occupancy"), color: "violet" }, { label: _t("On the books"), color: "mint" },
            { label: _t("Forecast"), color: "orange" }, { label: _t("Last year"), color: "ly" },
        ];
    }

    get mixSpec() {
        const parts = this.p.mix.parts;
        return {
            type: "doughnut", labels: parts.map((part) => part.label), format: "money",
            datasets: [{ label: _t("Revenue"), data: parts.map((part) => part.value), colors: parts.map((part) => part.color),
                         opens: parts.map((part) => part.open) }],
        };
    }

    get mixLegend() {
        return this.p.mix.parts.map((part) => ({ label: `${part.label} ${part.share_text}`, color: part.color }));
    }

    get spotMore() {
        const count = this.p.spotlight?.more || 0;
        return count ? _t("%(count)s more arrivals today", { count }) : "";
    }

    get shiftMore() {
        const count = this.p.shift?.more || 0;
        return count ? _t("and %(count)s more", { count }) : "";
    }

    get thisMonthText() {
        return _t("this month");
    }

    go(key) {
        this.env.tkCr.go(key);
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

registry.category("tk_resort.control_room_branches").add("overview", { component: TkControlRoomOverview });
