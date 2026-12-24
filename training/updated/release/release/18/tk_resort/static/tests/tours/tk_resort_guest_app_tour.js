/**
 * The guest app on a phone: the stay (Wi-Fi), then a request for towels from the Requests section, in its sheet;
 * an activity booked for two from the Book section (its day, one adult more, the total).
 * Data comes from tests/test_guest_app.py ("Phone Bay").
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_guest_app_tour", {
    steps: () => [
        { content: "The stay, with the Wi-Fi", trigger: ".o_tk_ga_wifi:contains('BayGuests')" },
        { content: "Requests", trigger: ".o_tk_ga_tabs a:contains('Requests')", run: "click" },
        { content: "Towels", trigger: ".o_tk_ga_request:contains('Towels')", run: "click" },
        { content: "What", trigger: "#o_tk_ga_request_sheet[open] textarea[name='description']", run: "edit Two bath towels" },
        { content: "Send", trigger: "#o_tk_ga_request_sheet[open] button:contains('Send request')", run: "click", expectUnloadPage: true },
        { content: "On its way", trigger: ".o_tk_ga_toast:contains('on its way')" },
        { content: "In the list", trigger: "#requests .o_tk_ga_mine .o_tk_ga_pill" },
    ],
});

registry.category("web_tour.tours").add("tk_resort_guest_app_book_tour", {
    steps: () => [
        { content: "Book", trigger: ".o_tk_ga_tabs a:contains('Book')", run: "click" },
        { content: "The second day", trigger: "#book .o_tk_ga_chips button[data-day]:eq(2)", run: "click" },
        { content: "Only its session", trigger: "#book .o_tk_ga_session:not([hidden]):contains('Reef Walk')" },
        { content: "Book it", trigger: "#book .o_tk_ga_session:not([hidden]) button:contains('Book')", run: "click" },
        { content: "One adult more", trigger: "#o_tk_ga_activity_sheet[open] [data-step='1']:first", run: "click" },
        { content: "The total for two", trigger: "#o_tk_ga_activity_sheet[open] [data-total]:contains('60.00')" },
        { content: "Book", trigger: "#o_tk_ga_activity_sheet[open] button:contains('Book'):not([type='button'])", run: "click", expectUnloadPage: true },
        { content: "Booked", trigger: ".o_tk_ga_toast:contains('Booked')" },
    ],
});
