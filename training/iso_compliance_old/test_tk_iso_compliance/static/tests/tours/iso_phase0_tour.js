import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

// Phase 0 screens load in a real browser: the app, the audit trail and the integrity settings.
registry.category("web_tour.tours").add("tk_iso_phase0_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            content: "Open Reporting",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_reporting"]',
            run: "click",
        },
        {
            content: "Open the audit trail",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_audit_log"]',
            run: "click",
        },
        {
            content: "Trail entries are listed (install wrote the settings events)",
            trigger: ".o_list_view .o_data_row",
        },
        {
            content: "Open Configuration",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_config"]',
            run: "click",
        },
        {
            content: "Open Settings",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_config_settings"]',
            run: "click",
        },
        {
            content: "The ISO settings are shown",
            trigger: '.app_settings_block[data-key="tk_iso_compliance"]:contains("Integrity Check")',
        },
        {
            content: "Verify the trail now",
            trigger: 'button[name="action_tk_iso_verify_now"]',
            run: "click",
        },
        {
            content: "The check passes",
            trigger: '.o_notification:contains("Audit trail verified")',
        },
    ],
});
