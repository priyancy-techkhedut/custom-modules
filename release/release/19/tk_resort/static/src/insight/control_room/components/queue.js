/**
 * "Needs attention": the rows a branch's rules raise, grouped Act now / Watch / Good to know. Each row has a pastel
 * icon of its kind with a dot of its severity (no coloured stripe), what and for whom, when, what is at stake,
 * why it is here, and a round arrow that opens the record in Odoo. Filters by kind when there are several; the
 * Overview shows the first rows and a "Show all".
 *
 * Rows come from the server (ctx.row): {sev, kind, kind_label, title, sub, clock, impact, why, open, branch}.
 * A branch with a new kind adds its look: `Object.assign(QUEUE_KINDS, { kind: ["icon", "#pastel"] })`.
 */
import { Component, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { CardHead, EmptyState } from "./components";
import { Icon } from "./icons";

export const QUEUE_KINDS = {
    arrivals: ["door", "#c4d5fb"],
    guests: ["bell", "#d6d0fc"],
    money: ["money", "#bdeed6"],
    rooms: ["bed", "#ffdcc2"],
    channels: ["globe", "#e4f3b0"],
    packages: ["gift", "#fbd6ec"],
    services: ["spa", "#fbd6ec"],
    owners: ["key", "#fde7b0"],
    system: ["pulse", "#e5e7eb"],
};

export class QueueCard extends Component {
    static template = "tk_resort.CrQueueCard";
    static components = { CardHead, EmptyState, Icon };
    static props = {
        rows: Array,
        title: { type: String, optional: true },
        question: { type: String, optional: true },
        limit: { type: Number, optional: true },
        book: { type: String, optional: true },
        className: { type: String, optional: true },
        emptyText: { type: String, optional: true },
    };
    static defaultProps = { limit: 0, book: "queue", className: "cr-s12" };

    setup() {
        this.state = useState({ kind: "all", all: false, narrow: false });
        this.cardRef = useRef("card");
        // the rows fold onto two lines when the card is narrow (a container query, measured: the stylesheet
        // compiler does not know @container)
        onMounted(() => {
            this.observer = new ResizeObserver(([entry]) => {
                this.state.narrow = entry.contentRect.width < 620;
            });
            this.observer.observe(this.cardRef.el);
        });
        onWillUnmount(() => this.observer?.disconnect());
    }

    get title() {
        return this.props.title || _t("Needs attention");
    }

    get question() {
        return this.props.question || _t("Only what is late, at risk or wrong. Each row opens the record in Odoo.");
    }

    get emptyText() {
        return this.props.emptyText || _t("Nothing here needs attention right now.");
    }

    get kinds() {
        const seen = new Map();
        for (const row of this.props.rows) {
            seen.set(row.kind, { key: row.kind, label: row.kind_label, count: (seen.get(row.kind)?.count || 0) + 1 });
        }
        return [{ key: "all", label: _t("All"), count: this.props.rows.length }, ...seen.values()];
    }

    get filtered() {
        return this.state.kind === "all" ? this.props.rows : this.props.rows.filter((row) => row.kind === this.state.kind);
    }

    get shown() {
        const rows = this.filtered;
        return this.props.limit && !this.state.all && this.state.kind === "all" ? rows.slice(0, this.props.limit) : rows;
    }

    get groups() {
        const labels = { bad: _t("Act now"), warn: _t("Watch"), note: _t("Good to know") };
        const shown = this.shown;
        const counts = {};
        for (const row of this.filtered) {
            counts[row.sev] = (counts[row.sev] || 0) + 1;
        }
        return ["bad", "warn", "note"]
            .map((sev) => ({ sev, label: labels[sev], count: counts[sev] || 0, rows: shown.filter((r) => r.sev === sev) }))
            .filter((group) => group.rows.length);
    }

    get hidden() {
        return this.filtered.length - this.shown.length;
    }

    get showAllText() {
        return _t("Show all %(count)s", { count: this.filtered.length });
    }

    look(row) {
        const [icon, tint] = QUEUE_KINDS[row.kind] || ["grid", "#e5e7eb"];
        return { icon, style: `--cr-k: ${tint}` };
    }

    openLabel(row) {
        return _t("Open %(what)s", { what: row.title });
    }

    setKind(key) {
        this.state.kind = key;
    }

    open(row) {
        if (row.open) {
            this.env.tkCr.open(row.open);
        }
    }
}
