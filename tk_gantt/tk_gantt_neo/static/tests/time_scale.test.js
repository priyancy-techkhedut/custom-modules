import { beforeEach, describe, expect, test } from "@odoo/hoot";
import { mockTimeZone } from "@odoo/hoot-mock";

import {
    computeTicks,
    floorTo,
    isoWeek,
    localDays,
    nearestLevel,
    ZOOM_LEVELS,
    zoomPreset,
} from "@tk_gantt_neo/utils/time_scale";

const ts = (iso) => Date.parse(iso) / 1000;

describe.current.tags("tk_gantt_neo");

describe("time scale", () => {
    beforeEach(() => mockTimeZone(0));

    test("each zoom preset has a readable pair of tiers", () => {
        const expected = {
            hour: ["hour", "day"],
            day: ["day", "week"],
            week: ["day", "week"],
            month: ["week", "month"],
            quarter: ["month", "quarter"],
            year: ["month", "year"],
        };
        for (const level of ZOOM_LEVELS) {
            const ticks = computeTicks(ts("2026-10-01T00:00:00Z"), ts("2026-12-31T00:00:00Z"), level.pxPerDay);
            expect([ticks.minorUnit, ticks.majorUnit]).toEqual(expected[level.key], { message: level.key });
            expect(ticks.minor.length).toBeGreaterThan(0);
            expect(ticks.minor.every((tick) => tick.label)).toBe(true);
        }
    });

    test("ticks follow each other without gaps", () => {
        const ticks = computeTicks(ts("2026-10-05T00:00:00Z"), ts("2026-11-30T00:00:00Z"), zoomPreset("week").pxPerDay);
        for (let i = 1; i < ticks.minor.length; i++) {
            expect(ticks.minor[i].ts).toBe(ticks.minor[i - 1].end);
        }
    });

    test("weeks start on Monday, ISO numbering", () => {
        const monday = floorTo("week", 1, new Date("2026-10-08T15:00:00Z"));  // a Thursday
        expect(monday.toISOString()).toBe("2026-10-05T00:00:00.000Z");
        expect(isoWeek(new Date("2026-01-01T12:00:00Z"))).toBe(1);
        expect(isoWeek(new Date("2026-12-31T12:00:00Z"))).toBe(53);
        expect(isoWeek(new Date("2027-01-04T12:00:00Z"))).toBe(1);
    });

    test("local days and the nearest preset", () => {
        const days = localDays(ts("2026-10-05T10:00:00Z"), ts("2026-10-08T10:00:00Z"));
        expect(days.map((day) => new Date(day.ts * 1000).getUTCDate())).toEqual([5, 6, 7, 8]);
        expect(nearestLevel(20)).toBe("week");
        expect(nearestLevel(900)).toBe("hour");
        expect(nearestLevel(1)).toBe("year");
    });

    test("local days join up in another time zone", () => {
        mockTimeZone(+5);
        const days = localDays(ts("2026-10-24T12:00:00Z"), ts("2026-11-02T12:00:00Z"));
        for (let i = 1; i < days.length; i++) {
            expect(days[i].ts).toBe(days[i - 1].end);
        }
        expect(new Date(days[0].ts * 1000).getHours()).toBe(0);  // local midnight
    });
});
