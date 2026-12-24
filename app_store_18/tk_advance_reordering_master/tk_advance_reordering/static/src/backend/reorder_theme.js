/**
 * The Advance Reordering palette (Settings > Advance Reordering > Theme) on the back office: the app's own
 * screens read the --tkr-* values. The dark variant is used when Odoo is in dark mode.
 */
import { session } from "@web/session";

export const PALETTES = {
    // light: main, second, page, surface, surface 2, surface 3, text, muted text, line · dark: main, second
    reorder: { label: "Reordering Violet", light: ["#5B45D9", "#8B6CF0", "#F8F7FD", "#FFFFFF", "#F9F8FE", "#F2F0FB", "#14112B", "#6B6785", "#E5E2F3"], dark: ["#8B74F5", "#C4B5FD"] },
    evergreen: { label: "Evergreen", light: ["#059669", "#0D9488", "#F6FBF9", "#FFFFFF", "#F7FAF9", "#EFF5F2", "#0B1A14", "#5B7268", "#DCE7E2"], dark: ["#10B981", "#2DD4BF"] },
    azure: { label: "Azure", light: ["#2563EB", "#06B6D4", "#F8FAFC", "#FFFFFF", "#F9FAFB", "#F3F4F6", "#111827", "#6B7280", "#E5E7EB"], dark: ["#3B82F6", "#22D3EE"] },
    iris: { label: "Iris", light: ["#4F46E5", "#7C3AED", "#F8FAFC", "#FFFFFF", "#F9FAFB", "#F3F4F6", "#111827", "#6B7280", "#E5E7EB"], dark: ["#6366F1", "#A78BFA"] },
    orchid: { label: "Orchid", light: ["#7C3AED", "#DB2777", "#FAF8FC", "#FFFFFF", "#FBF9FD", "#F4EFF8", "#160B1F", "#6B5B78", "#E7DCEF"], dark: ["#A78BFA", "#F472B6"] },
    graphite: { label: "Graphite", light: ["#475569", "#4F46E5", "#F8FAFC", "#FFFFFF", "#F8FAFC", "#F1F5F9", "#0F172A", "#64748B", "#E2E8F0"], dark: ["#818CF8", "#38BDF8"] },
    ember: { label: "Ember", light: ["#EA580C", "#E11D48", "#FDF9F6", "#FFFFFF", "#FDFAF8", "#F8F0EB", "#1C1008", "#7A6157", "#EEE0D8"], dark: ["#FB923C", "#FB7185"] },
};
const DARK_BASE = ["#0A0C10", "#12151C", "#171A22", "#1F232D", "#E5E7EB", "#9099A9", "#262B35"];

/** The CSS values of a palette for the Settings preview (the server makes the real ones, with the contrast checks). */
export function previewVars(key, custom1, custom2, dark) {
    const pal = PALETTES[key] || PALETTES.graphite;
    const custom = !PALETTES[key];
    const values = dark ? pal.dark.concat(DARK_BASE) : pal.light;
    const names = ["ac", "ac2", "bg", "surf", "surf2", "surf3", "ink", "mut", "line"];
    const colors = values.slice();
    if (custom) {
        colors[0] = custom1 || colors[0];
        colors[1] = custom2 || colors[1];
    }
    return names.map((name, i) => "--tkr-" + name + ": " + colors[i] + ";").join(" ");
}

const theme = session.tk_reorder_theme;
if (theme) {
    // both colour sets go on the page; reorder_theme.scss picks the dark set in Odoo's dark stylesheet only, so the
    // choice never depends on when this script runs
    const names = {
        primary: "ac", primary2: "ac2", on_primary: "on-ac", primary_text: "ac-text", bg: "bg", surf: "surf",
        surf2: "surf2", surf3: "surf3", ink: "ink", muted: "mut", line: "line",
    };
    const root = document.documentElement.style;
    for (const [mode, tokens] of [["l", theme.light], ["d", theme.dark]]) {
        for (const [name, value] of Object.entries(tokens)) {
            root.setProperty("--tkr-" + mode + "-" + (names[name] || name), value);
        }
        // Odoo's links read an "r, g, b" triplet
        const hex = tokens.primary_text.replace("#", "");
        root.setProperty("--tkr-" + mode + "-ac-text-rgb",
            [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(", "));
    }
    document.documentElement.classList.toggle("o_tkr_no_motion", !theme.motion);
}
