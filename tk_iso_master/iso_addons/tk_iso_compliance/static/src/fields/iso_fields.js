import { Component, proxy, t, useEffect, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { evaluateBooleanExpr } from "@web/core/py_js/py";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { StatusBarField, statusBarField } from "@web/views/fields/statusbar/statusbar_field";

/**
 * The risk matrix as a clickable heatmap on the risk form, set on the score field it fills:
 * clicking a cell sets the likelihood and impact fields named in the options. Every cell shows its score and level
 * in text, so colour is never the only signal. The grid (size, axis labels, levels) comes from the risk's matrix.
 */
export class RiskMatrixField extends Component {
    static template = "tk_iso_compliance.RiskMatrixField";
    props = useProps({
        ...standardFieldProps,
        likelihoodField: t.string(),
        impactField: t.string(),
    });

    setup() {
        this.orm = useService("orm");
        this.state = proxy({ grid: null });
        this.loadedFor = undefined;
        useEffect(() => {
            const matrixId = this.props.record.data.matrix_id?.id || false;
            if (matrixId !== this.loadedFor) {
                this.loadedFor = matrixId;
                this.load(matrixId);
            }
        });
    }

    async load(matrixId) {
        this.state.grid = matrixId ? await this.orm.call("tk.iso.risk.matrix", "tk_iso_grid", [[matrixId]]) : null;
    }

    get size() {
        return this.state.grid?.size || 0;
    }

    /** Likelihood from high to low, as on the dashboard and the risk register. */
    get rows() {
        return Array.from({ length: this.size }, (_, index) => this.size - index);
    }

    get columns() {
        return Array.from({ length: this.size }, (_, index) => index + 1);
    }

    get likelihood() {
        return this.props.record.data[this.props.likelihoodField] || 0;
    }

    get impact() {
        return this.props.record.data[this.props.impactField] || 0;
    }

    get score() {
        return this.props.record.data[this.props.name] || 0;
    }

    get editable() {
        const record = this.props.record;
        const readonly = (fieldName) => {
            const expr = record.activeFields[fieldName]?.readonly;
            return expr ? evaluateBooleanExpr(expr, record.evalContextWithVirtualIds) : false;
        };
        return record.isInEdition && !readonly(this.props.likelihoodField) && !readonly(this.props.impactField);
    }

    level(score) {
        return this.state.grid?.levels[score] || { level: "", label: "" };
    }

    isSelected(likelihood, impact) {
        return likelihood === this.likelihood && impact === this.impact;
    }

    /** The axes are named after the fields they set: "Likelihood" and "Impact" on a risk, "Severity" on a hazard. */
    get likelihoodName() {
        return this.props.record.fields[this.props.likelihoodField].string;
    }

    get impactName() {
        return this.props.record.fields[this.props.impactField].string;
    }

    cellTitle(likelihood, impact) {
        return _t("%(likelihood_name)s %(likelihood)s (%(likelihood_label)s) × %(impact_name)s %(impact)s (%(impact_label)s) = %(score)s, %(level)s", {
            likelihood_name: this.likelihoodName,
            likelihood,
            likelihood_label: this.state.grid.likelihood[likelihood - 1],
            impact_name: this.impactName,
            impact,
            impact_label: this.state.grid.impact[impact - 1],
            score: likelihood * impact,
            level: this.level(likelihood * impact).label,
        });
    }

    async select(likelihood, impact) {
        if (this.editable) {
            await this.props.record.update({
                [this.props.likelihoodField]: likelihood,
                [this.props.impactField]: impact,
            });
        }
    }
}

registry.category("fields").add("tk_iso_risk_matrix", {
    component: RiskMatrixField,
    displayName: _t("Risk Matrix"),
    supportedTypes: ["integer"],
    extractProps: ({ options }) => ({
        likelihoodField: options.likelihood_field,
        impactField: options.impact_field,
    }),
});

/**
 * Clause links (clause_ids) grouped by edition, with a picker: the clause tree of the editions the company runs,
 * searchable by number or title, headings shown but not linkable, and a badge where the crosswalk marks a clause
 * new or changed in its edition.
 */
export class ClauseTreeField extends Component {
    static template = "tk_iso_compliance.ClauseTreeField";
    props = useProps({ ...standardFieldProps });

    setup() {
        this.orm = useService("orm");
        this.state = proxy({ editions: [], open: false, editionId: null, search: "" });
        this.loadedFor = undefined;
        useEffect(() => {
            const companyId = this.props.record.data.company_id?.id || false;
            if (companyId !== this.loadedFor) {
                this.loadedFor = companyId;
                this.load(companyId);
            }
        });
    }

    async load(companyId) {
        const editions = await this.orm.call("tk.iso.clause", "tk_iso_clause_tree", [], {
            company_id: companyId,
            clause_ids: this.list.currentIds,
        });
        this.state.editions = editions;
        if (!editions.some((edition) => edition.id === this.state.editionId)) {
            this.state.editionId = (editions.find((edition) => edition.running) || editions[0])?.id || null;
        }
    }

    get list() {
        return this.props.record.data[this.props.name];
    }

    get selectedIds() {
        return new Set(this.list.currentIds);
    }

    /** Linked clauses by edition; a linked clause the tree does not hold is listed by its name. */
    get selection() {
        const selected = this.selectedIds;
        const groups = [];
        const known = new Set();
        for (const edition of this.state.editions) {
            const clauses = edition.clauses.filter((clause) => selected.has(clause.id));
            clauses.forEach((clause) => known.add(clause.id));
            if (clauses.length) {
                groups.push({ edition, clauses });
            }
        }
        const others = this.list.records.filter((record) => !known.has(record.resId));
        return { groups, others };
    }

    onEditionChange(ev) {
        // Owl 3 templates cannot call globals such as parseInt
        this.state.editionId = parseInt(ev.target.value);
    }

    get pickerEdition() {
        return this.state.editions.find((edition) => edition.id === this.state.editionId);
    }

    get pickerClauses() {
        const clauses = this.pickerEdition?.clauses || [];
        const term = this.state.search.trim().toLowerCase();
        if (!term) {
            return clauses;
        }
        return clauses.filter(
            (clause) => clause.number.toLowerCase().startsWith(term) || clause.title.toLowerCase().includes(term)
        );
    }

    changeLabel(clause, edition) {
        return clause.change === "new"
            ? _t("New in %(year)s", { year: edition.year })
            : _t("Changed in %(year)s", { year: edition.year });
    }

    async toggle(clause) {
        if (this.props.readonly || clause.heading) {
            return;
        }
        if (this.selectedIds.has(clause.id)) {
            await this.list.addAndRemove({ remove: [clause.id] });
        } else {
            await this.list.addAndRemove({ add: [clause.id] });
        }
    }

    async remove(clauseId) {
        if (!this.props.readonly) {
            await this.list.addAndRemove({ remove: [clauseId] });
        }
    }
}

registry.category("fields").add("tk_iso_clause_tree", {
    component: ClauseTreeField,
    displayName: _t("Clause Tree"),
    supportedTypes: ["many2many"],
    relatedFields: [{ name: "display_name", type: "char" }],
});

/**
 * The audit line's score as a status bar that stays usable offline. Odoo 20 disables every button not tagged
 * data-available-offline while offline, the status bar's included; the score is a plain field edit, saved with the
 * form, so Odoo queues it and replays it on reconnect like any other edit (D86).
 */
export class ScoreStatusBarField extends StatusBarField {
    static template = "tk_iso_compliance.ScoreStatusBarField";
}

registry.category("fields").add("tk_iso_score_statusbar", {
    ...statusBarField,
    component: ScoreStatusBarField,
    displayName: _t("Score (works offline)"),
});
