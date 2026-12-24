import { Component, onWillStart, proxy, t, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useChart } from "@web/core/utils/chart_hook";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const PERIODS = [
    ["month", _t("Month")],
    ["quarter", _t("Quarter")],
    ["year", _t("Year")],
];

/** A number that opens the records behind it. A component, not a t-call, so its label.translate is exported. */
export class IsoDashboardFigure extends Component {
    static template = "tk_iso_compliance.DashboardFigure";
    props = useProps({
        value: t.any(),
        label: t.string(),
        tone: t.string().optional(),
        action: t.any().optional(),
        onOpen: t.function(),
    });
}

/**
 * ISO dashboard: everything comes from one call, tk.iso.dashboard/dashboard_data, computed on the server as
 * the viewing user and cached per user (F6). Every number opens the records behind it.
 */
export class IsoDashboard extends Component {
    static template = "tk_iso_compliance.Dashboard";
    static components = { DashboardFigure: IsoDashboardFigure };
    props = useProps({ ...standardActionServiceProps });

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.periods = PERIODS;
        this.state = proxy({ period: "month", data: null });
        this.trendChart = useChart(() => this.trendConfig());
        onWillStart(() => this.load());
    }

    async load() {
        this.state.data = await this.orm.call("tk.iso.dashboard", "dashboard_data", [this.state.period]);
    }

    async setPeriod(period) {
        this.state.period = period;
        await this.load();
    }

    get data() {
        return this.state.data || {};
    }

    open(action) {
        if (!action) {
            return;
        }
        const views = action.view_mode.split(",").map((mode) => [false, mode]);
        this.actionService.doAction({
            type: "ir.actions.act_window",
            name: action.name,
            res_model: action.res_model,
            domain: action.domain,
            views,
            target: "current",
        });
    }

    openHeatCell(cell) {
        if (!cell.count) {
            return;
        }
        this.actionService.doAction({
            type: "ir.actions.act_window",
            name: _t("Risks: likelihood %(l)s, impact %(i)s", { l: cell.likelihood, i: cell.impact }),
            res_model: this.data.heatmap.res_model,
            domain: cell.domain,
            views: [
                [false, "list"],
                [false, "form"],
            ],
        });
    }

    openStep(step) {
        this.actionService.doAction(step.action);
    }

    async loadProcessTemplate() {
        await this.orm.call("tk.iso.dashboard", "action_load_process_template", []);
        await this.load();
    }

    async dismissOnboarding() {
        await this.orm.call("tk.iso.dashboard", "action_dismiss_onboarding", []);
        await this.load();
    }

    percent(part, total) {
        return total ? Math.round((100 * part) / total) : 0;
    }

    formatValue(value, unit) {
        if (value === null || value === undefined) {
            return "-";
        }
        const number = Number.isInteger(value) ? value : Math.round(value * 10) / 10;
        return unit ? `${number} ${unit}` : `${number}`;
    }

    formatMoney(amount) {
        const costs = this.data.costs;
        const text = Math.round(amount).toLocaleString();
        return costs.currency_position === "before" ? `${costs.currency} ${text}` : `${text} ${costs.currency}`;
    }

    trendConfig() {
        const trend = this.data.nonconformities?.trend || [];
        return {
            type: "bar",
            data: {
                labels: trend.map((month) => month.label),
                datasets: [
                    {
                        label: _t("Nonconformities raised"),
                        data: trend.map((month) => month.count),
                        backgroundColor: "rgba(113, 75, 103, 0.65)",
                    },
                ],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
            },
        };
    }
}

registry.category("actions").add("tk_iso_dashboard", IsoDashboard);
