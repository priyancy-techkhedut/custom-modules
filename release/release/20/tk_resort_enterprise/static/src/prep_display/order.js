import { patch } from "@web/core/utils/patch";
import { Order } from "@pos_enterprise/app/components/order/order";

/** Room service: the ticket is named after the unit, not the table (20.0: the screen names the ticket). */
patch(Order.prototype, {
    get order_name() {
        return this.order.pos_order_id.tk_room_delivery || super.order_name;
    },
});
