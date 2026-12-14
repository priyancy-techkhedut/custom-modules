/**
 * Writes display lists as SVG (export and print, plan 6.3): the same
 * primitives CanvasTarget paints, so the file looks like the screen.
 */
import { FONT_FAMILY } from "@tk_gantt_neo/render/display_list";

const ANCHOR = { left: "start", right: "end", center: "middle" };

function esc(value) {
    return String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function num(value) {
    return Number.isInteger(value) ? String(value) : value.toFixed(2).replace(/\.?0+$/, "");
}

function points(list) {
    const parts = [];
    for (let i = 0; i < list.length; i += 2) {
        parts.push(`${num(list[i])},${num(list[i + 1])}`);
    }
    return parts.join(" ");
}

function paint(item) {
    const alpha = item.alpha !== undefined && item.alpha !== 1 ? ` opacity="${num(item.alpha)}"` : "";
    const stroke = (item.stroke
        ? ` stroke="${esc(item.stroke)}" stroke-width="${num(item.lineWidth || 1)}"`
            + (item.dash ? ` stroke-dasharray="${item.dash.join(" ")}"` : "")
        : "");
    return { alpha, stroke };
}

/**
 * @param {DisplayList[]} layers painted in order, each shifted by its [dx, dy]
 * @returns {string} a standalone SVG document
 */
export function toSvg(layers, width, height, { title = "" } = {}) {
    const out = [
        `<svg xmlns="http://www.w3.org/2000/svg" width="${num(width)}" height="${num(height)}" `
            + `viewBox="0 0 ${num(width)} ${num(height)}" direction="ltr" `
            + `font-family="${esc(FONT_FAMILY)}">`,
    ];
    if (title) {
        out.push(`<title>${esc(title)}</title>`);
    }
    let clipId = 0;
    const open = [];
    for (const { list, dx = 0, dy = 0 } of layers) {
        out.push(`<g transform="translate(${num(dx)},${num(dy)})">`);
        for (const item of list.items) {
            const { alpha, stroke } = paint(item);
            switch (item.kind) {
                case "rect": {
                    const fill = item.fill ? `fill="${esc(item.fill)}"` : `fill="none"`;
                    const rx = item.radius ? ` rx="${num(Math.min(item.radius, item.w / 2, item.h / 2))}"` : "";
                    out.push(`<rect x="${num(item.x)}" y="${num(item.y)}" width="${num(item.w)}" height="${num(item.h)}"`
                        + `${rx} ${fill}${stroke}${alpha}/>`);
                    break;
                }
                case "line":
                    out.push(`<line x1="${num(item.x1)}" y1="${num(item.y1)}" x2="${num(item.x2)}" y2="${num(item.y2)}"`
                        + `${stroke}${alpha}/>`);
                    break;
                case "polyline":
                    out.push(`<polyline points="${points(item.points)}" fill="none"${stroke}${alpha}/>`);
                    break;
                case "polygon": {
                    const fill = item.fill ? `fill="${esc(item.fill)}"` : `fill="none"`;
                    out.push(`<polygon points="${points(item.points)}" ${fill}${stroke}${alpha}/>`);
                    break;
                }
                case "text":
                    out.push(`<text x="${num(item.x)}" y="${num(item.y)}" font-size="${num(item.size)}" `
                        + `font-weight="${item.weight}" fill="${esc(item.fill)}" text-anchor="${ANCHOR[item.align]}"`
                        + `${alpha}>${esc(item.text)}</text>`);
                    break;
                case "clip":
                    clipId++;
                    out.push(`<clipPath id="c${clipId}"><rect x="${num(item.x)}" y="${num(item.y)}" `
                        + `width="${num(item.w)}" height="${num(item.h)}"/></clipPath><g clip-path="url(#c${clipId})">`);
                    open.push(clipId);
                    break;
                case "unclip":
                    if (open.pop()) {
                        out.push("</g>");
                    }
                    break;
            }
        }
        while (open.pop()) {
            out.push("</g>");
        }
        out.push("</g>");
    }
    out.push("</svg>");
    return out.join("\n");
}
