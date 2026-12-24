import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

import { animateScrollTo, viewportWidth } from "./utils";

/** Header sticks (fixed + drop-in animation) once the page scrolls past it. */
export class HalStickyHeader extends Interaction {
    static selector = ".hal-header";
    dynamicContent = {
        _window: { "t-on-scroll": this.onScroll, "t-on-resize": this.publishHeight },
        _root: { "t-att-class": () => ({ "hal-is-sticky": this.isSticky }) },
    };

    setup() {
        this.isSticky = false;
        this.offset = this.el.getBoundingClientRect().top + window.scrollY + 120;
    }

    start() {
        this.publishHeight();
        this.onScroll();
        this.updateContent();
    }

    /** CR34: the header's height for CSS (--hal-header-h: anchors such as #hal-shop land below it). */
    publishHeight() {
        document.documentElement.style.setProperty("--hal-header-h", `${this.el.offsetHeight}px`);
    }

    onScroll() {
        this.isSticky = window.scrollY > this.offset;
    }
}

/** Off-canvas mobile menu (the menu itself is rendered server-side). */
export class HalMobileMenu extends Interaction {
    static selector = "#halMobileMenu";
    dynamicSelectors = {
        ...this.dynamicSelectors,
        _togglers: () => document.querySelectorAll(".hal-mobile-toggler"),
    };
    dynamicContent = {
        _togglers: {
            "t-on-click": this.open,
            "t-att-aria-expanded": () => (this.isOpen ? "true" : "false"),
        },
        _body: { "t-att-class": () => ({ "hal-mobile-menu-visible": this.isOpen }) },
        ".hal-menu-backdrop, .hal-close-btn, .hal-navigation a, .hal-mobile-cta": { "t-on-click": this.close },
        ".hal-close-btn": { "t-on-keydown": this.onCloseKeydown },
        _document: { "t-on-keyup": this.onKeyup },
        _window: { "t-on-resize": this.onResize },
    };

    setup() {
        this.isOpen = false;
    }

    open() {
        this.isOpen = true;
    }

    close() {
        this.isOpen = false;
    }

    onCloseKeydown(ev) {
        if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.close();
        }
    }

    onKeyup(ev) {
        if (ev.key === "Escape") {
            this.close();
        }
    }

    onResize() {
        if (this.isOpen && viewportWidth() > 991) {
            this.close();
        }
    }
}

/** "Go To Top" control: reading-progress bar, shows after 200px, smooth scroll to top. */
export class HalScrollTop extends Interaction {
    static selector = ".hal-scroll-to-top";
    dynamicContent = {
        _window: { "t-on-scroll": this.onScroll },
        ".hal-scroll-top-inner": {
            "t-on-click.prevent": () => animateScrollTo(0, 500),
            "t-att-class": () => ({ "hal-visible": this.visible }),
        },
        ".hal-bar-inner": {
            "t-att-style": () => (this.percent === null ? {} : { width: `${this.percent}%` }),
        },
    };

    setup() {
        this.visible = false;
        this.percent = null;
    }

    onScroll() {
        // document height, not <body> height: Odoo sets html, body { height: 100% }
        const total = document.documentElement.scrollHeight;
        this.percent = ((window.innerHeight + window.scrollY) / total) * 100;
        this.visible = window.scrollY > 200;
    }
}

registry
    .category("public.interactions")
    .add("tk_hal_website.sticky_header", HalStickyHeader)
    .add("tk_hal_website.mobile_menu", HalMobileMenu)
    .add("tk_hal_website.scroll_top", HalScrollTop);
