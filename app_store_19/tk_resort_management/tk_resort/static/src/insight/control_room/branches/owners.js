/**
 * The Control Room's Owners branch: the rental revenue of the owner units this month, the owners' share on the last
 * statements, the nights owners stay against their allowance, the weakest owner unit; each owner unit against the
 * resort (a row opens its guest stays this month, or its contract when it sold none); how the rental revenue of
 * pool and revenue-share units is shared (a share opens the folios of its postings). Shown when the Owners feature
 * is on and a contract runs. Figures come from `_tk_cr_owners` (owners.py).
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { ChartCanvas } from "../components/charts";
import { CR_COMPONENTS, openLabel, stateVar } from "../components/components";
import { QueueCard } from "../components/queue";

export class TkControlRoomOwners extends Component {
    static template = "tk_resort.CrOwners";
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

    get emptyText() {
        return this.p.empty || _t("The owners' figures could not be read: they come back with the next refresh.");
    }

    /** Four tiles side by side; three (no statements for this role) share the row. */
    get tileClass() {
        return this.p.tiles.length === 4 ? "cr-s3" : "cr-s4";
    }

    get poolSpec() {
        const parts = this.p.pool.parts;
        return {
            type: "doughnut", labels: parts.map((part) => part.label), format: "money",
            datasets: [{ label: _t("Rental revenue"), data: parts.map((part) => part.value), colors: parts.map((part) => part.color),
                         opens: parts.map((part) => part.open) }],
        };
    }

    get poolLegend() {
        return this.p.pool.parts.map((part) => ({ label: `${part.label} ${part.text}`, color: part.color }));
    }

    barStyle(row) {
        return `width: ${Math.max(2, Math.min(100, row.bar || 0))}%; background: ${stateVar(row.state)}`;
    }

    open(spec) {
        if (spec) {
            this.env.tkCr.open(spec);
        }
    }

    openLabel(figure) {
        return openLabel(figure);
    }
}

registry.category("tk_resort.control_room_branches").add("owners", { component: TkControlRoomOwners });
