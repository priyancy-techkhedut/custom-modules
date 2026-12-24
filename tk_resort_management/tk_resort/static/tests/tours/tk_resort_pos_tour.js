/**
 * Phase 5 exit, at the bar: an all-inclusive guest orders a Tk Test Mojito (covered by the package) and a Reef
 * Steak (not covered). The cashier finds the guest by unit, the mojito becomes free, the steak goes to the room.
 * Data comes from tests/test_pos.py (unit TOUR-1, outlet "Pool Bar").
 */
import { registry } from "@web/core/registry";
import * as Chrome from "@point_of_sale/../tests/pos/tours/utils/chrome_util";
import * as Dialog from "@point_of_sale/../tests/generic_helpers/dialog_util";
import * as Order from "@point_of_sale/../tests/generic_helpers/order_widget_util";
import * as ProductScreen from "@point_of_sale/../tests/pos/tours/utils/product_screen_util";
import * as PaymentScreen from "@point_of_sale/../tests/pos/tours/utils/payment_screen_util";
import * as ReceiptScreen from "@point_of_sale/../tests/pos/tours/utils/receipt_screen_util";

registry.category("web_tour.tours").add("tk_resort_pos_room_charge_tour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Tk Test Mojito"),
            ProductScreen.clickDisplayedProduct("Tk Test Steak"),
            { content: "Find the guest", trigger: ".o_tk_room_button", run: "click" },
            { content: "Type the unit", trigger: ".modal textarea", run: "edit TOUR-1" },
            Dialog.confirm("Apply"),
            { content: "The stay is on the order", trigger: ".o_tk_room_button:contains('TOUR-1')" },
            {
                content: "The package covers the mojito",
                trigger: ".order-container .orderline:has(.product-name:contains('Tk Test Mojito')):has(.price:contains('Free')) .info-list li:contains('100%')",
            },
            Order.hasLine({ productName: "Tk Test Steak", price: "30.00" }),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Charge to Room"),
            PaymentScreen.clickValidate(),
            ReceiptScreen.isShown(),
        ].flat(),
});

/**
 * An entitlement naming products (not categories): only those are free; a drink of the same category and the steak
 * are charged (owner's test, 2026-10-23: "all products became free").
 */
registry.category("web_tour.tours").add("tk_resort_pos_product_entitlement_tour", {
    steps: () =>
        [
            Chrome.startPoS(),
            Dialog.confirm("Open Register"),
            ProductScreen.clickDisplayedProduct("Tk Test Beer"),
            ProductScreen.clickDisplayedProduct("Tk Test Steak"),
            { content: "Find the guest", trigger: ".o_tk_room_button", run: "click" },
            { content: "Type the unit", trigger: ".modal textarea", run: "edit TOUR-1" },
            Dialog.confirm("Apply"),
            { content: "The stay is on the order", trigger: ".o_tk_room_button:contains('TOUR-1')" },
            // added once the room is chosen: free at once, before Payment
            ProductScreen.clickDisplayedProduct("Tk Test Mojito"),
            {
                content: "The mojito is free",
                trigger: ".order-container .orderline:has(.product-name:contains('Tk Test Mojito')):has(.price:contains('Free'))",
            },
            Order.hasLine({ productName: "Tk Test Beer", price: "7.00" }),
            Order.hasLine({ productName: "Tk Test Steak", price: "30.00" }),
            ProductScreen.clickPayButton(),
            PaymentScreen.clickPaymentMethod("Charge to Room"),
            PaymentScreen.clickValidate(),
            ReceiptScreen.isShown(),
        ].flat(),
});
