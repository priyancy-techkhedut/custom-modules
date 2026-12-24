import { Interaction } from "@web/public/interaction";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";

import { clearError, formValues, markError, sendFailed, showAlert, validate } from "./forms";
import { animateScrollTo, escapeHtml } from "./utils";

const loadFailed = () => _t("The visiting times could not be loaded. Please try again in a moment, or call us.");
const NEXT = { office: 2, day: 3, slot: 4 };

/**
 * D5 showroom booking (/book-a-visit): office -> day -> time -> details, then the thank-you.
 * The days with a free time and the free times come from the server (/book-a-visit/slots), which checks the
 * visit again when it is booked (/book-a-visit/submit). A choice made with the mouse or a finger moves on to the
 * next step; with the keyboard, "Next Step" (or Enter) does.
 */
export class HalBooking extends Interaction {
    static selector = "form.hal-booking";
    dynamicContent = {
        _root: {
            "t-on-submit.prevent": this.onSubmit,
            "t-on-change": this.onChange,
            "t-on-input": this.onEdit,
            "t-on-click": this.onClick,
            "t-on-pointerdown.noUpdate": () => (this.byPointer = true),
            "t-on-keydown.noUpdate": () => (this.byPointer = false),
        },
    };

    setup() {
        this.panel = this.el.closest(".hal-bk");
        this.steps = [...this.el.querySelectorAll(".hal-wizard__step")];
        this.stepper = [...(this.panel?.querySelectorAll(".hal-stepper__step") || [])];
        this.back = this.el.querySelector("[data-hal-bk=back]");
        this.next = this.el.querySelector("[data-hal-bk=next]");
        this.submit = this.el.querySelector("[data-hal-bk=submit]");
        this.days = this.el.querySelector("[data-hal-bk-days]");
        this.times = this.el.querySelector("[data-hal-bk-times]");
        this.empty = this.el.querySelector("[data-hal-bk-empty]");
        this.dayName = this.el.querySelector("[data-hal-bk-dayname]");
        this.summary = document.querySelector(".hal-bk__side");
        this.choice = { office: null, day: null, slot: null };
        this.current = 1;
        this.byPointer = false;
        this.sending = false;
        this.sent = false;
    }

    start() {
        this.stepper.forEach((step) => this.addListener(step, "click", () => {
            if (!this.sent && step.classList.contains("hal-is-done")) {
                this.show(Number(step.dataset.step), true);
            }
        }));
        const office = this.checked("office");
        if (office) {
            // a single office, or the office chosen on the contact page: straight to its days
            this.chooseOffice(office, true, false);
        } else {
            this.show(1, false);
        }
    }

    checked(name) {
        return this.el.querySelector(`input[name="${name}"]:checked`);
    }

    setSummary(key, text) {
        const value = this.summary?.querySelector(`[data-hal-bk-sum="${key}"]`);
        if (value) {
            value.textContent = text || "—";
        }
    }

    loading(box) {
        box.innerHTML = `<p class="hal-bk__loading">${escapeHtml(_t("Loading the free times…"))}</p>`;
    }

    onEdit(ev) {
        if (ev.target.classList?.contains("hal-is-invalid")) {
            clearError(ev.target);
        }
    }

    onChange(ev) {
        const input = ev.target;
        if (input.type !== "radio") {
            this.onEdit(ev);
        } else if (input.name === "office") {
            this.chooseOffice(input, this.byPointer, true);
        } else if (input.name === "day") {
            this.chooseDay(input, this.byPointer);
        } else if (input.name === "slot") {
            this.chooseSlot(input, this.byPointer);
        }
    }

    onClick(ev) {
        const target = ev.target;
        if (target.closest?.("[data-hal-bk=back]")) {
            this.show(this.current - 1, true);
        } else if (target.closest?.("[data-hal-bk=next]")) {
            this.goNext();
        } else if (target.matches?.("input[type=radio]") && this.byPointer && target.checked
                   && this.choice[target.name] === target.value && NEXT[target.name]) {
            // a click on the choice already made (no change event): move on
            this.show(NEXT[target.name], true);
        }
    }

    async chooseOffice(input, advance, scroll) {
        const office = input.value;
        this.setSummary("office", input.dataset.title);
        if (this.choice.office === office) {
            if (advance) {
                this.show(2, scroll);
            }
            return;
        }
        this.choice = { office, day: null, slot: null };
        this.setSummary("day", "");
        this.setSummary("time", "");
        this.times.replaceChildren();
        const loaded = this.loadDays(office);
        if (advance) {
            this.show(2, scroll);
        }
        await loaded;
    }

    async loadDays(office) {
        this.loading(this.days);
        this.empty.hidden = true;
        let result;
        try {
            result = await this.waitFor(rpc("/book-a-visit/slots", { office_id: Number(office) }));
        } catch {
            result = { ok: false, message: loadFailed() };
        }
        if (this.choice.office !== office) {
            return; // another office was chosen meanwhile
        }
        if (!result?.ok) {
            this.days.replaceChildren();
            showAlert(this.el, result?.message || loadFailed());
            return;
        }
        this.days.innerHTML = result.days.map((day) => `<label class="hal-bk-day">`
            + `<input type="radio" name="day" value="${escapeHtml(day.value)}" data-label="${escapeHtml(day.label)}"/>`
            + `<span><small>${escapeHtml(day.weekday)}</small><b>${escapeHtml(day.day)}</b>`
            + `<small>${escapeHtml(day.month)}</small></span></label>`).join("");
        this.empty.hidden = result.days.length > 0;
    }

    async chooseDay(input, advance) {
        const day = input.value;
        this.setSummary("day", input.dataset.label);
        if (this.choice.day === day) {
            if (advance) {
                this.show(3, true);
            }
            return;
        }
        this.choice.day = day;
        this.choice.slot = null;
        this.setSummary("time", "");
        if (this.dayName) {
            this.dayName.textContent = input.dataset.label;
        }
        const loaded = this.loadTimes(this.choice.office, day);
        if (advance) {
            this.show(3, true);
        }
        await loaded;
    }

    async loadTimes(office, day) {
        this.loading(this.times);
        let result;
        try {
            result = await this.waitFor(rpc("/book-a-visit/slots", { office_id: Number(office), day }));
        } catch {
            result = { ok: false, message: loadFailed() };
        }
        if (this.choice.office !== office || this.choice.day !== day) {
            return;
        }
        if (!result?.ok) {
            this.times.replaceChildren();
            showAlert(this.el, result?.message || loadFailed());
            return;
        }
        if (!result.slots.length) {
            this.times.innerHTML = `<p class="hal-bk__none">${escapeHtml(
                _t("This day is fully booked now. Please choose another day."))}</p>`;
            return;
        }
        this.times.innerHTML = result.slots.map((slot) => `<label class="hal-bk-time">`
            + `<input type="radio" name="slot" value="${escapeHtml(slot.value)}" data-label="${escapeHtml(slot.label)}"/>`
            + `<span>${escapeHtml(slot.label)}</span></label>`).join("");
    }

    chooseSlot(input, advance) {
        this.choice.slot = input.value;
        this.setSummary("time", input.dataset.label);
        if (advance) {
            this.show(4, true);
        }
    }

    /** "Next Step" (or Enter): the choice of the step is needed. */
    goNext() {
        const name = Object.keys(NEXT).find((key) => NEXT[key] === this.current + 1);
        const input = name && this.checked(name);
        if (!input) {
            const messages = {
                office: _t("Please choose an office."),
                day: _t("Please choose a day."),
                slot: _t("Please choose a time."),
            };
            showAlert(this.el, messages[name] || "");
            return;
        }
        if (name === "office") {
            this.chooseOffice(input, true, true);
        } else if (name === "day") {
            this.chooseDay(input, true);
        } else {
            this.chooseSlot(input, true);
        }
    }

    show(n, scroll) {
        n = Math.max(1, Math.min(this.steps.length, n));
        this.current = n;
        showAlert(this.el, "");
        this.steps.forEach((step) => step.classList.toggle("hal-is-active", Number(step.dataset.step) === n));
        this.stepper.forEach((step) => {
            const k = Number(step.dataset.step);
            step.classList.toggle("hal-is-active", k === n);
            step.classList.toggle("hal-is-done", k < n);
        });
        this.back.hidden = n === 1;
        this.next.hidden = n === this.steps.length;
        this.submit.hidden = n !== this.steps.length;
        const progress = this.el.querySelector(".hal-wizard__progress b");
        if (progress) {
            progress.textContent = n;
        }
        if (scroll) {
            const anchor = this.panel || this.el;
            const top = anchor.getBoundingClientRect().top + window.scrollY - 130;
            if (window.scrollY > top) {
                animateScrollTo(top, 300);
            }
        }
    }

    async onSubmit() {
        if (this.sending || this.sent) {
            return;
        }
        if (this.current < this.steps.length) {
            this.goNext();
            return;
        }
        const invalid = validate(this.el, this.steps[this.steps.length - 1], {
            groupMessage: _t("Please choose an option"),
        });
        if (invalid) {
            invalid.focus();
            return;
        }
        this.sending = true;
        this.submit.setAttribute("disabled", "disabled");
        showAlert(this.el, "");
        let result;
        try {
            result = await this.waitFor(rpc("/book-a-visit/submit", {
                office_id: Number(this.choice.office),
                slot: this.choice.slot,
                values: formValues(this.el),
            }));
        } catch {
            result = { ok: false, message: sendFailed() };
        }
        this.sending = false;
        this.submit.removeAttribute("disabled");
        if (result?.ok) {
            this.done(result.summary);
            return;
        }
        if (result?.slot_taken) {
            // the time was just taken by someone else: the free times again
            this.choice.slot = null;
            this.setSummary("time", "");
            this.show(3, true);
            if (this.choice.day) {
                await this.loadTimes(this.choice.office, this.choice.day);
            }
            showAlert(this.el, result.message);
            return;
        }
        let first = null;
        for (const [name, message] of Object.entries(result?.errors || {})) {
            const field = this.el.querySelector(`[name="${CSS.escape(name)}"]`);
            if (field && field.type !== "hidden") {
                markError(field, message);
                first = first || field;
            }
        }
        showAlert(this.el, result?.message || sendFailed());
        first?.focus();
    }

    done(summary) {
        this.sent = true;
        this.el.classList.add("hal-is-sent");
        this.panel?.classList.add("hal-is-sent");
        this.stepper.forEach((step) => {
            step.classList.remove("hal-is-active");
            step.classList.add("hal-is-done");
        });
        const when = this.el.querySelector("[data-hal-bk-sent]");
        if (when) {
            when.textContent = summary ? `${summary.date} · ${summary.time} · ${summary.office}` : "";
        }
        this.el.querySelector(".hal-wizard__sent").hidden = false;
    }
}

registry.category("public.interactions").add("tk_hal_website.booking", HalBooking);
