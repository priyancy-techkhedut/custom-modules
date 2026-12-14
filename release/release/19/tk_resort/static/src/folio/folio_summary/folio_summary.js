/**
 * The top of the folio form: who pays (and what this folio takes), the stay it belongs to (a link back to the
 * reservation) and the money as one strip: charges, paid, balance, with a paid bar. The amounts come from the form
 * itself (they follow the postings being edited); the rest from the server. The postings and the header's buttons
 * stay Odoo's.
 */
import { Component, onPatched, onWillStart, status, useState } from "@odoo/owl";
import { formatCurrency } from "@web/core/currency";
import { deserializeDate } from "@web/core/l10n/dates";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

export class TkFolioSummary extends Component {
    static template = "tk_resort.FolioSummary";
    static props = { ...standardWidgetProps };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.state = useState({ summary: null });
        onWillStart(() => this.load());
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                this.load();
            }
        });
    }

    get record() {
        return this.props.record;
    }

    /** The saved folio: when it changes (a save, a button, a payment), the panel follows. */
    signature() {
        const data = this.record.data;
        return JSON.stringify([this.record.resId, data.state, data.partner_id?.id, data.balance, data.invoice_count,
                               data.pays_room, data.pays_tourist_tax, data.pays_extras,
                               this.record.isDirty ? null : data.line_ids.count]);
    }

    async load() {
        this.loaded = this.signature();
        if (!this.record.resId) {
            this.state.summary = null;
            return;
        }
        const summary = await this.orm.call("tk.resort.folio", "tk_folio_summary", [[this.record.resId]]);
        if (status(this) !== "destroyed") {
            this.state.summary = summary;
        }
    }

    // ------------------------------------------------------------------ words

    money(amount) {
        return formatCurrency(amount || 0, this.record.data.currency_id?.id);
    }

    day(value) {
        return value ? deserializeDate(value).toLocaleString({ weekday: "short", day: "numeric", month: "short" }) : "";
    }

    /** The amounts as the form has them now (unsaved postings included). */
    get amounts() {
        const data = this.record.data;
        const charges = data.amount_total || 0;
        const paid = (data.amount_deposit_paid || 0) + (data.amount_invoice_paid || 0);
        return { charges, paid, balance: data.balance || 0, ahead: Math.max(paid - charges, 0) };
    }

    get paidPercent() {
        const { charges, paid } = this.amounts;
        if (!charges) {
            return paid ? 100 : 0;
        }
        return Math.max(0, Math.min(100, Math.round((paid / charges) * 100)));
    }

    get paidLabel() {
        return _t("%(percent)s% paid", { percent: this.paidPercent });
    }

    get nightsLabel() {
        const nights = this.state.summary.stay.nights;
        return nights === 1 ? _t("1 night") : _t("%(nights)s nights", { nights });
    }

    get routedLabel() {
        return _t("Pays: %(what)s", { what: this.state.summary.routed.join(", ") });
    }

    get postingsLabel() {
        const { count, corrections, invoiced } = this.state.summary.postings;
        const parts = [count === 1 ? _t("1 posting") : _t("%(count)s postings", { count })];
        if (corrections) {
            parts.push(corrections === 1 ? _t("1 correction") : _t("%(count)s corrections", { count: corrections }));
        }
        if (invoiced) {
            parts.push(_t("%(count)s invoiced", { count: invoiced }));
        }
        return parts.join(" · ");
    }

    get openInvoicesLabel() {
        return _t("%(amount)s on open invoices", { amount: this.money(this.state.summary.money.open_invoices) });
    }

    get aheadLabel() {
        return _t("%(amount)s paid ahead: it pays the charges as they come", { amount: this.money(this.amounts.ahead) });
    }

    get stayLabel() {
        const { name, guest } = this.state.summary.stay;
        return _t("Open the stay %(name)s of %(guest)s", { name, guest });
    }

    // ------------------------------------------------------------------ doing

    /** The stay, as the form's own buttons open a record (saved first). */
    async openStay() {
        if (!(await this.record.save())) {
            return;
        }
        await this.actionService.doActionButton({
            type: "object",
            name: "action_tk_open_reservation",
            resModel: "tk.resort.folio",
            resId: this.record.resId,
            onClose: () => status(this) === "mounted" && this.record.load(),
        });
    }
}

registry.category("view_widgets").add("tk_folio_summary", {
    component: TkFolioSummary,
    fieldDependencies: [
        { name: "state", type: "selection" },
        { name: "partner_id", type: "many2one", relation: "res.partner" },
        { name: "currency_id", type: "many2one", relation: "res.currency" },
        { name: "amount_total", type: "monetary" },
        { name: "amount_deposit_paid", type: "monetary" },
        { name: "amount_invoice_paid", type: "monetary" },
        { name: "balance", type: "monetary" },
        { name: "invoice_count", type: "integer" },
        { name: "pays_room", type: "boolean" },
        { name: "pays_tourist_tax", type: "boolean" },
        { name: "pays_extras", type: "boolean" },
    ],
});
