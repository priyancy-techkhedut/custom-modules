/**
 * The desk's stays (Arrivals, Departures, In House): Odoo's kanban of the stays, a card each with its next step,
 * under a strip of the desk's day. Its three tiles (arrivals, departures, in house) switch between the screens;
 * its flags (units to assign, balances to pay, VIPs, late requests) count the stays of the screen shown and
 * filter them in one click. The strip follows the cards: their search, and every guest checked in or out.
 */
import { Component, onPatched, onWillStart, onWillUnmount, status, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatMonetary } from "@web/views/fields/formatters";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";

export const STAY_SCREENS = {
    arrivals: "tk_resort.tk_resort_arrivals_action",
    departures: "tk_resort.tk_resort_departures_action",
    in_house: "tk_resort.tk_resort_in_house_action",
};

// the flags of each screen, and the search filter of each (views/frontdesk/tk_resort_stays_views.xml)
const SCREEN_FLAGS = {
    arrivals: ["to_assign", "vip", "owing", "late"],
    departures: ["owing", "vip", "late"],
    in_house: ["owing", "vip", "late"],
};
const FLAG_FILTERS = { to_assign: "tk_to_assign", owing: "tk_owing", vip: "tk_vip", late: "tk_late" };

export class TkStaysSummary extends Component {
    static template = "tk_resort.StaysSummary";
    static props = { summary: Object, screen: { type: String, optional: true }, flags: Array, onOpen: Function,
        onFlag: Function };

    get tiles() {
        const { arrivals, departures, in_house: inHouse } = this.props.summary.day;
        const percent = (done, total) => (total ? Math.round((done / total) * 100) : 0);
        const arrivalsTotal = arrivals.pending + arrivals.done;
        const departuresTotal = departures.pending + departures.done;
        return [
            {
                key: "arrivals", icon: "fa-sign-in", label: _t("Arrivals"), count: arrivals.pending,
                caption: _t("to check in"), total: arrivalsTotal, percent: percent(arrivals.done, arrivalsTotal),
                detail: _t("%(done)s of %(total)s checked in", { done: arrivals.done, total: arrivalsTotal }),
            },
            {
                key: "departures", icon: "fa-sign-out", label: _t("Departures"), count: departures.pending,
                caption: _t("to check out"), total: departuresTotal,
                percent: percent(departures.done, departuresTotal),
                detail: _t("%(done)s of %(total)s checked out", { done: departures.done, total: departuresTotal }),
            },
            {
                key: "in_house", icon: "fa-bed", label: _t("In house"), count: inHouse.stays,
                caption: inHouse.stays === 1 ? _t("stay") : _t("stays"),
                detail: inHouse.guests === 1 ? _t("1 guest") : _t("%(count)s guests", { count: inHouse.guests }),
            },
        ];
    }
}

export class TkStaysBoardRenderer extends KanbanRenderer {
    static template = "tk_resort.StaysBoardRenderer";
    static components = { ...KanbanRenderer.components, TkStaysSummary };

    setup() {
        super.setup();
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.board = useState({ summary: null });
        onWillStart(() => this.loadSummary());
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                clearTimeout(this.summaryTimer);
                this.summaryTimer = setTimeout(() => this.loadSummary(), 250);
            }
        });
        onWillUnmount(() => clearTimeout(this.summaryTimer));
    }

    /** Arrivals, Departures or In House (the action's context); none: the strip shows every flag. */
    get screen() {
        return this.props.list.context.tk_stays_screen;
    }

    /** What the cards show: their search, their count, each stay's state and balance. */
    signature() {
        const list = this.props.list;
        const records = list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
        return JSON.stringify([
            list.domain,
            list.isGrouped ? list.groups.map((group) => group.count) : list.count,
            records.map((record) => [record.resId, record.data.state, record.data.balance, record.data.tk_unassigned]),
        ]);
    }

    async loadSummary() {
        this.loaded = this.signature();
        const summary = await this.orm.call("tk.resort.reservation", "tk_stays_summary", [this.props.list.domain]);
        if (status(this) !== "destroyed") {
            this.board.summary = summary;
        }
    }

    /** The search filter of a flag, as the search model has it (with whether it is on). */
    filterOf(key) {
        const name = FLAG_FILTERS[key];
        return this.env.searchModel?.getSearchItems((item) => item.type === "filter" && item.name === name)[0];
    }

    get flags() {
        const here = this.board.summary.here;
        const labels = {
            to_assign: { icon: "fa-key", label: _t("Units to assign") },
            owing: { icon: "fa-credit-card", label: _t("Balance to pay") },
            vip: { icon: "fa-star", label: _t("VIP") },
            late: { icon: "fa-bell", label: _t("Late requests") },
        };
        const keys = SCREEN_FLAGS[this.screen] || Object.keys(FLAG_FILTERS);
        return keys.map((key) => {
            const filter = this.filterOf(key);
            const amount = key === "owing" && here.owing && here.currency_id
                ? formatMonetary(here.owing_amount, { currencyId: here.currency_id }) : "";
            return { key, ...labels[key], count: here[key], amount, active: Boolean(filter?.isActive),
                filterId: filter?.id };
        }).filter((flag) => flag.filterId);
    }

    toggleFlag(flag) {
        this.env.searchModel.toggleSearchItem(flag.filterId);
    }

    openScreen(screen) {
        return this.actionService.doAction(STAY_SCREENS[screen], { clearBreadcrumbs: true });
    }
}

export const tkStaysBoardView = { ...kanbanView, Renderer: TkStaysBoardRenderer };

registry.category("views").add("tk_stays_board", tkStaysBoardView);
