/**
 * The folio form: the summary (payer, stay, money), a charge posted from the header, two postings corrected at once
 * (Correct, then Odoo's own picker), the corrected posting marked, Take Payment prefilled, the stay one click away.
 * Data comes from tests/test_folio_form.py ("Tara Folio", a Spa Voucher and a Late Snack posted).
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_folio_tour", {
    steps: () => [
        { content: "The payer", trigger: ".o_tk_fs .o_tk_fs_payer b:contains('Tara Folio')" },
        { content: "The money", trigger: ".o_tk_fs .o_tk_fs_balance .o_tk_fs_due" },
        { content: "Postings of the day under one line", trigger: ".o_tk_postings .o_tk_day_row .o_tk_day_count:contains('2 postings')" },
        { content: "Each kind as a pill", trigger: ".o_tk_postings .o_data_row .o_tk_source_extra" },
        // a charge from the header (the sun button)
        { content: "Post a Charge", trigger: ".o_statusbar_buttons button.o_tk_sun[name='action_post_charge']", run: "click" },
        { content: "Pick the product", trigger: ".modal .o_field_widget[name='product_id'] input", run: "edit Late Snack" },
        { content: "From the list", trigger: ".o-autocomplete--dropdown-item:contains('Late Snack')", run: "click" },
        { content: "Post it", trigger: ".modal footer button[name='action_confirm']", run: "click" },
        { content: "The summary follows", trigger: "body:not(:has(.modal)) .o_tk_fs .o_tk_fs_note:contains('3 postings')" },
        // two postings corrected at once
        { content: "Correct", trigger: ".o_statusbar_buttons button[name='action_tk_correct_postings']", run: "click" },
        { content: "Add postings", trigger: ".modal .o_field_widget[name='line_ids'] .o_field_x2many_list_row_add a", run: "click" },
        { content: "Odoo's picker: tick the Spa Voucher", trigger: ".modal:last .o_data_row:contains('Spa Voucher') .o_list_record_selector input", run: "click" },
        { content: "And a Late Snack", trigger: ".modal:last .o_data_row:contains('Late Snack') .o_list_record_selector input", run: "click" },
        { content: "Select them", trigger: ".modal:last .o_select_button", run: "click" },
        { content: "Both are listed", trigger: ".modal .o_field_widget[name='line_ids'] .o_data_row:contains('Late Snack')" },
        { content: "Correct them", trigger: ".modal footer button[name='action_confirm']", run: "click" },
        { content: "The corrected posting is marked", trigger: "body:not(:has(.modal)) .o_tk_postings .o_tk_posting_corrected .o_tk_source_corrected" },
        { content: "Its correction too", trigger: ".o_tk_postings .o_tk_posting_correction .o_tk_source_adjustment" },
        { content: "No second correction from the row", trigger: ".o_tk_postings .o_tk_posting_corrected:not(:has(button[name='action_correct']))" },
        { content: "The summary counts them", trigger: ".o_tk_fs .o_tk_fs_note:contains('2 corrections')" },
        // the payment dialog, prefilled
        { content: "Take Payment", trigger: ".o_statusbar_buttons button[name='action_take_payment']", run: "click" },
        { content: "The balance is prefilled", trigger: ".modal .o_field_widget[name='amount'] input:value(10.00)" },
        { content: "Close it", trigger: ".modal footer button.btn-secondary", run: "click" },
        // the stay, one click away
        { content: "Open the stay", trigger: "body:not(:has(.modal)) .o_tk_fs .o_tk_fs_stay", run: "click" },
        { content: "The reservation opens", trigger: ".o_tk_res_form .o_tk_rs" },
    ],
});
