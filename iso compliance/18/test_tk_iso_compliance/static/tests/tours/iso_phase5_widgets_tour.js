import { registry } from "@web/core/registry";

// Phase 5 widgets on the risk form: score the risk on the heatmap (before and after treatment), then link a
// clause through the clause tree picker.
const cell = (field, likelihood, impact) =>
    `.o_field_widget[name="${field}"] .o_tk_iso_matrix_cell[data-likelihood="${likelihood}"][data-impact="${impact}"]`;

registry.category("web_tour.tours").add("tk_iso_phase5_widgets_tour", {
    steps: () => [
        {
            content: "Score before controls: likelihood 4, impact 3",
            trigger: cell("inherent_score", 4, 3),
            run: "click",
        },
        {
            content: "The cell is chosen and the score follows",
            trigger: `${cell("inherent_score", 4, 3)}.o_tk_iso_matrix_selected`,
        },
        {
            content: "Score after treatment: likelihood 2, impact 2",
            trigger: cell("residual_score", 2, 2),
            run: "click",
        },
        {
            content: "The residual cell is chosen",
            trigger: `${cell("residual_score", 2, 2)}.o_tk_iso_matrix_selected`,
        },
        {
            content: "Open the Clauses tab",
            trigger: '.o_notebook .nav-link[name="clauses"]',
            run: "click",
        },
        {
            content: "Open the clause picker",
            trigger: ".o_tk_iso_clause_add",
            run: "click",
        },
        {
            content: "Search for 6.1.2",
            trigger: ".o_tk_iso_clause_search",
            run: "edit 6.1.2",
        },
        {
            content: "Link it",
            trigger: ".o_tk_iso_clause_picker .form-check:contains('6.1.2') input",
            run: "click",
        },
        {
            content: "The linked clause is listed",
            trigger: ".o_tk_iso_clause_row:contains('6.1.2')",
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
