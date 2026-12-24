/**
 * Marks the page while Advance Reordering is the open app, so reorder_app.scss gives Odoo's own buttons, tabs and counters
 * the colours of the app there, and nowhere else.
 */
import { registry } from "@web/core/registry";

registry.category("services").add("tk_reorder_app", {
    dependencies: ["menu"],
    start(env, { menu }) {
        const update = () => document.documentElement.classList.toggle(
            "o_tkr_app", menu.getCurrentApp()?.xmlid === "tk_advance_reordering.menu_tk_reorder_root");
        env.bus.addEventListener("MENUS:APP-CHANGED", update);
        update();
    },
});
