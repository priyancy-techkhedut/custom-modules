/**
 * Theme tokens (tk.gantt.theme records) for the canvas and the DOM. Each token
 * is a CSS variable --gantt-neo-<name>; the canvas reads the same values.
 */

export const CSS_PREFIX = "--gantt-neo-";

/** The shipped "Light" theme: the fallback for any token a theme leaves out. */
export const DEFAULT_TOKENS = {
    "bg": "#ffffff",
    "surface": "#f7f8fa",
    "grid-line": "#e3e6eb",
    "weekend-bg": "#f2f4f7",
    "today-line": "#e5484d",
    "text": "#1c2024",
    "text-muted": "#60646c",
    "bar": "#3e63dd",
    "bar-text": "#ffffff",
    "bar-progress": "#1f3a93",
    "bar-critical": "#e5484d",
    "bar-summary": "#1c2024",
    "milestone": "#8e4ec6",
    "link": "#8b8d98",
    "link-driving": "#1c2024",
    "baseline": "#c1c8d4",
    "selection": "#3e63dd",
    "selection-text": "#ffffff",  // text on the selection colour (active buttons)
    "flash": "#f0a202",
    "load-ok": "#30a46c",
    "load-over": "#e5484d",
    "bar-radius": "4px",
};

// WCAG 2.2: text 4.5:1 (AA), graphics and focus indicators 3:1 (1.4.11, 2.4.13)
export const TEXT_CONTRAST = 4.5;
export const GRAPHIC_CONTRAST = 3;
const TEXT_TOKENS = ["text", "text-muted"];
const TEXT_BACKGROUNDS = ["bg", "surface", "weekend-bg"];
// lines and thin marks: links, today, the baseline ghost, the flash outline
const LINE_TOKENS = ["link", "link-driving", "today-line", "baseline", "flash"];

/** [r, g, b] (0-255) of "#rgb", "#rrggbb", "#rrggbbaa", "rgb(...)" or "rgba(...)"; null if unknown. */
export function parseColor(value) {
    const text = String(value || "").trim().toLowerCase();
    let match = text.match(/^#([0-9a-f]{3,8})$/);
    if (match) {
        let hex = match[1];
        if (hex.length === 3 || hex.length === 4) {
            hex = [...hex.slice(0, 3)].map((digit) => digit + digit).join("");
        }
        return hex.length >= 6 ? [0, 2, 4].map((index) => parseInt(hex.slice(index, index + 2), 16)) : null;
    }
    match = text.match(/^rgba?\(([^)]+)\)$/);
    if (match) {
        const parts = match[1].split(/[\s,/]+/).filter(Boolean).slice(0, 3).map(parseFloat);
        return parts.length === 3 && parts.every(Number.isFinite) ? parts : null;
    }
    return null;
}

function hex(rgb) {
    return "#" + rgb.map((value) => Math.round(Math.min(255, Math.max(0, value))).toString(16).padStart(2, "0")).join("");
}

/** fg over bg at this opacity. */
export function mix(fg, bg, amount) {
    return fg.map((value, index) => value * amount + bg[index] * (1 - amount));
}

function luminance(rgb) {
    const [r, g, b] = rgb.map((value) => {
        const c = value / 255;
        return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** WCAG contrast ratio of two colours (strings or [r, g, b]), 1 to 21. */
export function contrast(a, b) {
    const [la, lb] = [a, b].map((color) => luminance(Array.isArray(color) ? color : parseColor(color) || [0, 0, 0]));
    return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

export class Theme {
    /**
     * Colours are made readable here, for every theme, shipped or edited by a customer: text
     * reaches 4.5:1 on the backgrounds it sits on, lines 3:1 on the background (moved towards
     * the text colour as little as needed). Fills keep their colour: a shape too close to the
     * background gets an outline instead (outline()). Phase 7, accessibility.
     *
     * @param {Object} tokens {"bar": "#..."} or {"--gantt-neo-bar": "#..."}
     */
    constructor(tokens = {}, { dark = false, id = false, name = "" } = {}) {
        this.tokens = { ...DEFAULT_TOKENS };
        this.given = new Set();
        for (const [key, value] of Object.entries(tokens)) {
            const name = key.startsWith(CSS_PREFIX) ? key.slice(CSS_PREFIX.length) : key;
            this.tokens[name] = value;
            this.given.add(name);
        }
        this.dark = dark;
        this.id = id;
        this.name = name;
        this._outlines = new Map();
        const backgrounds = TEXT_BACKGROUNDS.map((token) => this.tokens[token]);
        for (const token of TEXT_TOKENS) {
            this.tokens[token] = this.legible(this.tokens[token], TEXT_CONTRAST, backgrounds);
        }
        for (const token of LINE_TOKENS) {
            this.tokens[token] = this.legible(this.tokens[token], GRAPHIC_CONTRAST);
        }
        if (!this.given.has("selection-text")) {
            this.tokens["selection-text"] = this.readableOn(this.tokens.selection);
        }
        // the selection as a line: outlines of the selected task, focus rings
        this.tokens.focus = this.legible(this.tokens.selection, GRAPHIC_CONTRAST);
    }

    /**
     * The colour, or the nearest one towards the text colour (or black / white) that reaches
     * `min` against every background given (the theme background by default).
     */
    legible(color, min, backgrounds = [this.tokens.bg]) {
        const rgb = parseColor(color);
        const grounds = backgrounds.map(parseColor).filter(Boolean);
        if (!rgb || !grounds.length || grounds.every((ground) => contrast(rgb, ground) >= min)) {
            return color;
        }
        const ground = grounds[0];
        const text = parseColor(this.tokens.text);
        const extreme = contrast([0, 0, 0], ground) >= contrast([255, 255, 255], ground) ? [0, 0, 0] : [255, 255, 255];
        for (const target of [text, extreme]) {
            if (!target) {
                continue;
            }
            for (let step = 1; step <= 20; step++) {
                const candidate = mix(target, rgb, step / 20);
                if (grounds.every((each) => contrast(candidate, each) >= min)) {
                    return hex(candidate);
                }
            }
        }
        return hex(extreme);
    }

    /** The text colour to use on `fill` laid at `alpha` over the background: the theme's text if it reads (4.5:1), else the best of background, black and white. */
    readableOn(fill, alpha = 1) {
        const ground = mix(parseColor(fill) || [0, 0, 0], parseColor(this.tokens.bg) || [255, 255, 255], alpha);
        const text = this.tokens.text;
        if (contrast(text, ground) >= TEXT_CONTRAST) {
            return text;
        }
        return [this.tokens.bg, "#000000", "#ffffff"].reduce(
            (best, candidate) => (contrast(candidate, ground) > contrast(best, ground) ? candidate : best), text);
    }

    /** A border for a filled shape whose colour is too close to the background (< 3:1), or null. */
    outline(fill) {
        if (!this._outlines.has(fill)) {
            const rgb = parseColor(fill);
            const weak = rgb && contrast(rgb, parseColor(this.tokens.bg) || [255, 255, 255]) < GRAPHIC_CONTRAST;
            this._outlines.set(fill, weak ? this.legible(fill, GRAPHIC_CONTRAST) : null);
        }
        return this._outlines.get(fill);
    }

    color(name, fallback = "#000000") {
        return this.tokens[name] || DEFAULT_TOKENS[name] || fallback;
    }

    number(name, fallback = 0) {
        const value = parseFloat(this.tokens[name]);
        return Number.isFinite(value) ? value : fallback;
    }

    /** CSS variables for the component root element. */
    cssVariables() {
        const variables = {};
        for (const [key, value] of Object.entries(this.tokens)) {
            variables[CSS_PREFIX + key] = value;
        }
        return variables;
    }

    styleString() {
        return Object.entries(this.cssVariables()).map(([key, value]) => `${key}: ${value}`).join("; ");
    }
}

/** A theme from the payload list: [{id, name, dark, tokens}]. */
export function themeFrom(record) {
    return record ? new Theme(record.tokens, { dark: record.dark, id: record.id, name: record.name }) : new Theme();
}
