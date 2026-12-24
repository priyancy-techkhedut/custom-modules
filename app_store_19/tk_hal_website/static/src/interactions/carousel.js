import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

import { contentWidth } from "./utils";

/**
 * HAL carousel. Replaces Owl Carousel 2.3.4 with the same DOM, the same layout
 * maths (item width, clones, stage offset) and the same behaviour (loop,
 * autoplay with hover pause, dots, arrows, cross-fade, drag), so the static
 * template renders pixel for pixel, but with hal- prefixed classes only.
 */
const DEFAULTS = {
    items: 3, margin: 0, loop: false, nav: false, dots: true, slideBy: 1,
    autoplay: false, autoplayTimeout: 5000, autoplaySpeed: false, autoplayHoverPause: false,
    smartSpeed: 250, navSpeed: false, dotsSpeed: false, dragEndSpeed: false,
    mouseDrag: true, touchDrag: true, responsive: null, responsiveRefreshRate: 200,
    navText: ['<span aria-label="Previous">‹</span>', '<span aria-label="Next">›</span>'],
    animateIn: false, animateOut: false,
};

// Same options as the static template's hal.js.
const CAROUSELS = {
    "hal-hero-carousel": {
        items: 1, loop: true, nav: true, dots: true, margin: 0, navText: ["", ""],
        autoplay: true, autoplayTimeout: 6000, autoplaySpeed: 900, autoplayHoverPause: true, smartSpeed: 900,
        animateOut: "hal-fadeOut", animateIn: "hal-fadeIn",
    },
    "hal-testi-carousel": {
        items: 1, loop: true, nav: false, dots: true, margin: 0,
        autoplay: true, autoplayTimeout: 7000, autoplaySpeed: 700, autoplayHoverPause: true, smartSpeed: 700,
    },
    "hal-client-carousel": {
        loop: true, nav: false, dots: false, margin: 0, slideBy: 1,
        autoplay: true, autoplayTimeout: 2200, autoplaySpeed: 1400, autoplayHoverPause: true, smartSpeed: 1400,
        responsive: { 0: { items: 2 }, 576: { items: 3 }, 768: { items: 4 }, 992: { items: 5 } },
    },
    "hal-featured-carousel": {
        loop: true, margin: 24, nav: false, dots: true,
        autoplay: true, autoplayTimeout: 6000, autoplaySpeed: 800, autoplayHoverPause: true, smartSpeed: 800,
        responsive: { 0: { items: 2, margin: 12 }, 600: { items: 2, margin: 12 }, 768: { items: 2 }, 992: { items: 3 }, 1200: { items: 4 } },
    },
    "hal-auto-carousel": {
        items: 1, loop: true, nav: false, dots: true,
        autoplay: true, autoplayTimeout: 6000, autoplayHoverPause: true, smartSpeed: 800,
    },
};

export class HalCarousel extends Interaction {
    static selector = Object.keys(CAROUSELS).map((c) => `.${c}`).join(", ");
    dynamicContent = {
        _root: {
            "t-on-mouseover": this.onMouseOver,
            "t-on-mouseleave": this.onMouseLeave,
            "t-on-hal-carousel:refresh": () => this.refresh(),
            "t-on-hal-carousel:reset": () => { this.stopAutoplay(); this.to(0, 0); },
        },
        _window: { "t-on-resize": this.onResize },
    };

    setup() {
        const key = Object.keys(CAROUSELS).find((c) => this.el.classList.contains(c));
        this.options = { ...DEFAULTS, ...CAROUSELS[key] };
        this.current = 0;
        this.clonesCount = 0;
        this.resizeTimer = null;
        this.autoplayTimer = null;
        this.hovered = false;
        this.drag = null;
    }

    start() {
        const el = this.el;
        this.originals = [...el.children];
        el.classList.add("hal-owl-loading");
        this.outer = document.createElement("div");
        this.outer.className = "hal-owl-stage-outer";
        this.stage = document.createElement("div");
        this.stage.className = "hal-owl-stage";
        this.outer.appendChild(this.stage);
        el.appendChild(this.outer);
        this.items = this.originals.map((child) => {
            const item = document.createElement("div");
            item.className = "hal-owl-item";
            item.appendChild(child);
            this.stage.appendChild(item);
            return item;
        });
        if (this.options.mouseDrag) {
            el.classList.add("hal-owl-drag");
        }
        this.buildNav();
        this.refresh();
        el.classList.remove("hal-owl-loading");
        el.classList.add("hal-owl-loaded");
        this.bindDrag();
        this.playAutoplay();
        this.registerCleanup(() => this.teardown());
    }

    teardown() {
        this.stopAutoplay();
        clearTimeout(this.resizeTimer);
        for (const item of this.items) {
            this.el.insertBefore(item.firstElementChild, this.outer);
        }
        this.outer.remove();
        this.navEl?.remove();
        this.dotsEl?.remove();
        this.el.classList.remove("hal-owl-loaded", "hal-owl-drag", "hal-owl-grab");
    }

    // ------------------------------------------------------------------ settings / layout
    get settings() {
        const opts = this.options;
        let settings = { ...opts };
        if (opts.responsive) {
            const viewport = window.innerWidth;
            let match = -1;
            for (const bp of Object.keys(opts.responsive)) {
                if (Number(bp) <= viewport && Number(bp) > match) {
                    match = Number(bp);
                }
            }
            settings = { ...opts, ...opts.responsive[match] };
        }
        return settings;
    }

    refresh() {
        const s = (this.s = this.settings);
        const relative = this.clonesCount ? this.relative(this.current) : 0;
        this.el.classList.add("hal-owl-refresh");
        // clones (Owl: view = max(items*2, 4), size = ceil(n/2)*2, half prepended half appended)
        const interactions = this.services["public.interactions"];
        this.stage.querySelectorAll(":scope > .hal-cloned").forEach((c) => {
            interactions.stopInteractions(c);
            c.remove();
        });
        const n = this.items.length;
        const view = Math.max(s.items * 2, 4);
        const size = Math.ceil(n / 2) * 2;
        let repeat = s.loop && n ? Math.max(view, size) / 2 : 0;
        const append = [];
        const prepend = [];
        const indexes = [];
        while (repeat > 0) {
            indexes.push(this.normalizeIndex(indexes.length / 2, n));
            append.push(this.items[indexes[indexes.length - 1]]);
            indexes.push(this.normalizeIndex(n - 1 - (indexes.length - 1) / 2, n));
            prepend.unshift(this.items[indexes[indexes.length - 1]]);
            repeat -= 1;
        }
        // copies get their own interactions (cart, wishlist, lightbox...), like the originals
        for (const item of append) {
            this.insert(this.cloneItem(item), this.stage, "beforeend", false);
        }
        for (const item of prepend.reverse()) {
            this.insert(this.cloneItem(item), this.stage, "afterbegin", false);
        }
        this.clonesCount = indexes.length;

        // widths and coordinates
        this.viewWidth = contentWidth(this.el) + s.margin;
        const width = (this.viewWidth / s.items).toFixed(3) - s.margin;
        this.itemWidth = width;
        const all = [...this.stage.children];
        this.coords = [];
        let previous = 0;
        for (let i = 0; i < all.length; i++) {
            previous = previous - (width + s.margin);
            this.coords.push(previous);
        }
        this.stage.style.width = `${Math.ceil(Math.abs(this.coords[this.coords.length - 1] || 0))}px`;
        for (const item of all) {
            item.style.width = `${width}px`;
            item.style.marginRight = s.margin ? `${s.margin}px` : "";
        }
        this.buildDots();
        this.reset(this.minimum() + relative);
        this.el.classList.remove("hal-owl-refresh");
    }

    cloneItem(item) {
        const clone = item.cloneNode(true);
        clone.classList.add("hal-cloned");
        clone.classList.remove("hal-active");
        return clone;
    }

    // ------------------------------------------------------------------ positions (Owl maths)
    normalizeIndex(position, n) {
        return position < 0 || position >= n ? ((position % n) + n) % n : position;
    }

    normalize(position, relative) {
        const n = this.items.length;
        const m = relative ? 0 : this.clonesCount;
        if (position < 0 || position >= n + m) {
            position = ((((position - m / 2) % n) + n) % n) + m / 2;
        }
        return position;
    }

    relative(position) {
        return this.normalize(position - this.clonesCount / 2, true);
    }

    minimum() {
        return this.s.loop ? this.clonesCount / 2 : 0;
    }

    maximum() {
        if (this.s.loop) {
            return this.clonesCount / 2 + this.items.length - 1;
        }
        return Math.max(0, this.items.length - this.s.items);
    }

    coordinate(position) {
        return Math.ceil(this.coords[position - 1] || 0);
    }

    duration(from, to, factor) {
        if (factor === 0) {
            return 0;
        }
        return Math.min(Math.max(Math.abs(to - from), 1), 6) * Math.abs(factor || this.s.smartSpeed);
    }

    reset(position) {
        this.current = this.normalize(position);
        this.translate(this.coordinate(this.current), 0);
        this.markActive();
    }

    to(position, speed) {
        let current = this.current;
        let distance = position - this.relative(current);
        const direction = (distance > 0) - (distance < 0);
        const n = this.items.length;
        if (this.s.loop) {
            if (Math.abs(distance) > n / 2) {
                distance += direction * -1 * n;
            }
            position = current + distance;
            const revert = ((((position - this.minimum()) % n) + n) % n) + this.minimum();
            if (revert !== position && revert - distance <= this.maximum() && revert - distance > 0) {
                current = revert - distance;
                position = revert;
                this.reset(current);
            }
        } else {
            position = Math.max(this.minimum(), Math.min(this.maximum(), position + this.minimum()));
        }
        const ms = this.duration(current, position, speed);
        const previous = current;
        this.current = position;
        this.move(previous, position, ms);
    }

    next(speed) {
        this.to(this.relative(this.current) + this.s.slideBy, speed);
    }

    prev(speed) {
        this.to(this.relative(this.current) - this.s.slideBy, speed);
    }

    move(previous, position, ms) {
        const s = this.s;
        const fade = s.items === 1 && (s.animateIn || s.animateOut) && previous !== position && ms > 0;
        this.translate(this.coordinate(position), fade ? 0 : ms);
        if (fade) {
            const all = this.stage.children;
            const out = all[previous];
            const inc = all[position];
            if (s.animateOut && out) {
                out.style.left = `${this.coordinate(previous) - this.coordinate(position)}px`;
                out.classList.add("hal-animated", "hal-owl-animated-out", s.animateOut);
                out.addEventListener("animationend", () => this.clearFade(out), { once: true });
            }
            if (s.animateIn && inc) {
                inc.classList.add("hal-animated", "hal-owl-animated-in", s.animateIn);
                inc.addEventListener("animationend", () => this.clearFade(inc), { once: true });
            }
        }
        this.markActive();
        this.updateDots();
    }

    clearFade(item) {
        item.style.left = "";
        item.classList.remove("hal-animated", "hal-owl-animated-out", "hal-owl-animated-in",
            this.s.animateIn, this.s.animateOut);
    }

    translate(x, ms) {
        this.stage.style.transform = `translate3d(${x}px, 0px, 0px)`;
        this.stage.style.transition = `${ms / 1000}s`;
    }

    markActive() {
        const begin = this.coordinate(this.current);
        const end = begin - this.viewWidth;
        [...this.stage.children].forEach((item, i) => {
            const inner = this.coords[i - 1] || 0;
            item.classList.toggle("hal-active", inner <= begin && inner > end);
        });
    }

    // ------------------------------------------------------------------ nav / dots
    buildNav() {
        const nav = document.createElement("div");
        nav.className = "hal-owl-nav";
        const [prevText, nextText] = this.options.navText;
        nav.innerHTML = `<button type="button" role="presentation" class="hal-owl-prev">${prevText}</button>`
            + `<button type="button" role="presentation" class="hal-owl-next">${nextText}</button>`;
        nav.querySelector(".hal-owl-prev").addEventListener("click", () => this.prev(this.s.navSpeed));
        nav.querySelector(".hal-owl-next").addEventListener("click", () => this.next(this.s.navSpeed));
        const dots = document.createElement("div");
        dots.className = "hal-owl-dots";
        this.el.appendChild(nav);
        this.el.appendChild(dots);
        this.navEl = nav;
        this.dotsEl = dots;
    }

    buildDots() {
        const s = this.s;
        this.navEl.classList.toggle("hal-disabled", !s.nav);
        this.dotsEl.classList.toggle("hal-disabled", !s.dots);
        // Owl pages: one dot per `items` real slides (no dot at all when dots are off,
        // the empty container stays, like Owl's)
        const size = s.items;
        const maximum = this.s.loop ? this.items.length - 1 : this.maximum();
        this.pages = [];
        let j = 0;
        for (let i = 0; s.dots && i < this.items.length; i++) {
            if (j >= size || j === 0) {
                this.pages.push({ start: Math.min(maximum, i), end: i + size - 1 });
                if (Math.min(maximum, i) === maximum) {
                    break;
                }
                j = 0;
            }
            j += 1;
        }
        this.dotsEl.replaceChildren(...this.pages.map((page) => {
            const dot = document.createElement("button");
            dot.setAttribute("role", "button");
            dot.className = "hal-owl-dot";
            dot.innerHTML = "<span></span>";
            dot.addEventListener("click", () => this.to(page.start, this.s.dotsSpeed));
            return dot;
        }));
        this.updateDots();
    }

    updateDots() {
        if (!this.pages) {
            return;
        }
        const current = this.relative(this.current);
        const page = this.pages.filter((p) => p.start <= current && p.end >= current).pop();
        const index = this.pages.indexOf(page);
        [...this.dotsEl.children].forEach((dot, i) => dot.classList.toggle("hal-active", i === index));
    }

    // ------------------------------------------------------------------ autoplay
    playAutoplay() {
        if (!this.s.autoplay || this.hovered) {
            return;
        }
        this.stopAutoplay();
        this.autoplayTimer = setTimeout(() => {
            if (!document.hidden && !this.drag) {
                this.next(this.s.autoplaySpeed);
            }
            this.playAutoplay();
        }, this.s.autoplayTimeout);
    }

    stopAutoplay() {
        clearTimeout(this.autoplayTimer);
        this.autoplayTimer = null;
    }

    onMouseOver() {
        if (this.s.autoplayHoverPause && !this.hovered) {
            this.hovered = true;
            this.stopAutoplay();
        }
    }

    onMouseLeave() {
        if (this.s.autoplayHoverPause) {
            this.hovered = false;
            this.playAutoplay();
        }
    }

    onResize() {
        clearTimeout(this.resizeTimer);
        this.resizeTimer = setTimeout(() => this.refresh(), this.options.responsiveRefreshRate);
    }

    // ------------------------------------------------------------------ drag (mouse + touch)
    bindDrag() {
        this.addListener(this.stage, "pointerdown", (ev) => {
            if ((ev.pointerType === "mouse" && (!this.s.mouseDrag || ev.button !== 0))
                || (ev.pointerType !== "mouse" && !this.s.touchDrag)) {
                return;
            }
            this.drag = { x: ev.clientX, start: this.coordinate(this.current), moved: false, id: ev.pointerId };
            if (ev.pointerType === "mouse") {
                this.el.classList.add("hal-owl-grab");
            }
        });
        this.addListener(window, "pointermove", (ev) => {
            if (!this.drag || ev.pointerId !== this.drag.id) {
                return;
            }
            const delta = ev.clientX - this.drag.x;
            if (!this.drag.moved && Math.abs(delta) < 3) {
                return;
            }
            this.drag.moved = true;
            this.translate(this.drag.start + delta, 0);
        });
        const end = (ev) => {
            if (!this.drag || ev.pointerId !== this.drag.id) {
                return;
            }
            const { moved, x } = this.drag;
            this.drag = null;
            this.el.classList.remove("hal-owl-grab");
            if (!moved) {
                return;
            }
            const delta = ev.clientX - x;
            const slot = this.itemWidth + this.s.margin;
            const steps = Math.abs(delta) > 30 ? Math.max(1, Math.round(Math.abs(delta) / slot)) : 0;
            if (steps) {
                this.to(this.relative(this.current) + (delta < 0 ? steps : -steps), this.s.dragEndSpeed);
            } else {
                this.translate(this.coordinate(this.current), this.s.smartSpeed);
            }
            // a drag must not also open the link the pointer was released on
            this.stage.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); },
                { capture: true, once: true });
            this.playAutoplay();
        };
        this.addListener(window, "pointerup", end);
        this.addListener(window, "pointercancel", end);
    }
}

registry.category("public.interactions").add("tk_hal_website.carousel", HalCarousel);
