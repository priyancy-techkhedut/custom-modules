/**
 * The check-out's choices, on the folio cards: Odoo's radio field (a selection, or a many2one and its domain) drawn
 * as one row of pills, or with option `as_select` as a plain select (a payment journal: there can be many).
 * With option `available_field`, only the values that comma-separated field lists are offered: the settle choice
 * (Pay Now, City Ledger, Leave Open, eWallet) shows only what this payer has, and an add-on that adds a choice
 * adds it to that field too.
 *
 * Fields on kanban cards are read-only in Odoo (cards open a form to be edited); these cards are the dialog's
 * lines, so the widget is editable whenever the dialog is.
 */
import { registry } from "@web/core/registry";
import { RadioField, radioField } from "@web/views/fields/radio/radio_field";

export class TkSettleChoiceField extends RadioField {
    static template = "tk_resort.SettleChoiceField";
    static props = {
        ...RadioField.props,
        availableField: { type: String, optional: true },
        asSelect: { type: Boolean, optional: true },
    };
    static defaultProps = {
        ...RadioField.defaultProps,
        orientation: "horizontal",
    };

    get isReadonly() {
        const root = this.props.record.model.root;
        return !root.isInEdition;
    }

    get available() {
        const raw = this.props.availableField && this.props.record.data[this.props.availableField];
        return typeof raw === "string" ? raw.split(",").filter(Boolean) : null;
    }

    get items() {
        const available = this.available;
        const items = super.items || [];
        // the choice already made always shows (an older value, or the list not computed yet)
        return available ? items.filter(([value]) => available.includes(value) || value === this.value) : items;
    }

    /** the select's value is a string: back to the item */
    onSelect(ev) {
        const item = this.items.find(([value]) => String(value) === ev.target.value);
        if (item) {
            this.onChange(item);
        } else if (this.type === "many2one") {
            this.props.record.update({ [this.props.name]: false });
        }
    }
}

export const tkSettleChoiceField = {
    ...radioField,
    component: TkSettleChoiceField,
    fieldDependencies: ({ options }) =>
        options.available_field ? [{ name: options.available_field, type: "char" }] : [],
    extractProps: (fieldInfo, dynamicInfo) => ({
        ...radioField.extractProps(fieldInfo, dynamicInfo),
        orientation: "horizontal",
        availableField: fieldInfo.options.available_field,
        asSelect: Boolean(fieldInfo.options.as_select),
    }),
};

registry.category("fields").add("tk_settle_choice", tkSettleChoiceField);
