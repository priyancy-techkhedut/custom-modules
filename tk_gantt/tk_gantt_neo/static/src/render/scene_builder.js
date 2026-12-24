/**
 * Model -> display lists (plan 6.3). Pure functions of (store, viewport, theme,
 * options): only visible rows and the links that touch or cross them are built.
 *
 * Layers: ruler (header canvas), background (grid, shading, guides),
 * content (bars, links, labels), overlay (hover, selection).
 */
import { DisplayList } from "@tk_gantt_neo/render/display_list";
import { arrowHead, pathBounds, routeLink } from "@tk_gantt_neo/render/link_router";
import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { computeTicks, localDays } from "@tk_gantt_neo/utils/time_scale";

export const RULER_HEIGHT = 48;
const LABEL_GAP = 6;
const OFFSCREEN = 400;

/** Crisp 1-px lines: centre them on a pixel. */
const crisp = (value) => Math.round(value) + 0.5;

/** Vertical geometry of the bars of a row. */
export function rowGeometry(viewport, row, withBaseline) {
    const top = viewport.rowTop(row);
    const h = viewport.rowHeight;
    const barHeight = Math.round(h * (withBaseline ? 0.46 : 0.56));
    const barTop = Math.round(top + (withBaseline ? h * 0.16 : (h - barHeight) / 2));
    return { top, bottom: top + h, barTop, barHeight, mid: barTop + barHeight / 2 };
}

/** Screen box of a task: {x1 (start), x2 (finish), y, top, bottom} or null when unscheduled. */
export function taskBox(store, viewport, task, row, withBaseline) {
    if (!task.start || !task.end) {
        return null;
    }
    const geometry = rowGeometry(viewport, row, withBaseline);
    let x1 = viewport.timeToX(task.start);
    let x2 = viewport.timeToX(task.end);
    if (task.flags & FLAGS.MILESTONE) {
        const half = geometry.barHeight * 0.55;
        const sign = viewport.rtl ? -1 : 1;
        x1 -= sign * half;
        x2 += sign * half;
    }
    return { x1, x2, y: geometry.mid, top: geometry.top, bottom: geometry.bottom, geometry };
}

// ---------------------------------------------------------------------------
// ruler
// ---------------------------------------------------------------------------

export function buildRuler(viewport, theme, { locale = "en-US", now = null, measureText, words } = {}) {
    const list = new DisplayList();
    const width = viewport.width;
    const tier = RULER_HEIGHT / 2;
    list.rect(0, 0, width, RULER_HEIGHT, { fill: theme.color("surface") });
    const [start, end] = viewport.visibleTimeRange();
    const ticks = computeTicks(start, end, viewport.pxPerDay, locale, words);
    const text = theme.color("text");
    const muted = theme.color("text-muted");
    const line = theme.color("grid-line");
    for (const [tierTicks, y0, major] of [[ticks.major, 0, true], [ticks.minor, tier, false]]) {
        for (const tick of tierTicks) {
            const xs = viewport.timeToX(tick.ts);
            const xe = viewport.timeToX(tick.end);
            list.line(crisp(xs), y0, crisp(xs), y0 + tier, { stroke: line });
            const left = Math.min(xs, xe);
            const right = Math.max(xs, xe);
            const size = major ? 12 : 11;
            const weight = major ? 600 : 400;
            // major labels stay readable when their period starts off screen
            const from = major ? Math.max(left, 0) : left;
            const to = major ? Math.min(right, width) : right;
            const gap = major ? LABEL_GAP : 3;
            const room = to - from - 2 * gap;
            const labelWidth = measureText ? measureText(tick.label, size, weight) : tick.label.length * size * 0.6;
            if (room < labelWidth) {
                continue;
            }
            if (viewport.rtl) {
                list.text(to - gap, y0 + tier / 2 + size * 0.36, tick.label,
                          { fill: major ? text : muted, size, weight, align: "right" });
            } else {
                list.text(from + gap, y0 + tier / 2 + size * 0.36, tick.label,
                          { fill: major ? text : muted, size, weight });
            }
        }
    }
    list.line(0, crisp(tier), width, crisp(tier), { stroke: line });
    list.line(0, RULER_HEIGHT - 0.5, width, RULER_HEIGHT - 0.5, { stroke: line });
    if (now) {
        const x = viewport.timeToX(now);
        if (x >= -6 && x <= width + 6) {
            list.polygon([x - 5, RULER_HEIGHT - 7, x + 5, RULER_HEIGHT - 7, x, RULER_HEIGHT - 1],
                         { fill: theme.color("today-line") });
        }
    }
    return { list, ticks };
}

// ---------------------------------------------------------------------------
// background
// ---------------------------------------------------------------------------

export function buildBackground(store, viewport, theme, options = {}) {
    const list = new DisplayList();
    const { width, height } = viewport;
    list.rect(0, 0, width, height, { fill: theme.color("bg") });
    const [start, end] = viewport.visibleTimeRange();
    shadeNonWorking(list, store.calendars[options.calendarKey], viewport, start, end, theme);

    const ticks = options.ticks || computeTicks(start, end, viewport.pxPerDay, options.locale, options.words);
    for (const tick of ticks.minor) {
        const x = crisp(viewport.timeToX(tick.ts));
        list.line(x, 0, x, height, { stroke: theme.color("grid-line"), alpha: 0.7 });
    }
    for (const tick of ticks.major) {
        const x = crisp(viewport.timeToX(tick.ts));
        list.line(x, 0, x, height, { stroke: theme.color("text-muted"), alpha: 0.35 });
    }
    const [first, last] = viewport.visibleRows(store.rows.length, 0);
    for (let row = first; row <= last; row++) {
        const y = crisp(viewport.rowTop(row + 1)) - 1;
        list.line(0, y, width, y, { stroke: theme.color("grid-line"), alpha: 0.6 });
    }
    const guide = (ts, stroke, dash, lineWidth = 1) => {
        if (!ts) {
            return;
        }
        const x = viewport.timeToX(ts);
        if (x >= -2 && x <= width + 2) {
            list.line(crisp(x), 0, crisp(x), height, { stroke, dash, lineWidth });
        }
    };
    const meta = store.meta || {};
    guide(meta.project_start, theme.color("bar-summary"), [2, 4]);
    guide(meta.project_finish, theme.color("bar-summary"), [2, 4]);
    guide(meta.status_date, theme.color("text-muted"), [6, 4]);
    guide(options.now ?? meta.now, theme.color("today-line"), null, 1.5);
    return list;
}

function shadeNonWorking(list, calendar, viewport, start, end, theme) {
    const intervals = calendar?.intervals;
    if (!intervals?.length || viewport.pxPerDay < 5) {
        return;  // wider than month zoom, non-working days become noise
    }
    const fill = theme.color("weekend-bg");
    const shade = (from, to) => {
        const x1 = viewport.timeToX(from);
        const x2 = viewport.timeToX(to);
        list.rect(Math.min(x1, x2), 0, Math.abs(x2 - x1), viewport.height, { fill });
    };
    let i = firstIntervalEndingAfter(intervals, start);
    if (viewport.pxPerDay >= 200) {
        // hour zoom: every gap (nights, lunch breaks)
        let cursor = i > 0 ? intervals[i - 1][1] : start;
        for (; i < intervals.length && intervals[i][0] < end; i++) {
            if (intervals[i][0] > cursor) {
                shade(Math.max(cursor, start), intervals[i][0]);
            }
            cursor = intervals[i][1];
        }
        if (cursor < end && i >= intervals.length) {
            shade(cursor, end);
        }
        return;
    }
    // day zoom and wider: whole days without work (weekends, holidays)
    for (const day of localDays(start, end)) {
        let k = firstIntervalEndingAfter(intervals, day.ts);
        const works = k < intervals.length && intervals[k][0] < day.end;
        if (!works) {
            shade(day.ts, day.end);
        }
    }
}

function firstIntervalEndingAfter(intervals, moment) {
    let lo = 0;
    let hi = intervals.length;
    while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (intervals[mid][1] <= moment) {
            lo = mid + 1;
        } else {
            hi = mid;
        }
    }
    return lo;
}

// ---------------------------------------------------------------------------
// content: bars, labels, links
// ---------------------------------------------------------------------------

export function buildContent(store, viewport, theme, options = {}) {
    const list = new DisplayList();
    const { showCritical = true, showLinks = true, showBaseline = false, showFloat = false, measureText } = options;
    const [first, last] = viewport.visibleRows(store.rows.length);
    const width = viewport.width;
    const rtl = viewport.rtl;
    const radius = theme.number("bar-radius", 4);

    if (showLinks) {
        drawLinks(list, store, viewport, theme, first, last, showBaseline, showCritical);
    }
    for (let row = first; row <= last; row++) {
        const task = store.rows[row];
        const box = taskBox(store, viewport, task, row, showBaseline);
        if (!box) {
            continue;
        }
        const left = Math.min(box.x1, box.x2);
        const right = Math.max(box.x1, box.x2);
        if (right < -OFFSCREEN || left > width + OFFSCREEN) {
            continue;
        }
        const { barTop, barHeight, mid } = box.geometry;
        const critical = showCritical && task.flags & FLAGS.CRITICAL;
        if (showBaseline) {
            drawBaseline(list, store, viewport, theme, task, barTop + barHeight + 3);
        }
        if (showFloat && task.lf && task.end && task.lf > task.end && !(task.flags & FLAGS.SUMMARY)) {
            const xf1 = viewport.timeToX(task.end);
            const xf2 = viewport.timeToX(task.lf);
            list.line(xf1, crisp(barTop + barHeight + 1), xf2, crisp(barTop + barHeight + 1),
                      { stroke: theme.color("text-muted"), lineWidth: 2, alpha: 0.7 });
        }
        let labelEdge = right;
        if (task.flags & FLAGS.SUMMARY) {
            const fill = critical ? theme.color("bar-critical") : theme.color("bar-summary");
            const color = theme.outline(fill) || fill;  // a thin shape: its own colour must stand out
            const thickness = Math.max(4, Math.round(barHeight * 0.36));
            list.rect(left, barTop, right - left, thickness, { fill: color });
            const cap = Math.min(7, Math.max(3, (right - left) / 2));
            list.polygon([left, barTop, left + cap, barTop, left, barTop + barHeight * 0.8], { fill: color });
            list.polygon([right, barTop, right - cap, barTop, right, barTop + barHeight * 0.8], { fill: color });
        } else if (task.flags & FLAGS.MILESTONE) {
            const x = viewport.timeToX(task.start);
            const half = barHeight * 0.55;
            const color = critical ? theme.color("bar-critical") : theme.color("milestone");
            list.polygon([x, mid - half, x + half, mid, x, mid + half, x - half, mid],
                         { fill: color, stroke: theme.outline(color) || undefined, lineWidth: 1.5 });
            labelEdge = x + half;
        } else {
            const color = critical ? theme.color("bar-critical") : task.color || theme.color("bar");
            const manual = task.flags & FLAGS.MANUAL;
            // a light bar on a light background gets a border in a stronger shade (3:1, WCAG 1.4.11)
            const edge = manual ? null : theme.outline(color);
            list.rect(left, barTop, Math.max(right - left, 2), barHeight,
                      { fill: color, radius, alpha: manual ? 0.75 : 1, stroke: edge || undefined });
            const progress = task.flags & FLAGS.DONE ? 100 : Math.min(100, Math.max(0, task.progress));
            if (progress > 0) {
                const done = (right - left) * progress / 100;
                const from = rtl ? right - done : left;
                list.rect(from, barTop + barHeight * 0.3, done, barHeight * 0.4,
                          { fill: theme.color("bar-progress"), alpha: 0.85 });
            }
            if (manual) {
                list.rect(left, barTop, Math.max(right - left, 2), barHeight,
                          { stroke: theme.color("text-muted"), radius });
            }
        }
        if (task.flags & FLAGS.NEGATIVE) {
            list.rect(left - 2, barTop - 2, right - left + 4, barHeight + 4,
                      { stroke: theme.color("today-line"), lineWidth: 2, radius: radius + 2 });
        }
        if (task.deadline && !(task.flags & FLAGS.SUMMARY)) {
            const x = viewport.timeToX(task.deadline);
            const late = task.flags & FLAGS.LATE;
            list.polygon([x - 4, barTop - 5, x + 4, barTop - 5, x, barTop + 1],
                         { fill: late ? theme.color("today-line") : theme.color("text-muted") });
        }
        // the name, after the bar (to the left of it in RTL)
        const textEdge = rtl ? left - LABEL_GAP : labelEdge + LABEL_GAP;
        const size = 12;
        list.text(textEdge, mid + size * 0.36, task.name, {
            fill: theme.color("text"), size, weight: task.flags & FLAGS.SUMMARY ? 600 : 400,
            align: rtl ? "right" : "left",
        });
    }
    return list;
}

function drawBaseline(list, store, viewport, theme, task, y) {
    const baseline = store.baseline.get(task.id);
    if (!baseline || !baseline[0] || !baseline[1]) {
        return;
    }
    const x1 = viewport.timeToX(baseline[0]);
    const x2 = viewport.timeToX(baseline[1]);
    if (task.flags & FLAGS.MILESTONE) {
        list.polygon([x1, y - 3, x1 + 4, y + 1, x1, y + 5, x1 - 4, y + 1], { fill: theme.color("baseline") });
    } else {
        list.rect(Math.min(x1, x2), y, Math.max(Math.abs(x2 - x1), 2), 4, { fill: theme.color("baseline") });
    }
}

/** Screen path of a link, or null when hidden (collapsed, unscheduled) or off screen. */
export function linkPath(store, viewport, link, withBaseline, first = 0, last = store.rows.length - 1) {
    const fromRow = store.rowOf.get(link.pred);
    const toRow = store.rowOf.get(link.succ);
    if (fromRow === undefined || toRow === undefined) {
        return null;  // inside a collapsed summary
    }
    if (Math.max(fromRow, toRow) < first || Math.min(fromRow, toRow) > last) {
        return null;
    }
    const from = taskBox(store, viewport, store.rows[fromRow], fromRow, withBaseline);
    const to = taskBox(store, viewport, store.rows[toRow], toRow, withBaseline);
    if (!from || !to) {
        return null;
    }
    const points = routeLink(link.type, from, to, viewport.rtl);
    const bounds = pathBounds(points);
    if (bounds.maxX < 0 || bounds.minX > viewport.width || bounds.maxY < 0 || bounds.minY > viewport.height) {
        return null;
    }
    return points;
}

function drawLinks(list, store, viewport, theme, first, last, withBaseline, showCritical) {
    for (const link of store.links) {
        const points = linkPath(store, viewport, link, withBaseline, first, last);
        if (!points) {
            continue;
        }
        const pred = store.byId.get(link.pred);
        const succ = store.byId.get(link.succ);
        const onCritical = showCritical && link.driving && pred.flags & FLAGS.CRITICAL && succ.flags & FLAGS.CRITICAL;
        const color = onCritical ? theme.color("bar-critical")
            : link.driving ? theme.color("link-driving") : theme.color("link");
        list.polyline(points, { stroke: color, lineWidth: link.driving ? 1.5 : 1 });
        list.polygon(arrowHead(points), { fill: color });
    }
}

/** The link whose path passes within `tolerance` px of a screen point, or null. */
export function hitLink(store, viewport, x, y, { withBaseline = false, tolerance = 5 } = {}) {
    const [first, last] = viewport.visibleRows(store.rows.length);
    let best = null;
    let bestDistance = tolerance;
    for (const link of store.links) {
        const points = linkPath(store, viewport, link, withBaseline, first, last);
        if (!points) {
            continue;
        }
        for (let i = 0; i + 3 < points.length; i += 2) {
            const distance = segmentDistance(x, y, points[i], points[i + 1], points[i + 2], points[i + 3]);
            if (distance <= bestDistance) {
                best = link;
                bestDistance = distance;
            }
        }
    }
    return best;
}

function segmentDistance(px, py, x1, y1, x2, y2) {
    const dx = x2 - x1;
    const dy = y2 - y1;
    const length = dx * dx + dy * dy;
    const t = length ? Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / length)) : 0;
    return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

// ---------------------------------------------------------------------------
// overlay: hover and selection (repainted alone while the pointer moves)
// ---------------------------------------------------------------------------

/**
 * The overlay: hover, selection, and what an edit in progress shows (plan 6.3, layer 3):
 * drag ghosts, the link being drawn, the marquee, and the amber flash of corrected bars.
 */
export function buildOverlay(store, viewport, theme, options = {}) {
    const { hoverId = null, selectedId = null, showBaseline = false, selection = null, linkId = null,
            ghosts = null, rubber = null, targetId = null, targetValid = true, marquee = null, flash = null,
            highlight = null, driving = null } = options;
    const list = new DisplayList();
    const selected = selection || new Set(selectedId !== null ? [selectedId] : []);
    const outline = (task, row, stroke, lineWidth = 2) => {
        const box = taskBox(store, viewport, task, row, showBaseline);
        if (box) {
            const geometry = box.geometry;
            const left = Math.min(box.x1, box.x2);
            const right = Math.max(box.x1, box.x2);
            list.rect(left - 3, geometry.barTop - 3, right - left + 6, geometry.barHeight + 6,
                      { stroke, lineWidth, radius: 5 });
        }
    };
    const band = (taskId, fill, alpha) => {
        const row = taskId !== null ? store.rowOf.get(taskId) : undefined;
        if (row !== undefined) {
            list.rect(0, viewport.rowTop(row), viewport.width, viewport.rowHeight, { fill, alpha });
        }
        return row;
    };
    band(hoverId, theme.color("selection"), 0.06);
    const [first, last] = viewport.visibleRows(store.rows.length, 1);
    for (let row = first; row <= last; row++) {
        const task = store.rows[row];
        if (selected.has(task.id)) {
            band(task.id, theme.color("selection"), 0.12);
            outline(task, row, theme.color("focus"));
        }
        if (flash?.has(task.id)) {
            outline(task, row, theme.color("flash", "#f0a202"), 3);
        }
        if (highlight?.has(task.id)) {
            // the tasks of the resource picked in the workload pane
            const box = taskBox(store, viewport, task, row, showBaseline);
            if (box) {
                const left = Math.min(box.x1, box.x2);
                const right = Math.max(box.x1, box.x2);
                list.rect(left - 2, box.geometry.barTop - 2, right - left + 4, box.geometry.barHeight + 4,
                          { stroke: theme.legible(theme.color("load-ok"), 3), lineWidth: 2, radius: 4, dash: [4, 2] });
            }
        }
    }
    if (driving?.links.size) {
        // the driving path of the selected task (Phase 6): what sets its start, back to the beginning
        const color = theme.color("flash", "#f0a202");
        for (const link of store.links) {
            if (!driving.links.has(link.id)) {
                continue;
            }
            const points = linkPath(store, viewport, link, showBaseline);
            if (points) {
                list.polyline(points, { stroke: color, lineWidth: 3, alpha: 0.9 });
                list.polygon(arrowHead(points, 7), { fill: color });
            }
        }
        for (let row = first; row <= last; row++) {
            const task = store.rows[row];
            if (driving.tasks.has(task.id)) {
                outline(task, row, color, 2);
            }
        }
    }
    if (linkId !== null) {
        const link = store.linkById.get(linkId);
        const points = link && linkPath(store, viewport, link, showBaseline);
        if (points) {
            list.polyline(points, { stroke: theme.color("focus"), lineWidth: 3 });
            list.polygon(arrowHead(points, 7), { fill: theme.color("focus") });
        }
    }
    if (targetId !== null) {
        const color = targetValid ? theme.color("focus") : theme.color("today-line");
        const row = band(targetId, color, 0.14);
        if (row !== undefined) {
            outline(store.rows[row], row, color);
        }
    }
    if (ghosts) {
        for (const [taskId, dates] of ghosts) {
            const row = store.rowOf.get(taskId);
            const task = store.byId.get(taskId);
            if (row === undefined || !task) {
                continue;
            }
            const box = taskBox(store, viewport, { ...task, start: dates.start, end: dates.end }, row, showBaseline);
            if (!box) {
                continue;
            }
            const { barTop, barHeight, mid } = box.geometry;
            if (task.flags & FLAGS.MILESTONE) {
                const x = viewport.timeToX(dates.start);
                const half = barHeight * 0.55;
                list.polygon([x, mid - half, x + half, mid, x, mid + half, x - half, mid],
                             { fill: theme.color("selection"), alpha: 0.55 });
                continue;
            }
            const left = Math.min(box.x1, box.x2);
            const right = Math.max(box.x1, box.x2);
            list.rect(left, barTop, Math.max(right - left, 2), barHeight,
                      { fill: theme.color("selection"), alpha: 0.35, radius: 4 });
            list.rect(left, barTop, Math.max(right - left, 2), barHeight,
                      { stroke: theme.color("focus"), lineWidth: 1.5, radius: 4, dash: [4, 3] });
            if (dates.progress !== undefined) {
                const done = (right - left) * dates.progress / 100;
                const from = viewport.rtl ? right - done : left;
                list.rect(from, barTop + barHeight * 0.3, done, barHeight * 0.4, { fill: theme.color("bar-progress") });
            }
        }
    }
    if (rubber) {
        list.line(rubber.x1, rubber.y1, rubber.x2, rubber.y2,
                  { stroke: targetValid ? theme.color("focus") : theme.color("today-line"), lineWidth: 2, dash: [5, 4] });
        list.polygon(arrowHead([rubber.x1, rubber.y1, rubber.x2, rubber.y2], 7),
                     { fill: targetValid ? theme.color("focus") : theme.color("today-line") });
    }
    if (marquee) {
        const x = Math.min(marquee.x1, marquee.x2);
        const y = Math.min(marquee.y1, marquee.y2);
        const w = Math.abs(marquee.x2 - marquee.x1);
        const h = Math.abs(marquee.y2 - marquee.y1);
        list.rect(x, y, w, h, { fill: theme.color("selection"), alpha: 0.08 });
        list.rect(x, y, w, h, { stroke: theme.color("focus"), lineWidth: 1, dash: [4, 3] });
    }
    return list;
}

/** Tasks whose bars cross a screen rectangle (marquee selection). */
export function tasksInRect(store, viewport, rect, withBaseline = false) {
    const x1 = Math.min(rect.x1, rect.x2);
    const x2 = Math.max(rect.x1, rect.x2);
    const y1 = Math.min(rect.y1, rect.y2);
    const y2 = Math.max(rect.y1, rect.y2);
    const found = [];
    for (let row = Math.max(0, viewport.rowAt(y1)); row <= Math.min(store.rows.length - 1, viewport.rowAt(y2)); row++) {
        const task = store.rows[row];
        const box = taskBox(store, viewport, task, row, withBaseline);
        if (!box) {
            continue;
        }
        const left = Math.min(box.x1, box.x2);
        const right = Math.max(box.x1, box.x2);
        const { barTop, barHeight } = box.geometry;
        if (right >= x1 && left <= x2 && barTop + barHeight >= y1 && barTop <= y2) {
            found.push(task.id);
        }
    }
    return found;
}

/** Every layer at once (SVG export, parity test, benchmark). */
export function buildScene(store, viewport, theme, options = {}) {
    const ruler = buildRuler(viewport, theme, options);
    return {
        ruler: ruler.list,
        background: buildBackground(store, viewport, theme, { ...options, ticks: ruler.ticks }),
        content: buildContent(store, viewport, theme, options),
        overlay: buildOverlay(store, viewport, theme, options),
    };
}

/** The task under a screen point (row + bar hit test), or null. */
export function hitTest(store, viewport, x, y, { withBaseline = false, slack = 4 } = {}) {
    const row = viewport.rowAt(y);
    const task = store.rows[row];
    if (!task) {
        return null;
    }
    const box = taskBox(store, viewport, task, row, withBaseline);
    const onBar = !!box && x >= Math.min(box.x1, box.x2) - slack && x <= Math.max(box.x1, box.x2) + slack;
    return { task, row, onBar };
}
