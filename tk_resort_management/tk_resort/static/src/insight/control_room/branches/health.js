/**
 * The System health branch of the Control Room (managers): the resort app's scheduled jobs, the channels'
 * calendars and webhooks, the e-mails sent and failed, data checks, the installation, and the system rows needing
 * attention. Figures come from `_tk_cr_health` (models/insight/control_room/health.py).
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCanvas } from "../components/charts";
import { CR_COMPONENTS, openLabel } from "../components/components";
import { QueueCard } from "../components/queue";

/** A status light: green when all is well (not the theme's accent: a light reads as a light). */
const LIGHTS = { good: "var(--cr-good)", warn: "var(--cr-warn-line)", bad: "var(--cr-bad)", off: "var(--cr-faint)" };

export class TkControlRoomHealth extends Component {
    static template = "tk_resort.CrSystemHealth";
    static components = { ...CR_COMPONENTS, ChartCanvas, QueueCard };
    static props = {
        payload: { type: [Object, Boolean], optional: true },
        queue: Array,
        data: Object,
        branch: { optional: true },
    };

    get p() {
        return this.props.payload || {};
    }

    lightStyle(state) {
        return `background: ${LIGHTS[state] || LIGHTS.off}`;
    }

    stateLabel(state) {
        return { good: _t("on time"), warn: _t("late"), bad: _t("failing"), off: _t("switched off") }[state] || "";
    }

    fixLabel(check) {
        return _t("Fix: %(check)s", { check: check.label });
    }

    get mailSpec() {
        const m = this.p.mails;
        return {
            type: "bar", labels: m.labels, dates: true, format: "int", opens: m.opens,
            x: { stacked: true },
            y: { stacked: true, beginAtZero: true, precision: 0 },
            datasets: [
                { label: _t("Sent"), data: m.sent, color: "lilac", stack: "m", thickness: 26 },
                { label: _t("Failed"), data: m.failed, color: "coral", stack: "m", thickness: 26 },
                { type: "line", label: _t("7-day mean"), data: m.labels.map(() => m.mean), color: "ink", dash: true,
                  width: 1.4, tension: 0 },
            ],
        };
    }

    get mailLegend() {
        return [
            { label: _t("E-mails sent"), color: "lilac" }, { label: _t("Failed"), color: "coral" },
            { label: _t("7-day mean"), dash: true },
        ];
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

registry.category("tk_resort.control_room_branches").add("health", { component: TkControlRoomHealth });
