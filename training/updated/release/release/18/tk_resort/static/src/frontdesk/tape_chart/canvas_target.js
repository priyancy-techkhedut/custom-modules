/** Copied from tk_gantt_neo (same vendor, plan section 6). */
/**
 * Paints a display list on a <canvas>, sharp on any screen:
 *  - the backing store has device pixels (devicePixelRatio), the drawing is in CSS pixels;
 *  - text and box edges are snapped to device pixels: a label whose baseline falls between
 *    two pixel rows is smoothed over both and looks blurred;
 *  - `opaque` canvases (the chart, the ruler, the workload) let the browser use its sharpest
 *    text smoothing (ClearType / LCD); a transparent canvas only gets greyscale smoothing.
 */
import { fontOf } from "@tk_resort/frontdesk/tape_chart/display_list";

/**
 * Shift canvases by the sub-pixel part of their container's position, so their pixels land
 * on device pixels (a container at x = 120.4 would make the browser resample the canvas).
 */
export function alignToDevicePixels(container, canvases, dpr = globalThis.devicePixelRatio || 1) {
    const rect = container.getBoundingClientRect();
    const offset = (value) => (Math.round(value * dpr) - value * dpr) / dpr;
    const transform = `translate(${offset(rect.left)}px, ${offset(rect.top)}px)`;
    for (const canvas of canvases) {
        if (canvas.style.transform !== transform) {
            canvas.style.transform = transform;
        }
    }
}

export class CanvasTarget {
    constructor(canvas, { opaque = false } = {}) {
        this.canvas = canvas;
        this.opaque = opaque;
        this.ctx = canvas.getContext("2d", { alpha: !opaque });
        this.width = 0;
        this.height = 0;
        this.dpr = 1;
        this._font = null;
        this._widths = new Map();
    }

    resize(width, height, dpr = globalThis.devicePixelRatio || 1) {
        width = Math.max(0, Math.floor(width));
        height = Math.max(0, Math.floor(height));
        if (width === this.width && height === this.height && dpr === this.dpr) {
            return false;
        }
        this.width = width;
        this.height = height;
        this.dpr = dpr;
        // whole device pixels, and a CSS size that is exactly that many device pixels: with a browser
        // zoom of 90 % or 110 % (devicePixelRatio 1.8, 2.2, 1.25 ...) a rounded backing store in a CSS box
        // of whole CSS pixels is stretched by the browser, and every label goes soft
        this.canvas.width = Math.floor(width * dpr);
        this.canvas.height = Math.floor(height * dpr);
        this.canvas.style.width = `${this.canvas.width / dpr}px`;
        this.canvas.style.height = `${this.canvas.height / dpr}px`;
        this._font = null;
        return true;
    }

    /** Text width in CSS pixels (cached: labels repeat every frame). */
    measureText(text, size = 12, weight = 400) {
        const key = `${size}|${weight}|${text}`;
        let width = this._widths.get(key);
        if (width === undefined) {
            this._setFont(size, weight);
            width = this.ctx.measureText(text).width;
            if (this._widths.size > 20000) {
                this._widths.clear();
            }
            this._widths.set(key, width);
        }
        return width;
    }

    _setFont(size, weight) {
        const font = fontOf(size, weight);
        if (font !== this._font) {
            this.ctx.font = font;
            this._font = font;
        }
    }

    /** A CSS-pixel coordinate on the nearest device pixel. */
    snap(value) {
        return Math.round(value * this.dpr) / this.dpr;
    }

    /** Paint a display list; dx / dy shift it (CSS pixels): several lists on one picture (exports). */
    paint(list, { clear = true, dx = 0, dy = 0 } = {}) {
        const ctx = this.ctx;
        ctx.setTransform(this.dpr, 0, 0, this.dpr, Math.round(dx * this.dpr), Math.round(dy * this.dpr));
        if (clear && !this.opaque) {
            ctx.clearRect(-dx, -dy, this.width, this.height);
        }
        ctx.direction = "ltr";
        ctx.textBaseline = "alphabetic";
        for (const item of list.items) {
            ctx.globalAlpha = item.alpha ?? 1;
            switch (item.kind) {
                case "rect":
                    this._rect(item);
                    break;
                case "line":
                    ctx.beginPath();
                    ctx.moveTo(item.x1, item.y1);
                    ctx.lineTo(item.x2, item.y2);
                    this._stroke(item);
                    break;
                case "polyline": {
                    const p = item.points;
                    ctx.beginPath();
                    ctx.moveTo(p[0], p[1]);
                    for (let i = 2; i < p.length; i += 2) {
                        ctx.lineTo(p[i], p[i + 1]);
                    }
                    this._stroke(item);
                    break;
                }
                case "polygon": {
                    const p = item.points;
                    ctx.beginPath();
                    ctx.moveTo(p[0], p[1]);
                    for (let i = 2; i < p.length; i += 2) {
                        ctx.lineTo(p[i], p[i + 1]);
                    }
                    ctx.closePath();
                    if (item.fill) {
                        ctx.fillStyle = item.fill;
                        ctx.fill();
                    }
                    if (item.stroke) {
                        this._stroke(item);
                    }
                    break;
                }
                case "text":
                    this._setFont(item.size, item.weight);
                    ctx.fillStyle = item.fill;
                    ctx.textAlign = item.align;
                    ctx.fillText(item.text, this.snap(item.x), this.snap(item.y));
                    break;
                case "clip":
                    ctx.save();
                    ctx.beginPath();
                    ctx.rect(item.x, item.y, item.w, item.h);
                    ctx.clip();
                    break;
                case "unclip":
                    ctx.restore();
                    this._font = null;
                    break;
            }
        }
        ctx.globalAlpha = 1;
    }

    _rect(item) {
        const ctx = this.ctx;
        if (item.fill && !item.stroke) {
            // filled boxes (bars, cells): edges on device pixels, no half-lit border pixels
            const x0 = this.snap(item.x);
            const y0 = this.snap(item.y);
            item = { ...item, x: x0, y: y0, w: Math.max(this.snap(item.x + item.w) - x0, item.w > 0 ? 1 / this.dpr : 0),
                     h: this.snap(item.y + item.h) - y0 };
        }
        if (item.radius) {
            ctx.beginPath();
            ctx.roundRect(item.x, item.y, item.w, item.h, Math.min(item.radius, item.w / 2, item.h / 2));
            if (item.fill) {
                ctx.fillStyle = item.fill;
                ctx.fill();
            }
            if (item.stroke) {
                this._stroke(item);
            }
            return;
        }
        if (item.fill) {
            ctx.fillStyle = item.fill;
            ctx.fillRect(item.x, item.y, item.w, item.h);
        }
        if (item.stroke) {
            ctx.lineWidth = item.lineWidth;
            ctx.strokeStyle = item.stroke;
            ctx.setLineDash(item.dash || []);
            ctx.strokeRect(item.x, item.y, item.w, item.h);
        }
    }

    _stroke(item) {
        const ctx = this.ctx;
        ctx.lineWidth = item.lineWidth || 1;
        ctx.strokeStyle = item.stroke;
        ctx.setLineDash(item.dash || []);
        ctx.stroke();
    }
}
