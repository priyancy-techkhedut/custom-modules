/**
 * Pixels <-> time and rows, for left-to-right and right-to-left timelines.
 *
 * "Content" coordinates grow with time; "screen" x is inside the timeline
 * canvas. In RTL the timeline flows right to left, so the screen x of a moment
 * is mirrored: plan 6.1, "direction from day one".
 */
import { DAY, MAX_PX_PER_DAY, MIN_PX_PER_DAY } from "@tk_gantt_neo/utils/time_scale";

export class Viewport {
    constructor({ origin = 0, end = 0, pxPerDay = 22, direction = "ltr", width = 0, height = 0,
                  rowHeight = 32, scrollX = 0, scrollY = 0 } = {}) {
        this.origin = origin;       // moment at content x = 0
        this.end = end;             // last moment of the content
        this.pxPerDay = pxPerDay;
        this.direction = direction;
        this.width = width;         // visible timeline size (CSS pixels)
        this.height = height;
        this.rowHeight = rowHeight;
        this.scrollX = scrollX;     // content px scrolled "forward in time"
        this.scrollY = scrollY;
    }

    get rtl() {
        return this.direction === "rtl";
    }

    get pxPerSecond() {
        return this.pxPerDay / DAY;
    }

    get contentWidth() {
        return Math.max(this.width, Math.ceil((this.end - this.origin) * this.pxPerSecond));
    }

    /** Screen x of a moment. */
    timeToX(ts) {
        const x = (ts - this.origin) * this.pxPerSecond - this.scrollX;
        return this.rtl ? this.width - x : x;
    }

    /** Moment at a screen x. */
    xToTime(x) {
        const forward = this.rtl ? this.width - x : x;
        return this.origin + (forward + this.scrollX) / this.pxPerSecond;
    }

    /** [first moment, last moment] visible, earliest first. */
    visibleTimeRange() {
        const a = this.xToTime(0);
        const b = this.xToTime(this.width);
        return a < b ? [a, b] : [b, a];
    }

    rowTop(row) {
        return row * this.rowHeight - this.scrollY;
    }

    rowAt(y) {
        return Math.floor((y + this.scrollY) / this.rowHeight);
    }

    /** [first, last] row indexes to draw, with an overscan band. */
    visibleRows(total, overscan = 2) {
        if (!total) {
            return [0, -1];
        }
        const first = Math.max(0, Math.floor(this.scrollY / this.rowHeight) - overscan);
        const last = Math.min(total - 1, Math.ceil((this.scrollY + this.height) / this.rowHeight) + overscan);
        return [first, last];
    }

    clampScroll(totalRows) {
        this.scrollX = Math.min(Math.max(0, this.scrollX), Math.max(0, this.contentWidth - this.width));
        this.scrollY = Math.min(Math.max(0, this.scrollY), Math.max(0, totalRows * this.rowHeight - this.height));
    }

    /** Zoom keeping the moment under screen x where it is. */
    zoomAt(factor, x = this.width / 2) {
        const anchor = this.xToTime(x);
        this.pxPerDay = Math.min(MAX_PX_PER_DAY, Math.max(MIN_PX_PER_DAY, this.pxPerDay * factor));
        this.scrollToTime(anchor, x);
    }

    /** Scroll so that a moment sits at screen x. */
    scrollToTime(ts, x = this.width / 2) {
        const forward = this.rtl ? this.width - x : x;
        this.scrollX = Math.max(0, (ts - this.origin) * this.pxPerSecond - forward);
    }

    /** Zoom and scroll so [start, end] fills the width, with a small margin. */
    fit(start, end, margin = 24) {
        if (!(end > start) || !this.width) {
            return;
        }
        const usable = Math.max(40, this.width - 2 * margin);
        this.pxPerDay = Math.min(MAX_PX_PER_DAY, Math.max(MIN_PX_PER_DAY, usable / ((end - start) / DAY)));
        this.scrollX = Math.max(0, (start - this.origin) * this.pxPerSecond - margin);
    }

    /** Native scrollLeft of the scroll container (negative in RTL, as browsers do). */
    toScrollLeft() {
        return this.rtl ? -this.scrollX : this.scrollX;
    }

    fromScrollLeft(scrollLeft) {
        this.scrollX = Math.abs(scrollLeft);
    }
}
