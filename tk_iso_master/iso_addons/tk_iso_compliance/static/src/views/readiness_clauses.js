/**
 * Readiness by clause: the Readiness kanban drawn as one ring per standard, then each chapter of the standard with
 * its bar, then its clauses with status, owner and evidence count. "Gaps first" sorts the work inside each chapter.
 * The records are the kanban's own (search and filters apply); chapter titles come from the clauses.
 */
import { Component, onWillStart, onWillUpdateProps, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { bindMethods } from "@tk_iso_compliance/fields/bind_methods";
import { m2o } from "@tk_iso_compliance/fields/m2o";

const ORDER = { gap: 0, partial: 1, ready: 2, excluded: 3 };

export class IsoReadinessClauses extends Component {
    static template = "tk_iso_compliance.ReadinessClauses";

    setup() {
        bindMethods(this);
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ chapters: {}, gapsFirst: false, closed: {} });
        onWillStart(() => this.loadChapters(this.props));
        onWillUpdateProps((next) => this.loadChapters(next));
    }

    recordsOf(props) {
        const list = props.list;
        return list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
    }

    async loadChapters(props) {
        const editions = [...new Set(this.recordsOf(props).map((record) => m2o(record.data.edition_id)?.id).filter(Boolean))];
        const missing = editions.filter((id) => !(id in this.state.chapters));
        if (missing.length) {
            Object.assign(this.state.chapters, await this.orm.call("tk.iso.readiness", "get_tk_iso_chapters", [missing]));
        }
    }

    count(records) {
        const counts = { ready: 0, partial: 0, gap: 0, excluded: 0 };
        for (const record of records) {
            counts[record.data.readiness] = (counts[record.data.readiness] || 0) + 1;
        }
        counts.total = counts.ready + counts.partial + counts.gap;
        return counts;
    }

    percent(part, total) {
        return total ? Math.round((100 * part) / total) : 0;
    }

    /** Standards, each with its chapters, each with its clauses, in the clause order of the standard. */
    get standards() {
        const standards = new Map();
        for (const record of this.recordsOf(this.props)) {
            const standard = m2o(record.data.company_standard_id);
            if (!standard) {
                continue;
            }
            if (!standards.has(standard.id)) {
                standards.set(standard.id, { id: standard.id, name: standard.display_name, records: [] });
            }
            standards.get(standard.id).records.push(record);
        }
        return [...standards.values()].map((standard) => {
            const chapters = new Map();
            for (const record of standard.records) {
                const number = record.data.clause_number || "";
                const top = number.split(".")[0];
                if (!chapters.has(top)) {
                    const titles = this.state.chapters[m2o(record.data.edition_id)?.id] || {};
                    chapters.set(top, { key: standard.id + "-" + top, number: top, title: titles[top] || "", records: [] });
                }
                chapters.get(top).records.push(record);
            }
            const list = [...chapters.values()].map((chapter) => {
                const records = chapter.records.slice();
                if (this.state.gapsFirst) {
                    records.sort((a, b) => (ORDER[a.data.readiness] ?? 9) - (ORDER[b.data.readiness] ?? 9));
                }
                return { ...chapter, records, counts: this.count(chapter.records) };
            });
            return { ...standard, counts: this.count(standard.records), chapters: list };
        });
    }

    ringStyle(counts) {
        const ready = this.percent(counts.ready, counts.total);
        return "--a: " + ready + "%; --b: " + this.percent(counts.ready + counts.partial, counts.total) + "%;";
    }

    barStyle(part, total) {
        return "width: " + this.percent(part, total) + "%";
    }

    tone(readiness) {
        return { ready: "o_tki_ok", partial: "o_tki_warn", gap: "o_tki_bad" }[readiness] || "";
    }

    label(record) {
        const option = (record.fields.readiness.selection || []).find((item) => item[0] === record.data.readiness);
        return option ? option[1] : "";
    }

    toggleGapsFirst() {
        this.state.gapsFirst = !this.state.gapsFirst;
    }

    toggleChapter(chapter) {
        this.state.closed[chapter.key] = !this.state.closed[chapter.key];
    }

    async openLine(record) {
        const action = await this.orm.call("tk.iso.readiness", "action_open_line", [[record.resId]]);
        this.action.doAction(action);
    }
}

registry.category("views").add("tk_iso_readiness_clauses", {
    ...kanbanView,
    Renderer: IsoReadinessClauses,
});
