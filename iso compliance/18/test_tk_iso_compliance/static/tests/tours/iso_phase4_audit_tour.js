import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

// Phase 4 in a real browser: run an audit on the touch runner, report it and raise the NCR of its finding.
registry.category("web_tour.tours").add("tk_iso_phase4_audit_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            content: "Open Check",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_check"]',
            run: "click",
        },
        {
            content: "Open Audits",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_audit"]',
            run: "click",
        },
        {
            content: "Open the tour audit",
            trigger: ".o_data_row .o_data_cell:contains('Tour audit')",
            run: "click",
        },
        {
            content: "Run the audit",
            trigger: '.o_form_view button[name="action_run"]',
            run: "click",
        },
        {
            content: "The runner shows the open questions as cards",
            trigger: ".o_kanban_record:contains('Are the welders qualified')",
        },
        {
            content: "The welders are qualified",
            trigger: ".o_kanban_record:contains('Are the welders qualified') button[name='action_compliant']",
            run: "click",
        },
        {
            content: "The scored question leaves the open list",
            trigger: ".o_kanban_view:not(:has(.o_kanban_record:contains('Are the welders qualified')))",
        },
        {
            content: "Preheat is not recorded: a nonconformity",
            trigger: ".o_kanban_record:contains('Is preheat recorded') button[name='action_nc']",
            run: "click",
        },
        {
            content: "Nothing is left to score",
            trigger: ".o_kanban_view:not(:has(.o_kanban_record:contains('Is preheat recorded')))",
        },
        {
            content: "Back to the audit",
            trigger: ".o_breadcrumb .breadcrumb-item a:contains('Tour audit')",
            run: "click",
        },
        {
            content: "Report the audit",
            trigger: '.o_form_view button[name="action_report"]',
            run: "click",
        },
        {
            content: "The audit is in reporting",
            trigger: '.o_statusbar_status .o_arrow_button_current:contains("Reporting")',
        },
        {
            content: "Open the findings",
            trigger: '.o_notebook .nav-link:contains("Findings")',
            run: "click",
        },
        {
            content: "Raise the NCR of the nonconformity finding",
            trigger: '.o_field_widget[name="finding_ids"] button[name="action_raise_ncr"]',
            run: "click",
        },
        {
            content: "The nonconformity opens, raised from the audit",
            trigger: ".o_breadcrumb .active:contains('Audit AUD')",
        },
    ],
});
