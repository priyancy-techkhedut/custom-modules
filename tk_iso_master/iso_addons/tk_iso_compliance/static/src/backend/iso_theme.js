/**
 * The company's ISO palette (Settings > ISO Compliance > Look) for the app's own back-office screens: they read the
 * --tki-* values. The dark variant is used when Odoo is in dark mode. Odoo's own screens never use them.
 */
import { session } from "@web/session";

const theme = session.tk_iso_theme;
if (theme) {
    const scheme = getComputedStyle(document.documentElement).getPropertyValue("--o-webclient-color-scheme").trim();
    const colors = scheme === "dark" ? theme.dark : theme.light;
    const root = document.documentElement.style;
    const names = {
        primary: "ac", primary2: "ac2", on_primary: "on-ac", primary_text: "ac-text", bg: "bg", surf: "surf",
        surf2: "surf2", surf3: "surf3", ink: "ink", muted: "mut", line: "line",
    };
    for (const [key, name] of Object.entries(names)) {
        root.setProperty("--tki-" + name, colors[key]);
    }
    document.documentElement.classList.toggle("o_tk_iso_no_motion", !theme.motion);
}
