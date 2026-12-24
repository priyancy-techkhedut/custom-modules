import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { mockTimeZone } from "@odoo/hoot-mock";

import { GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { Viewport } from "@tk_gantt_neo/core/viewport";
import { buildPrint, MAX_PRINT_ROWS, PRINT_ROW } from "@tk_gantt_neo/render/print_builder";
import { buildOverlay, RULER_HEIGHT } from "@tk_gantt_neo/render/scene_builder";
import { toSvg } from "@tk_gantt_neo/render/svg_target";
import { Theme } from "@tk_gantt_neo/render/theme";
import { syntheticPayload } from "@tk_gantt_neo/../tests/helpers/synthetic";

describe.current.tags("tk_gantt_neo");

const theme = new Theme();
const texts = (list) => list.items.filter((item) => item.kind === "text").map((item) => item.text);

describe("print and export", () => {
    beforeEach(() => mockTimeZone(0));

    test("one page: every visible row, the whole span, the task table beside the bars", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 66, links: 60 }));
        const scene = buildPrint(store, theme, { width: 1800, labels: { name: "Task" } });
        expect(scene.rows).toBe(66);
        expect(scene.pages.length).toBe(1);
        const [page] = scene.pages;
        expect(page.height).toBe(RULER_HEIGHT + 66 * PRINT_ROW);
        const [table, ruler, background, content] = page.layers;
        expect(table.dx).toBe(0);
        expect(ruler.dx).toBeGreaterThan(400);
        expect(texts(table.list)).toInclude("Task");
        expect(texts(table.list)).toInclude(store.rows[65].name);
        // the last task's bar is on the page, with room for its label after it
        const bars = content.list.items.filter((item) => item.kind === "rect");
        const right = Math.max(...bars.map((item) => item.x + item.w));
        expect(right).toBeLessThan(1800 - ruler.dx - 150);
        // the ruler, the grid and the bars stop at the chart's edge (the table is beside them)
        for (const layer of [ruler, background, content]) {
            expect(layer.list.items[0]).toEqual({ kind: "clip", x: 0, y: 0, w: 1800 - ruler.dx,
                                                  h: layer === ruler ? RULER_HEIGHT : 66 * PRINT_ROW });
            expect(layer.list.items.at(-1).kind).toBe("unclip");
        }
        const svg = toSvg(page.layers, page.width, page.height, { title: "Plan" });
        expect(svg).toInclude("<title>Plan</title>");
    });

    test("pages: the rows in order, each page with the ruler and the table header, one time scale", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 66, links: 60 }));
        const scene = buildPrint(store, theme, { width: 1800, rowsPerPage: 25, labels: { name: "Task" } });
        expect(scene.pages.map((page) => page.height)).toEqual(
            [25, 25, 16].map((rows) => RULER_HEIGHT + rows * PRINT_ROW));
        const names = scene.pages.flatMap((page) => texts(page.layers[0].list).filter((text) => text !== "Task"
                                                                                       && store.rows.some((task) => task.name === text)));
        expect(names).toEqual(store.rows.map((task) => task.name));
        for (const page of scene.pages) {
            expect(texts(page.layers[0].list)).toInclude("Task");
        }
        // the same ticks on every page
        const ticks = (page) => JSON.stringify(texts(page.layers[1].list));
        expect(ticks(scene.pages[2])).toBe(ticks(scene.pages[0]));
    });

    test("collapsed rows are left out, long plans are cut and say so, right to left mirrors", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 66, links: 0 }));
        store.collapseTo(0);
        expect(buildPrint(store, theme).rows).toBe(6);
        const big = new GanttStore().load(syntheticPayload({ tasks: MAX_PRINT_ROWS + 50, links: 0 }));
        const cut = buildPrint(big, theme);
        expect([cut.rows, cut.truncated]).toEqual([MAX_PRINT_ROWS, true]);
        const rtl = buildPrint(store, theme, { direction: "rtl", width: 1800 });
        expect(rtl.pages[0].layers[0].dx).toBeGreaterThan(1000);   // the table on the right
        expect(rtl.pages[0].layers[1].dx).toBe(0);
    });

    test("the driving path of a task is drawn on the overlay", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 22, links: 30 }));
        const link = store.links.find((item) => item.driving && store.rowOf.has(item.pred) && store.rowOf.has(item.succ));
        const [start, end] = store.span();
        const viewport = new Viewport({ origin: start - 86400, end, pxPerDay: 22, width: 1400, height: 800, rowHeight: 32 });
        const overlay = buildOverlay(store, viewport, theme, {
            driving: { tasks: new Set([link.pred]), links: new Set([link.id]) },
        });
        const flash = theme.color("flash");
        expect(overlay.items.some((item) => item.kind === "polyline" && item.stroke === flash)).toBe(true);
        expect(overlay.items.some((item) => item.kind === "rect" && item.stroke === flash)).toBe(true);
    });
});
