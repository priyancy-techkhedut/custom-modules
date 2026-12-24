import { describe, expect, test } from "@odoo/hoot";

import { CalendarIntervals } from "@tk_gantt_neo/engine/calendar_index";
import { FLAGS, GanttStore } from "@tk_gantt_neo/core/gantt_store";
import { syntheticPayload } from "@tk_gantt_neo/../tests/helpers/synthetic";

describe.current.tags("tk_gantt_neo");

describe("store", () => {
    test("decodes the payload in outline order", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 33, links: 40 }));
        expect(store.tasks.length).toBe(33);
        expect(store.rows.length).toBe(33);
        const phase = store.tasks[0];
        expect(store.has(phase, FLAGS.SUMMARY)).toBe(true);
        expect(phase.children.length).toBe(10);
        expect(store.tasks[1].parent).toBe(phase.id);
        expect(store.tasks[1].depth).toBe(1);
        expect(store.links.length).toBe(40);
        const link = store.links[0];
        expect(store.outgoing.get(link.pred)).toInclude(link);
        expect(store.incoming.get(link.succ)).toInclude(link);
    });

    test("collapse and expand the outline", () => {
        const store = new GanttStore().load(syntheticPayload({ tasks: 33, links: 10 }));
        const phase = store.tasks[0];
        store.toggle(phase.id);
        expect(store.rows.length).toBe(23);
        expect(store.rowOf.has(store.tasks[1].id)).toBe(false);
        store.collapseTo(0);
        expect(store.rows.length).toBe(3);
        store.expandAll();
        expect(store.rows.length).toBe(33);
        store.toggle(store.tasks[1].id);  // a leaf: nothing to collapse
        expect(store.rows.length).toBe(33);
    });

    test("collapsed state survives a reload", () => {
        const store = new GanttStore();
        store.load(syntheticPayload({ tasks: 22, links: 5 }));
        store.toggle(store.tasks[0].id);
        store.load(syntheticPayload({ tasks: 22, links: 5 }));
        expect(store.rows.length).toBe(12);
    });

    test("an old payload schema fails loudly", () => {
        expect(() => new GanttStore().load({ ...syntheticPayload({ tasks: 3, links: 0 }), schema: 99 })).toThrow();
    });
});

describe("calendar intervals", () => {
    test("working time between two moments, over a weekend", () => {
        const at = (iso) => Date.parse(iso) / 1000;
        const days = [5, 6, 7, 8, 9, 12].map((d) => [at(`2026-10-${String(d).padStart(2, "0")}T08:00:00Z`),
                                                      at(`2026-10-${String(d).padStart(2, "0")}T16:00:00Z`)]);
        const calendar = new CalendarIntervals(days, 8);
        expect(calendar.workingDays(at("2026-10-05T08:00:00Z"), at("2026-10-12T08:00:00Z"))).toBe(5);
        expect(calendar.workingDays(at("2026-10-09T16:00:00Z"), at("2026-10-12T16:00:00Z"))).toBe(1);
        expect(calendar.workingDays(at("2026-10-12T16:00:00Z"), at("2026-10-09T16:00:00Z"))).toBe(-1);
    });
});
