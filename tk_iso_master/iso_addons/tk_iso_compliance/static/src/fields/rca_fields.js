import { Component, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { bindMethods } from "@tk_iso_compliance/fields/bind_methods";

// The 6M categories, in the order the fishbone draws them: three bones above the spine, three below.
export const CAUSE_CATEGORIES = [
    ["people", _t("People")],
    ["machine", _t("Machine")],
    ["method", _t("Method")],
    ["material", _t("Material")],
    ["measurement", _t("Measurement")],
    ["environment", _t("Environment")],
];

const LINE_FIELDS = () => [
    { name: "name", type: "char", readonly: false },
    { name: "kind", type: "selection", readonly: false, selection: [["why", _t("Why")], ["cause", _t("Cause")]] },
    { name: "category", type: "selection", readonly: false, selection: CAUSE_CATEGORIES },
    { name: "verified", type: "boolean", readonly: false },
    { name: "root_cause", type: "boolean", readonly: false },
    { name: "evidence", type: "text", readonly: false },
    { name: "sequence", type: "integer", readonly: false },
];

/**
 * Shared editing of root cause analysis lines (``tk.iso.rca.cause``) held by a one2many field:
 * add a line, toggle "verified" and "root cause", edit the selected line, remove it.
 */
class RcaLinesField extends Component {
    static props = { ...standardFieldProps };
    kind = "cause";

    setup() {
        bindMethods(this);
        this.state = useState({ drafts: {}, selectedId: null });
        this.categories = CAUSE_CATEGORIES;
    }

    get list() {
        return this.props.record.data[this.props.name];
    }

    get lines() {
        return [...(this.list?.records || [])].sort(
            (a, b) => (a.data.sequence || 0) - (b.data.sequence || 0) || a.resId - b.resId
        );
    }

    get problem() {
        return this.props.record.data.problem || "";
    }

    get selected() {
        return this.lines.find((line) => line.id === this.state.selectedId);
    }

    categoryLabel(category) {
        return (CAUSE_CATEGORIES.find(([key]) => key === category) || [null, ""])[1];
    }

    async addLine(text, values = {}) {
        text = (text || "").trim();
        if (!text || this.props.readonly) {
            return null;
        }
        const sequence = Math.max(0, ...this.lines.map((line) => line.data.sequence || 0)) + 1;
        const line = await this.list.addNewRecord({
            position: "bottom",
            context: { default_kind: this.kind },
        });
        await line.update({ name: text, kind: this.kind, sequence, ...values });
        return line;
    }

    async toggle(line, fieldName) {
        if (!this.props.readonly) {
            await line.update({ [fieldName]: !line.data[fieldName] });
        }
    }

    async updateLine(line, fieldName, value) {
        if (!this.props.readonly) {
            await line.update({ [fieldName]: value || false });
        }
    }

    async removeLine(line) {
        if (this.state.selectedId === line.id) {
            this.state.selectedId = null;
        }
        await this.list.delete(line);
    }

    select(line) {
        this.state.selectedId = this.state.selectedId === line.id ? null : line.id;
    }
}

export class FishboneField extends RcaLinesField {
    static template = "tk_iso_compliance.FishboneField";
    kind = "cause";

    get topBones() {
        return CAUSE_CATEGORIES.slice(0, 3);
    }

    get bottomBones() {
        return CAUSE_CATEGORIES.slice(3);
    }

    linesOf(category) {
        return this.lines.filter((line) => line.data.category === category);
    }

    async addCause(category) {
        const line = await this.addLine(this.state.drafts[category], { category });
        if (line) {
            this.state.drafts[category] = "";
        }
    }

    onDraftKeydown(ev, category) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.addCause(category);
        }
    }
}

export class FiveWhysField extends RcaLinesField {
    static template = "tk_iso_compliance.FiveWhysField";
    kind = "why";

    async addWhy() {
        const line = await this.addLine(this.state.drafts.why);
        if (line) {
            this.state.drafts.why = "";
        }
    }

    onDraftKeydown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.addWhy();
        }
    }

    question(index) {
        return index === 0 ? _t("Why did it happen?") : _t("Why? (%(n)s)", { n: index + 1 });
    }
}

const rcaFieldDescription = {
    supportedTypes: ["one2many"],
    fieldDependencies: [{ name: "problem", type: "text" }],
    relatedFields: LINE_FIELDS,
};

registry.category("fields").add("tk_iso_fishbone", {
    ...rcaFieldDescription,
    component: FishboneField,
    displayName: _t("Fishbone"),
});
registry.category("fields").add("tk_iso_five_whys", {
    ...rcaFieldDescription,
    component: FiveWhysField,
    displayName: _t("5 Whys"),
});
