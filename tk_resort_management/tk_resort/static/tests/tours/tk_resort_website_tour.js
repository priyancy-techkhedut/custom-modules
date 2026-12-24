/**
 * Phase 6 exit, first half: a guest finds a suite on the booking site, books it, and sees it confirmed (no
 * payment provider: paid at the resort). Data comes from tests/test_booking_engine.py ("Website Lagoon").
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_website_booking_tour", {
    steps: () => [
        {
            content: "The suite is offered",
            trigger: ".o_tk_result:contains('Lagoon Suite')",
            run() {
                window.tkSamePage = true; // a reload would lose it
            },
        },
        { content: "Its price for two nights", trigger: ".o_tk_result:contains('480.00')" },
        { content: "Only the studios", trigger: ".o_tk_chip:contains('Studios') span", run: "click" },
        {
            content: "The list follows",
            trigger: "#o_tk_rooms:has(.o_tk_result:contains('Garden Studio')):not(:has(.o_tk_result:contains('Lagoon Suite')))",
        },
        { content: "Clear the filters", trigger: ".o_tk_filters a.o_tk_clear", run: "click" },
        { content: "Every stay again", trigger: "#o_tk_rooms .o_tk_result:contains('Lagoon Suite')" },
        { content: "Open it", trigger: ".o_tk_result:contains('Lagoon Suite') a.o_tk_choose", run: "click" },
        { content: "Its rate", trigger: ".o_tk_offer[aria-current='true']:contains('Best Rate Online')" },
        { content: "A thumbnail", trigger: ".o_tk_thumb:nth-child(2)", run: "click" },
        { content: "Changes the picture", trigger: ".o_tk_gallery_main[src*='/resort/media/photo/']" },
        { content: "Fewer guests", trigger: "select[name='adults']", run: "select 1" },
        { content: "Repriced in place", trigger: "a.o_tk_checkout[href*='adults=1']" },
        { content: "Back to the rooms", trigger: ".o_tk_pill:contains('All rooms')", run: "click" },
        { content: "The same stay", trigger: ".o_tk_result:contains('Lagoon Suite') a.o_tk_choose[href*='adults=1']", run: "click" },
        { content: "Checkout", trigger: "a.o_tk_checkout", run: "click" },
        {
            content: "The summary, and no page was loaded on the way",
            trigger: ".o_tk_summary:contains('Lagoon Suite')",
            run() {
                if (!window.tkSamePage) {
                    throw new Error("The booking site reloaded the page");
                }
            },
        },
        { content: "Name", trigger: "input[name='name']", run: "edit Noor Haddad" },
        { content: "E-mail", trigger: "input[name='email']", run: "edit noor@example.com" },
        { content: "Requests", trigger: "textarea[name='requests']", run: "edit Honeymoon" },
        { content: "Accept the conditions", trigger: "#tk_accept", run: "click" },
        { content: "Book", trigger: "button.o_tk_book_button", run: "click", expectUnloadPage: true },
        { content: "Confirmed", trigger: "h1:contains('Your stay is confirmed')" },
    ],
});
