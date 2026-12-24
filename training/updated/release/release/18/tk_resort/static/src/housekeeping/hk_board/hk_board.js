/**
 * The housekeeping board: Odoo's kanban of the day's tasks, one column per state, under a strip that says how
 * the day goes (tasks per state, the work left, arrivals first) and who does what. The strip follows the board:
 * its search, and every task started, done or given to someone.
 */
import { Component, onPatched, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";

/** "4 h 20", "35 min" */
export function hkDuration(minutes) {
    const hours = Math.floor(minutes / 60);
    const rest = Math.round(minutes % 60);
    if (!hours) {
        return _t("%(minutes)s min", { minutes: rest });
    }
    return rest ? _t("%(hours)s h %(minutes)s", { hours, minutes: String(rest).padStart(2, "0") })
                : _t("%(hours)s h", { hours });
}

export class TkHkSummary extends Component {
    static template = "tk_resort.HkSummary";
    static props = { summary: Object, onPlan: Function };

    get percent() {
        const { total, finished } = this.props.summary;
        return total ? Math.round((finished / total) * 100) : 0;
    }

    get states() {
        const counts = this.props.summary.counts;
        return [
            { key: "todo", label: _t("To do"), count: counts.todo },
            { key: "in_progress", label: _t("In progress"), count: counts.in_progress },
            { key: "done", label: _t("To inspect"), count: counts.done },
            { key: "inspected", label: _t("Inspected"), count: counts.inspected },
        ];
    }

    get workLeft() {
        const minutes = this.props.summary.minutes_left;
        return minutes ? _t("%(time)s of work left", { time: hkDuration(minutes) }) : _t("Nothing left to do");
    }

    /** The units of guests arriving today are cleaned first. */
    get firstLabel() {
        const count = this.props.summary.first;
        return count === 1 ? _t("1 arrival first") : _t("%(count)s arrivals first", { count });
    }

    load(person) {
        return person.open
            ? _t("%(tasks)s left · %(time)s", { tasks: person.open, time: hkDuration(person.minutes) })
            : _t("%(tasks)s done", { tasks: person.finished });
    }
}

export class TkHkBoardRenderer extends KanbanRenderer {
    static template = "tk_resort.HkBoardRenderer";
    static components = { ...KanbanRenderer.components, TkHkSummary };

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

    /** What the board shows: its search, its columns' counts, each task's state and housekeeper. */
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
        this.board.summary = await this.orm.call("tk.resort.hk.task", "tk_board_summary", [this.props.list.domain]);
    }

    /** Each state's column gets its colour (the strip and the cards use the same ones). */
    getGroupClasses(group, isGroupProcessing) {
        const classes = super.getGroupClasses(group, isGroupProcessing);
        return this.props.list.groupByField?.name === "state" ? `${classes} o_tk_hk_col o_tk_hk_col_${group.value}` : classes;
    }

    planRounds() {
        return this.actionService.doAction("tk_resort.tk_resort_hk_rounds_wizard_action", {
            onClose: () => this.props.list.model.load(),
        });
    }
}

export const tkHkBoardView = { ...kanbanView, Renderer: TkHkBoardRenderer };

registry.category("views").add("tk_hk_board", tkHkBoardView);
