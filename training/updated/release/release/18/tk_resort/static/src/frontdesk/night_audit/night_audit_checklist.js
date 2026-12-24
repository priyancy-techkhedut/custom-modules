/**
 * The night audit wizard as a checklist: the property and the day to close on top, then what blocks the close
 * (departures not checked out, each stay with a button to open it) and what the close will do (arrivals that become
 * no-shows, holds released, tonight's accommodation and tourist tax posted), each green, amber or coral. The
 * wizard's own footer keeps the "Close the Day" button (shown only when nothing blocks) and its confirmation.
 */
import { Component, onPatched, onWillStart, status, useState } from "@odoo/owl";
import { formatCurrency } from "@web/core/currency";
import { deserializeDate } from "@web/core/l10n/dates";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

export class TkNightAuditChecklist extends Component {
    static template = "tk_resort.NightAuditChecklist";
    static props = { ...standardWidgetProps };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        this.state = useState({ data: null });
        onWillStart(async () => {
            // several properties: the wizard's own field above names (and changes) the property
            this.multiProperty = await user.hasGroup("tk_resort.group_tk_resort_multi_property");
            await this.load();
        });
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                this.load();
            }
        });
    }

    /** Another property chosen in the wizard: the checklist follows. */
    signature() {
        const data = this.props.record.data;
        return JSON.stringify([this.propertyId, String(data.business_date)]);
    }

    /** The property chosen in the wizard (a many2one is an {id, display_name} or an [id, name], by version). */
    get propertyId() {
        const value = this.props.record.data.property_id;
        if (Array.isArray(value)) {
            return value[0];
        }
        return value?.id ?? (typeof value === "number" ? value : false);
    }

    async load() {
        this.loaded = this.signature();
        // no property known here: the server answers for the user's own property
        const data = await this.orm.call("tk.resort.night.audit", "tk_checklist", [this.propertyId || false]);
        if (status(this) !== "destroyed") {
            this.state.data = data;
        }
    }

    // ------------------------------------------------------------------ words

    money(amount) {
        return formatCurrency(amount || 0, this.state.data.currency_id);
    }

    day(value, long = false) {
        if (!value) {
            return "";
        }
        const options = long
            ? { weekday: "long", day: "numeric", month: "long", year: "numeric" }
            : { weekday: "short", day: "numeric", month: "short" };
        return deserializeDate(value).toLocaleString(options);
    }

    get kicker() {
        return this.multiProperty ? _t("Night audit") : this.state.data.property.name;
    }

    get titleLabel() {
        return _t("Close %(date)s", { date: this.day(this.state.data.date, true) });
    }

    get nextDayLabel() {
        return _t("The business date then moves to %(date)s.", { date: this.day(this.state.data.next_date) });
    }

    get barWidth() {
        return Math.min(this.state.data.in_house.occupancy || 0, 100);
    }

    get occupancyLabel() {
        const house = this.state.data.in_house;
        return _t("%(units)s of %(total)s units · %(rate)s%", {
            units: house.units,
            total: house.total_units,
            rate: house.occupancy,
        });
    }

    get ready() {
        return !this.state.data.blocked;
    }

    get statusLabel() {
        const count = this.state.data.departures.count;
        if (!count) {
            return _t("Ready to close");
        }
        return count === 1 ? _t("1 stay blocks the close") : _t("%(count)s stays block the close", { count });
    }

    /** The checklist rows: key, tone (done, warn, block), icon, title, badge, detail, stays (and how many more). */
    get items() {
        const d = this.state.data;
        const list = (group) => ({ stays: group.stays, more: group.count - group.stays.length });
        const dep = d.departures.count;
        const arr = d.arrivals.count;
        const holds = d.holds.count;
        const house = d.in_house;
        const tax = d.tourist_tax;
        let houseDetail = _t("No unit is occupied tonight.");
        if (house.units) {
            houseDetail = house.nights
                ? _t("Tonight's accommodation is posted to the folios: about %(amount)s.", {
                      amount: this.money(house.amount),
                  })
                : _t("Tonight's accommodation is already posted.");
        }
        let taxDetail = "";
        if (tax.count) {
            taxDetail = tax.count === 1
                ? _t("1 posting, on the guests' folios.")
                : _t("%(count)s postings, on the guests' folios.", { count: tax.count });
        }
        return [
            {
                key: "departures",
                tone: dep ? "block" : "done",
                icon: "fa-sign-out",
                title: !dep
                    ? _t("Every departure has checked out")
                    : dep === 1
                      ? _t("1 departure not checked out")
                      : _t("%(count)s departures not checked out", { count: dep }),
                badge: dep ? _t("Blocks the close") : _t("Done"),
                detail: dep ? _t("Check out or extend these stays: the day cannot close before.") : "",
                open: true,
                ...list(d.departures),
            },
            {
                key: "arrivals",
                tone: arr ? "warn" : "done",
                icon: "fa-sign-in",
                title: !arr
                    ? _t("Every arrival has checked in")
                    : arr === 1
                      ? _t("1 arrival not checked in")
                      : _t("%(count)s arrivals not checked in", { count: arr }),
                badge: !arr ? _t("Done") : d.auto_no_show ? _t("Become no-shows") : _t("Stay confirmed"),
                detail: !arr
                    ? ""
                    : d.auto_no_show
                      ? _t("Check them in now if they are here; the others become no-shows and the policy's fee is posted.")
                      : _t("Check them in now if they are here; the others stay confirmed (no-shows are off for this property)."),
                ...list(d.arrivals),
            },
            {
                key: "holds",
                tone: holds ? "warn" : "done",
                icon: "fa-hourglass-half",
                title: !holds
                    ? _t("No hold to release")
                    : holds === 1
                      ? _t("1 hold to release")
                      : _t("%(count)s holds to release", { count: holds }),
                badge: holds ? _t("Released") : _t("Done"),
                detail: holds ? _t("Their units are freed; the bookings go back to quotations.") : "",
                ...list(d.holds),
            },
            {
                key: "in_house",
                tone: "done",
                icon: "fa-bed",
                title: !house.units
                    ? _t("No unit in house")
                    : house.units === 1
                      ? _t("1 unit in house")
                      : _t("%(count)s units in house", { count: house.units }),
                badge: house.nights ? _t("Posted at close") : _t("Nothing to post"),
                detail: houseDetail,
                stays: [],
                more: 0,
            },
            {
                key: "tourist_tax",
                tone: "done",
                icon: "fa-university",
                title: tax.count
                    ? _t("Tourist tax of about %(amount)s", { amount: this.money(tax.amount) })
                    : _t("No tourist tax tonight"),
                badge: tax.count ? _t("Posted at close") : _t("Nothing to post"),
                detail: taxDetail,
                stays: [],
                more: 0,
            },
        ];
    }

    moreLabel(count) {
        return count === 1 ? _t("and 1 more") : _t("and %(count)s more", { count });
    }

    stayDates(stay) {
        return _t("%(from)s → %(to)s", { from: this.day(stay.date_from), to: this.day(stay.date_to) });
    }

    openLabel(stay) {
        return _t("Open %(name)s", { name: stay.name });
    }

    // ------------------------------------------------------------------ doing

    /** The stay's form in place of the wizard (the dialog closes): check out, extend, check in, then back. */
    openStay(stay) {
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "tk.resort.reservation",
            res_id: stay.id,
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("view_widgets").add("tk_night_audit_checklist", {
    component: TkNightAuditChecklist,
    fieldDependencies: [
        { name: "property_id", type: "many2one", relation: "tk.resort.property" },
        { name: "business_date", type: "date" },
    ],
});