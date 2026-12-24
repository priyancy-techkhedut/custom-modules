import { Interaction } from "@web/public/interaction";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";

import { animateScrollTo, escapeHtml } from "./utils";

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
export const sendFailed = () => _t("Your message could not be sent. Please try again in a moment, or call us.");

/** The element that shows a field's error (the .hal-field, else the label's parent). */
function errorHost(field) {
    return field.closest(".hal-field") || field.closest("label")?.parentElement || field.parentElement;
}

export function markError(field, message) {
    field.classList.add("hal-is-invalid");
    const host = errorHost(field);
    if (![...host.children].some((c) => c.classList.contains("hal-error"))) {
        const span = document.createElement("span");
        span.className = "hal-error";
        span.textContent = message;
        host.appendChild(span);
    }
}

export function clearError(field) {
    field.classList.remove("hal-is-invalid");
    [...errorHost(field).children].filter((c) => c.classList.contains("hal-error")).forEach((c) => c.remove());
}

/**
 * Validate the [required] controls inside `scope`. Radio groups / multi-box
 * groups need one checked option, single boxes must be ticked, emails must look
 * like emails. Returns the first invalid control (or null).
 */
export function validate(form, scope, { groupMessage }) {
    let first = null;
    const seen = new Set();
    for (const field of scope.querySelectorAll("[required]")) {
        const value = (field.value || "").trim();
        clearError(field);
        let error = null;
        if (field.type === "checkbox" || field.type === "radio") {
            const group = form.querySelectorAll(`input[name="${CSS.escape(field.name)}"]`);
            if (field.type === "radio" || group.length > 1) {
                if (seen.has(field.name)) {
                    continue;
                }
                seen.add(field.name);
                clearError(group[0]);
                if (![...group].some((g) => g.checked)) {
                    markError(group[0], groupMessage);
                    first = first || group[0];
                }
                continue;
            }
            if (!field.checked) {
                error = _t("Please tick this to continue");
            }
        } else if (!value) {
            error = _t("This field is required");
        } else if (field.type === "email" && !EMAIL.test(value)) {
            error = _t("Enter a valid email address");
        }
        if (error) {
            markError(field, error);
            first = first || field;
        }
    }
    return first;
}

/** The answers of a form as {name: [values]} (unticked boxes are left out, as in a normal post). */
export function formValues(form) {
    const values = {};
    for (const [name, value] of new FormData(form)) {
        if (typeof value === "string") {
            (values[name] = values[name] || []).push(value);
        }
    }
    return values;
}

export function showAlert(form, message) {
    const alert = form.querySelector(".hal-form__alert");
    if (alert) {
        alert.textContent = message || "";
        alert.hidden = !message;
    }
}

/**
 * Send a form (data-hal-form = its key) to the server, which checks it again and creates
 * a CRM lead. Returns null once sent, else the first field the server rejected (or the form).
 */
async function sendForm(interaction, form) {
    const submit = form.querySelector("button[type=submit]");
    showAlert(form, "");
    submit?.setAttribute("disabled", "disabled");
    let result;
    try {
        result = await interaction.waitFor(rpc("/hal/form/submit", {
            form: form.dataset.halForm,
            values: formValues(form),
        }));
    } catch {
        result = { ok: false, message: sendFailed() };
    }
    if (result?.ok) {
        const sent = form.querySelector(".hal-wizard__sent");
        if (sent) {
            sent.hidden = false;
        }
        return null;
    }
    submit?.removeAttribute("disabled");
    let first = null;
    for (const [name, message] of Object.entries(result?.errors || {})) {
        const field = form.querySelector(`[name="${CSS.escape(name)}"]`);
        if (field && field.type !== "hidden") {
            markError(field, message);
            first = first || field;
        }
    }
    showAlert(form, result?.message || sendFailed());
    return first || form;
}

/** Single-step forms (contact, after-sales): inline validation, then the confirmation block. */
export class HalSimpleForm extends Interaction {
    static selector = "form.hal-simpleform";
    dynamicContent = {
        _root: {
            "t-on-submit.prevent": this.onSubmit,
            "t-on-input": this.onEdit,
            "t-on-change": this.onEdit,
        },
    };

    onEdit(ev) {
        if (ev.target.classList?.contains("hal-is-invalid")) {
            clearError(ev.target);
        }
    }

    async onSubmit() {
        if (this.sending) {
            return;
        }
        const first = validate(this.el, this.el, { groupMessage: _t("Please choose an option") });
        if (first) {
            first.focus();
            return;
        }
        if (!this.el.dataset.halForm) {
            const sent = this.el.querySelector(".hal-wizard__sent");
            if (sent) {
                sent.hidden = false;
            }
            this.el.querySelector("button[type=submit]")?.setAttribute("disabled", "disabled");
            return;
        }
        this.sending = true;
        const invalid = await sendForm(this, this.el);
        this.sending = false;
        invalid?.focus?.();
    }
}

/** Multi-step wizard (financing, request a quotation). */
export class HalWizard extends Interaction {
    static selector = "form.hal-wizard";
    dynamicContent = {
        _root: {
            "t-on-submit.prevent": this.onSubmit,
            "t-on-input": this.onEdit,
            "t-on-change": this.onEdit,
            "t-on-click": this.onClick,
        },
    };

    setup() {
        this.steps = [...this.el.querySelectorAll(".hal-wizard__step")];
        this.stepper = [...(this.el.closest(".hal-panel")?.querySelectorAll(".hal-stepper .hal-stepper__step") || [])];
        this.back = this.el.querySelector("[data-wizard=back]");
        this.next = this.el.querySelector("[data-wizard=next]");
        this.submit = this.el.querySelector("[data-wizard=submit]");
        this.total = this.steps.length;
        this.current = 1;
    }

    start() {
        this.stepper.forEach((step) => this.addListener(step, "click", () => {
            if (step.classList.contains("hal-is-done")) {
                this.show(Number(step.dataset.step), true);
            }
        }));
        this.show(1, false);
    }

    step(n) {
        return this.steps.find((s) => Number(s.dataset.step) === n);
    }

    onEdit(ev) {
        if (ev.target.classList?.contains("hal-is-invalid")) {
            clearError(ev.target);
        }
    }

    onClick(ev) {
        const target = ev.target.closest("[data-wizard], .hal-review__edit");
        if (!target) {
            return;
        }
        if (target.matches("[data-wizard=next]")) {
            const first = validate(this.el, this.step(this.current), { groupMessage: _t("Please choose at least one option") });
            if (first) {
                first.focus();
            } else {
                this.show(Math.min(this.total, this.current + 1), true);
            }
        } else if (target.matches("[data-wizard=back]")) {
            this.show(Math.max(1, this.current - 1), true);
        } else if (target.matches(".hal-review__edit")) {
            this.show(Number(target.dataset.goto), true);
        }
    }

    readable(scope) {
        return [...scope.querySelectorAll("[data-label]")].map((el) => {
            let value;
            if (el.matches("input[type=checkbox]")) {
                value = el.checked ? "Yes" : "No";
            } else if (el.matches(".hal-radiogroup, .hal-pickgrid, .hal-tagpick")) {
                value = [...el.querySelectorAll("input:checked")].map((i) => i.value).join(", ");
            } else {
                value = (el.value || "").trim();
            }
            return { label: el.dataset.label, value };
        });
    }

    buildReview() {
        let html = "";
        for (const step of this.steps) {
            const n = Number(step.dataset.step);
            if (n === this.total) {
                continue;
            }
            const title = step.querySelector(".hal-wizard__head h3")?.textContent.trim() || "";
            html += `<div class="hal-review__group"><div class="hal-review__head"><h5>${escapeHtml(title)}</h5>`
                + `<button type="button" class="hal-review__edit" data-goto="${n}">Edit</button></div><dl class="hal-review__list">`;
            for (const row of this.readable(step)) {
                const empty = !row.value;
                html += `<div><dt>${escapeHtml(row.label)}</dt><dd${empty ? ' class="hal-is-empty"' : ""}>`
                    + `${empty ? escapeHtml(_t("Not provided")) : escapeHtml(row.value)}</dd></div>`;
            }
            html += "</dl></div>";
        }
        const review = this.el.querySelector(".hal-review");
        if (review) {
            review.innerHTML = html;
        }
    }

    show(n, scroll) {
        this.current = n;
        this.steps.forEach((s) => s.classList.toggle("hal-is-active", Number(s.dataset.step) === n));
        this.stepper.forEach((s) => {
            const k = Number(s.dataset.step);
            s.classList.toggle("hal-is-active", k === n);
            s.classList.toggle("hal-is-done", k < n);
        });
        if (this.back) {
            this.back.hidden = n === 1;
        }
        if (this.next) {
            this.next.hidden = n === this.total;
        }
        if (this.submit) {
            this.submit.hidden = n !== this.total;
        }
        const progress = this.el.querySelector(".hal-wizard__progress b");
        if (progress) {
            progress.textContent = n;
        }
        if (n === this.total) {
            this.buildReview();
        }
        if (scroll) {
            const anchor = this.stepper[0] || this.el;
            const top = anchor.getBoundingClientRect().top + window.scrollY - 130;
            if (window.scrollY > top) {
                animateScrollTo(top, 300);
            }
        }
    }

    /** Show the step holding `field` and put the cursor in it. */
    focusField(field) {
        const step = field.closest(".hal-wizard__step");
        if (step && Number(step.dataset.step) !== this.current) {
            this.show(Number(step.dataset.step), true);
        }
        field.focus();
    }

    async onSubmit() {
        if (this.sending) {
            return;
        }
        for (const step of this.steps) {
            const first = validate(this.el, step, { groupMessage: _t("Please choose at least one option") });
            if (first) {
                this.focusField(first);
                return;
            }
        }
        if (!this.el.dataset.halForm) {
            const sent = this.el.querySelector(".hal-wizard__sent");
            if (sent) {
                sent.hidden = false;
            }
            this.submit?.setAttribute("disabled", "disabled");
            return;
        }
        this.sending = true;
        const invalid = await sendForm(this, this.el);
        this.sending = false;
        if (invalid && invalid !== this.el) {
            this.focusField(invalid);
        }
    }
}

/** Financing repayment estimator (straight-line annuity). */
export class HalEstimator extends Interaction {
    static selector = "#halEstimator";
    dynamicContent = {
        _root: { "t-on-submit.prevent": () => {} },
        "input[type=range]": { "t-on-input": this.recalc, "t-on-change": this.recalc },
        "[data-hal-estimator-apply]": { "t-on-click": this.apply },
    };

    start() {
        this.recalc();
    }

    recalc() {
        const d = this.el.dataset;
        const currency = d.currency || "USD";
        const money = (n) => `${currency} ${Math.round(n).toLocaleString("en-US")}`;
        const num = (id) => Number(this.el.querySelector(`#${id}`)?.value || 0);
        const price = num("hal-estPrice");
        const depPct = num("hal-estDeposit");
        const months = num("hal-estTerm") || 1;
        const rate = num("hal-estRate");
        const deposit = (price * depPct) / 100;
        const principal = price - deposit;
        const i = rate / 100 / 12;
        const monthly = i === 0 ? principal / months : (principal * i) / (1 - Math.pow(1 + i, -months));
        const total = monthly * months;
        const out = {
            price: money(price),
            deposit: `${depPct}% · ${money(deposit)}`,
            term: `${months} months`,
            rate: `${rate.toFixed(1)}% a year`,
            financed: money(principal),
            monthly: principal > 0 ? money(monthly) : money(0),
            interest: money(Math.max(0, total - principal)),
            total: money(Math.max(0, total)),
        };
        for (const [key, value] of Object.entries(out)) {
            this.el.querySelectorAll(`[data-out="${key}"]`).forEach((el) => (el.textContent = value));
        }
    }

    /** "Apply With These Figures": the estimate goes with the financing request, its term is chosen. */
    apply() {
        const form = document.querySelector("form[data-hal-form=financing]");
        if (!form) {
            return;
        }
        const out = (key) => this.el.querySelector(`[data-out="${key}"]`)?.textContent.trim() || "";
        const figures = form.querySelector("input[name=estimator]");
        if (figures) {
            figures.value = [
                "Price " + out("price"),
                "Deposit " + out("deposit"),
                out("term"),
                out("rate"),
                "Monthly " + out("monthly"),
            ].join(" · ");
        }
        const months = Number(this.el.querySelector("#hal-estTerm")?.value || 0);
        const term = form.querySelector("select[name=term]");
        const option = term && [...term.options].find((o) => o.value && parseInt(o.value, 10) === months);
        if (option) {
            term.value = option.value;
        }
    }
}

/**
 * CR9 WhatsApp: when the website has a WhatsApp number (the pop-up is only rendered then), a click on
 * a quote button (any link to /request-quotation) asks "WhatsApp or online form?"; the "Prefer
 * WhatsApp?" boxes open the WhatsApp step directly. Name + phone create a CRM lead on the server,
 * which answers with the wa.me link of the country (ready-made message), opened in a new tab.
 */
export class HalQuoteChoice extends Interaction {
    static selector = "#halQuoteModal";
    dynamicContent = {
        "[data-hal-close]": { "t-on-click": this.close },
        "[data-hal-goto]": { "t-on-click.prevent.withTarget": (ev, el) => this.show(el.dataset.halGoto) },
        "form[data-step=whatsapp]": { "t-on-submit.prevent": this.onSubmit, "t-on-input": this.onEdit },
    };

    setup() {
        this.form = this.el.querySelector("form[data-step=whatsapp]");
        this.formLink = this.el.querySelector("[data-hal-form-link]");
        this.opened = this.el.querySelector(".hal-quotemodal__opened");
        this.opener = null;
        this.sending = false;
    }

    start() {
        this.addListener(document, "click.capture", (ev) => this.onDocumentClick(ev));
        this.addListener(document, "keydown", (ev) => {
            if (ev.key === "Escape" && !this.el.hidden) {
                this.close();
            }
        });
    }

    onDocumentClick(ev) {
        if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) {
            return;
        }
        const trigger = ev.target.closest('a[href^="/request-quotation"], [data-hal-whatsapp-open]');
        if (!trigger || this.el.contains(trigger)) {
            return;
        }
        ev.preventDefault();
        if (trigger.matches("[data-hal-whatsapp-open]")) {
            // the floating button of a vehicle / accessory page carries that item (data-hal-quote)
            const quote = trigger.dataset.halQuote || "";
            this.open(trigger, quote, "whatsapp", "/request-quotation" + quote);
        } else {
            const url = new URL(trigger.getAttribute("href"), window.location.href);
            this.open(trigger, url.search, "choice", url.pathname + url.search);
        }
    }

    open(trigger, quote, step, formHref) {
        this.opener = trigger;
        this.form.elements.quote.value = quote;
        this.form.elements.page.value = window.location.pathname;
        this.formLink.setAttribute("href", formHref);
        this.opened.hidden = true;
        showAlert(this.form, "");
        this.el.hidden = false;
        document.documentElement.classList.add("hal-modal-open");
        this.show(step);
    }

    show(step) {
        for (const panel of this.el.querySelectorAll(".hal-quotemodal__step")) {
            panel.hidden = panel.dataset.step !== step;
        }
        const focus = step === "whatsapp" ? this.form.elements["full-name"] : this.el.querySelector(".hal-quotemodal__choice");
        focus?.focus();
    }

    close() {
        this.el.hidden = true;
        document.documentElement.classList.remove("hal-modal-open");
        this.opener?.focus?.();
    }

    onEdit(ev) {
        if (ev.target.classList?.contains("hal-is-invalid")) {
            clearError(ev.target);
        }
    }

    async onSubmit() {
        if (this.sending) {
            return;
        }
        const invalid = validate(this.form, this.form, { groupMessage: "" });
        if (invalid) {
            invalid.focus();
            return;
        }
        // the WhatsApp tab is opened during the click: browsers block windows opened after a request
        const tab = window.open("", "_blank");
        const submit = this.form.querySelector("button[type=submit]");
        this.sending = true;
        submit.setAttribute("disabled", "disabled");
        showAlert(this.form, "");
        let result;
        try {
            result = await this.waitFor(rpc("/hal/form/submit", { form: "whatsapp", values: formValues(this.form) }));
        } catch {
            result = { ok: false, message: sendFailed() };
        }
        this.sending = false;
        submit.removeAttribute("disabled");
        if (result?.ok && result.whatsapp_url) {
            this.el.querySelector(".hal-quotemodal__walink").setAttribute("href", result.whatsapp_url);
            this.opened.hidden = false;
            if (tab) {
                tab.opener = null;
                tab.location.href = result.whatsapp_url;
            } else {
                window.location.assign(result.whatsapp_url);
            }
            return;
        }
        tab?.close();
        for (const [name, message] of Object.entries(result?.errors || {})) {
            const field = this.form.querySelector(`[name="${CSS.escape(name)}"]`);
            if (field && field.type !== "hidden") {
                markError(field, message);
            }
        }
        showAlert(this.form, result?.message || sendFailed());
    }
}

registry
    .category("public.interactions")
    .add("tk_hal_website.simple_form", HalSimpleForm)
    .add("tk_hal_website.wizard", HalWizard)
    .add("tk_hal_website.estimator", HalEstimator)
    .add("tk_hal_website.quote_choice", HalQuoteChoice);
