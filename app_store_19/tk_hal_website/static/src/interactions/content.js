import { Interaction } from "@web/public/interaction";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

import { animateScrollTo, escapeHtml, topBelowHeader } from "./utils";

/**
 * Tab strips (home featured products, vehicle / accessory detail panels):
 * switching panes inside the closest section, "more" fade while a tab is out
 * of reach, and a tapped tab scrolls itself fully into view on phones.
 */
export class HalTabs extends Interaction {
    static selector = ".hal-tabs";
    dynamicContent = {
        _root: {
            "t-on-scroll": this.syncFade,
            "t-att-class": () => ({ "hal-has-more": this.hasMore }),
        },
        ".hal-tabs__link": { "t-on-click.prevent.withTarget": this.onTabClick },
        _window: { "t-on-resize": this.syncFade },
    };

    setup() {
        this.hasMore = false;
        const links = this.el.querySelectorAll(".hal-tabs__link");
        this.last = links[links.length - 1] || this.el.lastElementChild;
    }

    start() {
        this.syncFade();
        this.updateContent();
    }

    syncFade() {
        this.hasMore = !!this.last
            && this.last.getBoundingClientRect().right > this.el.getBoundingClientRect().right + 1;
    }

    onTabClick(ev, link) {
        const r = link.getBoundingClientRect();
        const b = this.el.getBoundingClientRect();
        if (r.right > b.right) {
            this.el.scrollLeft += r.right - b.right + 20;
        } else if (r.left < b.left) {
            this.el.scrollLeft -= b.left - r.left + 20;
        }
        const scope = this.el.closest("section") || document;
        scope.querySelectorAll(".hal-tabs__link").forEach((l) => l.classList.remove("hal-is-active"));
        link.classList.add("hal-is-active");
        scope.querySelectorAll(".hal-tabpane").forEach((p) => p.classList.remove("hal-is-active"));
        const target = link.dataset.tab && scope.querySelector(link.dataset.tab);
        if (target) {
            target.classList.add("hal-is-active");
            // a carousel measured while its pane was hidden must re-measure now
            target.querySelectorAll(".hal-owl-carousel").forEach((c) =>
                c.dispatchEvent(new CustomEvent("hal-carousel:refresh")));
        }
        this.syncFade();
    }
}

/** Phone position dots under the CSS scroll-snap card rows (not the blog list: a column on phones). */
export class HalScrollDots extends Interaction {
    static selector = ".hal-vehgrid, .hal-bloggrid:not(.hal-npblog__grid), .hal-vehgrid-row";
    dynamicContent = {
        _root: { "t-on-scroll": this.onScroll },
        _window: { "t-on-resize": this.sync },
    };

    setup() {
        this.cards = [...this.el.children];
        this.pending = false;
    }

    start() {
        if (this.cards.length < 2) {
            return;
        }
        // DOM API rather than nested template literals: Odoo's JS minifier (rjsmin)
        // strips spaces inside a template literal nested in another one.
        this.dots = document.createElement("div");
        this.dots.className = "hal-slider-dots";
        this.cards.forEach((_, i) => {
            const dot = document.createElement("button");
            dot.type = "button";
            dot.className = i ? "hal-slider-dot" : "hal-slider-dot hal-is-active";
            dot.dataset.i = i;
            dot.setAttribute("aria-label", _t("Go to slide %s", i + 1));
            this.dots.appendChild(dot);
        });
        this.insert(this.dots, this.el, "afterend");
        this.addListener(this.dots, "click", (ev) => {
            const dot = ev.target.closest(".hal-slider-dot");
            if (!dot) {
                return;
            }
            const i = Number(dot.dataset.i);
            this.mark(i);
            const card = this.cards[i];
            this.el.scrollLeft += card.getBoundingClientRect().left - this.el.getBoundingClientRect().left;
        });
    }

    activeIndex() {
        const left = this.el.getBoundingClientRect().left;
        let best = 0;
        let min = Infinity;
        this.cards.forEach((card, i) => {
            const d = Math.abs(card.getBoundingClientRect().left - left);
            if (d < min) {
                min = d;
                best = i;
            }
        });
        return best;
    }

    mark(i) {
        [...this.dots.children].forEach((d, j) => d.classList.toggle("hal-is-active", i === j));
    }

    sync() {
        if (this.dots) {
            this.mark(this.activeIndex());
        }
    }

    onScroll() {
        if (this.pending || !this.dots) {
            return;
        }
        this.pending = true;
        window.requestAnimationFrame(() => {
            this.pending = false;
            this.sync();
        });
    }
}

/** Quantity stepper (never below 1). */
export class HalQty extends Interaction {
    static selector = ".hal-qty";
    dynamicContent = {
        "button": { "t-on-click.prevent.withTarget": this.onStep },
    };

    onStep(ev, button) {
        const input = this.el.querySelector("input");
        const value = (parseInt(input.value, 10) || 1) + (button.classList.contains("hal-plus") ? 1 : -1);
        input.value = Math.max(1, value);
        input.dispatchEvent(new Event("change", { bubbles: true }));
    }
}

/** Detail pages: the thumbnail rail swaps the main stage image (with a fade). */
export class HalThumbRail extends Interaction {
    static selector = ".hal-vd__thumbs";
    dynamicContent = {
        ".hal-vd__thumb": { "t-on-click.withTarget": this.onThumb },
    };

    onThumb(ev, thumb) {
        const full = thumb.dataset.full;
        const stage = document.getElementById("hal-vdStage");
        if (!full || !stage || thumb.classList.contains("hal-is-active")) {
            return;
        }
        this.el.querySelectorAll(".hal-vd__thumb").forEach((t) => t.classList.toggle("hal-is-active", t === thumb));
        stage.classList.add("hal-is-swapping");
        const pre = new Image();
        pre.onload = pre.onerror = () => {
            stage.setAttribute("src", full);
            stage.classList.remove("hal-is-swapping");
            // the lightbox always opens what is on the stage
            stage.closest("a")?.setAttribute("href", full);
        };
        pre.src = full;
    }
}

/** Vehicle detail: extra-options selection state and counter. */
export class HalOptionForm extends Interaction {
    static selector = ".hal-optionform";
    dynamicContent = {
        ".hal-option > input[type=checkbox]": { "t-on-change": this.sync },
    };

    start() {
        this.sync();
    }

    sync() {
        const boxes = [...this.el.querySelectorAll(".hal-option > input[type=checkbox]")];
        const n = boxes.filter((b) => b.checked).length;
        boxes.forEach((b) => b.closest(".hal-option").classList.toggle("hal-is-selected", b.checked));
        const counter = this.el.querySelector("[data-count]");
        if (counter) {
            // the number in bold inside the (translated) sentence
            const text = n === 0 ? _t("No options selected")
                : n === 1 ? _t("%s option selected", n) : _t("%s options selected", n);
            counter.innerHTML = escapeHtml(text).replace(String(n), `<b>${n}</b>`);
        }
    }
}

/**
 * CR26 / CR30: the stars under the accessory name and the #reviews address (back from
 * signing in, or after sending a review) open the Reviews tab and bring it into view
 * below the sticky header; "Show all reviews" shows the reviews after the first 5.
 */
export class HalReviewsOpener extends Interaction {
    static selector = "#hal-ad-reviews";
    dynamicSelectors = {
        ...this.dynamicSelectors,
        _stars: () => document.querySelectorAll("[data-hal-open-reviews]"),
    };
    dynamicContent = {
        _stars: {
            "t-on-click.prevent": this.open,
            "t-on-keydown": this.onKeydown,
        },
        _window: { "t-on-hashchange": this.fromHash },
        ".hal-reviews": { "t-att-class": () => ({ "hal-is-all": this.showAll }) },
        ".hal-reviews__more": {
            "t-on-click": () => (this.showAll = true),
            "t-att-hidden": () => this.showAll,
        },
    };

    setup() {
        this.showAll = false;
    }

    start() {
        this.fromHash();
    }

    fromHash() {
        if (window.location.hash === "#reviews") {
            this.open();
        }
    }

    onKeydown(ev) {
        if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.open();
        }
    }

    open() {
        const link = document.querySelector('.hal-tabs__link[data-tab="#hal-ad-reviews"]');
        if (link && !link.classList.contains("hal-is-active")) {
            link.click();
        }
        animateScrollTo(topBelowHeader(this.el.closest(".hal-vd__panel") || this.el), 500);
    }
}

registry
    .category("public.interactions")
    .add("tk_hal_website.tabs", HalTabs)
    .add("tk_hal_website.scroll_dots", HalScrollDots)
    .add("tk_hal_website.qty", HalQty)
    .add("tk_hal_website.thumb_rail", HalThumbRail)
    .add("tk_hal_website.option_form", HalOptionForm)
    .add("tk_hal_website.reviews_opener", HalReviewsOpener);
