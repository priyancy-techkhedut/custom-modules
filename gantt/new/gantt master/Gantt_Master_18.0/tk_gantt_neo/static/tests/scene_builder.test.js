import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { mockTimeZone } from "@odoo/hoot-mock";

import { GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { Viewport } from "@tk_gantt_neo/core/viewport";
import { CanvasTarget } from "@tk_gantt_neo/render/canvas_target";
import { buildBackground, buildContent, buildOverlay, buildRuler, buildScene, hitLink, hitTest, tasksInRect }
    from "@tk_gantt_neo/render/scene_builder";
import { toSvg } from "@tk_gantt_neo/render/svg_target";
import { Theme } from "@tk_gantt_neo/render/theme";
import { LINK_COLUMNS, syntheticPayload, TASK_COLUMNS, weekdayIntervals } from "@tk_gantt_neo/../tests/helpers/synthetic";

describe.current.tags("tk_gantt_neo");

const DAY = 86400;
const START = Date.parse("2026-10-05T08:00:00Z") / 1000;  // a Monday
const W = 800;
const H = 200;

/** Summary S; A (critical, 2 days); B (3 days) after A; milestone M. */
function smallStore() {
    const row = (id, parent, wbs, name, start, end, flags) => {
        const values = { id, parent, wbs, name, start, end, duration: 1, uom: "day", progress: 0, flags, color: "",
                         users: [], tf: 0, ff: 0, deadline: null, calendar: 1, project: 1, es: start,
                         lf: end, constraint: "asap", constraint_date: null, extra: [] };
        return TASK_COLUMNS.map((column) => values[column]);
    };
    return new GanttStore().load({
        schema: 1,
        task_columns: TASK_COLUMNS,
        tasks: [
            row(1, false, "1", "Phase", START, START + 6 * DAY, 1),
            row(2, 1, "1.1", "Alpha", START, START + 2 * DAY, 4),
            row(3, 1, "1.2", "Bravo", START + 2 * DAY, START + 5 * DAY, 0),
            row(4, false, "2", "Done!", START + 6 * DAY, START + 6 * DAY, 2),
        ],
        link_columns: LINK_COLUMNS,
        links: [[1, 2, 3, "fs", 0, "day", true]],
        baseline: [],
        calendars: { 1: { hours_per_day: 8, intervals: weekdayIntervals(START - 10 * DAY, 60) } },
        meta: { now: START + 3 * DAY, calendar: 1 },
    });
}

function viewportFor(direction) {
    return new Viewport({ origin: START - DAY, end: START + 30 * DAY, pxPerDay: 40, direction, width: W, height: H,
                          rowHeight: 32 });
}

const theme = new Theme();
const rects = (list, fill) => list.items.filter((item) => item.kind === "rect" && item.fill === fill);

describe("scene builder", () => {
    beforeEach(() => mockTimeZone(0));

    test("bars at their dates, critical in red, a milestone diamond, labels after the bar", () => {
        const store = smallStore();
        const vp = viewportFor("ltr");
        const content = buildContent(store, vp, theme, { showCritical: true });
        const [alpha] = rects(content, theme.color("bar-critical"));
        expect(Math.round(alpha.x)).toBe(Math.round(vp.timeToX(START)));
        expect(Math.round(alpha.w)).toBe(80);  // 2 days at 40 px per day
        const [bravo] = rects(content, theme.color("bar"));
        expect(Math.round(bravo.x)).toBe(Math.round(vp.timeToX(START + 2 * DAY)));
        const diamonds = content.items.filter((item) => item.kind === "polygon" && item.fill === theme.color("milestone"));
        expect(diamonds.length).toBe(1);
        const labels = content.items.filter((item) => item.kind === "text");
        expect(labels.map((label) => label.text)).toEqual(["Phase", "Alpha", "Bravo", "Done!"]);
        expect(labels.every((label) => label.align === "left")).toBe(true);
        const noCritical = buildContent(store, vp, theme, { showCritical: false });
        expect(rects(noCritical, theme.color("bar-critical")).length).toBe(0);
    });

    test("float: a line from the finish to the late finish, only with Float on", () => {
        const store = smallStore();
        store.byId.get(3).lf = START + 7 * DAY;  // Bravo can slip two days
        const vp = viewportFor("ltr");
        const floatLines = (content) => content.items.filter((item) => item.kind === "line"
            && item.stroke === theme.color("text-muted") && item.lineWidth === 2);
        expect(floatLines(buildContent(store, vp, theme, {}))).toHaveLength(0);
        const [line] = floatLines(buildContent(store, vp, theme, { showFloat: true }));
        expect(line.x1).toBe(vp.timeToX(START + 5 * DAY));
        expect(line.x2).toBe(vp.timeToX(START + 7 * DAY));
        expect(floatLines(buildContent(store, vp, theme, { showFloat: true }))).toHaveLength(1);
    });

    test("right to left: bars mirrored, labels before them", () => {
        const store = smallStore();
        const ltr = rects(buildContent(store, viewportFor("ltr"), theme), theme.color("bar"))[0];
        const content = buildContent(store, viewportFor("rtl"), theme);
        const rtl = rects(content, theme.color("bar"))[0];
        expect(Math.round(rtl.x + rtl.w)).toBe(Math.round(W - ltr.x));
        expect(content.items.filter((item) => item.kind === "text").every((label) => label.align === "right"))
            .toBe(true);
    });

    test("links: routed, driving links stronger, hidden when collapsed or off", () => {
        const store = smallStore();
        const vp = viewportFor("ltr");
        const paths = buildContent(store, vp, theme).items.filter((item) => item.kind === "polyline");
        expect(paths.length).toBe(1);
        expect(paths[0].lineWidth).toBe(1.5);
        expect(buildContent(store, vp, theme, { showLinks: false }).items.some((i) => i.kind === "polyline"))
            .toBe(false);
        store.toggle(1);
        expect(buildContent(store, vp, theme).items.some((item) => item.kind === "polyline")).toBe(false);
    });

    test("only visible rows are built", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 2000, links: 3000 }));
        const vp = new Viewport({ origin: store.span()[0] - DAY, end: store.span()[1], pxPerDay: 22, width: W,
                                  height: H, rowHeight: 32, scrollY: 32 * 1000 });
        vp.scrollToTime(store.rows[998].start, 60);
        const content = buildContent(store, vp, theme, { showLinks: false });
        const labels = content.items.filter((item) => item.kind === "text");
        expect(labels.length).toBeLessThan(15);
        expect(labels[0].text).toBe(store.rows[998].name);
    });

    test("background: non-working days shaded, today line, ruler labels", () => {
        const store = smallStore();
        const vp = viewportFor("ltr");
        const background = buildBackground(store, vp, theme, { now: START + 3 * DAY, calendarKey: 1 });
        expect(rects(background, theme.color("weekend-bg")).length).toBeGreaterThan(0);
        expect(background.items.some((item) => item.kind === "line" && item.stroke === theme.color("today-line")))
            .toBe(true);
        const ruler = buildRuler(vp, theme);
        expect(ruler.list.items.some((item) => item.kind === "text")).toBe(true);
    });

    test("overlay and hit test", () => {
        const store = smallStore();
        const vp = viewportFor("ltr");
        const overlay = buildOverlay(store, vp, theme, { selectedId: 3 });
        expect(overlay.items.some((item) => item.kind === "rect" && item.stroke === theme.color("selection")))
            .toBe(true);
        const x = vp.timeToX(START + 3 * DAY);
        expect(hitTest(store, vp, x, 2 * 32 + 16).task.id).toBe(3);
        expect(hitTest(store, vp, x, 2 * 32 + 16).onBar).toBe(true);
        expect(hitTest(store, vp, 5, 2 * 32 + 16).onBar).toBe(false);
        expect(hitTest(store, vp, x, 40 * 32)).toBe(null);
    });

    test("editing: the marquee selects the bars it crosses, a click near a link picks it", () => {
        const store = smallStore();
        const vp = viewportFor("ltr");
        const alpha = vp.timeToX(START + DAY);
        // rows 1 and 2 (Alpha, Bravo), over Alpha's bar only in time
        expect(tasksInRect(store, vp, { x1: alpha - 5, y1: 40, x2: alpha + 5, y2: 90 })).toEqual([2]);
        expect(tasksInRect(store, vp, { x1: 0, y1: 0, x2: W, y2: H }).sort()).toEqual([1, 2, 3, 4]);
        // the link Alpha -> Bravo leaves Alpha's finish on its row
        const finish = vp.timeToX(START + 2 * DAY);
        expect(hitLink(store, vp, finish + 4, 32 + 16)?.id).toBe(1);
        expect(hitLink(store, vp, finish + 4, 3 * 32 + 16)).toBe(null);
        // the overlay draws ghosts of a drag and the amber flash of corrected bars
        const overlay = buildOverlay(store, vp, theme, {
            ghosts: new Map([[2, { start: START + DAY, end: START + 3 * DAY }]]), flash: new Set([3]),
        });
        expect(overlay.items.some((item) => item.kind === "rect" && item.stroke === theme.color("flash"))).toBe(true);
        expect(overlay.items.some((item) => item.kind === "rect" && item.dash)).toBe(true);
    });
});

describe("svg target", () => {
    beforeEach(() => mockTimeZone(0));

    test("the SVG export draws the same picture as the canvas", async () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 120, links: 150 }));
        const [start] = store.span();
        const vp = new Viewport({ origin: start - 7 * DAY, end: start + 200 * DAY, pxPerDay: 22, width: 600,
                                  height: 320, rowHeight: 32 });
        const measure = new CanvasTarget(document.createElement("canvas"));
        const scene = buildScene(store, vp, theme, { measureText: (t, s, w) => measure.measureText(t, s, w),
                                                      calendarKey: 1, now: start + 20 * DAY });
        const layers = [scene.background, scene.content, scene.overlay];

        const screen = new CanvasTarget(document.createElement("canvas"));
        screen.resize(600, 320, 1);
        for (const [index, list] of layers.entries()) {
            screen.paint(list, { clear: index === 0 });
        }
        const svg = toSvg(layers.map((list) => ({ list })), 600, 320);
        expect(svg.startsWith("<svg")).toBe(true);
        const image = new Image();
        await new Promise((resolve, reject) => {
            image.onload = resolve;
            image.onerror = reject;
            image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
        });
        const vector = document.createElement("canvas");
        vector.width = 600;
        vector.height = 320;
        vector.getContext("2d").drawImage(image, 0, 0);

        const a = screen.ctx.getImageData(0, 0, 600, 320).data;
        const b = vector.getContext("2d").getImageData(0, 0, 600, 320).data;
        let different = 0;
        for (let i = 0; i < a.length; i += 4) {
            const delta = Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]);
            if (delta > 96) {
                different++;
            }
        }
        // anti-aliasing of text and diagonals differs a little between the two painters
        expect(different / (600 * 320)).toBeLessThan(0.02);
    });
});
