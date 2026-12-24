/**
 * Guest 360: the guest on one panel (profile, the stay now or next, requests, what is booked, loyalty, stays,
 * spend, ratings), opened from a contact, a reservation or a folio. Data: res.partner.tk_guest360.
 */
import { Component, onWillStart, proxy } from "@odoo/owl";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { formatCurrency } from "@web/core/currency";
import { _t } from "@web/core/l10n/translation";
import { formatDate, formatDateTime, deserializeDate, deserializeDateTime } from "@web/core/l10n/dates";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class TkResortGuest360 extends Component {
    static template = "tk_resort.Guest360";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.dialog = useService("dialog");
        this.state = proxy({ data: null });
        onWillStart(() => this.load());
    }

    get partnerId() {
        return this.props.action?.params?.partner_id;
    }

    async load() {
        this.state.data = await this.orm.call("res.partner", "tk_guest360", [this.partnerId]);
    }

    money(amount) {
        return formatCurrency(amount || 0, this.state.data.kpis.currency_id);
    }

    formatMoney(amount, currencyId) {
        return formatCurrency(amount || 0, currencyId);
    }

    giveUpgrade(upgrade) {
        this.dialog.add(ConfirmationDialog, {
            title: _t("Give the upgrade"),
            body: _t("Move the stay to a free %(type)s for %(price)s per night?", {
                type: upgrade.type, price: this.formatMoney(upgrade.price, upgrade.currency_id),
            }),
            confirm: async () => {
                await this.orm.call("tk.resort.upsell.offer", "action_accept", [[upgrade.id]]);
                await this.load();
            },
            cancel: () => {},
        });
    }

    date(iso) {
        return iso ? formatDate(deserializeDate(iso)) : "";
    }

    /** "Thu 15 Oct" */
    day(iso) {
        return iso ? deserializeDate(iso).toLocaleString({ weekday: "short", day: "numeric", month: "short" }) : "";
    }

    /** "15 Oct 2026" */
    shortDate(iso) {
        return iso ? deserializeDate(iso.slice(0, 10)).toLocaleString({ day: "numeric", month: "short", year: "numeric" }) : "";
    }

    nightsLabel(nights) {
        return nights === 1 ? _t("1 night") : _t("%(nights)s nights", { nights });
    }

    ageLabel(age) {
        return _t("%(age)s years", { age });
    }

    cancelledLabel(count) {
        return _t("%(count)s cancelled", { count });
    }

    noShowLabel(count) {
        return count === 1 ? _t("1 no-show") : _t("%(count)s no-shows", { count });
    }

    outletsLabel(amount) {
        return _t("%(amount)s in the outlets", { amount: this.money(amount) });
    }

    get nowLabel() {
        return _t("Staying now");
    }

    get nextLabel() {
        return _t("Next stay");
    }

    /** A rating out of 5: happy, so-so or unhappy (colour and face). */
    mood(rating) {
        if (!rating) {
            return "none";
        }
        return rating >= 4 ? "good" : rating >= 2.5 ? "fair" : "bad";
    }

    face(rating) {
        return { good: "sentiment_satisfied", fair: "sentiment_neutral", bad: "sentiment_sad", none: "star" }[this.mood(rating)];
    }

    /** The panel's own close button (its dialog header is hidden). */
    close() {
        return this.actionService.doAction({ type: "ir.actions.act_window_close" });
    }

    dateTime(iso) {
        return iso ? formatDateTime(deserializeDateTime(iso), { showSeconds: false }) : "";
    }

    open(resModel, resId) {
        return this.actionService.doAction({
            type: "ir.actions.act_window", res_model: resModel, res_id: resId, views: [[false, "form"]],
        });
    }

    newRequest() {
        const current = this.state.data.current;
        return this.actionService.doAction({
            type: "ir.actions.act_window", res_model: "tk.resort.guest.request", views: [[false, "form"]],
            target: "new", name: _t("New Guest Request"),
            context: { default_reservation_id: current.id, default_source: "desk" },
        }, { onClose: () => this.load() });
    }
}

registry.category("actions").add("tk_resort.guest360", TkResortGuest360);
