/**
 * Guests in house at the till: find the stay (wristband scan, unit, name), give what the package covers at no
 * charge, and charge the rest to the room. The server checks everything again when the order is paid.
 * Odoo 18 point of sale (get_order, get_orderlines, set_discount, PaymentScreen._isOrderValid).
 */
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { TextInputPopup } from "@point_of_sale/app/utils/input_popups/text_input_popup";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";

patch(PosStore.prototype, {
    get tkRoomCharge() {
        return this.config.payment_method_ids.some((method) => method.tk_charge_to_room);
    },

    /** Ask for the room or wristband, choose the stay, apply the package. */
    async tkChooseStay(order = this.get_order()) {
        const query = await makeAwaitable(this.dialog, TextInputPopup, {
            title: _t("Room, wristband or guest"),
            placeholder: _t("Scan the wristband or type the room"),
            startingValue: "",
        });
        if (!query?.trim()) {
            return;
        }
        const stays = await this.data.call("pos.order", "tk_resort_find_stays", [this.config.id, query]);
        if (!stays.length) {
            this.notification.add(_t("No guest in house matches “%s”.", query), { type: "warning" });
            return;
        }
        let stay = stays[0];
        if (stays.length > 1) {
            stay = await makeAwaitable(this.dialog, SelectionPopup, {
                title: _t("Which stay?"),
                list: stays.map((s) => ({ id: s.id, label: s.label, item: s })),
            });
            if (!stay) {
                return;
            }
        }
        return this.tkSetStay(order, stay);
    },

    async tkSetStay(order, stay) {
        order.tk_stay_ref = stay ? stay.id : 0;
        order.tk_stay_label = stay ? stay.label : "";
        await this.tkApplyPackage(order);
    },

    /** Lines the package covers get a 100 % discount (or the covered share of it). */
    async tkApplyPackage(order) {
        const lines = order.get_orderlines().filter((line) => !line.combo_parent_id);
        let covered = lines.map(() => 0);
        if (order.tk_stay_ref && lines.length) {
            covered = await this.data.call("pos.order", "tk_resort_cover", [
                this.config.id,
                order.tk_stay_ref,
                lines.map((line) => ({
                    product_id: line.product_id.id,
                    quantity: line.qty,
                    price_unit: line.price_unit,
                })),
            ]);
        }
        lines.forEach((line, index) => {
            const quantity = Math.min(covered[index] || 0, line.qty);
            const wasCovered = (line.tk_covered || 0) > 0;
            line.tk_covered = quantity;
            if (quantity > 0) {
                line.set_discount((quantity / line.qty) * 100);
            } else if (wasCovered) {
                line.set_discount(0);
            }
        });
    },

    /** An item added once the room is chosen is free at once when the package covers it (not only at Payment). */
    async addLineToOrder(vals, order, opts = {}, configure = true) {
        const line = await super.addLineToOrder(...arguments);
        if (line && order?.tk_stay_ref) {
            await this.tkApplyPackage(order);
        }
        return line;
    },

    async pay() {
        const order = this.get_order();
        if (order?.tk_stay_ref) {
            await this.tkApplyPackage(order);
        }
        return super.pay(...arguments);
    },
});

patch(ControlButtons.prototype, {
    async clickTkRoom() {
        await this.pos.tkChooseStay(this.currentOrder);
    },
});

patch(PaymentScreen.prototype, {
    async _isOrderValid() {
        if (!(await super._isOrderValid(...arguments))) {
            return false;
        }
        const order = this.currentOrder;
        const toRoom = order.payment_ids.some((payment) => payment.payment_method_id.tk_charge_to_room);
        if (toRoom && !order.tk_stay_ref) {
            this.dialog.add(AlertDialog, {
                title: _t("Which room?"),
                body: _t("Choose the guest's room (Room button) before charging to it."),
            });
            return false;
        }
        return true;
    },
});
