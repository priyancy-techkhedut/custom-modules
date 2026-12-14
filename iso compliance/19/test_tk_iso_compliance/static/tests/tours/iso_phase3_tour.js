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

// Phase 3 in a real browser: the 5 Whys and fishbone widgets of a root cause analysis,
// then the nonconformity that uses it.
registry.category("web_tour.tours").add("tk_iso_phase3_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            content: "Open Operate",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_operate"]',
            run: "click",
        },
        {
            content: "Open Root Cause Analyses",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_rca"]',
            run: "click",
        },
        {
            content: "Open the analysis of the tour nonconformity",
            trigger: ".o_list_view .o_data_row .o_data_cell:contains('Tour weld cracks')",
            run: "click",
        },
        {
            content: "First answer",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_why_input",
            run: typeOver("The plate was cold"),
        },
        {
            content: "Ask why again",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_why_add",
            run: "click",
        },
        {
            content: "The first answer is in the chain",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_cause:contains('The plate was cold')",
        },
        {
            content: "Second answer",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_why_input",
            run: typeOver("No preheat step"),
        },
        {
            content: "Ask why again",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_why_add",
            run: "click",
        },
        {
            content: "Select the second answer",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_cause:contains('No preheat step')",
            run: "click",
        },
        {
            content: "Its category is the method",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_rca_editor select",
            run: "select method",
        },
        {
            content: "Verified",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_rca_editor_verified",
            run: "click",
        },
        {
            content: "It is the root cause",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_rca_editor_root",
            run: "click",
        },
        {
            content: "The root cause carries the star",
            trigger: ".o_tk_iso_five_whys .o_tk_iso_cause_root:contains('No preheat step')",
        },
        {
            content: "Open the fishbone",
            trigger: ".o_notebook .nav-link:contains('Fishbone')",
            run: "click",
        },
        {
            content: "A cause on the Machine bone",
            trigger: ".o_tk_iso_bone[data-category='machine'] .o_tk_iso_bone_input",
            run: typeOver("Worn feeder rolls"),
        },
        {
            content: "Add it",
            trigger: ".o_tk_iso_bone[data-category='machine'] .o_tk_iso_bone_add",
            run: "click",
        },
        {
            content: "A cause on the Method bone, added with Enter",
            trigger: ".o_tk_iso_bone[data-category='method'] .o_tk_iso_bone_input",
            run: typeOver("No preheat step", { enter: true }),
        },
        {
            content: "Select it",
            trigger: ".o_tk_iso_bone[data-category='method'] .o_tk_iso_cause:contains('No preheat step')",
            run: "click",
        },
        {
            content: "Verified",
            trigger: ".o_tk_iso_fishbone .o_tk_iso_rca_editor_verified",
            run: "click",
        },
        {
            content: "Root cause",
            trigger: ".o_tk_iso_fishbone .o_tk_iso_rca_editor_root",
            run: "click",
        },
        {
            content: "The fishbone shows the root cause",
            trigger: ".o_tk_iso_bone[data-category='method'] .o_tk_iso_cause_root",
        },
        {
            content: "State the root cause",
            trigger: ".o_field_widget[name='conclusion'] textarea",
            run: "edit The instruction has no preheat step for thick plates.",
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
