import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";

/** Open the Gantt from the project form. `direction`: "ltr" or "rtl" (developer switch in localStorage). */
function openGantt(direction) {
    return [
        {
            content: "Choose the reading direction",
            trigger: "button[name=action_tk_open_gantt]",
            run() {
                if (direction === "rtl") {
                    localStorage.setItem("tk_gantt_neo.direction", "rtl");
                } else {
                    localStorage.removeItem("tk_gantt_neo.direction");
                }
            },
        },
        {
            content: "Open the Gantt",
            trigger: "button[name=action_tk_open_gantt]",
            run: "click",
        },
        {
            content: "The schedule is loaded: grid rows and the chart canvas",
            trigger: `.o_gantt_neo[data-status=ready][dir=${direction}] .o_gantt_neo_row:contains(Tour Dig)`,
        },
        {
            content: "The chart canvas is there",
            trigger: ".o_gantt_neo_scroller canvas[aria-label='Gantt chart']",
        },
    ];
}

/** Every zoom preset renders (Phase 3 exit criteria). */
function allZoomLevels() {
    return ["hour", "day", "week", "month", "quarter", "year"].flatMap((zoom) => [
        {
            content: `Zoom: ${zoom}`,
            trigger: `.o_gantt_neo_zoom[data-zoom=${zoom}]`,
            run: "click",
        },
        {
            content: `Zoomed to ${zoom}`,
            trigger: `.o_gantt_neo[data-zoom=${zoom}] .o_gantt_neo_zoom[data-zoom=${zoom}].active`,
        },
    ]);
}

registry.category("web_tour.tours").add("tk_gantt_neo_tour", {
    steps: () => [
        ...openGantt("ltr"),
        {
            content: "Four rows: the phase, its two tasks, the milestone",
            trigger: ".o_gantt_neo[data-rows='4']",
        },
        ...allZoomLevels(),
        {
            content: "Fit the whole project",
            trigger: ".o_gantt_neo_fit",
            run: "click",
        },
        {
            content: "Hide the critical path",
            trigger: "[data-toggle=critical]",
            run: "click",
        },
        {
            content: "Critical path hidden",
            trigger: ".o_gantt_neo[data-critical='0']",
        },
        {
            content: "Show it again",
            trigger: "[data-toggle=critical]",
            run: "click",
        },
        {
            content: "Select the milestone in the grid",
            trigger: ".o_gantt_neo_row:contains(Tour Handover)",
            run: "click",
        },
        {
            content: "It is selected",
            trigger: ".o_gantt_neo_row.o_selected:contains(Tour Handover)",
        },
        {
            content: "Switch to the dark theme",
            trigger: ".o_gantt_neo_theme",
            run: "selectByLabel Dark",
        },
        {
            content: "Dark theme applied",
            trigger: ".o_gantt_neo[data-theme=dark]",
        },
        {
            content: "Collapse the phase",
            trigger: ".o_gantt_neo_row:contains(Tour Phase) .o_gantt_neo_expander",
            run: "click",
        },
        {
            content: "Its tasks are hidden",
            trigger: ".o_gantt_neo[data-rows='2']",
        },
        {
            content: "Back to the project",
            trigger: ".o_breadcrumb .breadcrumb-item.o_back_button",
            run: "click",
        },
        {
            content: "Open the Gantt again",
            trigger: "button[name=action_tk_open_gantt]",
            run: "click",
        },
        {
            content: "The saved view came back: phase still collapsed, dark theme",
            trigger: ".o_gantt_neo[data-status=ready][data-rows='2'][data-theme=dark]",
        },
    ],
});

registry.category("web_tour.tours").add("tk_gantt_neo_tour_rtl", {
    steps: () => [
        ...openGantt("rtl"),
        ...allZoomLevels(),
        {
            content: "Fit the whole project",
            trigger: ".o_gantt_neo_fit",
            run: "click",
        },
        {
            content: "Select a task",
            trigger: ".o_gantt_neo_row:contains(Tour Pour)",
            run: "click",
        },
        {
            content: "Selected, right to left",
            trigger: ".o_gantt_neo[dir=rtl] .o_gantt_neo_row.o_selected:contains(Tour Pour)",
            run() {
                localStorage.removeItem("tk_gantt_neo.direction");
            },
        },
    ],
});

// ---------------------------------------------------------------------------
// Phase 4: edits round-trip (keyboard, drag, link, inspector, inbox, conflict)
// ---------------------------------------------------------------------------

const row = (name) => `.o_gantt_neo_row:contains(${name})`;

/** The n-th answer from the server is in, nothing is waiting. */
function saved(writes, content = "Saved") {
    return {
        content: `${content} (${writes})`,
        trigger: `.o_gantt_neo[data-pending='0'][data-reloading='0'][data-writes='${writes}']`,
    };
}

function press(keys, content) {
    return { content, trigger: ".o_gantt_neo_scroller", run: `press ${keys}` };
}

/** Drag a DOM handle of the selected bar to a point of the chart (px from the stage's top-left). */
function dragHandle(handle, where, content) {
    return {
        content,
        trigger: `.o_gantt_neo_handle_${handle}:not([hidden])`,
        async run(helpers) {
            const stage = document.querySelector(".o_gantt_neo_stage").getBoundingClientRect();
            const from = this.anchor.getBoundingClientRect();
            const { left, top } = where({ stage, from });
            await helpers.drag_and_drop(".o_gantt_neo_stage", { position: { left, top }, relative: true });
        },
    };
}

/** Another tab (or person) changes a task behind the screen's back. */
function changeElsewhere(name, values) {
    return {
        content: `Someone else changes ${name}`,
        trigger: row(name),
        async run() {
            const id = Number(this.anchor.dataset.id);
            await rpc("/web/dataset/call_kw/project.task/write", {
                model: "project.task", method: "write", args: [[id], values], kwargs: {},
            });
        },
    };
}

registry.category("web_tour.tours").add("tk_gantt_neo_edit_tour", {
    steps: () => [
        ...openGantt("ltr"),
        { content: "Select Dig", trigger: row("Tour Dig"), run: "click" },
        { content: "Dig is selected, its handles are shown", trigger: ".o_gantt_neo_handle_end:not([hidden])" },
        press("ArrowRight", "Move Dig one working day later with the keyboard"),
        { content: "Saved, and the browser guessed the scheduler's answer", trigger: ".o_gantt_neo[data-pending='0'][data-writes='1'][data-exact='1']" },
        press("ctrl+z", "Undo"),
        { ...saved(2, "Undone"), trigger: ".o_gantt_neo[data-pending='0'][data-writes='2'][data-exact='2']" },
        press("ctrl+shift+z", "Redo"),
        saved(3, "Done again"),
        press("shift+ArrowRight", "One working day longer"),
        saved(4),
        dragHandle("end", ({ stage, from }) => ({ left: from.left - stage.left + 70, top: from.top - stage.top + 6 }),
                   "Drag the finish of Dig later"),
        saved(5, "Resized"),
        // keyboard-only link (Phase 4 exit): L, arrows, Enter
        press("l", "Link mode from Dig"),
        { content: "Link mode is on", trigger: ".o_gantt_neo[data-link-mode='1'] .o_gantt_neo_link_banner" },
        press("ArrowDown", "Choose the next task"),
        press("Enter", "Link Dig to it"),
        saved(6, "Linked"),
        { content: "Open the task details", trigger: "[data-panel=inspector]", run: "click" },
        { content: "Select Dig", trigger: row("Tour Dig"), run: "click" },
        { content: "Dig now links to the milestone", trigger: ".o_gantt_neo_inspector .o_gantt_neo_link_row:contains(Tour Handover)" },
        { content: "Select Pour", trigger: row("Tour Pour"), run: "click" },
        { content: "Pour in the details", trigger: ".o_gantt_neo_inspector_name:value(Tour Pour)" },
        {
            content: "Pour takes 4 days",
            trigger: ".o_gantt_neo_inspector_duration",
            async run(helpers) {
                await helpers.edit("4");
                this.anchor.dispatchEvent(new Event("change", { bubbles: true }));  // as leaving the field does
            },
        },
        saved(7, "Duration saved"),
        // the unscheduled inbox
        { content: "Open the unscheduled tasks", trigger: "[data-panel=inbox]", run: "click" },
        { content: "Schedule the permit today", trigger: ".o_gantt_neo_inbox_item:contains(Tour Permit) .o_gantt_neo_inbox_schedule", run: "click" },
        saved(8, "Scheduled"),
        { content: "The inbox is empty", trigger: ".o_gantt_neo_inbox:contains(Every task has dates)" },
        // everything round-trips: reload and look again
        { content: "Reload", trigger: ".o_gantt_neo_toolbar button[aria-label=Reload]", run: "click" },
        { content: "Select Pour", trigger: row("Tour Pour"), run: "click" },
        { content: "Still 4 days after a reload", trigger: ".o_gantt_neo_inspector_duration:value(4)" },
        { content: "The permit has dates now", trigger: `${row("Tour Permit")}:not(.o_unscheduled)` },
        // plan 6.6: someone else changed Pour; my move is not saved until I choose
        changeElsewhere("Tour Pour", { tk_duration: 5 }),
        press("ArrowRight", "Move Pour"),
        // (the name is the admin's: "Mitchell Admin" with demo data, "Administrator" without; test_write checks names)
        { content: "The conflict bar says who changed how many tasks", trigger: ".o_gantt_neo_conflict_text:contains(changed 1 of these tasks)" },
        { content: "Keep mine", trigger: ".o_gantt_neo_conflict_keep", run: "click" },
        { content: "Mine is saved (and the plan caught up with the other change)", trigger: ".o_gantt_neo[data-pending='0'][data-reloading='0'][data-writes='9']:not(:has(.o_gantt_neo_conflict))" },
        changeElsewhere("Tour Pour", { tk_duration: 6 }),
        press("ArrowRight", "Move Pour again"),
        { content: "Conflict again", trigger: ".o_gantt_neo_conflict" },
        { content: "This time, take theirs", trigger: ".o_gantt_neo_conflict_reload", run: "click" },
        { content: "Their duration is shown", trigger: ".o_gantt_neo[data-status=ready][data-pending='0'][data-reloading='0']:not(:has(.o_gantt_neo_conflict)) .o_gantt_neo_inspector_duration:value(6)" },
        // draw a link with the pointer, then remove it from the details
        { content: "Select Pour", trigger: row("Tour Pour"), run: "click" },
        dragHandle("link", ({ stage }) => {
            const target = [...document.querySelectorAll(".o_gantt_neo_row")]
                .find((element) => element.textContent.includes("Tour Permit")).getBoundingClientRect();
            return { left: stage.width * 0.5, top: target.top + target.height / 2 - stage.top };
        }, "Drag from Pour's link handle to the permit"),
        saved(10, "Linked with the pointer"),
        { content: "Pour -> Permit in the details", trigger: ".o_gantt_neo_inspector .o_gantt_neo_link_row:contains(Tour Permit)" },
        { content: "Remove that link", trigger: ".o_gantt_neo_inspector .o_gantt_neo_link_row:contains(Tour Permit) .o_gantt_neo_unlink", run: "click" },
        saved(11, "Link removed"),
        { content: "Gone", trigger: ".o_gantt_neo_inspector:not(:has(.o_gantt_neo_link_row:contains(Tour Permit)))" },
        // several tasks at once: Ctrl + click, then one move for both (one call, one undo step)
        { content: "Select Dig", trigger: row("Tour Dig"), run: "click" },
        {
            content: "Ctrl + click Permit: added to the selection",
            trigger: row("Tour Permit"),
            run() {
                this.anchor.dispatchEvent(new MouseEvent("click", { bubbles: true, ctrlKey: true }));
            },
        },
        { content: "Two tasks selected", trigger: ".o_gantt_neo_row.o_selected:contains(Tour Dig) ~ .o_gantt_neo_row.o_selected:contains(Tour Permit)" },
        press("ArrowRight", "Move both"),
        saved(12, "Both moved"),
        press("ctrl+z", "Undo both"),
        saved(13, "Both back"),
        { content: "Close the details", trigger: "[data-panel=inspector]", run: "click" },
        { content: "Close the inbox", trigger: "[data-panel=inbox]", run: "click" },
        { content: "Panels closed", trigger: ".o_gantt_neo_body:not(.o_with_side)" },
    ],
});

registry.category("web_tour.tours").add("tk_gantt_neo_edit_tour_rtl", {
    steps: () => [
        ...openGantt("rtl"),
        { content: "Select Dig", trigger: row("Tour Dig"), run: "click" },
        press("ArrowLeft", "Right to left: the left arrow is later"),
        { content: "Saved, guessed right", trigger: ".o_gantt_neo[dir=rtl][data-pending='0'][data-writes='1'][data-exact='1']" },
        press("ctrl+z", "Undo"),
        {
            ...saved(2, "Undone"),
            run() {
                localStorage.removeItem("tk_gantt_neo.direction");
            },
        },
    ],
});

// ---------------------------------------------------------------------------
// Phase 5: workload, staffing from the details panel, levelling from the Gantt
// ---------------------------------------------------------------------------

registry.category("web_tour.tours").add("tk_gantt_neo_workload_tour", {
    steps: () => [
        ...openGantt("ltr"),
        { content: "Show the workload", trigger: "[data-toggle=workload]", run: "click" },
        { content: "One row per person or machine", trigger: ".o_gantt_neo_workload_row" },
        {
            content: "Hover the heatmap: hours and tasks",
            trigger: ".o_gantt_neo_workload_stage",
            run() {
                const rect = this.anchor.getBoundingClientRect();
                this.anchor.dispatchEvent(new PointerEvent("pointermove", {
                    bubbles: true, clientX: rect.left + rect.width / 2, clientY: rect.top + 14,
                }));
            },
        },
        { content: "The tooltip says what is available and planned", trigger: ".o_gantt_neo_workload .o_gantt_neo_tooltip:contains(Available):contains(Planned)" },
        { content: "Pick the person: their tasks are outlined", trigger: ".o_gantt_neo_workload_row", run: "click" },
        { content: "Picked", trigger: ".o_gantt_neo_workload_row.o_selected" },
        // staffing from the details panel
        { content: "Open the task details", trigger: "[data-panel=inspector]", run: "click" },
        { content: "Select Pour", trigger: row("Tour Pour"), run: "click" },
        { content: "Nobody on Pour yet", trigger: ".o_gantt_neo_inspector_name:value(Tour Pour)" },
        {
            content: "Add someone",
            trigger: ".o_gantt_neo_assign",
            run() {
                this.anchor.value = this.anchor.options[1].value;
                this.anchor.dispatchEvent(new Event("change", { bubbles: true }));
            },
        },
        saved(1, "Assigned"),
        { content: "On the task", trigger: ".o_gantt_neo_inspector .o_gantt_neo_assignment_row" },
        {
            content: "Half time",
            trigger: ".o_gantt_neo_assignment_row .o_gantt_neo_units",
            async run(helpers) {
                await helpers.edit("50");
                this.anchor.dispatchEvent(new Event("change", { bubbles: true }));
            },
        },
        saved(2, "Units saved"),
        { content: "Effort driven", trigger: ".o_gantt_neo_effort", run: "click" },
        saved(3, "Effort driven saved"),
        { content: "Remove them again", trigger: ".o_gantt_neo_assignment_row .o_gantt_neo_unassign", run: "click" },
        saved(4, "Unassigned"),
        { content: "Nobody left on Pour", trigger: ".o_gantt_neo_inspector:not(:has(.o_gantt_neo_assignment_row))" },
        { content: "Undo: back on the task", trigger: ".o_gantt_neo_undo", run: "click" },
        saved(5, "Assigned again"),
        { content: "Back", trigger: ".o_gantt_neo_inspector .o_gantt_neo_assignment_row" },
        // levelling: preview from the Gantt
        { content: "Level", trigger: ".o_gantt_neo_level", run: "click" },
        { content: "The preview opens", trigger: ".modal .o_form_view:contains(Only Within Float)" },
        { content: "Apply", trigger: ".modal button[name=action_apply]", run: "click" },
        { content: "Back on the plan", trigger: ".o_gantt_neo[data-status=ready]:not(:has(.modal))" },
        // the Reschedule button of the Gantt opens its preview the same way
        { content: "Reschedule", trigger: ".o_gantt_neo_reschedule", run: "click" },
        { content: "Its preview opens", trigger: ".modal .o_form_view:contains(Status Date)" },
        { content: "Discard", trigger: ".modal button.btn-secondary:contains(Discard)", run: "click" },
        { content: "Closed", trigger: "body:not(:has(.modal))" },
        { content: "Close the details", trigger: "[data-panel=inspector]", run: "click" },
        { content: "Hide the workload", trigger: "[data-toggle=workload]", run: "click" },
        { content: "Hidden", trigger: ".o_gantt_neo_body:not(.o_with_workload)" },
    ],
});

// ---------------------------------------------------------------------------
// Phase 6: summary, driving path, exports, baselines, history
// ---------------------------------------------------------------------------

function exportAs(kind, item) {
    return [
        { content: `Export menu (${kind})`, trigger: ".o_gantt_neo_export:not([disabled])", run: "click" },
        { content: `Export as ${kind}`, trigger: `.o_gantt_neo_export_menu ${item}`, run: "click" },
        { content: `${kind} made`, trigger: `.o_gantt_neo[data-exported=${kind}][data-exporting='0']` },
    ];
}

registry.category("web_tour.tours").add("tk_gantt_neo_report_tour", {
    steps: () => [
        ...openGantt("ltr"),
        { content: "Open the summary", trigger: "[data-panel=summary]", run: "click" },
        { content: "The KPIs are there", trigger: ".o_gantt_neo_summary[data-loaded='1'] .o_kpi_progress:contains(Planned)" },
        { content: "No baseline yet", trigger: ".o_kpi_finish:contains(No active baseline)" },
        // a baseline from the Gantt
        { content: "Export menu", trigger: ".o_gantt_neo_export:not([disabled])", run: "click" },
        { content: "Capture a baseline", trigger: ".o_gantt_neo_export_menu .o_gantt_neo_capture", run: "click" },
        { content: "Name it", trigger: ".modal div[name=name] input", run: "edit Tour Signed" },
        { content: "Capture", trigger: ".modal button[name=action_capture]", run: "click" },
        { content: "The summary compares with it", trigger: ".o_gantt_neo:not(:has(.modal)) .o_kpi_finish:contains(on the baseline)" },
        { content: "Select Pour", trigger: row("Tour Pour"), run: "click" },
        { content: "Show what drives it", trigger: "[data-toggle=driving]", run: "click" },
        { content: "Driving path on", trigger: "[data-toggle=driving].active" },
        // everything the chart can draw goes to the PDF: the server's SVG check must accept all of it
        { content: "Baseline bars", trigger: "[data-toggle=baseline]", run: "click" },
        { content: "Float bars", trigger: "[data-toggle=float]", run: "click" },
        ...exportAs("xlsx", ".o_gantt_neo_export_xlsx"),
        ...exportAs("pdf", ".o_gantt_neo_export_pdf_a4"),
        ...exportAs("png", ".o_gantt_neo_export_png"),
        ...exportAs("svg", ".o_gantt_neo_export_svg"),
        { content: "Baseline bars off", trigger: "[data-toggle=baseline]", run: "click" },
        { content: "Float bars off", trigger: "[data-toggle=float]", run: "click" },
        { content: "Export menu", trigger: ".o_gantt_neo_export:not([disabled])", run: "click" },
        { content: "The variance, task by task", trigger: ".o_gantt_neo_export_menu .o_gantt_neo_variance", run: "click" },
        { content: "The baseline lines", trigger: ".o_list_view .o_data_row:contains(Tour Dig)" },
        { content: "Back to the Gantt", trigger: ".o_breadcrumb .breadcrumb-item.o_back_button", run: "click" },
        { content: "The Gantt again", trigger: `.o_gantt_neo[data-status=ready] ${row("Tour Dig")}` },
        // the history of a task
        { content: "Open the details", trigger: "[data-panel=inspector]", run: "click" },
        { content: "Select Dig", trigger: row("Tour Dig"), run: "click" },
        press("ArrowRight", "Move Dig"),
        { content: "Saved", trigger: ".o_gantt_neo[data-pending='0'][data-reloading='0'][data-writes='1']" },
        { content: "Its history says so", trigger: ".o_gantt_neo_history li:contains(Gantt)" },
        { content: "Close the details", trigger: "[data-panel=inspector]", run: "click" },
        { content: "Close the summary", trigger: "[data-panel=summary]", run: "click" },
        { content: "Driving path off", trigger: "[data-toggle=driving]", run: "click" },
        { content: "Panels closed", trigger: ".o_gantt_neo_body:not(.o_with_side)" },
    ],
});
