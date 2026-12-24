/**
 * Advance Reordering > Purchase Planner (approved demo, docs/design/p0_demo.html): what to order, one card per
 * vendor, most urgent vendor first. The weekly budget (Settings) is filled with the most urgent lines across all
 * vendors; the rest waits. Every number comes from tk.reorder.profile.get_planner; the screen only draws it.
 */
import { Component, onWillStart, proxy, status, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const MODEL = "tk.reorder.profile";

export class PurchasePlanner extends Component {
    static template = "tk_advance_reordering.PurchasePlanner";
    props = useProps({ ...standardActionServiceProps });

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = proxy({ data: null, picked: {}, busy: false });
        onWillStart(() => this.load());
    }

    async load() {
        const data = await this.orm.call(MODEL, "get_planner", []);
        if (status(this) === "destroyed") {
            return;
        }
        const picked = {};
        for (const card of [...data.vendors, ...data.plans]) {
            for (const line of card.lines) {
                picked[line.key] = line.fits;
            }
        }
        this.state.picked = picked;
        this.state.data = data;
    }

    get words() {
        return {
            budget: _t("This week's budget"), noBudget: _t("No weekly budget set (Settings)"),
            left: _t("left · most urgent first"), ordered: _t("already ordered this week"), promises: _t("Promises %s days"), promisesOne: _t("Promises 1 day"), really: _t("really %s"),
            onTime: _t("on time %(pct)s% (%(n)s receipts)"), minimum: _t("Vendor minimum %s"),
            reached: _t("Minimum reached"), below: _t("Below minimum"), waits: _t("waits for next week"),
            create: _t("Create request for quotation"), wait: _t("Wait for next order day"),
            products: _t("%s products"), product: _t("1 product"), next: _t("next %s"), empty: _t("Nothing to order right now."),
            short: _t("%s to go"), runsOut: _t("runs out first"),
            noVendor: _t("Add a vendor on the product to order it here."), print: _t("Print plan"),
            plans: _t("Planned demand"), orderBy: _t("Order by %s"), from: _t("from %s"),
        };
    }

    pickedLines(vendor) {
        return vendor.lines.filter((line) => this.state.picked[line.key]);
    }

    toggle(line) {
        this.state.picked[line.key] = !this.state.picked[line.key];
    }

    minPct(vendor) {
        return vendor.minimum ? Math.min(100, (vendor.total / vendor.minimum) * 100) : 100;
    }

    async createRfq(vendor) {
        const ids = this.pickedLines(vendor).map((line) => line.id);
        if (!ids.length) {
            this.notification.add(_t("Tick at least one line."), { type: "warning" });
            return;
        }
        this.state.busy = true;
        try {
            const action = await this.orm.call(MODEL, "action_create_rfqs", [ids]);
            await this.load();
            await this.action.doAction(action);
        } finally {
            this.state.busy = false;
        }
    }

    async createPlanRfq(plan) {
        const lines = this.pickedLines(plan);
        if (!lines.length) {
            this.notification.add(_t("Tick at least one line."), { type: "warning" });
            return;
        }
        const quantities = Object.fromEntries(lines.map((line) => [line.id, line.qty]));
        this.state.busy = true;
        try {
            const action = await this.orm.call(MODEL, "action_create_rfqs", [lines.map((line) => line.id)], {
                event_id: plan.event_id,
                quantities,
            });
            await this.load();
            await this.action.doAction(action);
        } finally {
            this.state.busy = false;
        }
    }

    async waitWeek(vendor) {
        await this.orm.call(MODEL, "action_wait", [vendor.lines.map((line) => line.id)]);
        this.notification.add(_t("%s moved to its next order day.", vendor.name), { type: "info" });
        await this.load();
    }

    async printPlan(vendor) {
        const ids = this.pickedLines(vendor).map((line) => line.id);
        const action = await this.orm.call(MODEL, "action_print_plan", [ids.length ? ids : vendor.lines.map((l) => l.id)]);
        await this.action.doAction(action);
    }

    openLine(line) {
        this.action.doAction({ type: "ir.actions.act_window", res_model: MODEL, res_id: line.id, views: [[false, "form"]] });
    }
}

registry.category("actions").add("tk_reorder_planner", PurchasePlanner);
