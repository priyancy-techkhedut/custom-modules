/**
 * The workload heatmap (plan 12, Phase 5 item 2): one row per resource, one cell per day,
 * week or month under the timeline, coloured by load (demand / capacity): green up to
 * full, red above, the number of hours in the cell when it is wide enough.
 */
import { DisplayList } from "@tk_gantt_neo/render/display_list";

export const WORKLOAD_ROW = 28;

/** Cells per day when a day is wide enough to read, else per week, else per month. */
export function workloadUnit(pxPerDay) {
    return pxPerDay >= 14 ? "day" : pxPerDay >= 2.2 ? "week" : "month";
}

/** Load of a cell: {ratio, over, empty}. capacity null: no limit (no colour scale). */
export function loadOf({ capacity, demand }) {
    if (demand <= 0.01) {
        return { ratio: 0, over: false, empty: true };
    }
    if (capacity === null) {
        return { ratio: null, over: false, empty: false };
    }
    const ratio = capacity > 0 ? demand / capacity : Infinity;
    return { ratio, over: ratio > 1 + 1e-6, empty: false };
}

const hours = (value) => (value >= 10 || Number.isInteger(value) ? String(Math.round(value)) : value.toFixed(1));

export function buildWorkload(workload, viewport, theme, { rows, scrollY = 0, height, selectedId = null, hover = null }) {
    const list = new DisplayList();
    const width = viewport.width;
    list.rect(0, 0, width, height, { fill: theme.color("bg") });
    const [start, end] = viewport.visibleTimeRange();
    const buckets = workload.buckets(workloadUnit(viewport.pxPerDay), start, end);
    const first = Math.max(0, Math.floor(scrollY / WORKLOAD_ROW));
    const last = Math.min(rows.length - 1, Math.ceil((scrollY + height) / WORKLOAD_ROW));
    for (let row = first; row <= last; row++) {
        const resource = rows[row];
        const top = row * WORKLOAD_ROW - scrollY;
        if (resource.id === selectedId) {
            list.rect(0, top, width, WORKLOAD_ROW, { fill: theme.color("selection"), alpha: 0.1 });
        }
        for (const bucket of buckets) {
            const x1 = viewport.timeToX(bucket.start);
            const x2 = viewport.timeToX(bucket.end);
            const left = Math.min(x1, x2);
            const w = Math.abs(x2 - x1);
            const sum = workload.sum(resource.id, bucket.from, bucket.to);
            const load = loadOf(sum);
            if (load.empty) {
                if (sum.capacity === 0) {
                    list.rect(left, top, w, WORKLOAD_ROW, { fill: theme.color("weekend-bg") });
                }
                continue;
            }
            let fill;
            let alpha;
            if (load.ratio === null) {
                fill = theme.color("bar");
                alpha = 0.3;
            } else if (load.over) {
                fill = theme.color("load-over");
                alpha = Math.min(1, 0.6 + 0.25 * Math.min(load.ratio - 1, 1.6));
            } else {
                fill = theme.color("load-ok");
                alpha = 0.25 + 0.55 * load.ratio;
            }
            list.rect(left + 1, top + 4, Math.max(w - 2, 1), WORKLOAD_ROW - 8, { fill, alpha, radius: 2 });
            if (hover && hover.resourceId === resource.id && hover.bucket === bucket.start) {
                list.rect(left + 0.5, top + 3.5, Math.max(w - 1, 1), WORKLOAD_ROW - 7,
                          { stroke: theme.color("text"), lineWidth: 1, radius: 2 });
            }
            if (w >= 24) {
                // the readable colour on this cell as drawn (fill at its opacity over the background)
                list.text(left + w / 2, top + WORKLOAD_ROW / 2 + 4, hours(sum.demand), {
                    fill: theme.readableOn(fill, alpha), size: 11, weight: load.over ? 700 : 400,
                    align: "center",
                });
            }
        }
        list.line(0, top + WORKLOAD_ROW - 0.5, width, top + WORKLOAD_ROW - 0.5,
                  { stroke: theme.color("grid-line"), alpha: 0.6 });
    }
    return list;
}

/** The cell under a point: {resource, bucket} or null. */
export function workloadHit(workload, viewport, rows, x, y, scrollY) {
    const resource = rows[Math.floor((y + scrollY) / WORKLOAD_ROW)];
    if (!resource) {
        return null;
    }
    const moment = viewport.xToTime(x);
    const [bucket] = workload.buckets(workloadUnit(viewport.pxPerDay), moment, moment + 1);
    return bucket ? { resource, bucket } : null;
}
