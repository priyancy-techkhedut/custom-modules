import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

// Phase 1 screens load in a real browser: readiness, risks, the risk matrix heatmap,
// the standards library and the process "turtle" form.
registry.category("web_tour.tours").add("tk_iso_phase1_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            content: "Open Audits and Reviews",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_check"]',
            run: "click",
        },
        {
            content: "Open Readiness",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_readiness"]',
            run: "click",
        },
        {
            content: "Readiness loads by clause (or the empty-state help)",
            trigger: ".o_tk_iso_readiness_clauses, .o_view_nocontent",
        },
        {
            content: "Open Plan",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_plan"]',
            run: "click",
        },
        {
            content: "Open Processes",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_process"]',
            run: "click",
        },
        {
            content: "Create a process",
            trigger: ".o_control_panel_main_buttons .o_list_button_add, .o_control_panel_main_buttons .o-kanban-button-new",
            run: "click",
        },
        {
            content: "The turtle layout is shown",
            trigger: ".o_tk_iso_turtle .o_tk_iso_turtle_cell",
        },
        {
            content: "Name the process",
            trigger: '.o_field_widget[name="name"] input',
            run: "edit Final inspection",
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
        {
            content: "Open Configuration",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_config"]',
            run: "click",
        },
        {
            content: "Open the risk matrix",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_risk_matrix"]',
            run: "click",
        },
        {
            content: "Open the company's matrix",
            trigger: ".o_list_view .o_data_row .o_data_cell",
            run: "click",
        },
        {
            content: "The heatmap is drawn",
            trigger: ".o_tk_iso_heatmap td.o_tk_iso_heat_critical",
        },
        {
            content: "Open Configuration again",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_config"]',
            run: "click",
        },
        {
            content: "Open the standards library",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_standard"]',
            run: "click",
        },
        {
            content: "ISO 9001 is installed",
            trigger: ".o_list_view .o_data_row:contains('9001')",
        },
    ],
});
