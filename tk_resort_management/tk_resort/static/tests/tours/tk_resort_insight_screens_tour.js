/**
 * The resort map and the control room, from tests/test_insight_screens.py ("Map Isle": Omar in IV-9).
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_resort_map_tour", {
    steps: () => [
        { content: "The unit on the plan, in house", trigger: ".o_tk_map_shape.o_tk_map_occupied[data-unit='IV-9']" },
        { content: "Its pin and name", trigger: ".o_tk_map_marker.o_tk_map_occupied:contains('IV-9')" },
        { content: "Click it", trigger: ".o_tk_map_shape.o_tk_map_occupied polygon", run: "click" },
        { content: "The guest", trigger: ".o_tk_map_side:contains('Omar Islander')" },
        { content: "And what to do", trigger: ".o_tk_map_side button:contains('Guest 360')" },
        {
            content: "Switch to the other plan",
            trigger: ".o_tk_map_switch",
            run() {
                // the switcher once called Number() in its template, which Owl templates do not have
                const select = document.querySelector(".o_tk_map_switch");
                select.value = [...select.options].find((option) => option.textContent.includes("Isle North")).value;
                select.dispatchEvent(new Event("change", { bubbles: true }));
            },
        },
        { content: "Its unit is drawn", trigger: ".o_tk_map_shape[data-unit='IV-10']" },
    ],
});

/**
 * The Control Room (test_map_and_control_room: "Map Isle", Omar in house; a made-up "Tour desk" branch with
 * rooms ready at 50% and one row needing attention, Omar's stay): the Overview, the theme, a branch opened from
 * the health card, a row opened.
 */
registry.category("web_tour.tours").add("tk_resort_control_room_tour", {
    steps: () => [
        { content: "The resort right now", trigger: ".o_tk_cr .cr-photo-card h2:contains('Map Isle')" },
        { content: "The four tiles", trigger: ".o_tk_cr .cr-tiles-2x2 .cr-ptile:contains('Occupancy tonight')" },
        { content: "Omar's two guests in house", trigger: ".o_tk_cr .cr-stat:contains('guests in house') b:contains('2')" },
        // the theme: dark, then the Ocean colours, then back to Auto and Lagoon
        { content: "Open the theme menu", trigger: ".o_tk_cr .cr-theme-btn", run: "click" },
        { content: "Dark", trigger: ".o_tk_cr .cr-mode-seg [data-mode='dark']", run: "click" },
        { content: "The console is dark", trigger: ".o_tk_cr[data-mode='dark'][data-choice='dark']" },
        { content: "Ocean", trigger: ".o_tk_cr .cr-swatches [data-palette='ocean']", run: "click" },
        { content: "In Ocean colours", trigger: ".o_tk_cr[data-palette='ocean']" },
        { content: "Auto again", trigger: ".o_tk_cr .cr-mode-seg [data-mode='auto']", run: "click" },
        { content: "Lagoon again", trigger: ".o_tk_cr .cr-swatches [data-palette='lagoon']", run: "click" },
        { content: "Close the theme menu", trigger: ".o_tk_cr[data-choice='auto'][data-palette='lagoon'] .cr-theme-btn", run: "click" },
        // the health card leads into the branch to look at
        { content: "The health score", trigger: ".o_tk_cr .cr-health-card .cr-score b:contains('20')" },
        { content: "The menu marks the branch", trigger: ".o_tk_cr .cr-nav[data-branch='tour_desk'] .cr-badge-bad" },
        { content: "Open it from the health card", trigger: ".o_tk_cr .cr-health-card .cr-mini-row[data-branch='tour_desk']", run: "click" },
        { content: "The branch is open", trigger: ".o_tk_cr[data-branch='tour_desk'] .cr-title h1:contains('Tour desk')" },
        { content: "Its screen is not installed: said calmly", trigger: ".o_tk_cr .cr-view .cr-empty" },
        { content: "Back to the Overview", trigger: ".o_tk_cr .cr-nav[data-branch='overview']", run: "click" },
        // "i": how a figure is made
        { content: "How occupancy is made", trigger: ".o_tk_cr .cr-ptile:contains('Occupancy tonight') .cr-ibtn", run: "click" },
        { content: "Its formula and source, in plain words", trigger: ".o_tk_cr .cr-pop:contains('units sold tonight'):contains('Reserved nights')" },
        { content: "Close it", trigger: ".o_tk_cr .cr-pop-x", run: "click" },
        // the row needing attention opens the stay
        { content: "Act now", trigger: ".o_tk_cr .cr-qcard .cr-q-row.cr-q-bad:contains('Omar Islander not ready')" },
        { content: "Open the stay", trigger: ".o_tk_cr .cr-qcard .cr-q-row.cr-q-bad .cr-go", run: "click" },
        { content: "The stay's form", trigger: ".o_form_view .o_field_widget[name='partner_id']:contains('Omar Islander')" },
        { content: "Back to the Control Room", trigger: ".o_breadcrumb a:contains('Control Room')", run: "click" },
        { content: "The Overview again", trigger: ".o_tk_cr[data-branch='overview'] .cr-photo-card" },
        // a KPI opens the records behind it: occupancy tonight, Omar's stay (one stay: its form)
        { content: "Click occupancy tonight", trigger: ".o_tk_cr .cr-ptile:contains('Occupancy tonight') .cr-hit", run: "click" },
        { content: "The stay sold tonight", trigger: ".o_form_view .o_field_widget[name='partner_id']:contains('Omar Islander')" },
        { content: "Back again", trigger: ".o_breadcrumb a:contains('Control Room')", run: "click" },
        { content: "The Overview, once more", trigger: ".o_tk_cr[data-branch='overview'] .cr-photo-card" },
    ],
});
