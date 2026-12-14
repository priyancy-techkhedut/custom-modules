import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { Component, onWillStart, onWillUpdateProps, useState } from "@odoo/owl";

import { scurveModel } from "@tk_gantt_neo/components/scurve/scurve_model";

/** The S-curve of a project and its earned value figures (Phase 8). */
export class EvmSCurve extends Component {
    static template = "tk_gantt_neo.EvmSCurve";
    static props = { projectId: Number, showFigures: { type: Boolean, optional: true } };

    setup() {
        this.orm = useService("orm");
        this.state = useState({ data: null, loaded: false });
        onWillStart(() => this.load(this.props.projectId));
        onWillUpdateProps((next) => next.projectId !== this.props.projectId && this.load(next.projectId));
    }

    async load(projectId) {
        this.state.data = await this.orm.call("tk.gantt.evm", "gantt_neo_evm", [projectId]);
        this.state.loaded = true;
    }

    get model() {
        return this.state.data?.available ? scurveModel(this.state.data, { locale: user.lang || undefined }) : null;
    }

    get label() {
        const data = this.state.data;
        return _t("S-curve: planned value %(pv)s, earned value %(ev)s, actual cost %(ac)s at the status date",
                  { pv: this.money(data.pv), ev: this.money(data.ev), ac: this.money(data.ac) });
    }

    money(amount) {
        const currency = this.state.data?.currency || {};
        try {
            return new Intl.NumberFormat(user.lang || undefined, {
                style: "currency", currency: currency.code || "USD", maximumFractionDigits: 0,
            }).format(amount || 0);
        } catch {
            return String(Math.round(amount || 0));
        }
    }

    index(value) {
        return value === null || value === undefined ? "—" : value.toFixed(2);
    }

    tone(value) {
        if (value === null || value === undefined) {
            return "";
        }
        return value >= 1 ? "o_good" : value >= 0.9 ? "o_warn" : "o_bad";
    }
}
