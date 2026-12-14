/**
 * Orthogonal link paths (plan 6.2). Vertical segments run beside the bars and
 * horizontal detours run along row borders, so a path never crosses a bar's
 * label area of the rows it links. Works for both directions: "after" in time
 * is right in LTR and left in RTL.
 *
 * A box is {x1, x2, y, top, bottom}: x1 = screen x of the start, x2 of the finish.
 */

export const GAP = 8;
export const ARROW = 5;

/**
 * @param {"fs"|"ss"|"ff"|"sf"} type
 * @returns {number[]} points [x0, y0, x1, y1, ...]; the last point is the arrow tip
 */
export function routeLink(type, from, to, rtl = false, gap = GAP) {
    const sign = rtl ? -1 : 1;
    const after = (x, d = gap) => x + sign * d;
    const before = (x, d = gap) => x - sign * d;
    const later = (a, b) => sign * (a - b) > 0;       // a is later in time than b
    const latest = (a, b) => (later(a, b) ? a : b);
    const earliest = (a, b) => (later(a, b) ? b : a);
    // horizontal detour just inside the target row, on the side facing the source: close to the
    // row border, but not on it (a detour on the border line reads as a row separator)
    const inset = 3;
    const border = to.y > from.y ? to.top + inset : to.bottom - inset;

    if (type === "ss") {
        const x = before(earliest(from.x1, to.x1));
        return [from.x1, from.y, x, from.y, x, to.y, to.x1, to.y];
    }
    if (type === "ff") {
        const x = after(latest(from.x2, to.x2));
        return [from.x2, from.y, x, from.y, x, to.y, to.x2, to.y];
    }
    if (type === "sf") {
        const out = before(from.x1);
        const into = after(to.x2);
        return [from.x1, from.y, out, from.y, out, border, into, border, into, to.y, to.x2, to.y];
    }
    // finish to start
    const out = after(from.x2);
    const into = before(to.x1);
    if (!later(out, into)) {
        return [from.x2, from.y, out, from.y, out, to.y, to.x1, to.y];
    }
    return [from.x2, from.y, out, from.y, out, border, into, border, into, to.y, to.x1, to.y];
}

/** Arrow head at the end of a path, pointing along its last segment. */
export function arrowHead(points, size = ARROW) {
    const n = points.length;
    const [x0, y0, x1, y1] = [points[n - 4], points[n - 3], points[n - 2], points[n - 1]];
    const dx = Math.sign(x1 - x0);
    const dy = Math.sign(y1 - y0);
    if (dx) {
        return [x1, y1, x1 - dx * size, y1 - size * 0.8, x1 - dx * size, y1 + size * 0.8];
    }
    return [x1, y1, x1 - size * 0.8, y1 - dy * size, x1 + size * 0.8, y1 - dy * size];
}

/** Axis-aligned bounds of a path, to cull paths outside the view. */
export function pathBounds(points) {
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (let i = 0; i < points.length; i += 2) {
        minX = Math.min(minX, points[i]);
        maxX = Math.max(maxX, points[i]);
        minY = Math.min(minY, points[i + 1]);
        maxY = Math.max(maxY, points[i + 1]);
    }
    return { minX, minY, maxX, maxY };
}
