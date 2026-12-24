/**
 * The plan for print and export (plan 12, Phase 6 item 4): every visible row (the outline as it
 * is collapsed on screen), the whole span fitted to the width, the task table on the side.
 * Built from the same display lists as the screen, so the PDF, the PNG and the SVG look like the
 * chart. One page with every row (PNG, SVG), or pages of `rowsPerPage` rows (PDF) that each
 * repeat the ruler and the table header, on the same time scale. Columns are not tiled (v1.1).
 */
import { FLAGS } from "@tk_gantt_neo/core/gantt_store";
import { Viewport } from "@tk_gantt_neo/core/viewport";
import { DisplayList } from "@tk_gantt_neo/render/display_list";
import { buildBackground, buildContent, buildRuler, RULER_HEIGHT } from "@tk_gantt_neo/render/scene_builder";
import { DAY } from "@tk_gantt_neo/utils/time_scale";

export const PRINT_ROW = 24;
export const MAX_PRINT_ROWS = 600;
const COLUMNS = [
    { code: "wbs", width: 56 },
    { code: "name", width: 300 },
    { code: "start", width: 92 },
    { code: "finish", width: 92 },
];
const DATE = { day: "2-digit", month: "short", year: "2-digit" };
// room before the first bar, and after the last one for its label (px)
const PAD_START = 16;
const PAD_END = 240;

/**
 * @returns {{pages: {layers: {list, dx, dy}[], width, height}[], width, rows, truncated}}
 */
export function buildPrint(store, theme, { width = 2400, rowsPerPage = 0, direction = "ltr", labels = {}, locale, words,
                                            measureText, showCritical = true, showBaseline = false,
                                            showFloat = false, showLinks = true } = {}) {
    const rows = store.rows.slice(0, MAX_PRINT_ROWS);
    const truncated = store.rows.length > rows.length;
    const gridWidth = COLUMNS.reduce((total, column) => total + column.width, 0);
    const chartWidth = width - gridWidth;
    let [start, end] = store.span();
    if (start === null) {
        start = store.meta.now;
        end = start + 30 * DAY;
    }
    const padEnd = Math.min(PAD_END, chartWidth * 0.2);
    const pxPerDay = (chartWidth - PAD_START - padEnd) / (Math.max(end - start, DAY) / DAY);
    const origin = start - (PAD_START / pxPerDay) * DAY;
    const finish = origin + (chartWidth / pxPerDay) * DAY;
    const options = { measureText, showCritical, showLinks, showBaseline, showFloat, locale, words,
                      calendarKey: store.meta.calendar, now: store.meta.now };
    const rtl = direction === "rtl";
    const chartX = rtl ? 0 : gridWidth;
    const gridX = rtl ? chartWidth : 0;
    const size = rowsPerPage > 0 ? rowsPerPage : Math.max(rows.length, 1);
    const pages = [];
    for (let first = 0; first < Math.max(rows.length, 1); first += size) {
        const pageRows = rows.slice(first, first + size);
        const chartHeight = pageRows.length * PRINT_ROW;
        const viewport = new Viewport({
            origin, end: finish, direction, width: chartWidth, height: chartHeight, rowHeight: PRINT_ROW, pxPerDay,
        });
        // the chart of exactly these rows
        const view = { ...store, rows: pageRows, rowOf: new Map(pageRows.map((task, index) => [task.id, index])) };
        Object.setPrototypeOf(view, Object.getPrototypeOf(store));
        const ruler = buildRuler(viewport, theme, options);
        const background = buildBackground(view, viewport, theme, { ...options, ticks: ruler.ticks });
        const content = buildContent(view, viewport, theme, options);
        const grid = buildTable(pageRows, theme, { labels, locale, direction, height: chartHeight + RULER_HEIGHT });
        pages.push({
            layers: [
                { list: grid, dx: gridX, dy: 0 },
                // each part stops at its edge, as the screen's canvases do
                { list: clipped(ruler.list, chartWidth, RULER_HEIGHT), dx: chartX, dy: 0 },
                { list: clipped(background, chartWidth, chartHeight), dx: chartX, dy: RULER_HEIGHT },
                { list: clipped(content, chartWidth, chartHeight), dx: chartX, dy: RULER_HEIGHT },
            ],
            width,
            height: chartHeight + RULER_HEIGHT,
        });
    }
    return { pages, width, rows: rows.length, truncated };
}

/** The items of a display list drawn inside (0, 0, width, height) only. */
function clipped(list, width, height) {
    const out = new DisplayList();
    out.clip(0, 0, width, height);
    out.items = out.items.concat(list.items);
    out.unclip();
    return out;
}

/** WBS, task, start, finish: the table next to the bars. */
function buildTable(rows, theme, { labels, locale, direction, height }) {
    const list = new DisplayList();
    const rtl = direction === "rtl";
    const total = COLUMNS.reduce((sum, column) => sum + column.width, 0);
    list.rect(0, 0, total, height, { fill: theme.color("bg") });
    list.rect(0, 0, total, RULER_HEIGHT, { fill: theme.color("surface") });
    // columns run right to left in RTL
    const columns = [];
    let x = 0;
    for (const column of rtl ? [...COLUMNS].reverse() : COLUMNS) {
        columns.push({ ...column, x });
        x += column.width;
    }
    const at = (column, y, text, style) => {
        if (!text) {
            return;
        }
        const pad = 6;
        list.clip(column.x, y - 16, column.width - 2, 22);
        if (rtl) {
            list.text(column.x + column.width - pad - (style.indent || 0), y, text, { ...style, align: "right" });
        } else {
            list.text(column.x + pad + (style.indent || 0), y, text, { ...style, align: "left" });
        }
        list.unclip();
    };
    for (const column of columns) {
        at(column, RULER_HEIGHT - 12, labels[column.code] || column.code, {
            fill: theme.color("text-muted"), size: 11, weight: 600,
        });
        list.line(column.x + 0.5, 0, column.x + 0.5, height, { stroke: theme.color("grid-line") });
    }
    list.line(0, RULER_HEIGHT - 0.5, total, RULER_HEIGHT - 0.5, { stroke: theme.color("grid-line") });
    const date = (ts) => (ts ? new Date(ts * 1000).toLocaleDateString(locale, DATE) : "");
    rows.forEach((task, index) => {
        const top = RULER_HEIGHT + index * PRINT_ROW;
        const y = top + PRINT_ROW / 2 + 4;
        const summary = (task.flags & FLAGS.SUMMARY) !== 0;
        const style = { fill: theme.color("text"), size: 11, weight: summary ? 600 : 400 };
        const byCode = Object.fromEntries(columns.map((column) => [column.code, column]));
        at(byCode.wbs, y, task.wbs, { ...style, fill: theme.color("text-muted"), weight: 400 });
        at(byCode.name, y, task.name, { ...style, indent: task.depth * 12 });
        at(byCode.start, y, date(task.start), style);
        at(byCode.finish, y, date(task.end), style);
        list.line(0, top + PRINT_ROW - 0.5, total, top + PRINT_ROW - 0.5, { stroke: theme.color("grid-line"), alpha: 0.6 });
    });
    return list;
}
