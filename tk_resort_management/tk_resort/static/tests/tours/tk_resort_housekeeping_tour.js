/**
 * Phase 4 exit: a unit finished on the housekeeper's phone shows ready on the front desk's tape chart within
 * 2 seconds, with no click. The phone is played by a request to the staff app's sync API (what the app sends);
 * the time runs from that request to the new count on the chart. Data comes from tests/test_staff_app.py
 * (property "Staff Lagoon": SF-1 and SF-2 dirty, SF-3 ready; SF-2 has an open departure task).
 */
import { registry } from "@web/core/registry";

const LIMIT_MS = 2000;

async function waitFor(test, what, timeout = 10000) {
    const start = performance.now();
    while (!test()) {
        if (performance.now() - start > timeout) {
            throw new Error(`Timeout: ${what}`);
        }
        await new Promise((resolve) => setTimeout(resolve, 20));
    }
}

async function jsonrpc(route, params) {
    const response = await fetch(route, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", method: "call", params, id: Date.now() }),
    });
    const data = await response.json();
    if (data.error) {
        throw new Error(data.error.data?.message || data.error.message);
    }
    return data.result;
}

const readyCount = () => document.querySelector(".o_tk_stat_ready b")?.textContent.trim();

registry.category("web_tour.tours").add("tk_resort_live_status_tour", {
    url: "/odoo/action-tk_resort.tk_resort_tape_chart_action",
    steps: () => [
        { content: "The chart is drawn", trigger: ".o_tk_tape_chart canvas.o_tk_tape_canvas" },
        { content: "One unit ready", trigger: '.o_tk_stat_ready b:contains("1")' },
        { content: "Two units dirty", trigger: '.o_tk_stat_dirty b:contains("2")' },
        {
            content: "The chart listens to the bus",
            trigger: ".o_tk_tape_chart",
            async run() {
                const bus = odoo.__WOWL_DEBUG__.root.env.services.bus_service;
                await waitFor(() => bus.workerState === "CONNECTED", "the bus connects");
            },
        },
        {
            content: "SF-2 is finished on the phone: ready on the chart within 2 s",
            trigger: ".o_tk_tape_chart",
            async run() {
                const { tasks } = await jsonrpc("/tk_resort/hk/api/tasks", {});
                const task = tasks.find((t) => t.unit === "SF-2");
                const started = performance.now();
                const { results } = await jsonrpc("/tk_resort/hk/api/sync", {
                    actions: [{ uid: "tour-sf-2", task_id: task.id, action: "done" }],
                });
                if (!results[0].ok) {
                    throw new Error(`The sync refused the task: ${results[0].error}`);
                }
                await waitFor(() => readyCount() === "2", "SF-2 ready on the chart", LIMIT_MS);
                const elapsed = Math.round(performance.now() - started);
                console.info(`tk_resort: SF-2 ready on the tape chart ${elapsed} ms after the phone sent it`);
            },
        },
        { content: "One unit still dirty", trigger: '.o_tk_stat_dirty b:contains("1")' },
    ],
});
