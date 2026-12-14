import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { debounce } from "@web/core/utils/timing";
import { Component, onWillStart, onWillUnmount, onWillUpdateProps, useState } from "@odoo/owl";
import { userLocale } from "@tk_gantt_neo/utils/locale";

const DATE = { weekday: "short", day: "numeric", month: "short", year: "numeric" };

/**
 * The project at a glance (plan 12, Phase 6 item 3): the KPI service's numbers, refreshed
 * after the plan changes. The same figures head the PDF.
 */
export class GanttNeoSummary extends Component {
    static template = "tk_gantt_neo.GanttNeoSummary";
    static props = ["gantt", "revision", "projectId"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({ kpis: null, loading: true });
        this.refresh = debounce(() => this.load(), 1200);
        this.ticket = 0;
        onWillStart(() => this.load());
        onWillUnmount(() => this.refresh.cancel());
        onWillUpdateProps((next) => {
            if (next.projectId !== this.props.projectId) {
                this.state.kpis = null;
                return this.load(next.projectId);
            }
            if (next.revision !== this.props.revision) {
                this.refresh();
            }
        });
    }

    async load(projectId = this.props.projectId) {
        // only the last request counts: a slow answer about the previous project is dropped
        const ticket = ++this.ticket;
        this.state.loading = true;
        let kpis = null;
        try {
            kpis = await this.orm.silent.call("tk.gantt.kpi", "gantt_neo_kpis", [projectId]);
        } catch {
            kpis = null;
        }
        if (ticket === this.ticket) {
            this.state.kpis = kpis;
            this.state.loading = false;
        }
    }

    date(ts) {
        return ts ? new Date(ts * 1000).toLocaleDateString(userLocale(), DATE) : "—";
    }

    get slip() {
        const days = this.state.kpis?.slip_days;
        if (days === null || days === undefined) {
            return null;
        }
        if (Math.abs(days) < 0.01) {
            return { text: _t("on the baseline"), tone: "ok" };
        }
        return days > 0 ? { text: _t("%s working days late", days), tone: "bad" }
            : { text: _t("%s working days early", -days), tone: "ok" };
    }

    get pace() {
        const index = this.state.kpis?.schedule_index;
        if (index === null || index === undefined) {
            return { text: "—", tone: "" };
        }
        if (index >= 0.98) {
            return { text: _t("on pace (%s)", index), tone: "ok" };
        }
        return { text: _t("behind (%s)", index), tone: index < 0.9 ? "bad" : "warn" };
    }

    /** Widths of the progress meter, in % (done, and where the plan says it should be). */
    get meter() {
        const kpis = this.state.kpis || {};
        return { done: Math.min(kpis.progress || 0, 100), planned: Math.min(kpis.planned_progress || 0, 100) };
    }

    selectTask(taskId) {
        this.props.gantt.select(taskId, { reveal: true });
    }

    selectResource(resourceId) {
        if (!this.props.gantt.state.showWorkload) {
            this.props.gantt.toggle("showWorkload");
        }
        this.props.gantt.selectResource(resourceId);
    }
}
