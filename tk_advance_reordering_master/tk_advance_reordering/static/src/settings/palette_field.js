/**
 * Settings > Advance Reordering > Theme: one card per palette (main, second and page colour), Custom last, and a light and
 * a dark preview of the choice.
 */
import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { PALETTES, previewVars } from "../backend/reorder_theme";

export class ReorderPaletteField extends Component {
    static template = "tk_advance_reordering.PaletteField";
    static props = {
        ...standardFieldProps,
        color: { type: String, optional: true },
        color2: { type: String, optional: true },
        sameAsApp: { type: Boolean, optional: true },
    };

    get fieldNames() {
        return [this.props.color || "tk_reorder_theme_color", this.props.color2 || "tk_reorder_theme_color2"];
    }

    /** The key and colours the previews show: "Same as the app" shows the app's own choice. */
    get shown() {
        const data = this.props.record.data;
        if (this.value === "app") {
            return [data.tk_reorder_theme_preset, data.tk_reorder_theme_color, data.tk_reorder_theme_color2];
        }
        const [c1, c2] = this.fieldNames;
        return [this.value, data[c1], data[c2]];
    }

    get value() {
        return this.props.record.data[this.props.name];
    }

    get cards() {
        const data = this.props.record.data;
        const [c1, c2] = this.fieldNames;
        const cards = Object.entries(PALETTES).map(([key, pal]) => ({
            key, label: pal.label, swatches: pal.light.slice(0, 3),
        }));
        cards.push({
            key: "custom", label: _t("Custom"),
            swatches: [data[c1] || "#475569", data[c2] || "#4F46E5", "#F8FAFC"],
        });
        if (this.props.sameAsApp) {
            const app = PALETTES[data.tk_reorder_theme_preset];
            cards.unshift({
                key: "app", label: _t("Same as the app"),
                swatches: app ? app.light.slice(0, 3) : [data.tk_reorder_theme_color, data.tk_reorder_theme_color2, "#F8FAFC"],
            });
        }
        return cards;
    }

    get previews() {
        const [key, c1, c2] = this.shown;
        return [false, true].map((dark) => ({
            key: dark ? "dark" : "light",
            label: dark ? _t("Dark") : _t("Light"),
            style: previewVars(key, c1, c2, dark),
        }));
    }

    swatchStyle(color) {
        return "background-color: " + color + ";";
    }

    pick(key) {
        if (!this.props.readonly) {
            this.props.record.update({ [this.props.name]: key });
        }
    }
}

registry.category("fields").add("tk_reorder_palette", {
    component: ReorderPaletteField,
    displayName: _t("Reordering colours"),
    supportedTypes: ["selection"],
    extractProps: ({ options }) => ({ color: options.color, color2: options.color2, sameAsApp: options.same_as_app }),
});
