/**
 * New Booking, as room cards: the wizard's options (one per unit type and rate plan) grouped into a card per unit
 * type, its photo and facts, its rate plans with their price and a − n + stepper, the plans that cannot be sold
 * folded with their reason, the free units to pick once a plan is chosen, and a basket with the total at the bottom.
 * The quantities are the options' own (the wizard books them: Book & Confirm, Hold, Save as Quotation).
 */
import { Component, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { formatMonetary } from "@web/views/fields/formatters";
import { m2oId, m2oName } from "@tk_resort/utils/m2o";

export class TkBookingOptions extends Component {
    static template = "tk_resort.BookingOptions";
    static props = { ...standardFieldProps };

    setup() {
        this.state = useState({ availableOnly: false, sort: "recommended", open: {} });
    }

    /** For the template: the name of a many2one value, whatever the version. */
    m2oName(value) {
        return m2oName(value);
    }

    get options() {
        return this.props.record.data[this.props.name].records;
    }

    get currencyId() {
        return m2oId(this.options[0]?.data.currency_id);
    }

    money(value) {
        return formatMonetary(value, { currencyId: this.currencyId });
    }

    /** A card per unit type (and property, booking for every property), in the server's order: bookable first. */
    get cards() {
        const byKey = new Map();
        for (const option of this.options) {
            const data = option.data;
            const key = `${m2oId(data.property_id)}-${m2oId(data.unit_type_id)}`;
            if (!byKey.has(key)) {
                byKey.set(key, {
                    key, data, property: m2oName(data.property_id), plans: [], closed: [],
                });
            }
            const card = byKey.get(key);
            (data.bookable ? card.plans : card.closed).push(option);
        }
        let cards = [...byKey.values()];
        for (const card of cards) {
            if (this.state.sort === "price") {
                card.plans.sort((a, b) => a.data.total - b.data.total);
            }  // else the resort's own order of its rate plans
            card.from = card.plans.length ? Math.min(...card.plans.map((option) => option.data.avg_night)) : null;
            card.chosen = card.plans.reduce((sum, option) => sum + option.data.quantity, 0);
        }
        if (this.state.availableOnly) {
            cards = cards.filter((card) => card.plans.length);
        }
        if (this.state.sort === "price") {
            cards.sort((a, b) => (a.from ?? Infinity) - (b.from ?? Infinity));
        }
        return cards;
    }

    get multiProperty() {
        return new Set(this.options.map((option) => m2oId(option.data.property_id))).size > 1;
    }

    /** The cheapest stay that can be sold: a "Best price" mark. */
    get bestId() {
        const bookable = this.options.filter((option) => option.data.bookable);
        if (bookable.length < 2) {
            return null;
        }
        return bookable.reduce((best, option) => (option.data.total < best.data.total ? option : best)).id;
    }

    get countLabel() {
        const count = this.cards.length;
        return count === 1 ? _t("1 to choose from") : _t("%(count)s to choose from", { count });
    }

    closedLabel(card) {
        return _t("Not available (%(count)s)", { count: card.closed.length });
    }

    get chosenLabel() {
        const units = this.summary.units;
        return units === 1 ? _t("1 unit chosen") : _t("%(count)s units chosen", { count: units });
    }

    get summary() {
        const lines = this.options.filter((option) => option.data.quantity > 0);
        return {
            lines,
            units: lines.reduce((sum, option) => sum + option.data.quantity, 0),
            total: lines.reduce((sum, option) => sum + option.data.quantity * option.data.total, 0),
        };
    }

    photo(card) {
        return card.data.has_photo
            ? `/web/image/tk.resort.unit.type/${m2oId(card.data.unit_type_id)}/image_512`
            : false;
    }

    photoStyle(card) {
        const url = this.photo(card);
        return url ? `background-image: url('${url}')` : "";
    }

    facts(card) {
        const facts = [];
        if (card.data.bed_setup) {
            facts.push({ icon: "fa-bed", text: card.data.bed_setup });
        }
        if (card.data.max_occupancy) {
            facts.push({ icon: "fa-user", text: _t("up to %(count)s", { count: card.data.max_occupancy }) });
        }
        return facts;
    }

    freeLabel(card) {
        const free = card.data.free;
        if (!free) {
            return _t("Sold out");
        }
        return free === 1 ? _t("1 left") : _t("%(count)s free", { count: free });
    }

    taxLabel(option) {
        return option.data.tourist_tax
            ? _t("incl. %(tax)s tax", { tax: this.money(option.data.tourist_tax) })
            : _t("total");
    }

    // ------------------------------------------------------------------ choosing

    /** How many more of this unit type can still be booked (the plans of a type share its free units). */
    left(card) {
        return Math.max(0, card.data.free - card.chosen);
    }

    async step(option, card, delta) {
        const quantity = Math.max(0, option.data.quantity + delta);
        if (delta > 0 && this.left(card) <= 0) {
            return;
        }
        const units = option.data.unit_ids.records;
        if (quantity < units.length) {
            // fewer than the units picked: the last one picked goes back
            await option.data.unit_ids.addAndRemove({ remove: [units[units.length - 1].resId] });
        }
        await option.update({ quantity });
    }

    isPicked(option, unit) {
        return option.data.unit_ids.records.some((record) => record.resId === unit.resId);
    }

    /** A unit given now: it counts as one booked (picking more units books more). */
    async togglePick(option, card, unit) {
        if (this.isPicked(option, unit)) {
            await option.data.unit_ids.addAndRemove({ remove: [unit.resId] });
            return;
        }
        const picked = option.data.unit_ids.records.length + 1;
        if (picked > option.data.quantity) {
            if (this.left(card) <= 0) {
                return;
            }
            await option.update({ quantity: picked });
        }
        await option.data.unit_ids.addAndRemove({ add: [unit.resId] });
    }

    /** The free units not already picked on another plan of the same type. */
    pickable(option, card) {
        const elsewhere = new Set(
            card.plans.filter((other) => other !== option)
                .flatMap((other) => other.data.unit_ids.records.map((record) => record.resId))
        );
        return option.data.free_unit_ids.records.filter((unit) => !elsewhere.has(unit.resId));
    }

    async clear() {
        for (const option of this.summary.lines) {
            const units = option.data.unit_ids.records.map((record) => record.resId);
            if (units.length) {
                await option.data.unit_ids.addAndRemove({ remove: units });
            }
            await option.update({ quantity: 0 });
        }
    }

    toggleClosed(card) {
        this.state.open[card.key] = !this.state.open[card.key];
    }
}

export const tkBookingOptions = {
    component: TkBookingOptions,
    displayName: _t("Room cards"),
    supportedTypes: ["one2many"],
    useSubView: true,
};

registry.category("fields").add("tk_booking_options", tkBookingOptions);

/** − n + for a small number (adults, children). */
export class TkStepper extends Component {
    static template = "tk_resort.Stepper";
    static props = { ...standardFieldProps, min: { type: Number, optional: true }, max: { type: Number, optional: true } };
    static defaultProps = { min: 0, max: 99 };

    get value() {
        return this.props.record.data[this.props.name] || 0;
    }

    set(value) {
        if (!this.props.readonly && value >= this.props.min && value <= this.props.max) {
            this.props.record.update({ [this.props.name]: value });
        }
    }
}

registry.category("fields").add("tk_stepper", {
    component: TkStepper,
    displayName: _t("Stepper"),
    supportedTypes: ["integer"],
    extractProps: ({ options }) => ({ min: options.min, max: options.max }),
});