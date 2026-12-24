/**
 * The Control Room's theme: Light, Dark or Auto, and five colour themes (Lagoon, Sunset, Ocean, Forest, Graphite),
 * each with light and dark values (control_room.scss). Auto follows Odoo's own choice when it has one (the
 * `color_scheme` cookie that Enterprise's dark mode sets), else the computer's. The choice is kept in this
 * browser. Charts read the colours of the theme in force from the console's root (`tokens`).
 */
import { reactive } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { cookie } from "@web/core/browser/cookie";
import { _t } from "@web/core/l10n/translation";

const MODE_KEY = "tk_resort.control_room.mode";
const PALETTE_KEY = "tk_resort.control_room.palette";

export const MODES = [
    { key: "light", label: _t("Light"), icon: "sun" },
    { key: "dark", label: _t("Dark"), icon: "moon" },
    { key: "auto", label: _t("Auto"), icon: "grid" },
];

export const PALETTES = [
    { key: "lagoon", label: _t("Lagoon"), sub: _t("lime and violet"), swatch: ["#d9f36b", "#6e56cf", "#bdeed6"] },
    { key: "sunset", label: _t("Sunset"), sub: _t("orange and rose"), swatch: ["#ffd2b0", "#d9467a", "#fde7b0"] },
    { key: "ocean", label: _t("Ocean"), sub: _t("calm blue"), swatch: ["#d6e2ff", "#4a63e7", "#cfeef3"] },
    { key: "forest", label: _t("Forest"), sub: _t("garden green"), swatch: ["#c5efd6", "#1a8a5c", "#e5f1c6"] },
    { key: "graphite", label: _t("Graphite"), sub: _t("black and white"), swatch: ["#16181d", "#8a93a2", "#e2e5ea"] },
];

/** The colour names a chart or a dataset may use, and the CSS token behind each. */
export const TOKENS = {
    ink: "--cr-ink", muted: "--cr-muted", faint: "--cr-faint", grid: "--cr-grid", track: "--cr-track",
    card: "--cr-card", panel: "--cr-panel", line: "--cr-line", barMuted: "--cr-bar-muted", ly: "--cr-ly",
    violet: "--cr-violet", lilac: "--cr-accent-soft", orange: "--cr-orange", lime: "--cr-lime",
    good: "--cr-good", warn: "--cr-warn-line", bad: "--cr-bad",
    mint: "--cr-c-mint", pink: "--cr-c-pink", peri: "--cr-c-peri", coral: "--cr-c-coral",
    coralSoft: "--cr-c-coral-soft", amber: "--cr-c-amber", chartLime: "--cr-c-lime",
};

function read(key, fallback) {
    try {
        return browser.localStorage.getItem(key) || fallback;
    } catch {
        return fallback;  // storage can be blocked: the choice lasts this visit
    }
}

function write(key, value) {
    try {
        browser.localStorage.setItem(key, value);
    } catch {
        // storage blocked: the choice lasts this visit
    }
}

function systemDark() {
    const host = cookie.get("color_scheme");
    if (host === "dark" || host === "light") {
        return host === "dark";
    }
    return browser.matchMedia?.("(prefers-color-scheme: dark)").matches || false;
}

/**
 * The theme of the console: `choice` (light, dark, auto), `palette`, the resolved `mode` (light or dark), and
 * `version`, raised at every change (a chart redraws when it changes).
 */
export function createTheme() {
    const choice = read(MODE_KEY, "auto");
    const palette = read(PALETTE_KEY, "lagoon");
    const theme = reactive({
        choice: MODES.some((m) => m.key === choice) ? choice : "auto",
        palette: PALETTES.some((p) => p.key === palette) ? palette : "lagoon",
        mode: "light",
        version: 0,
    });
    const resolve = () => {
        theme.mode = theme.choice === "dark" || (theme.choice === "auto" && systemDark()) ? "dark" : "light";
        theme.version++;
    };
    resolve();
    const query = browser.matchMedia?.("(prefers-color-scheme: dark)");
    const onSystem = () => theme.choice === "auto" && resolve();
    query?.addEventListener?.("change", onSystem);
    return {
        theme,
        setChoice(key) {
            theme.choice = key;
            write(MODE_KEY, key);
            resolve();
        },
        setPalette(key) {
            theme.palette = key;
            write(PALETTE_KEY, key);
            theme.version++;
        },
        destroy() {
            query?.removeEventListener?.("change", onSystem);
        },
    };
}

/** {name: colour} of the theme in force, read from the console's root element. */
export function readTokens(el) {
    const style = el ? getComputedStyle(el) : null;
    const tokens = {};
    for (const [name, variable] of Object.entries(TOKENS)) {
        tokens[name] = (style && style.getPropertyValue(variable).trim()) || "#8a93a2";
    }
    return tokens;
}

/** A colour with transparency, from #rrggbb. */
export function alpha(hex, a) {
    const h = (hex || "").replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((x) => x + x).join("") : h, 16);
    if (Number.isNaN(n)) {
        return hex;
    }
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
