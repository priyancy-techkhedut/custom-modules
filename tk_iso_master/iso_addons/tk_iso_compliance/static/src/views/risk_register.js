/**
 * The risk register: the Risks kanban drawn as one matrix with every risk where it is now (solid) and where its
 * treatment should bring it (dashed), next to the risks sorted by score and the card of the selected one.
 * The records are the kanban's own (search, filters and record rules apply); the matrix's levels and labels come
 * from tk.iso.risk.matrix/tk_iso_grid, as on the risk form.
 */
import { Component, onWillStart, onWillUpdateProps, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { bindMethods } from "@tk_iso_compliance/fields/bind_methods";
import { m2o } from "@tk_iso_compliance/fields/m2o";

export class IsoRiskRegister extends Component {
    static template = "tk_iso_compliance.RiskRegister";

    setup() {
        bindMethods(this);
        this.orm = useService("orm");
        this.state = useState({ grid: null, matrixId: null, selected: null });
        onWillStart(() => this.loadGrid(this.props));
        onWillUpdateProps((next) => this.loadGrid(next));
    }

    recordsOf(props) {
        const list = props.list;
        return list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
    }

    get records() {
        return this.recordsOf(this.props)
            .slice()
            .sort((a, b) => (b.data.current_score || 0) - (a.data.current_score || 0));
    }

    async loadGrid(props) {
        const first = this.recordsOf(props).find((record) => record.data.matrix_id);
        const matrixId = first ? m2o(first.data.matrix_id).id : null;
        if (matrixId && matrixId !== this.state.matrixId) {
            this.state.grid = await this.orm.call("tk.iso.risk.matrix", "tk_iso_grid", [[matrixId]]);
            this.state.matrixId = matrixId;
        }
    }

    get size() {
        return this.state.grid?.size || 5;
    }

    get rows() {
        const size = this.size;
        const rows = [];
        for (let likelihood = size; likelihood >= 1; likelihood--) {
            const cells = [];
            for (let impact = 1; impact <= size; impact++) {
                const level = this.state.grid?.levels[likelihood * impact]?.level || "low";
                cells.push({ likelihood, impact, level, dots: this.dotsAt(likelihood, impact) });
            }
            rows.push({ likelihood, label: this.state.grid?.likelihood[likelihood - 1] || String(likelihood), cells });
        }
        return rows;
    }

    get impactLabels() {
        return Array.from({ length: this.size }, (_, index) => this.state.grid?.impact[index] || String(index + 1));
    }

    /** The risks now at this cell (solid) and those whose treatment should bring them here (dashed). */
    dotsAt(likelihood, impact) {
        const dots = [];
        for (const record of this.recordsOf(this.props)) {
            const data = record.data;
            if (data.current_likelihood === likelihood && data.current_impact === impact) {
                dots.push({ key: "now-" + record.resId, record, ghost: false });
            }
            const hasTarget = data.residual_likelihood && data.residual_impact;
            const elsewhere = data.residual_likelihood !== data.current_likelihood || data.residual_impact !== data.current_impact;
            if (hasTarget && elsewhere && data.residual_likelihood === likelihood && data.residual_impact === impact) {
                dots.push({ key: "after-" + record.resId, record, ghost: true });
            }
        }
        return dots;
    }

    /** Short tag of a risk on the matrix: its number without the year and zeros (RSK/2026/0004 → 4). */
    tag(record) {
        const name = record.data.name || "";
        const last = name.split("/").pop();
        return /^\d+$/.test(last) ? String(Number(last)) : last;
    }

    select(record) {
        this.state.selected = record.resId;
    }

    get selected() {
        const records = this.records;
        return records.find((record) => record.resId === this.state.selected) || records[0];
    }

    levelTone(level) {
        return { critical: "o_tki_bad", high: "o_tki_warn", medium: "o_tki_ac", low: "o_tki_ok" }[level] || "";
    }

    label(record, field) {
        const value = record.data[field];
        const option = (record.fields[field].selection || []).find((item) => item[0] === value);
        return option ? option[1] : "";
    }

    date(value) {
        return value ? value.toLocaleString({ month: "short", day: "numeric", year: "numeric" }) : "";
    }

    scoreText(record) {
        const now = record.data.current_score || record.data.inherent_score || 0;
        const after = record.data.residual_score;
        return after && after !== now ? now + " → " + after : String(now || "-");
    }

    open(record) {
        this.props.openRecord(record);
    }

    get emptyText() {
        return _t("No risk matches the search.");
    }
}

registry.category("views").add("tk_iso_risk_register", {
    ...kanbanView,
    Renderer: IsoRiskRegister,
});
