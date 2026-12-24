/**
 * The desk's board of guest requests: Odoo's kanban, one column per state (done and cancelled folded), under a
 * strip that says what guests wait for and how late: open, late, due within the hour, done today, the longest
 * wait, by team and by kind. The strip follows the board (its search, every card started, done or moved).
 * A card dropped in another column runs the request's step (Start, Done, Cancel); the server says no to the rest.
 * The board reloads when a request comes in (the control room's ping on the bus) and every minute (the waits).
 */
import { Component, onPatched, onWillStart, onWillUnmount, proxy } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";

const CHANNEL = "tk_resort/control_room";
const REFRESH = 60000;
const TEAM_ICONS = {
    front_desk: "notifications",
    housekeeping: "bed",
    maintenance: "build",
    concierge: "signpost",
};

/** "35 min", "2 h 05", "3 d 4 h" */
export function rqDuration(minutes) {
    const days = Math.floor(minutes / 1440);
    const hours = Math.floor((minutes % 1440) / 60);
    const rest = Math.floor(minutes % 60);
    if (days) {
        return hours ? _t("%(days)s d %(hours)s h", { days, hours }) : _t("%(days)s d", { days });
    }
    if (hours) {
        return rest ? _t("%(hours)s h %(minutes)s", { hours, minutes: String(rest).padStart(2, "0") })
                    : _t("%(hours)s h", { hours });
    }
    return _t("%(minutes)s min", { minutes: rest });
}

export class TkRequestSummary extends Component {
    static template = "tk_resort.RequestSummary";
    static props = { summary: Object, isActive: Function, onFilter: Function };

    get states() {
        const counts = this.props.summary.counts;
        return [
            { key: "new", label: _t("New"), count: counts.new },
            { key: "in_progress", label: _t("In progress"), count: counts.in_progress },
        ];
    }

    get openLabel() {
        return this.props.summary.open === 1 ? _t("request open") : _t("requests open");
    }

    get longestLabel() {
        return _t("Longest wait %(time)s", { time: rqDuration(this.props.summary.longest) });
    }

    teamIcon(team) {
        return TEAM_ICONS[team.key] || "group";
    }

    lateLabel(row) {
        return _t("%(count)s late", { count: row.late });
    }

    /** aria-pressed of a chip that filters the board */
    pressed(name) {
        return this.props.isActive(name) ? "true" : "false";
    }
}

export class TkRequestBoardRenderer extends KanbanRenderer {
    static template = "tk_resort.RequestBoardRenderer";
    static components = { ...KanbanRenderer.components, TkRequestSummary };

    setup() {
        super.setup();
        this.orm = useService("orm");
        this.busService = useService("bus_service");
        this.board = proxy({ summary: null });
        onWillStart(() => this.loadSummary());
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                clearTimeout(this.summaryTimer);
                this.summaryTimer = setTimeout(() => this.loadSummary(), 250);
            }
        });
        this.onPing = () => {
            clearTimeout(this.pingTimer);
            this.pingTimer = setTimeout(() => this.reload(), 2000);
        };
        this.busService.subscribe(CHANNEL, this.onPing);
        this.refreshTimer = setInterval(() => this.reload(), REFRESH);
        onWillUnmount(() => {
            this.busService.unsubscribe(CHANNEL, this.onPing);
            clearInterval(this.refreshTimer);
            clearTimeout(this.pingTimer);
            clearTimeout(this.summaryTimer);
        });
    }

    /** What the board shows: its search, its columns' counts, each request's state and who took it. */
    signature() {
        const list = this.props.list;
        const records = list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
        return JSON.stringify([
            list.domain,
            list.isGrouped ? list.groups.map((group) => group.count) : list.count,
            records.map((record) => [record.resId, record.data.state, record.data.user_id?.id]),
        ]);
    }

    async loadSummary() {
        this.loaded = this.signature();
        this.board.summary = await this.orm.call("tk.resort.guest.request", "tk_board_summary", [this.props.list.domain]);
    }

    /** The waits move on: the cards and the strip again, unless a card is being dragged or the tab is hidden. */
    async reload() {
        if (document.hidden || document.querySelector(".o_tk_rq_board .o_dragged")) {
            return;
        }
        await this.props.list.model.load();
        await this.loadSummary();
    }

    /** Each state's column gets its colour (the strip uses the same ones). */
    getGroupClasses(group, isGroupProcessing) {
        const classes = super.getGroupClasses(group, isGroupProcessing);
        return this.props.list.groupByField?.name === "state" ? `${classes} o_tk_rq_col o_tk_rq_col_${group.value}` : classes;
    }

    /** Dropped in another state's column: the request's own step, then the board as the server has it. */
    async sortRecordDrop(dataRecordId, params) {
        const list = this.props.list;
        const { parent } = params;
        const target = list.isGrouped && list.groupByField?.name === "state"
            && list.groups.find((group) => group.id === parent?.dataset.id);
        // 20.0: the drop no longer names the card's column; it is the group that holds the record
        const source = target && list.groups.find((group) => group.list.records.some((rec) => rec.id === dataRecordId));
        if (!target || target === source) {
            return super.sortRecordDrop(...arguments);
        }
        const record = source?.list.records.find((rec) => rec.id === dataRecordId);
        if (!record) {
            return;
        }
        parent.classList.remove("o_kanban_hover");
        this.toggleProcessing(dataRecordId, true);
        try {
            await this.orm.call("tk.resort.guest.request", "tk_board_move", [[record.resId], target.value]);
        } finally {
            this.toggleProcessing(dataRecordId, false);
            await list.model.load();
        }
    }

    // ------------------------------------------------------------ the strip's chips filter the board

    searchItem(name) {
        const searchModel = this.env.searchModel;
        return searchModel && Object.values(searchModel.searchItems).find((item) => item.name === name);
    }

    isFilterActive(name) {
        const item = this.searchItem(name);
        return Boolean(item && this.env.searchModel.query.some((query) => query.searchItemId === item.id));
    }

    toggleFilter(name) {
        const item = this.searchItem(name);
        if (item) {
            this.env.searchModel.toggleSearchItem(item.id);
        }
    }
}

export const tkRequestBoardView = { ...kanbanView, Renderer: TkRequestBoardRenderer };

registry.category("views").add("tk_request_board", tkRequestBoardView);
