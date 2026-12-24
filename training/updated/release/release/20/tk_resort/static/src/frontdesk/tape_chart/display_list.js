/** Copied from tk_gantt_neo (same vendor, plan section 6): one scene description, painted on canvas. */
/**
 * The scene, described once (plan 6.3): a list of drawing primitives with
 * resolved colours. CanvasTarget paints it on screen, SvgTarget writes it as
 * vector for export and print: one description, two painters, same picture.
 */

export const FONT_FAMILY = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif";

export class DisplayList {
    constructor() {
        this.items = [];
    }

    /** Filled / stroked rectangle; radius for rounded corners. */
    rect(x, y, w, h, { fill = null, stroke = null, lineWidth = 1, radius = 0, alpha = 1, dash = null } = {}) {
        if (w < 0) {
            x += w;
            w = -w;
        }
        this.items.push({ kind: "rect", x, y, w, h, fill, stroke, lineWidth, radius, alpha, dash });
    }

    line(x1, y1, x2, y2, { stroke, lineWidth = 1, dash = null, alpha = 1 } = {}) {
        this.items.push({ kind: "line", x1, y1, x2, y2, stroke, lineWidth, dash, alpha });
    }

    /** Open path through points [x0, y0, x1, y1, ...]. */
    polyline(points, { stroke, lineWidth = 1, dash = null, alpha = 1 } = {}) {
        this.items.push({ kind: "polyline", points, stroke, lineWidth, dash, alpha });
    }

    /** Closed, filled shape through points [x0, y0, ...]. */
    polygon(points, { fill = null, stroke = null, lineWidth = 1, alpha = 1 } = {}) {
        this.items.push({ kind: "polygon", points, fill, stroke, lineWidth, alpha });
    }

    /** Text on its baseline; align = "left" | "right" | "center". */
    text(x, y, text, { fill, size = 12, weight = 400, align = "left", alpha = 1 } = {}) {
        if (text) {
            this.items.push({ kind: "text", x, y, text, fill, size, weight, align, alpha });
        }
    }

    /** Clip everything after this to a rectangle, until `unclip`. */
    clip(x, y, w, h) {
        this.items.push({ kind: "clip", x, y, w, h });
    }

    unclip() {
        this.items.push({ kind: "unclip" });
    }

    get length() {
        return this.items.length;
    }
}

export function fontOf(size, weight) {
    return `${weight} ${size}px ${FONT_FAMILY}`;
}
