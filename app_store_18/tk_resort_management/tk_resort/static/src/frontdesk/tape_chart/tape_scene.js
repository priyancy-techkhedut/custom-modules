/**
 * Tape chart scene: the payload of `tk.resort.tape.chart.tk_load` turned into drawing primitives.
 * Rows are unit types (headers), units and lanes of unassigned stays; bars run from the afternoon of the
 * arrival to the morning of the departure. Spike 2 measured this approach at 7 ms per frame for 1,000 units.
 */
import { _t } from "@web/core/l10n/translation";
import { DisplayList } from "@tk_resort/frontdesk/tape_chart/display_list";

export const LABEL_W = 210;
export const LABEL_W_SMALL = 128;   // on a phone: more days in view
export const HEADER_H = 66;
export const ROW_H = 30;
export const STATES = ["hold", "confirmed", "checked_in", "checked_out"];
// colours: the theme (tape_chart.scss, read by tape_chart.js), so the chart follows the app's look
const WEEKDAY_FMT = { weekday: "short", timeZone: "UTC" };
const DAY_FMT = { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" };

/** "Thu, Oct 15" in the user's language, for an ISO date. */
export function dayLabel(iso) {
    return new Date(`${iso}T00:00:00Z`).toLocaleDateString(document.documentElement.lang || undefined, DAY_FMT);
}

/** Booking fields, in the order of the payload's flat arrays. */
export const B = { line: 0, reservation: 1, row: 2, start: 3, nights: 4, state: 5, guest: 6, group: 7, due: 8, vip: 9 };

/** Indexes over the payload: bookings per row, sorted by start. */
export class TapeModel {
    constructor(data) {
        this.data = data;
        this.days = data.dates.length;
        this.todayIndex = data.dates.indexOf(data.today);
        this.byRow = data.rows.map(() => []);
        for (const booking of data.bookings) {
            this.byRow[booking[B.row]].push(booking);
        }
        for (const list of this.byRow) {
            list.sort((a, b) => a[B.start] - b[B.start]);
        }
        // unit blocks: [row, start, nights, kind (0 out of order, 1 out of service), reason]
        this.blocksByRow = data.rows.map(() => []);
        for (const block of data.blocks || []) {
            this.blocksByRow[block[0]].push(block);
        }
    }

    row(index) {
        return this.data.rows[index];
    }

    /** The booking whose bar covers `day` (a fractional day index) on this row. */
    bookingAt(rowIndex, day) {
        for (const booking of this.byRow[rowIndex] || []) {
            const start = booking[B.start] + 0.5;
            if (day >= start && day < start + booking[B.nights]) {
                return booking;
            }
        }
        return null;
    }

    /** Bookings of a row overlapping [start, end) nights, except `skip`. */
    overlapping(rowIndex, start, end, skip) {
        return (this.byRow[rowIndex] || []).filter(
            (b) => b !== skip && b[B.start] < end && b[B.start] + b[B.nights] > start
        );
    }

    guest(booking) {
        return this.data.guests[booking[B.guest]] || "";
    }

    reservationName(booking) {
        return this.data.reservations[booking[B.reservation]] || "";
    }
}

export class TapeView {
    constructor({ width, height, cellW, labelW = LABEL_W }) {
        Object.assign(this, { width, height, cellW, labelW, scrollX: 0, scrollY: 0 });
    }

    x(day) {
        return this.labelW + day * this.cellW - this.scrollX;
    }

    y(row) {
        return HEADER_H + row * ROW_H - this.scrollY;
    }

    visibleRows(model) {
        const first = Math.max(0, Math.floor(this.scrollY / ROW_H));
        const last = Math.min(model.data.rows.length, Math.ceil((this.scrollY + this.height - HEADER_H) / ROW_H) + 1);
        return [first, last];
    }

    visibleDays(model) {
        const first = Math.max(0, Math.floor(this.scrollX / this.cellW));
        const last = Math.min(model.days, Math.ceil((this.scrollX + this.width - this.labelW) / this.cellW) + 1);
        return [first, last];
    }

    /** Canvas point → {row, day (fractional)} in the body, or null on the header and labels. */
    hit(x, y) {
        if (x < this.labelW || y < HEADER_H) {
            return null;
        }
        return { row: Math.floor((y - HEADER_H + this.scrollY) / ROW_H), day: (x - this.labelW + this.scrollX) / this.cellW };
    }
}

function isWeekend(iso) {
    const day = new Date(`${iso}T00:00:00Z`).getUTCDay();
    return day === 0 || day === 6;
}

function fit(text, width, measure, size = 11, weight = 500) {
    if (!text || width < 12) {
        return "";
    }
    if (measure(text, size, weight) <= width) {
        return text;
    }
    let lo = 0;
    let hi = text.length;
    while (lo < hi) {
        const mid = (lo + hi + 1) >> 1;
        if (measure(text.slice(0, mid) + "…", size, weight) <= width) {
            lo = mid;
        } else {
            hi = mid - 1;
        }
    }
    return lo ? text.slice(0, lo) + "…" : "";
}

/** Dates, weekdays and occupancy per day; today's date in the sun. */
export function buildHeader(model, view, theme, measure) {
    const list = new DisplayList();
    const { dates, occupancy } = model.data;
    const [d0, d1] = view.visibleDays(model);
    list.rect(0, 0, view.width, HEADER_H, { fill: theme.bg });
    list.clip(view.labelW, 0, view.width - view.labelW, HEADER_H);
    for (let d = d0; d < d1; d++) {
        const x = view.x(d);
        const date = new Date(`${dates[d]}T00:00:00Z`);
        const weekend = isWeekend(dates[d]);
        const today = d === model.todayIndex;
        if (today) {
            list.rect(x, 0, view.cellW, HEADER_H, { fill: theme.todaySoft });
        } else if (weekend) {
            list.rect(x, 0, view.cellW, HEADER_H, { fill: theme.weekend });
        }
        const center = x + view.cellW / 2;
        // three lines: month (first day of a month and first column), weekday, day; occupancy at the bottom
        if (date.getUTCDate() === 1 || d === d0) {
            list.text(x + 5, 13, date.toLocaleDateString(undefined, { month: "short", year: "numeric", timeZone: "UTC" }),
                      { fill: theme.text, size: 10, weight: 700 });
        }
        if (view.cellW >= 30) {
            list.text(center, 28, date.toLocaleDateString(undefined, WEEKDAY_FMT),
                      { fill: today ? theme.ink : theme.muted, size: 10, weight: today ? 700 : 500, align: "center" });
        }
        if (today) {
            const r = Math.min(12, view.cellW / 2 - 1);
            list.rect(center - r, 45 - 15, 2 * r, 21, { fill: theme.todayChip, radius: r });
        }
        list.text(center, 45, String(date.getUTCDate()),
                  { fill: today ? theme.ink : theme.text, size: 13, weight: today ? 800 : 600, align: "center" });
        const occ = occupancy[d] || 0;
        const barH = Math.max(occ ? 2 : 0, (occ / 100) * 8);
        list.rect(x + 4, HEADER_H - 4 - barH, view.cellW - 8, barH, {
            fill: theme.occupancy[occ >= 90 ? 2 : occ >= 70 ? 1 : 0], radius: Math.min(2, barH / 2),
        });
        list.line(x + 0.5, 0, x + 0.5, HEADER_H, { stroke: theme.grid });
    }
    list.unclip();
    list.rect(0, 0, view.labelW, HEADER_H, { fill: theme.bg });
    const room = view.labelW - 22;
    list.text(14, 28, fit(model.data.property.name, room, measure, 13, 700), { fill: theme.text, size: 13, weight: 700 });
    const day = dayLabel(model.data.today);
    const business = _t("Business date %(day)s", { day });
    list.text(14, 46, measure(business, 11) <= room ? business : fit(day, room, measure, 11), { fill: theme.muted, size: 11 });
    list.line(0, HEADER_H - 0.5, view.width, HEADER_H - 0.5, { stroke: theme.grid });
    list.line(view.labelW - 0.5, 0, view.labelW - 0.5, HEADER_H, { stroke: theme.grid });
    return list;
}

/** Rows, grid, bars and the label column. */
export function buildBody(model, view, theme, measure) {
    const list = new DisplayList();
    const { dates, types, rows } = model.data;
    const [r0, r1] = view.visibleRows(model);
    const [d0, d1] = view.visibleDays(model);
    const top = HEADER_H;
    const bodyH = view.height - HEADER_H;
    list.rect(0, top, view.width, bodyH, { fill: theme.bg });
    list.clip(0, top, view.width, bodyH);
    for (let d = d0; d < d1; d++) {
        if (d === model.todayIndex) {
            list.rect(view.x(d), top, view.cellW, bodyH, { fill: theme.todaySoft });
        } else if (isWeekend(dates[d])) {
            list.rect(view.x(d), top, view.cellW, bodyH, { fill: theme.weekend });
        }
    }
    for (let r = r0; r < r1; r++) {
        const row = rows[r];
        const y = view.y(r);
        if (row.kind === "type") {
            list.rect(view.labelW, y, view.width - view.labelW, ROW_H, { fill: theme.typeRow });
        } else if (row.kind === "unassigned") {
            list.rect(view.labelW, y, view.width - view.labelW, ROW_H, { fill: theme.unassigned });
        }
        list.line(view.labelW, y + ROW_H - 0.5, view.width, y + ROW_H - 0.5, { stroke: theme.grid });
    }
    for (let d = d0; d < d1; d++) {
        list.line(view.x(d) + 0.5, top, view.x(d) + 0.5, top + bodyH, { stroke: theme.grid, alpha: 0.7 });
    }
    if (model.todayIndex >= 0) {
        const xToday = view.x(model.todayIndex) + view.cellW / 2;
        list.line(xToday, top, xToday, top + bodyH, { stroke: theme.today, lineWidth: 2, alpha: 0.85 });
    }
    // bars
    list.clip(view.labelW, top, view.width - view.labelW, bodyH);
    const pad = 4;
    for (let r = r0; r < r1; r++) {
        for (const [, start, nights, kind, reason] of model.blocksByRow[r]) {
            if (start + nights < d0 - 1 || start > d1) {
                continue;
            }
            const x = view.x(start);
            const w = nights * view.cellW;
            const y = view.y(r) + 3;
            const h = ROW_H - 6;
            if (kind === 0) {
                list.rect(x + 1, y, w - 2, h, { fill: theme.block, alpha: 0.14, radius: 6 });
                for (let s = 4; s < w + h; s += 7) {   // hatching: out of order
                    list.line(x + Math.max(1, s - h), y + Math.min(h, s), x + Math.min(w - 1, s), y + Math.max(0, s - w + 1),
                              { stroke: theme.block, alpha: 0.35 });
                }
            } else {
                list.rect(x + 1, y, w - 2, h, { stroke: theme.block, lineWidth: 1, dash: [3, 3], radius: 6 });
            }
            const textX = Math.max(x + 7, view.labelW + 6);
            const label = fit(reason, x + w - textX - 5, measure, 10, 600);
            if (label) {
                list.text(textX, y + h / 2 + 4, label, { fill: theme.text, size: 10, weight: 600 });
            }
        }
    }
    for (let r = r0; r < r1; r++) {
        const y = view.y(r) + pad;
        const h = ROW_H - 2 * pad;
        for (const booking of model.byRow[r]) {
            const start = booking[B.start];
            if (start + booking[B.nights] < d0 - 1 || start > d1) {
                continue;
            }
            const state = STATES[booking[B.state]];
            const colors = theme.states[state];
            const x = view.x(start) + view.cellW / 2;
            const w = booking[B.nights] * view.cellW - 2;
            const unassigned = rows[r].kind === "unassigned";
            // a soft pill: on hold dashed, waiting for a unit outlined in ink
            list.rect(x, y, w, h, {
                fill: colors.fill, radius: 7,
                stroke: unassigned ? theme.ink : state === "hold" ? colors.edge : null,
                lineWidth: 1, dash: unassigned ? [4, 3] : state === "hold" ? [3, 2] : null,
            });
            // its edge: the state's colour, a group's violet
            list.rect(x + 3, y + 3, 3, h - 6, { fill: booking[B.group] ? theme.group : colors.edge, radius: 1.5 });
            let right = x + w - 7;
            if (booking[B.due]) {
                list.rect(right - 6, y + h / 2 - 3, 6, 6, { fill: theme.due, radius: 3 });
                right -= 10;
            }
            if (booking[B.vip]) {
                list.text(right, y + h / 2 + 4, "★", { fill: theme.vip, size: 11, weight: 700, align: "right" });
                right -= 13;
            }
            // the name stays in view when the stay began before the first visible day
            const textX = Math.max(x + 11, view.labelW + 8);
            const label = fit(model.guest(booking), right - textX - 1, measure, 11, 600);
            if (label) {
                list.text(textX, y + h / 2 + 4, label, { fill: colors.text, size: 11, weight: 600 });
            }
        }
    }
    list.unclip();
    // labels on top, pinned to the left
    list.rect(0, top, view.labelW, bodyH, { fill: theme.bg });
    for (let r = r0; r < r1; r++) {
        const row = rows[r];
        const y = view.y(r);
        const mid = y + ROW_H / 2 + 4;
        if (row.kind === "type") {
            const type = types[row.type];
            list.rect(0, y, view.labelW, ROW_H, { fill: theme.typeRow });
            const codeW = measure(type.code || "", 10, 700) + 12;
            // the code only beside a whole name (a narrow column on a phone)
            const code = type.code && 14 + measure(type.name, 12, 700) + 10 + codeW <= view.labelW - 12;
            list.text(14, mid, fit(type.name, view.labelW - 26 - (code ? codeW + 10 : 0), measure, 12, 700),
                      { fill: theme.text, size: 12, weight: 700 });
            if (code) {
                list.rect(view.labelW - 12 - codeW, y + 7, codeW, ROW_H - 14, { fill: theme.bg, radius: (ROW_H - 14) / 2 });
                list.text(view.labelW - 12 - codeW / 2, mid - 0.5, type.code, { fill: theme.muted, size: 10, weight: 700, align: "center" });
            }
        } else if (row.kind === "unit") {
            list.rect(14, y + ROW_H / 2 - 4, 8, 8, { fill: row.ready ? theme.hk.inspected : theme.hk[row.hk] || theme.hk.dirty,
                                                    radius: 4 });
            const name = fit(row.name, view.labelW - 42, measure, 12, 500);
            list.text(30, mid, name, { fill: theme.text, size: 12, weight: 500 });
            const note = row.parent ? _t("key of %(unit)s", { unit: row.parent })
                       : row.keys ? _t("%(count)s keys", { count: row.keys }) : "";
            // only where it fits beside the name (a narrow column on a phone)
            if (note && 30 + measure(name, 12, 500) + 10 + measure(note, 10) <= view.labelW - 12) {
                list.text(view.labelW - 12, mid, note, { fill: theme.muted, size: 10, align: "right" });
            }
        } else {
            list.rect(0, y, view.labelW, ROW_H, { fill: theme.unassigned });
            list.text(30, mid, row.lane ? "" : _t("To assign"), { fill: theme.muted, size: 11, weight: 700 });
        }
        list.line(0, y + ROW_H - 0.5, view.labelW, y + ROW_H - 0.5, { stroke: theme.grid });
    }
    list.line(view.labelW - 0.5, top, view.labelW - 0.5, top + bodyH, { stroke: theme.grid });
    list.unclip();
    return list;
}

/** While dragging: the ghost bar at its new place, red where it collides; or a hover outline. */
export function buildOverlay(model, view, theme, { drag, hover }) {
    const list = new DisplayList();
    list.clip(view.labelW, HEADER_H, view.width - view.labelW, view.height - HEADER_H);
    if (hover && !drag) {
        const y = view.y(hover[B.row]) + 3;
        list.rect(view.x(hover[B.start]) + view.cellW / 2 - 1, y, hover[B.nights] * view.cellW, ROW_H - 6,
                  { stroke: theme.ink, lineWidth: 2, radius: 8 });
    }
    if (drag) {
        const y = view.y(drag.row);
        list.rect(view.labelW, y, view.width - view.labelW, ROW_H, { fill: theme.todaySoft });
        for (const other of drag.conflicts) {
            const x0 = view.x(Math.max(other[B.start], drag.start)) + view.cellW / 2;
            const x1 = view.x(Math.min(other[B.start] + other[B.nights], drag.start + drag.nights)) + view.cellW / 2;
            list.rect(x0, y + 2, x1 - x0, ROW_H - 4, { fill: theme.due, alpha: 0.35, radius: 6 });
        }
        list.rect(view.x(drag.start) + view.cellW / 2, y + 4, drag.nights * view.cellW - 2, ROW_H - 8, {
            fill: drag.valid ? theme.states.confirmed.edge : theme.due, alpha: 0.85, radius: 7, stroke: theme.ink, lineWidth: 1,
        });
    }
    list.unclip();
    return list;
}
