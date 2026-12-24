/**
 * The guest app (website page /resort/stay/<id>): the sections as tabs (the phone's back button goes back a section),
 * a sheet for each thing the guest does (a request, a booking, the guest pass; Back closes it), the days of the
 * activities, the total of a booking as it is chosen. Installable (manifest + service worker), notifications on demand
 * (web push with Odoo's keys, registered for the guest of the stay).
 */
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { Interaction } from "@web/public/interaction";

// what comes in one after the other when a section shows (guest_app.scss)
const CARDS = ".o_tk_ga_card, .o_tk_ga_quick > a, .o_tk_ga_tile, .o_tk_ga_session, .o_tk_ga_offer, .o_tk_ga_banner";

function urlBase64ToUint8Array(base64) {
    const padding = "=".repeat((4 - (base64.length % 4)) % 4);
    const raw = atob((base64 + padding).replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from([...raw].map((char) => char.charCodeAt(0)));
}

export class TkGuestApp extends Interaction {
    static selector = ".o_tk_guest_app";
    dynamicContent = {
        _window: { "t-on-popstate": this.onPopState, "t-on-pageshow": this.onPageShow },
        "[data-tab]": { "t-on-click": this.onTab },
        "[data-sheet]": { "t-on-click": this.onSheet },
        "[data-close]": { "t-on-click": this.onClose },
        ".o_tk_ga_sheet": { "t-on-click": this.onOutside, "t-on-close": this.onSheetClosed },
        "[data-step]": { "t-on-click": this.onStep },
        "#o_tk_ga_activity_sheet input[type=number]": { "t-on-input": this.updateTotal },
        ".o_tk_ga_chips button[data-day]": { "t-on-click": this.onDay },
        ".o_tk_ga_segment [data-pane]": { "t-on-click": this.onPane },
        ".o_tk_ga_copy": { "t-on-click": this.onCopy },
        ".o_tk_ga_sheet form, form.o_tk_ga_offer, form.o_tk_ga_leave": { "t-on-submit": this.onSubmit },
        ".o_tk_ga_notify": { "t-on-click": this.onNotify },
    };

    setup() {
        this.base = this.el.dataset.base;
        this.token = this.el.dataset.token;
        this.vapid = this.el.dataset.vapid;
        this.prices = { adult: 0, child: 0 };
    }

    async willStart() {
        if ("serviceWorker" in navigator) {
            try {
                this.registration = await navigator.serviceWorker.register("/resort/stay/sw.js", { scope: "/resort/stay/" });
            } catch {
                this.registration = null;
            }
        }
    }

    start() {
        if (history.state?.tkSheet) {
            history.replaceState(null, "", window.location.href);  // reloaded with a sheet open: it is closed now
        }
        for (const section of this.el.querySelectorAll(".o_tk_ga_tab")) {
            this.stagger(section.querySelectorAll(CARDS));
        }
        this.show(window.location.hash.slice(1) || "stay");
        if (window.location.hash) {
            window.scrollTo(0, 0);
        }
        this.dismissNotices();
        const button = this.el.querySelector(".o_tk_ga_notify");
        if (this.registration && "PushManager" in window && "Notification" in window && Notification.permission !== "denied") {
            button.classList.remove("d-none");
            button.classList.toggle("active", Notification.permission === "granted");
        }
    }

    stagger(cards) {
        [...cards].forEach((card, index) => card.style.setProperty("--ga-i", Math.min(index, 8)));
    }

    /** "Booked", "Got it": seen for a few seconds, then gone (and not shown again on a reload). */
    dismissNotices() {
        const notices = [...this.el.querySelectorAll(".o_tk_ga_notice")];
        if (!notices.length) {
            return;
        }
        const url = new URL(window.location.href);
        url.searchParams.delete("message");
        url.searchParams.delete("error");
        history.replaceState(null, "", url.pathname + url.search + url.hash);
        this.waitForTimeout(() => {
            notices.forEach((notice) => notice.classList.add("is-gone"));
            this.waitForTimeout(() => notices.forEach((notice) => notice.remove()), 400);
        }, 6000);
    }

    // ------------------------------------------------------------------ sections

    show(tab) {
        const sections = [...this.el.querySelectorAll(".o_tk_ga_tab")];
        const target = sections.find((section) => section.id === tab) || sections[0];
        for (const section of sections) {
            section.classList.toggle("d-none", section !== target);  // shown again: its cards come in again
        }
        for (const link of this.el.querySelectorAll(".o_tk_ga_tabs a")) {
            const active = link.dataset.tab === target.id;
            link.classList.toggle("active", active);
            if (active) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        }
        this.current = target.id;
    }

    onTab(ev) {
        ev.preventDefault();
        const tab = ev.currentTarget.dataset.tab;
        if (tab !== this.current) {
            history.pushState(null, "", `#${tab}`);
            this.show(tab);
        }
        window.scrollTo({ top: 0, behavior: "instant" });
    }

    /** Back: closes the open sheet first, then goes back a section. */
    onPopState() {
        this.el.querySelector("dialog[open]")?.close();
        const tab = window.location.hash.slice(1) || "stay";
        if (tab !== this.current) {
            this.show(tab);
            window.scrollTo({ top: 0, behavior: "instant" });
        }
    }

    /** Back on the page from the browser's cache: the buttons are no longer busy. */
    onPageShow() {
        this.el.querySelectorAll(".is-busy").forEach((button) => button.classList.remove("is-busy"));
    }

    // ------------------------------------------------------------------ sheets

    onSheet(ev) {
        const opener = ev.currentTarget;
        const sheet = this.el.querySelector(`#${opener.dataset.sheet}`);
        if (!sheet) {
            return;
        }
        if (sheet.id === "o_tk_ga_request_sheet") {
            this.fillRequest(sheet, opener);
        } else if (sheet.id === "o_tk_ga_activity_sheet") {
            this.fillActivity(sheet, opener);
        }
        sheet.showModal();
        history.pushState({ tkSheet: true }, "", window.location.href);  // the phone's Back closes it
    }

    /** Closed by its button, Escape or a tap beside it: its step in the history goes with it. */
    onSheetClosed() {
        if (history.state?.tkSheet) {
            history.back();
        }
    }

    fillRequest(sheet, tile) {
        sheet.querySelector("[name=type_id]").value = tile.dataset.typeId;
        sheet.querySelector("h2").textContent = tile.querySelector("b").textContent;
        sheet.querySelector(".o_tk_ga_sheet_head .o_tk_ga_icon i").className = `fa ${tile.dataset.icon}`;
        const text = sheet.querySelector("textarea");
        text.placeholder = tile.dataset.placeholder;
        text.value = "";
    }

    fillActivity(sheet, button) {
        const data = button.dataset;
        this.prices = { adult: parseFloat(data.adult) || 0, child: parseFloat(data.child) || 0 };
        sheet.querySelector("[name=session_id]").value = data.sessionId;
        sheet.querySelector("h2").textContent = button.closest(".o_tk_ga_session").querySelector(".o_tk_ga_session_body > b").textContent;
        sheet.querySelector(".o_tk_ga_sheet_when").textContent = data.when;
        sheet.querySelector("[data-label=adult]").textContent = data.adultLabel;
        sheet.querySelector("[data-label=child]").textContent = data.childLabel;
        const adults = sheet.querySelector("[name=adults]");
        const children = sheet.querySelector("[name=children]");
        adults.value = 1;
        children.value = 0;
        adults.max = children.max = data.seats;
        this.updateTotal();
    }

    onClose(ev) {
        ev.currentTarget.closest("dialog").close();
    }

    /** A tap beside the sheet (on the dimmed page) closes it. */
    onOutside(ev) {
        const sheet = ev.currentTarget;
        const box = sheet.getBoundingClientRect();
        if (ev.target === sheet && (ev.clientY < box.top || ev.clientY > box.bottom || ev.clientX < box.left || ev.clientX > box.right)) {
            sheet.close();
        }
    }

    /** Adults and children: never below 0, together never more than the seats left. */
    onStep(ev) {
        const input = ev.currentTarget.parentElement.querySelector("input");
        const fields = [...input.form.querySelectorAll("input[type=number]")];
        const taken = fields.reduce((sum, field) => sum + (parseInt(field.value) || 0), 0);
        const step = parseInt(ev.currentTarget.dataset.step);
        if (step > 0 && taken >= (parseInt(input.max) || Infinity)) {
            return;
        }
        input.value = Math.max(0, (parseInt(input.value) || 0) + step);
        this.updateTotal();
    }

    updateTotal() {
        const sheet = this.el.querySelector("#o_tk_ga_activity_sheet");
        const adults = parseInt(sheet.querySelector("[name=adults]").value) || 0;
        const children = parseInt(sheet.querySelector("[name=children]").value) || 0;
        sheet.querySelector("[data-total]").textContent = this.money(adults * this.prices.adult + children * this.prices.child);
        sheet.querySelector(".o_tk_ga_btn_sun").disabled = adults + children <= 0;
    }

    /** An amount as the resort's currency shows it (symbol before or after, its decimals), in the page's language. */
    money(amount) {
        const { symbol, position, digits } = this.el.dataset;
        let number;
        try {
            number = new Intl.NumberFormat(document.documentElement.lang || undefined, {
                minimumFractionDigits: +digits, maximumFractionDigits: +digits,
            }).format(amount);
        } catch {
            number = amount.toFixed(+digits);
        }
        return position === "after" ? `${number} ${symbol}` : `${symbol} ${number}`;
    }

    onSubmit(ev) {
        // the browser has checked the form (a time chosen): sent once, and it shows
        ev.currentTarget.querySelector("button:not([type=button])")?.classList.add("is-busy");
    }

    // ------------------------------------------------------------------ book

    onDay(ev) {
        const chip = ev.currentTarget;
        for (const other of chip.parentElement.children) {
            other.classList.toggle("active", other === chip);
            other.setAttribute("aria-pressed", String(other === chip));
        }
        const pane = chip.closest(".o_tk_ga_pane");
        const cards = [...pane.querySelectorAll(".o_tk_ga_session")];
        for (const card of cards) {
            card.hidden = Boolean(chip.dataset.day) && card.dataset.day !== chip.dataset.day;
        }
        const shown = cards.filter((card) => !card.hidden);
        this.stagger(shown);
        pane.querySelector(".o_tk_ga_none").classList.toggle("d-none", shown.length > 0);
    }

    onPane(ev) {
        const button = ev.currentTarget;
        for (const other of button.parentElement.children) {
            other.classList.toggle("active", other === button);
            other.setAttribute("aria-pressed", String(other === button));
        }
        for (const pane of this.el.querySelectorAll(".o_tk_ga_pane")) {
            pane.classList.toggle("d-none", pane.dataset.paneId !== button.dataset.pane);
        }
    }

    // ------------------------------------------------------------------ the stay

    async onCopy(ev) {
        const button = ev.currentTarget;
        try {
            await this.waitFor(navigator.clipboard.writeText(button.dataset.copy));
        } catch {
            return;  // no clipboard (an old browser, no permission): the password is there to select
        }
        button.classList.add("is-done");
        this.waitForTimeout(() => button.classList.remove("is-done"), 2000);
    }

    async onNotify(ev) {
        const button = ev.currentTarget;
        if (await Notification.requestPermission() !== "granted" || !this.vapid) {
            return;
        }
        const subscription = await this.registration.pushManager.subscribe({
            userVisibleOnly: true, applicationServerKey: urlBase64ToUint8Array(this.vapid),
        });
        await rpc(`${this.base}/push`, { access_token: this.token, subscription: subscription.toJSON() });
        button.classList.add("active");
    }
}

registry.category("public.interactions").add("tk_resort.guest_app", TkGuestApp);
