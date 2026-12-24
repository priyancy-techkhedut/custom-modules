/**
 * The folio's postings, still Odoo's editable list: a line per day (its date, how many postings, their total)
 * before the postings of that day, each posting's kind as a small pill with an icon, corrections and corrected
 * postings marked, invoiced ones muted with a lock. Sorting by another column drops the day lines.
 */
import { Component } from "@odoo/owl";
import { formatCurrency } from "@web/core/currency";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { SelectionField, selectionField } from "@web/views/fields/selection/selection_field";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";
import { ListRenderer } from "@web/views/list/list_renderer";

const SOURCE_ICONS = {
    room: "fa-bed",
    package: "fa-cutlery",
    tourist_tax: "fa-university",
    outlet: "fa-glass",
    extra: "fa-shopping-basket",
    fee: "fa-exclamation-circle",
    adjustment: "fa-undo",
};

function sameDay(a, b) {
    return (!a && !b) || (a && b && a.toISODate() === b.toISODate());
}

export class TkPostingsListRenderer extends ListRenderer {
    static rowsTemplate = "tk_resort.PostingsListRenderer.Rows";

    /** Day lines only in the list's own order (by date), not when sorted by another column. */
    get byDay() {
        const orderBy = this.props.list.orderBy || [];
        return !orderBy.length || orderBy[0].name === "date";
    }

    /** The line above a day's first posting: its date, how many postings, their total. */
    dayHeader(record, index) {
        if (!this.byDay) {
            return null;
        }
        const records = this.props.list.records;
        const date = record.data.date;
        if (index > 0 && sameDay(records[index - 1].data.date, date)) {
            return null;
        }
        let count = 0;
        let total = 0;
        for (let i = index; i < records.length && sameDay(records[i].data.date, date); i++) {
            count++;
            total += records[i].data.price_total || 0;
        }
        return {
            label: date ? date.toLocaleString({ weekday: "long", day: "numeric", month: "long" }) : _t("New"),
            count: count === 1 ? _t("1 posting") : _t("%(count)s postings", { count }),
            total: formatCurrency(total, record.data.currency_id?.id),
        };
    }

    getRowClass(record) {
        const classes = [super.getRowClass(record)];
        if (record.data.source === "adjustment") {
            classes.push("o_tk_posting_correction");
        }
        if (record.data.is_corrected) {
            classes.push("o_tk_posting_corrected");
        }
        if (record.data.invoiced) {
            classes.push("o_tk_posting_invoiced");
        }
        return classes.join(" ");
    }
}

export class TkFolioPostingsField extends X2ManyField {
    static components = { ...X2ManyField.components, ListRenderer: TkPostingsListRenderer };
}

registry.category("fields").add("tk_folio_postings", {
    ...x2ManyField,
    component: TkFolioPostingsField,
    additionalClasses: ["o_field_one2many", "o_tk_postings"],
});

/** A posting's kind: an icon and its name in a soft pill; marks a corrected posting and an invoiced one. In a
 * row being edited: Odoo's selection. */
export class TkPostingSourceField extends Component {
    static template = "tk_resort.PostingSourceField";
    static components = { SelectionField };
    static props = { ...SelectionField.props };

    get value() {
        return this.props.record.data[this.props.name];
    }

    get label() {
        const options = this.props.record.fields[this.props.name].selection || [];
        return (options.find(([key]) => key === this.value) || [false, ""])[1];
    }

    get icon() {
        return SOURCE_ICONS[this.value] || "fa-circle-o";
    }

    get invoicedLabel() {
        return _t("Invoiced");
    }
}

registry.category("fields").add("tk_posting_source", {
    ...selectionField,
    component: TkPostingSourceField,
    listViewWidth: [150, 190],
});
