import { describe, expect, test } from "@odoo/hoot";

import { niceMax, scurveModel } from "@tk_gantt_neo/components/scurve/scurve_model";

describe.current.tags("tk_gantt_neo");

const DAY = 86400;
const start = Date.UTC(2026, 9, 5) / 1000;  // Monday 5 Oct 2026

describe("S-curve (Phase 8)", () => {
    test("the axis ends on a round number just above the highest value", () => {
        expect([1234, 6258, 21000, 0.5, 0].map(niceMax)).toEqual([2000, 8000, 24000, 0.6, 1]);
    });

    test("planned value, earned value, actual cost and the forecast on one chart", () => {
        const data = {
            currency: { code: "USD" }, bac: 6000, eac: 7200, status_date: start + 2 * DAY,
            pv: [[start, 0], [start + 7 * DAY, 5000], [start + 14 * DAY, 6000]],
            ev: [[start + 2 * DAY, 2500]],
            ac: [[start + 2 * DAY, 3000]],
            forecast: [[start + 2 * DAY, 3000], [start + 21 * DAY, 7200]],
        };
        const model = scurveModel(data, { width: 800, height: 320, locale: "en-US" });
        const { plot } = model;
        for (const name of ["pv", "ev", "ac", "forecast"]) {
            expect(model.paths[name].startsWith("M")).toBe(true);
        }
        expect(model.paths.pv.split("L").length).toBe(3);
        // the first point on the left edge at zero, the forecast ends on the right edge
        expect(model.paths.pv.startsWith(`M${plot.left.toFixed(1)},${plot.bottom.toFixed(1)}`)).toBe(true);
        expect(model.eac.x).toBeCloseTo(plot.right, { digits: 1 });
        expect(model.status).toBeGreaterThan(plot.left);
        expect(model.status).toBeLessThan(model.eac.x);
        // 8,000 at the top: BAC (6,000) three quarters up
        expect(model.yTicks.at(-1).label).toBe("$8K");
        expect(model.bac).toBeCloseTo(plot.top + 0.25 * (plot.bottom - plot.top), { digits: 1 });
        expect(model.xTicks.length).toBeGreaterThan(0);
    });

    test("nothing to draw without points", () => {
        expect(scurveModel({ pv: [], ev: [], ac: [], forecast: [] })).toBe(null);
    });
});
