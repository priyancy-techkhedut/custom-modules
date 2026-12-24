/**
 * The night audit wizard as a checklist: a guest who should have left blocks the close (the stay opens from the
 * list); once the stay is checked out, the day closes with the sun button and the audit shows as a report.
 * Data comes from tests/test_ui.py (property "Night Cove", the first one; guests "Late Leaver" and "Sound Sleeper").
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_night_audit_blocked_tour", {
    url: "/odoo/action-tk_resort.tk_resort_night_audit_wizard_action",
    steps: () => [
        { content: "The day to close", trigger: '.modal .o_tk_na_head h2:contains("Close")' },
        {
            content: "The departure blocks the close",
            trigger: '.o_tk_na_blocked .o_tk_na_item.o_tk_na_block[data-key="departures"] .o_tk_na_stay:contains("Late Leaver")',
        },
        { content: "The guest in house is counted", trigger: '.o_tk_na_item[data-key="in_house"]:contains("1 unit in house")' },
        {
            content: "No close while it blocks",
            trigger: ".modal-footer:not(:has(.o_tk_na_close))",
        },
        { content: "Open the stay", trigger: '.o_tk_na_item[data-key="departures"] .o_tk_na_open', run: "click" },
        {
            content: "Its reservation opens in place of the wizard",
            trigger: 'body:not(:has(.modal .o_tk_na)) .o_form_view .o_field_widget[name="partner_id"]:contains("Late Leaver")',
        },
    ],
});

registry.category("web_tour.tours").add("tk_resort_night_audit_close_tour", {
    url: "/odoo/action-tk_resort.tk_resort_night_audit_wizard_action",
    steps: () => [
        { content: "Nothing blocks", trigger: '.modal .o_tk_na_ready .o_tk_na_status:contains("Ready to close")' },
        { content: "Every departure has left", trigger: '.o_tk_na_item.o_tk_na_done[data-key="departures"]' },
        { content: "Close the day", trigger: ".modal-footer .o_tk_na_close", run: "click" },
        { content: "Confirm", trigger: '.modal:contains("Close the business date now?") .modal-footer .btn-primary', run: "click" },
        { content: "The audit as a report", trigger: '.o_tk_na_report .o_tk_na_fig:contains("Nights posted")' },
        { content: "Run by hand", trigger: '.o_tk_na_report .o_tk_na_status:contains("Run by hand"):visible' },
    ],
});
