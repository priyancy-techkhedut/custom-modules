import { Interaction } from "@web/public/interaction";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

import { htmlToElement, slideToggle, topBelowHeader, viewportWidth } from "./utils";

/**
 * Sidebar filter panel (accessories and vehicles): collapsible groups, the
 * inline toggle below 992px and, for the first panel of the page, the sticky
 * phone filter bar that opens the panel as a bottom sheet.
 * "Show results" / "Apply Filters" dispatch `hal-filters:apply` on the panel;
 * the page's filter interaction turns the selection into a URL.
 */
export class HalFilterPanel extends Interaction {
    static selector = ".hal-filter";
    dynamicContent = {
        ".hal-filter__head": { "t-on-click.withTarget": this.onGroupHead },
        "input[type=checkbox]": { "t-on-change": this.syncCount },
        _document: { "t-on-keyup": this.onKeyup },
        _window: { "t-on-resize": this.onResize },
    };

    setup() {
        this.isSheetPanel = document.querySelector(".hal-filter") === this.el;
        this.toggle = this.el.id && document.querySelector(`.hal-filter-toggle[aria-controls="${this.el.id}"]`);
        this.section = this.el.closest("section");
    }

    start() {
        if (this.toggle) {
            this.addListener(this.toggle, "click", () => {
                const open = !this.toggle.classList.contains("hal-is-open");
                this.toggle.classList.toggle("hal-is-open", open);
                this.el.classList.toggle("hal-is-open", open);
                this.toggle.setAttribute("aria-expanded", open ? "true" : "false");
            });
        }
        if (!this.isSheetPanel) {
            return;
        }
        const scope = this.el.closest(".hal-scope") || document.body;
        this.backdrop = htmlToElement('<div class="hal-sheet-backdrop"></div>');
        this.insert(this.backdrop, scope);
        const title = this.el.querySelector(".hal-filter__title");
        if (title) {
            const close = htmlToElement('<button type="button" class="hal-filter__close">'
                + '<svg width="13" height="13"><use href="#hal-i-close"/></svg></button>');
            close.setAttribute("aria-label", _t("Close filters"));
            this.insert(close, title);
        }
        const apply = htmlToElement('<div class="hal-filter__apply">'
            + '<button type="button" class="hal-btn hal-btn--outline" data-filter="reset"></button>'
            + '<button type="button" class="hal-btn hal-btn--red" data-filter="apply"></button></div>');
        apply.querySelector('[data-filter="reset"]').textContent = _t("Reset");
        apply.querySelector('[data-filter="apply"]').textContent = _t("Show results");
        this.insert(apply, this.el);
        // result count: server-side total when given, else the toolbar text, else the cards
        const count = this.el.dataset.halTotal
            || document.querySelector(".hal-toolbar__count")?.textContent.trim()
            || _t("%s vehicles", this.section ? this.section.querySelectorAll(".hal-vcard").length : 0);
        this.bar = htmlToElement('<div class="hal-filterbar"><span class="hal-filterbar__meta"></span>'
            + '<button type="button" class="hal-filterbar__btn"><svg width="15" height="15"><use href="#hal-i-sliders"/></svg>'
            + '<span class="hal-filterbar__label"></span><span class="hal-n" hidden=""></span></button></div>');
        this.bar.querySelector(".hal-filterbar__meta").textContent = count;
        this.bar.querySelector(".hal-filterbar__label").textContent = _t("Filters");
        const barBtn = this.bar.querySelector(".hal-filterbar__btn");
        barBtn.setAttribute("aria-controls", this.el.id);
        barBtn.setAttribute("aria-expanded", "false");
        this.insert(this.bar, scope);

        this.addListener(barBtn, "click", () => this.openSheet());
        this.addListener(this.backdrop, "click", () => this.closeSheet());
        this.addListener(this.el, "click", (ev) => {
            if (ev.target.closest(".hal-filter__close")) {
                this.closeSheet();
            } else if (ev.target.closest("[data-filter=apply]")) {
                this.closeSheet();
                this.el.dispatchEvent(new CustomEvent("hal-filters:apply", { bubbles: true }));
            } else if (ev.target.closest("[data-filter=reset]")) {
                this.el.querySelectorAll("input[type=checkbox]").forEach((b) => (b.checked = false));
                this.syncCount();
                this.el.dispatchEvent(new CustomEvent("hal-filters:reset", { bubbles: true }));
            }
        });
        if (window.IntersectionObserver && this.section) {
            const observer = new IntersectionObserver((entries) => {
                this.bar.classList.toggle("hal-is-hidden", !entries[0].isIntersecting);
            }, { rootMargin: "-80px 0px -60px 0px" });
            observer.observe(this.section);
            this.registerCleanup(() => observer.disconnect());
        }
        this.syncCount();
    }

    onGroupHead(ev, head) {
        const body = head.closest(".hal-filter__group")?.querySelector(".hal-filter__body");
        if (body) {
            slideToggle(body, 200);
        }
        head.querySelectorAll("svg use").forEach((use) => {
            const current = use.getAttribute("href");
            use.setAttribute("href", current === "#hal-i-chevron-up" ? "#hal-i-chevron-down" : "#hal-i-chevron-up");
        });
    }

    syncCount() {
        if (!this.isSheetPanel || !this.bar) {
            return;
        }
        const n = this.el.querySelectorAll("input[type=checkbox]:checked").length;
        const badge = this.bar.querySelector(".hal-n");
        badge.textContent = n;
        badge.hidden = n === 0;
        const toggleBadge = this.toggle?.querySelector(".hal-n");
        if (toggleBadge) {
            toggleBadge.textContent = `${n} active`;
            toggleBadge.hidden = n === 0;
        }
    }

    openSheet() {
        this.el.classList.add("hal-is-open", "hal-is-sheet");
        this.backdrop.classList.add("hal-is-visible");
        document.body.classList.add("hal-sheet-open");
        this.bar.querySelector(".hal-filterbar__btn").setAttribute("aria-expanded", "true");
    }

    closeSheet() {
        if (!this.backdrop) {
            return;
        }
        this.el.classList.remove("hal-is-open", "hal-is-sheet");
        this.backdrop.classList.remove("hal-is-visible");
        document.body.classList.remove("hal-sheet-open");
        this.bar.querySelector(".hal-filterbar__btn").setAttribute("aria-expanded", "false");
    }

    onKeyup(ev) {
        if (ev.key === "Escape") {
            this.closeSheet();
        }
    }

    onResize() {
        if (viewportWidth() > 991) {
            this.closeSheet();
        }
    }
}

/** Current listing URL without its "/page/N" suffix (keeps the language prefix). */
function listingUrl() {
    const url = new URL(window.location.href);
    url.pathname = url.pathname.replace(/\/page\/\d+\/?$/, "");
    url.search = "";
    url.hash = "";
    return url;
}

/**
 * "All …" box clears the group's specific boxes; a specific box clears "All …".
 * The listener belongs to the interaction (removed when it stops).
 */
function wireAllBoxes(interaction, selector) {
    const root = interaction.el;
    interaction.addListener(root, "change", (ev) => {
        const box = ev.target;
        if (!box.matches?.(selector)) {
            return;
        }
        if (box.value === "all") {
            if (box.checked) {
                root.querySelectorAll(selector).forEach((b) => b.value !== "all" && (b.checked = false));
            }
        } else if (box.checked) {
            const all = root.querySelector(`${selector}[value="all"]`);
            if (all) {
                all.checked = false;
            }
        }
    });
}

/** Accessories shop: sort / show / filters / price range / country -> /accessories?... */
export class HalShopFilters extends Interaction {
    static selector = "#hal-shop";
    dynamicSelectors = {
        ...this.dynamicSelectors,
        _shopLinks: () => document.querySelectorAll('a[href$="#hal-shop"]'),
    };
    dynamicContent = {
        "#hal-sort-select, #hal-show-select": { "t-on-change": this.apply },
        "#hal-country-select": { "t-on-change.withTarget": this.onCountry },
        "#hal-apply-filters": { "t-on-click.prevent": this.apply },
        _root: { "t-on-hal-filters:apply": this.apply },
        _shopLinks: { "t-on-click.withTarget": this.onShopLink },
    };

    start() {
        wireAllBoxes(this, ".hal-cat-checkbox");
        wireAllBoxes(this, ".hal-veh-checkbox");
        // CR34: opened at #hal-shop ("View All Accessories", "Reset Filters", a category tile, applied filters):
        // the browser's own jump left the filters and the count under the sticky header
        if (window.location.hash === "#hal-shop") {
            const place = () => window.scrollTo(0, topBelowHeader(this.el));
            if (document.readyState === "complete") {
                place();
            } else {
                this.addListener(window, "load", place, { once: true });
            }
        }
    }

    apply() {
        const url = listingUrl();
        const params = url.searchParams;
        const q = new URLSearchParams(window.location.search).get("q");
        if (q) {
            params.set("q", q);
        }
        const sort = this.el.querySelector("#hal-sort-select");
        const show = this.el.querySelector("#hal-show-select");
        if (sort) {
            params.set("sort_by", sort.value);
        }
        if (show) {
            params.set("show", show.value);
        }
        this.el.querySelectorAll(".hal-cat-checkbox:checked").forEach((b) => b.value !== "all" && params.append("category_id", b.value));
        this.el.querySelectorAll(".hal-veh-checkbox:checked").forEach((b) => b.value !== "all" && params.append("vehicle_id", b.value));
        // no parameter = in stock (the page opens like that, as in the design); none or both = all
        const avail = [...this.el.querySelectorAll(".hal-avail-checkbox:checked")].map((b) => b.value);
        if (avail.length !== 1) {
            params.set("availability", "all");
        } else if (avail[0] !== "in_stock") {
            params.set("availability", avail[0]);
        }
        const range = this.el.querySelector(".hal-price-range");
        if (range && range.dataset.valueMin !== undefined) {
            const lo = Number(range.dataset.valueMin);
            const hi = Number(range.dataset.valueMax);
            if (lo > Number(range.dataset.min) || hi < Number(range.dataset.max)) {
                params.set("price_min", lo);
                params.set("price_max", hi);
            }
        }
        url.hash = "hal-shop";
        window.location.assign(url.toString());
    }

    /** CR34: a link to the shop of the page already open (e.g. "View All Accessories" without filters) only
     * scrolls: below the sticky header, not under it like the browser's own jump. */
    onShopLink(ev, link) {
        const url = new URL(link.href, window.location.href);
        if (url.pathname === window.location.pathname && url.search === window.location.search) {
            ev.preventDefault();
            window.history.replaceState(window.history.state, "", url.hash);
            window.scrollTo({ top: topBelowHeader(this.el), behavior: "smooth" });
        }
    }

    /** "Country": switch to that country's price list (server route keeps the filters). */
    onCountry(ev, select) {
        if (select.value) {
            window.location.assign(select.value);
        }
    }
}

/** Vehicles listing: seating / type / chassis filters -> /vehicles?seat_id=..&type_id=..&chassis_id=.. */
export class HalVehicleFilters extends Interaction {
    static selector = "#hal-vehicleFilters";
    dynamicContent = {
        "#hal-vehicle-apply": { "t-on-click.prevent": this.apply },
        _root: { "t-on-hal-filters:apply": this.apply },
    };

    start() {
        for (const name of ["seat_id", "type_id", "chassis_id"]) {
            wireAllBoxes(this, `.hal-vfilter--${name}`);
        }
    }

    apply() {
        const url = listingUrl();
        this.el.querySelectorAll(".hal-vfilter:checked").forEach((b) => b.value !== "all" && url.searchParams.append(b.name, b.value));
        window.location.assign(url.toString());
    }
}

/** Vehicle comparison: choosing a vehicle updates the table. */
export class HalComparePick extends Interaction {
    static selector = ".hal-compare-pick";
    dynamicContent = {
        "select": { "t-on-change": () => this.el.requestSubmit() },
    };
}

/**
 * Two-handle price range (replaces the jQuery UI slider with the same DOM).
 * data-min / data-max: bounds; data-current-min / data-current-max: selection;
 * data-prefix / data-suffix: label formatting. The selection is mirrored in
 * data-value-min / data-value-max for the shop filters.
 */
export class HalPriceRange extends Interaction {
    static selector = ".hal-price-range";

    setup() {
        const d = this.el.dataset;
        this.min = parseInt(d.min, 10) || 0;
        this.max = parseInt(d.max, 10) || 5000000;
        const lo = parseInt(d.currentMin, 10);
        const hi = parseInt(d.currentMax, 10);
        this.values = [isNaN(lo) ? this.min : lo, isNaN(hi) ? this.max : hi];
        this.prefix = d.prefix || "";
        this.suffix = d.suffix || "";
        const vals = this.el.parentElement.querySelector(".hal-vals");
        this.loEl = vals?.querySelector(".hal-lo");
        this.hiEl = vals?.querySelector(".hal-hi");
        this.active = null;
    }

    start() {
        const classes = ["hal-ui-slider", "hal-ui-slider-horizontal", "hal-ui-widget", "hal-ui-widget-content", "hal-ui-corner-all"];
        this.el.classList.add(...classes);
        this.registerCleanup(() => this.el.classList.remove(...classes));
        this.range = htmlToElement('<div class="hal-ui-slider-range hal-ui-widget-header hal-ui-corner-all"></div>');
        this.handles = [0, 1].map(() =>
            htmlToElement('<span class="hal-ui-slider-handle hal-ui-state-default hal-ui-corner-all" tabindex="0"></span>'));
        this.insert(this.range, this.el);
        this.handles.forEach((h) => this.insert(h, this.el));
        this.render();

        this.addListener(this.el, "pointerdown", (ev) => {
            ev.preventDefault();
            const value = this.valueAt(ev.clientX);
            this.active = ev.target.classList.contains("hal-ui-slider-handle")
                ? this.handles.indexOf(ev.target)
                : (Math.abs(value - this.values[0]) <= Math.abs(value - this.values[1]) ? 0 : 1);
            this.el.setPointerCapture(ev.pointerId);
            this.handles[this.active].focus();
            this.slide(value);
        });
        this.addListener(this.el, "pointermove", (ev) => this.active !== null && this.slide(this.valueAt(ev.clientX)));
        const stop = () => { this.active = null; };
        this.addListener(this.el, "pointerup", stop);
        this.addListener(this.el, "pointercancel", stop);
        this.handles.forEach((h, i) => this.addListener(h, "keydown", (ev) => {
            const step = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[ev.key];
            const jump = { Home: this.min, End: this.max }[ev.key];
            if (step === undefined && jump === undefined) {
                return;
            }
            ev.preventDefault();
            this.active = i;
            this.slide(jump !== undefined ? jump : this.values[i] + step * Math.max(1, Math.round((this.max - this.min) / 100)));
            this.active = null;
        }));
    }

    valueAt(clientX) {
        const rect = this.el.getBoundingClientRect();
        const ratio = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
        return Math.round(this.min + ratio * (this.max - this.min));
    }

    slide(value) {
        const i = this.active;
        value = Math.min(this.max, Math.max(this.min, value));
        value = i === 0 ? Math.min(value, this.values[1]) : Math.max(value, this.values[0]);
        this.values[i] = value;
        this.render();
        if (this.loEl) {
            this.loEl.textContent = this.prefix + this.values[0].toLocaleString() + this.suffix;
        }
        if (this.hiEl) {
            this.hiEl.textContent = this.prefix + this.values[1].toLocaleString() + this.suffix;
        }
    }

    render() {
        const pct = (v) => ((v - this.min) / ((this.max - this.min) || 1)) * 100;
        const [a, b] = this.values.map(pct);
        this.range.style.left = `${a}%`;
        this.range.style.width = `${b - a}%`;
        this.handles[0].style.left = `${a}%`;
        this.handles[1].style.left = `${b}%`;
        this.el.dataset.valueMin = this.values[0];
        this.el.dataset.valueMax = this.values[1];
    }
}

registry
    .category("public.interactions")
    .add("tk_hal_website.filter_panel", HalFilterPanel)
    .add("tk_hal_website.shop_filters", HalShopFilters)
    .add("tk_hal_website.vehicle_filters", HalVehicleFilters)
    .add("tk_hal_website.compare_pick", HalComparePick)
    .add("tk_hal_website.price_range", HalPriceRange);
