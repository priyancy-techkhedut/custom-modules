/**
 * Guest 360 opens from a reservation, as a panel on the right: the guest, the allergy, the stay to come;
 * its close button brings the reservation back.
 * Data comes from tests/test_guest360.py ("Zara Panelli").
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_guest360_tour", {
    steps: () => [
        { content: "Open Guest 360", trigger: "button[name='action_tk_guest360']", run: "click" },
        { content: "The guest", trigger: ".o_tk_guest360 h3:contains('Zara Panelli')" },
        { content: "The allergy, first", trigger: ".o_tk_guest360 .o_tk_g360_allergy:contains('Shellfish')" },
        { content: "The stay to come", trigger: ".o_tk_guest360 .o_tk_g360_current:contains('Confirmed')" },
        { content: "Close the panel (its own button)", trigger: ".o_tk_guest360 button[aria-label='Close']", run: "click" },
        { content: "Back on the reservation", trigger: "body:not(:has(.o_tk_guest360)) button[name='action_tk_guest360']" },
        // the summary at the top of the reservation runs its buttons as the form does (call_button)
        { content: "Guest 360 from the summary", trigger: ".o_tk_rs .o_tk_rs_guest .o_tk_rs_link", run: "click" },
        { content: "It opens", trigger: ".o_tk_guest360 h3:contains('Zara Panelli')" },
        { content: "Close it again", trigger: ".o_tk_guest360 button[aria-label='Close']", run: "click" },
        { content: "Open the folio", trigger: "body:not(:has(.o_tk_guest360)) .o_tk_rs .o_tk_rs_money .o_tk_rs_link", run: "click" },
        { content: "The folio opens", trigger: ".o_breadcrumb:contains('RES/') .o_last_breadcrumb_item:not(:contains('RES/'))" },
    ],
});
