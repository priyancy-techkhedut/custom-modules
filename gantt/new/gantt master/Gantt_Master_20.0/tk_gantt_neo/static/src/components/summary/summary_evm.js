import { _t } from "@web/core/l10n/translation";
import { Dialog } from "@web/core/dialog/dialog";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { Component } from "@odoo/owl";

import { GanttNeoSummary } from "@tk_gantt_neo/components/summary/summary";
import { EvmSCurve } from "@tk_gantt_neo/components/scurve/scurve";

export class EvmSCurveDialog extends Component {
    static template = "tk_gantt_neo.EvmSCurveDialog";
    static components = { Dialog, EvmSCurve };
    static props = { projectId: Number, title: String, close: Function };
}

/** The project summary of the Gantt gets an earned value card (Phase 8). */
patch(GanttNeoSummary.prototype, {
    setup() {
        super.setup();
        this.dialogService = useService("dialog");
    },

    evmIndex(value) {
        return value === null || value === undefined ? "—" : value.toFixed(2);
    },

    evmTone(value) {
        if (value === null || value === undefined) {
            return "";
        }
        return value >= 1 ? "o_ok" : value >= 0.9 ? "o_warn" : "o_bad";
    },

    evmMoney(amount) {
        const code = this.state.kpis?.evm?.currency?.code || "USD";
        try {
            return new Intl.NumberFormat(user.lang || undefined, {
                style: "currency", currency: code, notation: "compact", maximumFractionDigits: 1,
            }).format(amount || 0);
        } catch {
            return String(Math.round(amount || 0));
        }
    },

    openSCurve() {
        this.dialogService.add(EvmSCurveDialog, {
            projectId: this.props.projectId,
            title: _t("Earned value: %s", this.state.kpis?.project || ""),
        });
    },
});
