import { describe, expect, test } from "@odoo/hoot";

import { Viewport } from "@tk_gantt_neo/core/viewport";

const HOUR = 3600;

describe.current.tags("tk_gantt_neo");

function viewport(direction) {
    // 24 px per day = 1 px per hour, easy to reason about
    return new Viewport({ origin: 0, end: 1000 * HOUR, pxPerDay: 24, direction, width: 400, height: 300,
                          rowHeight: 30, scrollX: 50 });
}

describe("viewport", () => {
    test("time to pixels, left to right", () => {
        const vp = viewport("ltr");
        expect(vp.timeToX(100 * HOUR)).toBe(50);
        expect(Math.round(vp.xToTime(50))).toBe(100 * HOUR);
        expect(vp.visibleTimeRange().map(Math.round)).toEqual([50 * HOUR, 450 * HOUR]);
    });

    test("time to pixels, right to left: the mirror image", () => {
        const ltr = viewport("ltr");
        const rtl = viewport("rtl");
        for (const moment of [60 * HOUR, 100 * HOUR, 300 * HOUR]) {
            expect(rtl.timeToX(moment)).toBe(ltr.width - ltr.timeToX(moment));
            expect(Math.round(rtl.xToTime(rtl.timeToX(moment)))).toBe(moment);
        }
        expect(rtl.visibleTimeRange().map(Math.round)).toEqual(ltr.visibleTimeRange().map(Math.round));
        expect(rtl.toScrollLeft()).toBe(-50);
        expect(ltr.toScrollLeft()).toBe(50);
    });

    test("zooming keeps the moment under the pointer in place", () => {
        for (const direction of ["ltr", "rtl"]) {
            const vp = viewport(direction);
            const anchorX = 123;
            const moment = vp.xToTime(anchorX);
            vp.zoomAt(2.5, anchorX);
            expect(vp.pxPerDay).toBe(60);
            expect(Math.round(vp.timeToX(moment))).toBe(anchorX);
        }
    });

    test("rows: visible window with overscan, and hit rows", () => {
        const vp = viewport("ltr");
        vp.scrollY = 95;
        expect(vp.visibleRows(1000, 0)).toEqual([3, 14]);
        expect(vp.visibleRows(1000, 2)).toEqual([1, 16]);
        expect(vp.visibleRows(5)).toEqual([1, 4]);
        expect(vp.rowAt(10)).toBe(3);
        expect(vp.rowTop(4)).toBe(25);
    });

    test("fit shows a whole range", () => {
        const vp = viewport("ltr");
        vp.fit(200 * HOUR, 400 * HOUR, 20);
        expect(Math.round(vp.timeToX(200 * HOUR))).toBe(20);
        expect(Math.round(vp.timeToX(400 * HOUR))).toBe(380);
    });
});
