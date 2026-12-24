/**
 * The day boards of the spa and the activities desk: Odoo's kanban of one day's records (spa bookings by room,
 * sessions by activity, activity bookings by session), under a strip that turns the day (previous, next, a date,
 * today) and says how it goes (a ring, each state, the facts that need someone, the rooms' free time, the guides'
 * and therapists' day). The day is kept by the search model, so the board's search, filters and groupings still
 * apply, and the list and calendar views show every day as before.
 */
import { Component, onPatched, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { Domain } from "@web/core/domain";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { SearchModel } from "@web/search/search_model";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";

const { DateTime } = luxon;

/** The search model with a day: the board's records start that day (`tk_board_day` gives its domain). */
export class TkDaySearchModel extends SearchModel {
    async load(config) {
        await super.load(config);
        if (!this.tkBoard) {
            this.tkBoard = await this.orm.call(this.resModel, "tk_board_day", [false]);
            this._reset();
        }
    }

    exportState() {
        return { ...super.exportState(), tkBoard: this.tkBoard };
    }

    _importState(state) {
        super._importState(state);
        if (state.tkBoard) {
            this.tkBoard = state.tkBoard;
        }
    }

    /** Show `day` (ISO date; empty: today). */
    async tkSetDay(day) {
        this.tkBoard = await this.orm.call(this.resModel, "tk_board_day", [day || false]);
        this._notify();
    }

    _getDomain(params = {}) {
        // a favourite saved from the board keeps its search, not the day
        if (!this.tkBoard || params.withGlobal === false) {
            return super._getDomain(params);
        }
        const domain = Domain.and([super._getDomain({ ...params, raw: true }), this.tkBoard.domain]);
        return params.raw ? domain : domain.toList(this.domainEvalContext);
    }
}

export class TkDayStrip extends Component {
    static template = "tk_resort.DayStrip";
    static props = { summary: Object, day: String, today: String, onDay: Function, onBook: Function };

    get date() {
        return DateTime.fromISO(this.props.day);
    }

    get dayLabel() {
        return this.date.toLocaleString({ weekday: "long", day: "numeric", month: "long" });
    }

    get isToday() {
        return this.props.day === this.props.today;
    }

    /** "Yesterday", "Tomorrow", "In 3 days", "4 days ago" next to the date (the business date is today). */
    get relative() {
        const days = Math.round(this.date.diff(DateTime.fromISO(this.props.today), "days").days);
        if (days === 0) {
            return _t("Today");
        } else if (days === -1) {
            return _t("Yesterday");
        } else if (days === 1) {
            return _t("Tomorrow");
        }
        return days > 0 ? _t("In %(count)s days", { count: days }) : _t("%(count)s days ago", { count: -days });
    }

    get percent() {
        const ring = this.props.summary.ring;
        return ring && ring.total ? Math.min(100, Math.round((ring.value / ring.total) * 100)) : 0;
    }

    get previousLabel() {
        return _t("Previous day");
    }

    get nextLabel() {
        return _t("Next day");
    }

    step(days) {
        this.props.onDay(this.date.plus({ days }).toISODate());
    }

    onPick(ev) {
        if (ev.target.value) {
            this.props.onDay(ev.target.value);
        }
    }

    /** The calendar button opens the browser's own date picker. */
    onPickClick(ev) {
        try {
            ev.target.showPicker?.();
        } catch {
            // not from a click (a test), or the browser has no picker: the field still takes a typed date
        }
    }
}

export class TkDayBoardRenderer extends KanbanRenderer {
    static template = "tk_resort.DayBoardRenderer";
    static components = { ...KanbanRenderer.components, TkDayStrip };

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

    get tkBoard() {
        return this.env.searchModel.tkBoard;
    }

    /** What the board shows: its day and search, its columns' counts, each record's state. */
    signature() {
        const list = this.props.list;
        const records = list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
        return JSON.stringify([
            list.domain,
            list.isGrouped ? list.groups.map((group) => group.count) : list.count,
            records.map((record) => [record.resId, record.data.state]),
        ]);
    }

    async loadSummary() {
        this.loaded = this.signature();
        const summary = await this.orm.call(this.props.list.resModel, "tk_board_summary", [
            this.props.list.domain,
            this.tkBoard?.day || false,
        ]);
        if (this.loaded === this.signature()) {
            this.board.summary = summary;
        }
    }

    goToDay(day) {
        return this.env.searchModel.tkSetDay(day);
    }

    book() {
        const book = this.board.summary.book;
        return this.actionService.doAction(
            {
                type: "ir.actions.act_window",
                name: book.label,
                res_model: this.props.list.resModel,
                views: [[false, "form"]],
                target: "new",
                context: book.context,
            },
            { onClose: () => this.props.list.model.load() }
        );
    }
}

export const tkDayBoardView = { ...kanbanView, Renderer: TkDayBoardRenderer, SearchModel: TkDaySearchModel };

registry.category("views").add("tk_day_board", tkDayBoardView);
