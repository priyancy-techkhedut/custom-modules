/**
 * The booking site feels live: moving through its pages swaps the page in place (no reload, no loading tab), with the
 * browser's view transitions where it has them; a changed stay or rate reprices at once; the page a link leads to is
 * fetched as soon as the pointer rests on it. The booking itself stays a normal post: it may redirect to a payment on
 * another address, and a guest must never book twice.
 */
import { registry } from "@web/core/registry";
import { Interaction } from "@web/public/interaction";

const PAGES = /^(\/[\w-]+)?\/resort(\/\d+(\/room\/\d+|\/book)?)?\/?$/;
const FRESH_MS = 20000; // how long a page fetched ahead may be shown; the booking checks the price again anyway

function withoutHash(url) {
    const clean = new URL(url, location.href);
    clean.hash = "";
    return clean.href;
}

/** The page for the stay and filters in the forms. A room has no filters, it keeps those of its list for the way back. */
function stayUrl(root) {
    const stay = root.querySelector(".o_tk_stay_form");
    const filters = root.querySelector(".o_tk_filter_form");
    const url = new URL(stay.getAttribute("action"), location.href);
    const params = new URLSearchParams(filters ? "" : location.search);
    for (const form of filters ? [stay, filters] : [stay]) {
        const data = new FormData(form);
        for (const name of new Set(data.keys())) {
            params.delete(name);
        }
        for (const [name, value] of data) {
            if (value) {
                params.append(name, value);
            }
        }
    }
    url.hash = "";
    url.search = params.toString();
    return url.href;
}

function calm() {
    return matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function pageScroller() {
    const wrap = document.getElementById("wrapwrap");
    return wrap && wrap.scrollHeight > wrap.clientHeight + 1 ? wrap : document.scrollingElement;
}

function inView(el) {
    const { top, bottom } = el.getBoundingClientRect();
    return bottom > 0 && top < window.innerHeight;
}

export class TkResortBooking extends Interaction {
    static selector = ".o_tk_booking";
    // on the root: its content is replaced, the root stays
    dynamicContent = {
        _root: {
            "t-on-click": this.onClick,
            "t-on-change": this.onChange,
            "t-on-input.noUpdate": this.onInput,
            "t-on-submit": this.onSubmit,
            "t-on-pointerover.noUpdate": this.onHover,
        },
        _window: {
            "t-on-popstate": this.onPopState,
            "t-on-pageshow": this.onPageShow,
        },
    };

    setup() {
        this.pages = new Map();
        this.ticket = 0; // only the latest request shows
        this.fetchAhead = this.debounced(this.fetchPage, 100);
        this.repriceSoon = this.debounced(this.reprice, 150);
    }

    start() {
        this.openFilters();
        this.keepClearOfHeader();
        const follow = this.throttled(this.keepClearOfHeader);
        const settled = this.debounced(this.keepClearOfHeader, 400); // a header can slide in after the scroll ends
        const onMove = () => {
            follow();
            settled();
        };
        this.addListener(window, "scroll", onMove, { capture: true, passive: true });
        this.addListener(window, "resize", onMove);
    }

    /** Each website sets its header: it stays over the page, slides away, fades or sits at the side. What sticks to
     * the top of the page, and the sections the links glide to, keep clear of it. */
    keepClearOfHeader() {
        const header = document.querySelector("header#top");
        const { bottom, height } = header?.getBoundingClientRect() || { bottom: 0, height: 0 };
        const above = header && height < window.innerHeight / 2 && getComputedStyle(header).opacity > 0.1;
        const clear = above ? Math.max(Math.round(bottom), 0) : 0;
        if (clear !== this.clear) {
            this.clear = clear;
            this.el.style.setProperty("--tk-clear", `${clear}px`);
        }
    }

    /** Open beside the rooms; on a phone they would push the rooms down, so they wait to be asked for. */
    openFilters() {
        const filters = this.el.querySelector(".o_tk_filters");
        if (filters && matchMedia("(min-width: 992px)").matches) {
            filters.open = true;
        }
    }

    // ------------------------------------------------------------------ events

    onClick(ev) {
        const thumb = ev.target.closest(".o_tk_thumb");
        if (thumb) {
            this.showPhoto(thumb);
            return;
        }
        const link = ev.target.closest("a[href]");
        if (!link || link.target || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) {
            return;
        }
        const href = link.getAttribute("href");
        if (href.startsWith("#")) {
            ev.preventDefault();
            this.glideTo(href.slice(1));
        } else if (link.origin === location.origin && PAGES.test(link.pathname)) {
            ev.preventDefault();
            if (link.matches(".o_tk_rate")) {
                this.chooseRate(link);
            } else if (link.matches(".o_tk_clear")) {
                this.update(link.href);
            } else {
                this.navigate(link.href);
            }
        }
    }

    onChange(ev) {
        const form = ev.target.closest(".o_tk_stay_form, .o_tk_filter_form");
        if (!form) {
            return;
        }
        const { checkin, checkout } = form.elements;
        if (ev.target === checkin && checkin.value) {
            const next = new Date(`${checkin.value}T00:00:00Z`);
            next.setUTCDate(next.getUTCDate() + 1);
            checkout.min = next.toISOString().slice(0, 10);
            if (checkout.value < checkout.min) {
                checkout.value = checkout.min;
            }
        }
        this.ticket++; // what is on its way is already out of date, and must not undo this change
        this.repriceSoon();
    }

    /** The budget follows the slider; the rooms follow when it is let go. */
    onInput(ev) {
        if (ev.target.name === "max_price") {
            const budget = this.el.querySelector(".o_tk_budget");
            const amount = Number(ev.target.value).toLocaleString(document.documentElement.lang);
            budget.textContent = budget.textContent.replace(/\d(.*\d)?/, amount);
        }
    }

    async onSubmit(ev) {
        const form = ev.target;
        if (form.matches(".o_tk_stay_form")) {
            ev.preventDefault();
            await this.reprice();
            this.glideTo("o_tk_rooms");
        } else if (form.matches(".o_tk_book_form")) {
            const button = form.querySelector(".o_tk_book_button");
            button.disabled = true;
            button.classList.add("o_tk_btn_busy");
        }
    }

    onHover(ev) {
        const thumb = ev.target.closest(".o_tk_thumb");
        if (thumb) {
            new Image().src = thumb.dataset.src;
            return;
        }
        const link = ev.target.closest("a[href]");
        if (link && !link.getAttribute("href").startsWith("#") && link.origin === location.origin
            && PAGES.test(link.pathname)) {
            this.fetchAhead(withoutHash(link.href));
        }
    }

    onPopState() {
        if (PAGES.test(location.pathname)) {
            this.navigate(location.href, false);
        } else {
            location.reload();
        }
    }

    /** Back from the payment: the page comes from the browser's memory, button still busy. */
    onPageShow(ev) {
        if (ev.persisted) {
            for (const button of this.el.querySelectorAll(".o_tk_btn_busy")) {
                button.disabled = false;
                button.classList.remove("o_tk_btn_busy");
            }
        }
    }

    // ------------------------------------------------------------------ pages

    fetchPage(url) {
        const known = this.pages.get(url);
        if (known && Date.now() - known.time < FRESH_MS) {
            return known.page;
        }
        const page = fetch(url)
            .then(async (response) => ({ ok: response.ok, url: response.url, html: await response.text() }))
            .catch(() => ({ ok: false }));
        this.pages.set(url, { page, time: Date.now() });
        return page;
    }

    /** The page as a document, when it is one of the booking site's; else nothing, and the browser goes there. */
    async load(url) {
        const page = await this.waitFor(this.fetchPage(withoutHash(url)));
        const doc = page.ok && new DOMParser().parseFromString(page.html, "text/html");
        return doc && doc.querySelector("#wrap.o_tk_booking") ? { doc, url: page.url } : null;
    }

    async navigate(url, push = true) {
        const ticket = ++this.ticket;
        const slow = setTimeout(() => this.el.classList.add("o_tk_busy"), 120);
        const page = await this.load(url);
        clearTimeout(slow);
        this.el.classList.remove("o_tk_busy");
        if (ticket !== this.ticket) {
            return;
        }
        if (!page) {
            location.assign(url);
            return;
        }
        const hash = new URL(url, location.href).hash;
        const fresh = page.doc.querySelector("#wrap.o_tk_booking");
        const shared = new Set([...fresh.querySelectorAll("[data-tk-morph]")].map((el) => el.dataset.tkMorph));
        const from = [...this.el.querySelectorAll("[data-tk-morph]")].find(
            (el) => shared.has(el.dataset.tkMorph) && inView(el)
        );
        const swap = async () => {
            this.el.classList.add("o_tk_swapped");
            this.el.replaceChildren(...fresh.childNodes);
            if (push) {
                history.pushState({}, "", page.url + hash);
            }
            this.syncPage(page.doc);
            this.openFilters();
            const target = hash && document.getElementById(hash.slice(1));
            if (target) {
                target.scrollIntoView();
            } else {
                pageScroller().scrollTop = 0;
            }
            const heading = this.el.querySelector("h1");
            heading?.setAttribute("tabindex", "-1");
            heading?.focus({ preventScroll: true });
            const to = from && this.el.querySelector(`[data-tk-morph="${from.dataset.tkMorph}"]`);
            if (to) {
                to.style.viewTransitionName = "tk-morph";
            }
            const photo = this.el.querySelector(".o_tk_gallery_main, .o_tk_summary_photo");
            if (photo) {
                await Promise.race([photo.decode().catch(() => {}), new Promise((done) => setTimeout(done, 300))]);
            }
        };
        if (!document.startViewTransition || calm()) {
            await swap();
            return;
        }
        if (from) {
            from.style.viewTransitionName = "tk-morph";
        }
        const transition = document.startViewTransition(swap);
        transition.finished
            .catch(() => {})
            .then(() => {
                for (const el of this.el.querySelectorAll("[data-tk-morph]")) {
                    el.style.viewTransitionName = "";
                }
            });
        await this.waitFor(transition.updateCallbackDone);
    }

    /** What the page keeps outside its content: the tab's title, the links to the other languages. */
    syncPage(doc) {
        document.title = doc.title;
        const languages = doc.querySelectorAll(".js_change_lang");
        document.querySelectorAll(".js_change_lang").forEach((link, index) => {
            if (languages[index]) {
                link.setAttribute("href", languages[index].getAttribute("href"));
            }
        });
    }

    glideTo(id) {
        document.getElementById(id)?.scrollIntoView({ behavior: calm() ? "auto" : "smooth", block: "start" });
    }

    // ------------------------------------------------------------------ the stay, repriced in place

    reprice() {
        const form = this.el.querySelector(".o_tk_stay_form");
        const { checkin, checkout } = form.elements;
        if (form.checkValidity() && checkout.value > checkin.value) {
            return this.update(stayUrl(this.el));
        }
        this.el.querySelectorAll(".o_tk_stale").forEach((region) => region.classList.remove("o_tk_stale"));
    }

    chooseRate(link) {
        for (const rate of this.el.querySelectorAll(".o_tk_rate")) {
            rate.removeAttribute("aria-current");
        }
        link.setAttribute("aria-current", "true");
        this.update(link.href);
    }

    /** Only what depends on the stay or filters changes: the fields keep their focus, the gallery does not move. */
    async update(url) {
        this.repriceSoon.cancel();
        const ticket = ++this.ticket;
        const regions = [...this.el.querySelectorAll("[data-tk-live]")];
        const focused = regions.some((region) => region.contains(document.activeElement));
        const focusedId = document.activeElement?.id;
        regions.forEach((region) => region.classList.add("o_tk_stale"));
        const page = await this.load(url);
        if (ticket !== this.ticket) {
            return;
        }
        if (!page) {
            location.assign(url);
            return;
        }
        for (const region of regions) {
            const fresh = page.doc.querySelector(`[data-tk-live="${region.dataset.tkLive}"]`);
            if (fresh) {
                if (region.matches("details")) {
                    fresh.open = region.open;
                }
                region.replaceWith(fresh);
            } else {
                region.classList.remove("o_tk_stale");
            }
        }
        const plan = this.el.querySelector("input[name='plan']");
        if (plan) {
            plan.value = page.doc.querySelector("input[name='plan']")?.value || "";
        }
        history.replaceState(history.state, "", page.url);
        this.syncPage(page.doc);
        if (focused) {
            const focus = focusedId ? document.getElementById(focusedId) : null;
            (focus || this.el.querySelector(".o_tk_rate[aria-current='true']"))?.focus({ preventScroll: true });
        }
        const status = this.el.querySelector(".o_tk_live_status");
        if (status) {
            const news = this.el.querySelector(".o_tk_total, .o_tk_section_head span");
            status.textContent = (news?.textContent || "").replace(/\s+/g, " ").trim();
        }
    }

    // ------------------------------------------------------------------ the gallery

    async showPhoto(thumb) {
        const main = this.el.querySelector(".o_tk_gallery_main");
        if (main.getAttribute("src") === thumb.dataset.src) {
            return;
        }
        const previous = main.cloneNode();
        previous.classList.add("o_tk_gallery_previous");
        previous.alt = "";
        main.after(previous);
        main.src = thumb.dataset.src;
        main.alt = thumb.dataset.alt;
        for (const other of this.el.querySelectorAll(".o_tk_thumb")) {
            other.setAttribute("aria-pressed", String(other === thumb));
        }
        await this.waitFor(main.decode().catch(() => {}));
        const fade = previous.animate({ opacity: [1, 0] }, { duration: calm() ? 0 : 420, easing: "ease" });
        fade.onfinish = () => previous.remove();
    }
}

registry.category("public.interactions").add("tk_resort.booking", TkResortBooking);
