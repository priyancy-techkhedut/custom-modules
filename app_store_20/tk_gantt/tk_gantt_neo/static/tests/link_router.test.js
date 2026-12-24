import { describe, expect, test } from "@odoo/hoot";

import { arrowHead, GAP, routeLink } from "@tk_gantt_neo/render/link_router";

describe.current.tags("tk_gantt_neo");

const W = 600;
const box = (x1, x2, row) => ({ x1, x2, y: row * 30 + 15, top: row * 30, bottom: row * 30 + 30 });
/** The same box on a right-to-left timeline. */
const mirror = (b) => ({ ...b, x1: W - b.x1, x2: W - b.x2 });
const mirrorPoints = (points) => points.map((value, i) => (i % 2 ? value : W - value));

describe("link router", () => {
    test("finish to start with room: one elbow, ends on the successor start", () => {
        const points = routeLink("fs", box(100, 200, 0), box(260, 300, 2));
        expect(points).toEqual([200, 15, 200 + GAP, 15, 200 + GAP, 75, 260, 75]);
    });

    test("finish to start without room: detour just inside the successor row, not on its border", () => {
        const points = routeLink("fs", box(100, 200, 0), box(150, 300, 2));
        expect(points.length).toBe(12);
        expect(points[5]).toBe(63);           // 3 px below the top border of row 2
        expect(points.slice(-2)).toEqual([150, 75]);
        const upward = routeLink("fs", box(100, 200, 3), box(150, 300, 1));
        expect(upward[5]).toBe(57);           // 3 px above the bottom border of row 1
    });

    test("every type ends on the right edge of the successor", () => {
        const from = box(100, 200, 0);
        const to = box(150, 250, 1);
        expect(routeLink("ss", from, to).slice(-2)).toEqual([150, 45]);
        expect(routeLink("ff", from, to).slice(-2)).toEqual([250, 45]);
        expect(routeLink("sf", from, to).slice(-2)).toEqual([250, 45]);
    });

    test("right to left is the mirror image", () => {
        const cases = [["fs", box(100, 200, 0), box(260, 300, 2)], ["fs", box(100, 200, 0), box(150, 300, 2)],
                       ["ss", box(100, 200, 0), box(150, 250, 1)], ["ff", box(100, 200, 0), box(150, 250, 1)],
                       ["sf", box(300, 400, 0), box(150, 290, 1)]];
        for (const [type, from, to] of cases) {
            expect(routeLink(type, mirror(from), mirror(to), true)).toEqual(mirrorPoints(routeLink(type, from, to)),
                                                                           { message: type });
        }
    });

    test("the arrow head points along the last segment", () => {
        const head = arrowHead([0, 10, 50, 10]);
        expect(head.slice(0, 2)).toEqual([50, 10]);
        expect(head[2]).toBeLessThan(50);
        const left = arrowHead([50, 10, 0, 10]);
        expect(left[2]).toBeGreaterThan(0);
    });
});
