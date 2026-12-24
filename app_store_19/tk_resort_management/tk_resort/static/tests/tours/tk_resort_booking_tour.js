/**
 * Phase 2: the front desk books through the availability search; the revenue manager changes a price on
 * the Rates & Availability grid. Data comes from tests/test_ui.py (property "Tour Lagoon", plan TBAR).
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_booking_tour", {
    url: "/odoo/action-tk_resort.tk_resort_reservation_action",
    steps: () => [
        {
            content: "Open the Reservations menu",
            trigger: 'button[data-menu-xmlid="tk_resort.tk_resort_menu_reservations_top"]',
            run: "click",
        },
        {
            content: "New Booking",
            trigger: 'a[data-menu-xmlid="tk_resort.tk_resort_menu_new_booking"]',
            run: "click",
        },
        { content: "Guest", trigger: '.modal div[name="partner_id"] input', run: "edit Tour Guest" },
        {
            content: "Pick the guest",
            trigger: '.o-autocomplete--dropdown-item:contains("Tour Guest")',
            run: "click",
        },
        {
            content: "A card per unit type, bookable ones first",
            trigger: '.modal .o_tk_bk_card:first h3:contains("Tour Room")',
        },
        { content: "Book one", trigger: ".modal .o_tk_bk_card:first .o_tk_bk_plan:first .o_tk_bk_plus", run: "click" },
        { content: "It is in the basket", trigger: '.modal .o_tk_bk_basket:contains("1 unit chosen")' },
        { content: "Book & Confirm", trigger: '.modal button[name="action_book_confirm"]', run: "click" },
        {
            content: "The reservation is confirmed",
            trigger: '.o_statusbar_status .o_arrow_button_current:contains("Confirmed")',
        },
        { content: "For the guest", trigger: 'div[name="partner_id"] input:value("Tour Guest")' },
    ],
});

registry.category("web_tour.tours").add("tk_resort_rate_grid_tour", {
    url: "/odoo/action-tk_resort.tk_resort_rate_grid_action",
    steps: () => [
        { content: "The grid is loaded", trigger: '.o_tk_rate_table td.o_tk_price[data-plan="TBAR"]' },
        {
            content: "Click today's price of the Tour plan",
            trigger: '.o_tk_rate_table td.o_tk_price.o_tk_editable[data-plan="TBAR"]:first',
            run: "click",
        },
        { content: "Type the new price", trigger: ".o_tk_price_input", run: "edit 222 && press Enter" },
        {
            content: "The price is set for that date",
            trigger: '.o_tk_rate_table td.o_tk_price.o_tk_override[data-plan="TBAR"]:contains("222")',
        },
        { content: "Show the derived plans", trigger: ".o_tk_rg_switch input", run: "click" },
        {
            content: "Derived plans follow (−10 %)",
            trigger: '.o_tk_rate_table td.o_tk_price[data-plan="TNR"]:first:contains("200")',
        },
        {
            content: "Drag across the next three days of the Tour plan",
            trigger: '.o_tk_rate_table td.o_tk_price.o_tk_editable[data-plan="TBAR"]:eq(3)',
            run() {
                const cells = document.querySelectorAll('.o_tk_rate_table td.o_tk_price.o_tk_editable[data-plan="TBAR"]');
                cells[1].dispatchEvent(new PointerEvent("pointerdown", { bubbles: true, button: 0 }));
                cells[2].dispatchEvent(new PointerEvent("pointerenter"));
                cells[3].dispatchEvent(new PointerEvent("pointerenter"));
                window.dispatchEvent(new PointerEvent("pointerup"));
            },
        },
        { content: "The bar of the days chosen", trigger: '.o_tk_rg_bulk:contains("3 days")' },
        { content: "One price for the three", trigger: "#o_tk_rg_price", run: "edit 199" },
        { content: "Set it", trigger: ".o_tk_rg_bulk .o_tk_rg_apply:first", run: "click" },
        {
            content: "The three days have it",
            trigger: '.o_tk_rate_table td.o_tk_price.o_tk_override[data-plan="TBAR"]:eq(3):contains("199")',
        },
    ],
});
