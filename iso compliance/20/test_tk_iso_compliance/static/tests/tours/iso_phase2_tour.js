import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

// "edit" clears a field with Control+A, which on macOS is Odoo's "Ask AI" shortcut once Odoo AI is installed:
// the focus leaves the field and the text is lost. Type over the field instead.
function typeOver(text, { enter = false } = {}) {
    return async function (helpers) {
        this.anchor.value = "";
        await helpers.fill(text);
        if (enter) {
            await helpers.press("Enter");
        }
    };
}

function signSteps(reason) {
    return [
        {
            content: "Give the reason",
            trigger: '.modal .o_field_widget[name="reason"] textarea',
            run: `edit ${reason}`,
        },
        {
            content: "Type the login",
            trigger: '.modal .o_field_widget[name="login"] input',
            run: "edit admin",
        },
        {
            content: "Type the password",
            trigger: '.modal .o_field_widget[name="password"] input',
            run: "edit admin",
        },
        {
            content: "Sign",
            trigger: '.modal button[name="action_sign"]',
            run: "click",
        },
    ];
}

// Phase 2 in a real browser: review and approve a document version with two signatures,
// open the competence matrix, register a measuring instrument.
registry.category("web_tour.tours").add("tk_iso_phase2_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            content: "Open Support",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_support"]',
            run: "click",
        },
        {
            content: "Open Versions in Progress",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_document_version"]',
            run: "click",
        },
        {
            content: "Open the version waiting for my review",
            trigger: ".o_list_view .o_data_row .o_data_cell:contains('Tour procedure')",
            run: "click",
        },
        {
            content: "Pass the review",
            trigger: 'button[name="action_review_ok"]',
            run: "click",
        },
        ...signSteps("Content checked"),
        {
            content: "The version is in approval and I may approve it",
            trigger: 'body:not(:has(.modal)) button[name="action_approve"]',
            run: "click",
        },
        ...signSteps("Approved for use"),
        {
            content: "Approved and effective at once: it can now be made obsolete",
            trigger: 'body:not(:has(.modal)) button[name="action_obsolete"]',
        },
        {
            content: "Open Support",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_support"]',
            run: "click",
        },
        {
            content: "Open the competence matrix",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_competence_matrix"]',
            run: "click",
        },
        {
            content: "The matrix loads (rows or the empty-state help)",
            trigger: ".o_list_view .o_list_table, .o_view_nocontent",
        },
        {
            content: "Open Support",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_support"]',
            run: "click",
        },
        {
            content: "Open measuring equipment",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_equipment"]',
            run: "click",
        },
        {
            content: "Register an instrument",
            trigger: ".o_control_panel_main_buttons .o_list_button_add",
            run: "click",
        },
        {
            content: "Equipment ID",
            trigger: '.o_field_widget[name="code"] input',
            run: "edit TOUR-01",
        },
        {
            content: "Description",
            trigger: '.o_field_widget[name="name"] input',
            run: "edit Tour caliper",
        },
        {
            content: "Tolerance",
            trigger: '.o_field_widget[name="tolerance"] input',
            run: typeOver("0.02"),
        },
        {
            content: "Save",
            trigger: ".o_form_button_save",
            run: "click",
        },
        {
            content: "Saved",
            trigger: ".o_form_saved",
        },
    ],
});
