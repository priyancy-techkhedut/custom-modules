/**
 * The audit runner: the checklist lines of one audit as question cards, with the audit's clauses on the side
 * (scored / total each) and a running count per score. A score is one tap on the card: the same buttons as
 * before (action_compliant, action_nc, ...), so a nonconformity or an observation still opens its finding.
 * The evidence note is written on the card; photos go through "Add evidence or a photo" (the line's form, which
 * also scores offline). The cards are the kanban's own records (Not Scored is on by default).
 */
import { Component, onWillStart, onWillUpdateProps, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { bindMethods } from "@tk_iso_compliance/fields/bind_methods";
import { m2o } from "@tk_iso_compliance/fields/m2o";

const BUTTONS = [
    ["compliant", "action_compliant", "o_tki_ok"],
    ["observation", "action_observation", "o_tki_info"],
    ["nc", "action_nc", "o_tki_bad"],
    ["na", "action_na", ""],
];

export class IsoAuditRunner extends Component {
    static template = "tk_iso_compliance.AuditRunner";

    setup() {
        bindMethods(this);
        this.orm = useService("orm");
        this.action = useService("action");
        this.buttons = BUTTONS;
        this.state = useState({ summary: null, clause: null, notes: {} });
        onWillStart(() => this.loadSummary(this.props));
        onWillUpdateProps((next) => this.loadSummary(next));
    }

    get records() {
        const list = this.props.list;
        const records = list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
        return this.state.clause === null
            ? records
            : records.filter((record) => (m2o(record.data.clause_id)?.id || 0) === this.state.clause);
    }

    auditId(props) {
        const list = props.list;
        const first = (list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records)[0];
        return m2o(first?.data.audit_id)?.id || list.context?.default_audit_id || null;
    }

    async loadSummary(props) {
        const auditId = this.auditId(props);
        if (auditId) {
            this.state.summary = await this.orm.call("tk.iso.audit.line", "get_tk_iso_runner", [auditId]);
        }
    }

    percent(part, total) {
        return total ? Math.round((100 * part) / total) : 0;
    }

    scoreLabel(record) {
        const option = (record.fields.score.selection || []).find((item) => item[0] === record.data.score);
        return option ? option[1] : "";
    }

    buttonLabel(record, score) {
        const option = (record.fields.score.selection || []).find((item) => item[0] === score);
        return option ? option[1] : score;
    }

    canScore(record) {
        return record.data.audit_state === "in_progress";
    }

    async score(record, method) {
        await this.saveNote(record);
        await this.orm.call("tk.iso.audit.line", method, [[record.resId]]);
        await this.props.list.model.load();
        await this.loadSummary(this.props);
    }

    onNote(record, ev) {
        this.state.notes[record.resId] = ev.target.value;
    }

    async saveNote(record) {
        const note = this.state.notes[record.resId];
        if (note !== undefined && note !== (record.data.evidence_note || "")) {
            await this.orm.write("tk.iso.audit.line", [record.resId], { evidence_note: note });
            delete this.state.notes[record.resId];
            await record.load();
        }
    }

    async openEvidence(record) {
        await this.saveNote(record);
        const action = await this.orm.call("tk.iso.audit.line", "action_open_evidence", [[record.resId]]);
        this.action.doAction(action, { onClose: () => this.props.list.model.load() });
    }

    pickClause(id) {
        this.state.clause = this.state.clause === id ? null : id;
    }
}

registry.category("views").add("tk_iso_audit_runner", {
    ...kanbanView,
    Renderer: IsoAuditRunner,
});
