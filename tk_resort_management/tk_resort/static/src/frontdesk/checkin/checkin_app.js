/**
 * Self check-in, step by step, for the lobby kiosk (find the booking, ID, details, signature, payment, check-in,
 * guest pass) and for online check-in before arrival (the same card, from the guest's link). Configuration in
 * session.tk_checkin: {mode: 'kiosk'|'online', base (route prefix), lib (MRZ library), property, logo, initials,
 * cover (the resort's photo), idle, payment, stay_id, key, payload, back (the guest app)}.
 */
import { Component, markup, onMounted, onWillUnmount, proxy } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { useLayoutEffect } from "@web/owl2/utils";
import { session } from "@web/session";
import { MrzScanner } from "@tk_resort/frontdesk/checkin/mrz_scanner";
import { SignaturePad } from "@tk_resort/frontdesk/checkin/signature_pad";

const EMPTY_CARD = {
    document_type: "passport", document_number: "", document_country: "", document_expiry: "", nationality: "",
    birthdate: "", arriving_from: "", going_to: "", purpose: "leisure", marketing_consent: false, email: "",
    phone: "", details: {}, document_image: null, signature: null, scanned: false,
};
const PHOTO_MAX = 1600;

export class CheckinApp extends Component {
    static template = "tk_resort.CheckinApp";
    static components = { MrzScanner, SignaturePad };
    static props = ["*"];

    setup() {
        this.config = session.tk_checkin || {};
        this.state = proxy(this.initialState());
        if (this.config.payload) {
            this.load(this.config.stay_id, this.config.key, this.config.payload);
            this.state.step = "confirm";
        }
        this.touch = () => (this.lastTouch = Date.now());
        this.touch();
        onMounted(() => {
            window.addEventListener("pointerdown", this.touch, true);
            window.addEventListener("keydown", this.touch, true);
            if (this.isKiosk) {
                this.idleTimer = setInterval(() => this.checkIdle(), 5000);
            }
        });
        // a new step starts at the top of the screen
        useLayoutEffect(() => {
            window.scrollTo({ top: 0, behavior: "instant" });
        }, () => [this.state.step]);
        onWillUnmount(() => {
            window.removeEventListener("pointerdown", this.touch, true);
            window.removeEventListener("keydown", this.touch, true);
            clearInterval(this.idleTimer);
            clearTimeout(this.payTimer);
        });
    }

    initialState() {
        return {
            step: this.config.mode === "kiosk" ? "find" : "confirm", busy: false, error: "",
            find: { name: "", reference: "" }, stayId: false, key: false, data: null,
            card: { ...EMPTY_CARD, details: {} }, scanning: false, scannedName: "", accepted: false, payment: null,
            result: null, arrival: this.config.arrival?.value || "",
        };
    }

    /** Online check-in: the guest may say when they arrive (config.arrival: {value, check_in, times}). */
    get arrival() {
        return this.isKiosk ? false : this.config.arrival || false;
    }

    get isKiosk() {
        return this.config.mode === "kiosk";
    }

    /** The steps at the top, named: done, the one on screen, to come. */
    get stepper() {
        const labels = { confirm: _t("Your stay"), id: _t("ID"), details: _t("Details"), sign: _t("Signature") };
        const order = Object.keys(labels);
        const step = this.state.step === "pay" ? "sign" : this.state.step;
        const index = step === "done" ? order.length : order.indexOf(step);
        return order.map((id, i) => ({ id, label: labels[id], done: i < index, active: i === index }));
    }

    get coverStyle() {
        return this.config.cover ? `background-image: url("${this.config.cover}")` : "";
    }

    checkIdle() {
        if (this.state.step !== "find" && Date.now() - this.lastTouch > (this.config.idle || 90) * 1000) {
            this.reset();
        }
    }

    reset() {
        clearTimeout(this.payTimer);
        Object.assign(this.state, this.initialState());
    }

    async call(route, params = {}) {
        this.state.busy = true;
        this.state.error = "";
        try {
            return await rpc(`${this.config.base}/${route}`, {
                stay_id: this.state.stayId, key: this.state.key, ...params,
            });
        } catch (error) {
            this.state.error = error.data?.message || error.message || _t("Something went wrong. Please try again.");
            throw error;
        } finally {
            this.state.busy = false;
        }
    }

    load(stayId, key, payload) {
        this.state.stayId = stayId;
        this.state.key = key;
        this.state.data = payload;
        const card = payload.card || {};
        Object.assign(this.state.card, {
            ...Object.fromEntries(Object.entries(card).filter(([name, value]) => name in EMPTY_CARD && value)),
            email: payload.stay.email, phone: payload.stay.phone, details: { ...(card.details || {}) },
        });
        if (!this.state.card.document_type) {
            this.state.card.document_type = "passport";
        }
    }

    // ------------------------------------------------------------------ steps

    async find() {
        const { name, reference } = this.state.find;
        if (!name.trim() || !reference.trim()) {
            this.state.error = _t("Type your last name and your booking number.");
            return;
        }
        const found = await this.call("find", { name, reference });
        this.load(found.stay_id, found.key, found.payload);
        this.state.step = "confirm";
    }

    confirmStay() {
        this.state.step = this.state.data.card.signed && this.isKiosk ? "pay_or_checkin" : "id";
        if (this.state.step === "pay_or_checkin") {
            return this.afterRegister();
        }
    }

    onScanned(fields) {
        const card = this.state.card;
        for (const name of ["document_type", "document_number", "document_country", "nationality", "birthdate",
                            "document_expiry"]) {
            if (fields[name]) {
                card[name] = fields[name];
            }
        }
        card.scanned = true;
        this.state.scanning = false;
        this.state.scannedName = fields.name;
    }

    async onPhoto(ev) {
        const file = ev.target.files?.[0];
        if (!file) {
            return;
        }
        const image = await new Promise((resolve, reject) => {
            const img = new Image();
            img.onload = () => resolve(img);
            img.onerror = reject;
            img.src = URL.createObjectURL(file);
        });
        const scale = Math.min(1, PHOTO_MAX / Math.max(image.width, image.height));
        const canvas = Object.assign(document.createElement("canvas"), {
            width: Math.round(image.width * scale), height: Math.round(image.height * scale),
        });
        canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
        this.state.card.document_image = canvas.toDataURL("image/jpeg", 0.85);
        URL.revokeObjectURL(image.src);
    }

    idDone() {
        const card = this.state.card;
        if (!card.document_type || !card.document_number.trim() || !card.nationality) {
            this.state.error = _t("Give your document's type and number, and your nationality.");
            return;
        }
        this.state.error = "";
        this.state.step = "details";
    }

    detailsDone() {
        this.state.error = "";
        this.state.step = "sign";
    }

    /** One step back (the card keeps what was typed). */
    back() {
        const order = ["confirm", "id", "details", "sign"];
        this.state.error = "";
        this.state.scanning = false;
        this.state.step = order[Math.max(order.indexOf(this.state.step) - 1, 0)];
    }

    onSignature(dataUrl) {
        this.state.card.signature = dataUrl;
    }

    async sign() {
        if (!this.state.card.signature) {
            this.state.error = _t("Please sign in the box.");
            return;
        }
        if (!this.state.accepted) {
            this.state.error = _t("Please accept the conditions.");
            return;
        }
        await this.call("register", { card: this.state.card, ...(this.arrival ? { arrival: this.state.arrival } : {}) });
        if (!this.isKiosk) {
            this.state.result = { done: false, online: true };
            this.state.step = "done";
            return;
        }
        return this.afterRegister();
    }

    async afterRegister() {
        if (this.config.payment && this.config.payment !== "none") {
            const payment = await this.call("pay");
            if (!payment.paid && payment.url) {
                this.state.payment = payment;
                this.state.step = "pay";
                this.pollPayment();
                return;
            }
            if (!payment.paid && this.config.payment === "required") {
                this.state.result = { done: false, message: _t("There is something left to pay: please see the front desk.") };
                this.state.step = "done";
                return;
            }
        }
        return this.checkIn();
    }

    pollPayment() {
        clearTimeout(this.payTimer);
        this.payTimer = setTimeout(async () => {
            if (this.state.step !== "pay") {
                return;
            }
            try {
                const payment = await rpc(`${this.config.base}/pay`, { stay_id: this.state.stayId, key: this.state.key });
                if (payment.paid) {
                    return this.checkIn();
                }
            } catch {
                // the next poll tries again
            }
            this.pollPayment();
        }, 4000);
    }

    async payLater() {
        clearTimeout(this.payTimer);
        return this.checkIn();
    }

    async checkIn() {
        clearTimeout(this.payTimer);
        this.state.result = await this.call("checkin");
        this.state.step = "done";
    }

    get terms() {
        return markup(this.state.data.property.text || "");
    }

    /** "Thu, Oct 15", in the page's language (a date of the stay, no time zone). */
    day(iso) {
        if (!iso) {
            return "";
        }
        const [year, month, date] = iso.split("-").map(Number);
        const options = { weekday: "short", month: "short", day: "numeric" };
        try {
            return new Intl.DateTimeFormat(document.documentElement.lang || undefined, options).format(new Date(year, month - 1, date));
        } catch {
            return iso;
        }
    }

    qr(value) {
        return `/report/barcode/?barcode_type=QR&value=${encodeURIComponent(value)}&width=280&height=280`;
    }
}
