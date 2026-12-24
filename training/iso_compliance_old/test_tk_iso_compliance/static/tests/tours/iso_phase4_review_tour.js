import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

// Phase 4 in a real browser: the dashboard (period switch, a figure opening its records), then a management
// review whose last input is discussed and whose meeting is marked held.
registry.category("web_tour.tours").add("tk_iso_phase4_review_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            // the app opens on the dashboard: mark it, so the steps below wait for the one the menu opens
            content: "The app opens on the dashboard",
            trigger: ".o_tk_iso_dashboard .o_tk_iso_kpis",
            run() {
                document.querySelector(".o_tk_iso_dashboard").dataset.tourOpenedByApp = "1";
            },
        },
        {
            content: "Open Overview",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_overview"]',
            run: "click",
        },
        {
            content: "Open the dashboard",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_dashboard"]',
            run: "click",
        },
        {
            content: "The KPIs are listed",
            trigger: ".o_tk_iso_dashboard:not([data-tour-opened-by-app]) .o_tk_iso_kpis td:contains('Nonconformities raised')",
        },
        {
            content: "Look at the quarter",
            trigger: ".o_tk_iso_dashboard .o_tk_iso_period:contains('Quarter')",
            run: "click",
        },
        {
            content: "The period is a quarter",
            trigger: ".o_tk_iso_dashboard h2 small:contains('-Q')",
        },
        {
            content: "Open the open nonconformities",
            trigger: ".o_tk_iso_dashboard .o_tk_iso_figure:contains('open'):first",
            run: "click",
        },
        {
            content: "The nonconformities behind the number are listed",
            trigger: ".o_list_view .o_data_row:contains('Tour dashboard weld')",
        },
        {
            content: "Open Check",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_check"]',
            run: "click",
        },
        {
            content: "Open Management Reviews",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_management_review"]',
            run: "click",
        },
        {
            content: "Open the tour review",
            trigger: ".o_data_row .o_data_cell:contains('Tour review')",
            run: "click",
        },
        {
            content: "Open the culture input, not discussed yet",
            trigger: ".o_field_widget[name='input_ids'] .o_data_row:contains('Quality culture') .o_data_cell[name='discussion']",
            run: "click",
        },
        {
            content: "Write what was said",
            trigger: ".o_field_widget[name='input_ids'] .o_selected_row .o_field_widget[name='discussion'] textarea",
            run: "edit Two speak-up reports, both answered within a week.",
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
            content: "The meeting was held",
            trigger: '.o_form_view button[name="action_held"]',
            run: "click",
        },
        {
            content: "The review is held",
            trigger: '.o_statusbar_status .o_arrow_button_current:contains("Held")',
        },
    ],
});
