import { describe, expect, test } from "@odoo/hoot";

import { GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { Viewport } from "@tk_gantt_neo/core/viewport";
import { buildContent } from "@tk_gantt_neo/render/scene_builder";
import { contrast, GRAPHIC_CONTRAST, mix, parseColor, TEXT_CONTRAST, Theme } from "@tk_gantt_neo/render/theme";
import { syntheticPayload } from "@tk_gantt_neo/../tests/helpers/synthetic";

describe.current.tags("tk_gantt_neo");

// a pale theme a customer could make: every colour too light on white
const PALE = {
    "bg": "#ffffff", "surface": "#f6f6f6", "weekend-bg": "#efefef", "text": "#9a9a9a", "text-muted": "#c8c8c8",
    "bar": "#bfe0ff", "milestone": "#ffe680", "link": "#dddddd", "today-line": "#ffc0c0", "selection": "#ffd400",
    "load-ok": "#b8f0c8", "load-over": "#ff9a9a",
};
const DARK = {
    "bg": "#101418", "surface": "#181d22", "weekend-bg": "#1d2329", "text": "#e6e9ec", "text-muted": "#4a5058",
    "bar": "#1f3550", "selection": "#9cc3ff", "link": "#262c33",
};

describe("theme contrast (Phase 7, WCAG 2.2)", () => {
    test("colours are read from hex and rgb(), and contrast is the WCAG ratio", () => {
        expect(parseColor("#fff")).toEqual([255, 255, 255]);
        expect(parseColor("#14324A")).toEqual([20, 50, 74]);
        expect(parseColor("rgb(10, 20, 30)")).toEqual([10, 20, 30]);
        expect(parseColor("rgba(10 20 30 / 0.5)")).toEqual([10, 20, 30]);
        expect(parseColor("var(--x)")).toBe(null);
        expect(Math.round(contrast("#ffffff", "#000000"))).toBe(21);
        expect(contrast("#777777", "#777777")).toBe(1);
    });

    test("text reaches 4.5:1 on every background, lines and the focus ring 3:1", () => {
        for (const tokens of [PALE, DARK]) {
            const theme = new Theme(tokens);
            for (const name of ["text", "text-muted"]) {
                for (const ground of ["bg", "surface", "weekend-bg"]) {
                    expect(contrast(theme.color(name), theme.color(ground))).toBeGreaterThan(TEXT_CONTRAST - 0.01);
                }
            }
            for (const name of ["link", "today-line", "focus"]) {
                expect(contrast(theme.color(name), theme.color("bg"))).toBeGreaterThan(GRAPHIC_CONTRAST - 0.01);
            }
            // the active buttons: text on the selection colour
            expect(contrast(theme.color("selection-text"), theme.color("selection"))).toBeGreaterThan(TEXT_CONTRAST - 0.01);
        }
        // a colour that reads already is left alone
        const sky = new Theme({ "bg": "#ffffff", "text": "#14324a", "link": "#14324a" });
        expect([sky.color("text"), sky.color("link")]).toEqual(["#14324a", "#14324a"]);
    });

    test("fills keep their colour: a pale bar gets an outline, a dark one none", () => {
        const theme = new Theme(PALE);
        expect(theme.color("bar")).toBe("#bfe0ff");
        const edge = theme.outline("#bfe0ff");
        expect(contrast(edge, "#ffffff")).toBeGreaterThan(GRAPHIC_CONTRAST - 0.01);
        expect(theme.outline("#14324a")).toBe(null);
        // the bars drawn by the renderer carry it
        const store = new GanttStore().load(syntheticPayload({ tasks: 12, links: 0 }));
        const [start, end] = store.span();
        const viewport = new Viewport({ origin: start - 86400, end, pxPerDay: 20, width: 1200, height: 600, rowHeight: 32 });
        const content = buildContent(store, viewport, theme, {});
        expect(content.items.some((item) => item.kind === "rect" && item.fill === "#bfe0ff" && item.stroke === edge)).toBe(true);
    });

    test("text on a coloured cell is readable at any colour and opacity", () => {
        let seed = 7;
        const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
        for (const tokens of [PALE, DARK, {}]) {
            const theme = new Theme(tokens);
            for (let i = 0; i < 300; i++) {
                const fill = "#" + [0, 0, 0].map(() => Math.floor(random() * 256).toString(16).padStart(2, "0")).join("");
                const alpha = 0.2 + random() * 0.8;
                const ground = mix(parseColor(fill), parseColor(theme.color("bg")), alpha);
                expect(contrast(theme.readableOn(fill, alpha), ground)).toBeGreaterThan(TEXT_CONTRAST - 0.01);
            }
        }
    });
});
