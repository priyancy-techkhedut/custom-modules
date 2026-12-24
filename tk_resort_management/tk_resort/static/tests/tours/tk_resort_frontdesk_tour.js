/**
 * Phase 3: the tape chart shows the stays; clicking one opens its reservation, which is checked in and out
 * from the form. Data comes from tests/test_ui.py (property "Desk Lagoon", guest "Desk Guest").
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_tape_chart_tour", {
    url: "/odoo/action-tk_resort.tk_resort_tape_chart_action",
    steps: () => [
        { content: "The chart is drawn", trigger: ".o_tk_tape_chart canvas.o_tk_tape_canvas" },
        {
            content: "The scroll bars cover the chart only",
            trigger: ".o_tk_tape_scroll",
            run() {
                // the canvases lie over the sizer (tape_chart.scss): out of the flow, they would add their own
                // height below it and the chart would scroll into blank space
                const scroll = document.querySelector(".o_tk_tape_scroll");
                const sizer = scroll.querySelector(".o_tk_tape_sizer");
                const extent = [scroll.scrollWidth, scroll.scrollHeight].join("x");
                const chart = [Math.max(sizer.offsetWidth, scroll.clientWidth),
                    Math.max(sizer.offsetHeight, scroll.clientHeight)].join("x");
                if (extent !== chart) {
                    throw new Error(`the scroll area is ${extent}, the chart ${chart}`);
                }
            },
        },
        { content: "Arrivals of the day are counted", trigger: '.o_tk_stat:contains("Arrivals") b:contains("1")' },
        {
            content: "Click the arriving stay on the chart",
            trigger: ".o_tk_tape_scroll",
            run() {
                // geometry of tape_scene.js: labels 210 px, header 66 px, rows 30 px, month zoom 46 px per day.
                // The chart starts two days before the business date; the stay (unit DK-1, the first unit row)
                // starts today, its bar from the middle of that day.
                const scroll = document.querySelector(".o_tk_tape_scroll");
                const rect = scroll.getBoundingClientRect();
                const x = rect.left + 210 + (2 + 1) * 46 - scroll.scrollLeft;
                const y = rect.top + 66 + 1 * 30 + 15 - scroll.scrollTop;
                const options = { bubbles: true, clientX: x, clientY: y, button: 0, pointerId: 1 };
                scroll.dispatchEvent(new PointerEvent("pointerdown", options));
                scroll.dispatchEvent(new PointerEvent("pointerup", options));
            },
        },
        { content: "Its reservation opens", trigger: '.modal .o_form_view div[name="partner_id"] input:value("Desk Guest")' },
        { content: "Check in", trigger: '.modal button[name="action_check_in"]', run: "click" },
        // the button closes the dialog and the chart reloads with the guest in house
        { content: "Checked in", trigger: '.o_tk_stat:contains("In house") b:contains("1")' },
    ],
});

registry.category("web_tour.tours").add("tk_resort_check_out_tour", {
    steps: () => [
        { content: "Check out from the stay's form", trigger: '.o_form_statusbar button:contains("Check Out")', run: "click" },
        // the dialog: who leaves, then a card per folio with its settle choice as pills
        { content: "The guest heads the dialog", trigger: '.modal .o_tk_co_head:contains("Desk Guest")' },
        { content: "The folio has its card", trigger: ".modal .o_tk_co_card .o_tk_co_folio" },
        {
            content: "It prints from the dialog",
            trigger: '.modal .o_tk_co_card a.o_tk_co_print[href^="/report/pdf/tk_resort.report_folio/"]',
        },
        { content: "A direct-billing guest goes on the city ledger", trigger: '.modal .o_tk_settle input[data-value="ledger"]:checked' },
        { content: "Nothing to collect now", trigger: '.modal .o_tk_co_total .o_tk_co_total_amount:contains("0.00")' },
        { content: "Choose Pay Now", trigger: '.modal .o_tk_settle_pill[data-value="pay"]', run: "click" },
        { content: "Paid With is asked", trigger: '.modal .o_tk_co_card div[name="paid_with"] .o_field_widget' },
        { content: "Back to the city ledger", trigger: '.modal .o_tk_settle_pill[data-value="ledger"]', run: "click" },
        { content: "Paid With is gone", trigger: '.modal .o_tk_co_card:not(:has(div[name="paid_with"]))' },
        { content: "Confirm the check-out", trigger: '.modal footer button:contains("Check Out")', run: "click" },
        // a settlement line saved without its folio failed here (Missing required value for the field 'Folio')
        { content: "Checked out", trigger: '.o_statusbar_status button.o_arrow_button_current:contains("Checked Out")' },
    ],
});

// Arrivals, In House: the desk's stays as cards under the day's strip (tests/test_ui.py, guest "Desk Guest")
registry.category("web_tour.tours").add("tk_resort_stays_board_tour", {
    steps: () => [
        { content: "Arrivals: the strip is on", trigger: ".o_tk_st_summary .o_tk_st_tile_arrivals.o_tk_st_current" },
        {
            content: "The guest's card offers the check-in",
            trigger: '.o_tk_st_card:contains("Desk Guest") button[name="action_check_in"]',
            run: "click",
        },
        // checked in: the card leaves Arrivals
        { content: "Checked in", trigger: '.o_tk_st_wrap:not(:has(.o_tk_st_card:contains("Desk Guest")))' },
        { content: "Open In House from the strip", trigger: "button.o_tk_st_tile_in_house", run: "click" },
        { content: "In House is shown", trigger: ".o_tk_st_tile_in_house.o_tk_st_current" },
        { content: "The guest's card", trigger: '.o_tk_st_card:contains("Desk Guest") .o_tk_st_vip:contains("Desk Gold")' },
        { content: "Only the VIPs", trigger: "button.o_tk_st_flag_vip", run: "click" },
        { content: "The VIP filter is on", trigger: '.o_searchview_facet:contains("VIP")' },
        { content: "Its flag says so", trigger: 'button.o_tk_st_flag_vip.o_tk_st_on[aria-pressed="true"]' },
        { content: "The list of the same stays", trigger: ".o_switch_view.o_list", run: "click" },
        { content: "The guest in the list", trigger: '.o_list_view .o_data_row:contains("Desk Guest")' },
    ],
});
