import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

// The redesigned back-office screens in a real browser: the nonconformity board's tiles are search filters,
// the risk register selects a risk from the matrix, readiness sorts the gaps first.
registry.category("web_tour.tours").add("tk_iso_redesign_tour", {
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open ISO Compliance",
            trigger: '.o_app[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_root"]',
            run: "click",
        },
        {
            content: "The dashboard shows the standard's readiness",
            trigger: ".o_tk_iso_dashboard .tkd-std .tkd-tri",
        },
        {
            content: "Open Operate",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_operate"]',
            run: "click",
        },
        {
            content: "Open Nonconformities",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_nonconformity"]',
            run: "click",
        },
        {
            content: "Switch to the board",
            trigger: ".o_switch_view.o_kanban",
            run: "click",
        },
        {
            content: "The card is on the board",
            trigger: ".o_tk_iso_nc_board .o_kanban_record:contains('Tour board weld')",
        },
        {
            content: "Tile: major and critical",
            trigger: ".o_tk_iso_board_strip .o_tki_tile[data-key='filter_critical']",
            run: "click",
        },
        {
            content: "The tile turned its filter on",
            trigger: ".o_searchview_facet:contains('Major and Critical')",
        },
        {
            content: "Open Plan",
            trigger: 'button[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_plan"]',
            run: "click",
        },
        {
            content: "Open Risks",
            trigger: 'a[data-menu-xmlid="tk_iso_compliance.menu_tk_iso_risk"]',
            run: "click",
        },
        {
            content: "Pick the risk on the matrix",
            trigger: ".o_tk_iso_register .o_tk_iso_risk_dot:not(.o_tk_iso_risk_dot_after)",
            run: "click",
        },
        {
            content: "Its card shows",
            trigger: ".o_tk_iso_risk_card:contains('Tour register risk')",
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
            content: "Gaps first",
            trigger: ".o_tk_iso_readiness_clauses .o_tk_iso_gaps_first",
            run: "click",
        },
        {
            content: "The clauses are sorted with the gaps first",
            trigger: ".o_tk_iso_readiness_clauses .o_tk_iso_gaps_first.active",
        },
    ],
});
