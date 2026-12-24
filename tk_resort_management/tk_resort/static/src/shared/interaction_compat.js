/**
 * Odoo 18 has no `@web/public/interaction` (the Interaction framework of Odoo 19). This runs the same classes
 * (static selector, dynamicContent with "t-on-<event>" entries, setup/start, addListener, debounced, throttled,
 * waitFor, waitForTimeout) as a public widget, so the booking site and the guest app need no other change.
 *
 * Not supported (the two apps do not use them): t-att-*, t-out, t-if, t-component, services, renderAt.
 */
import publicWidget from "@web/legacy/js/public/public_widget";

// events that do not bubble: listened to while they go down, on the root
const NO_BUBBLE = new Set(["close", "focus", "blur", "load", "scroll", "toggle", "pointerenter", "mouseenter"]);

function withTarget(ev, target) {
    return new Proxy(ev, {
        get(event, prop) {
            if (prop === "currentTarget") {
                return target;
            }
            const value = event[prop];
            return typeof value === "function" ? value.bind(event) : value;
        },
    });
}

export class Interaction {
    static selector = "";

    constructor(el) {
        this.el = el;
        this.__cleanups = [];
        this.__dead = false;
    }

    setup() {}
    start() {}
    destroy() {}

    addListener(target, event, handler, options) {
        const bound = handler.bind(this);
        target.addEventListener(event, bound, options);
        this.__cleanups.push(() => target.removeEventListener(event, bound, options));
    }

    debounced(fn, delay = 0) {
        let timer;
        const run = (...args) => {
            clearTimeout(timer);
            timer = setTimeout(() => !this.__dead && fn.apply(this, args), delay);
        };
        this.__cleanups.push(() => clearTimeout(timer));
        return run;
    }

    throttled(fn) {
        let frame = 0;
        const run = (...args) => {
            if (frame) {
                return;
            }
            frame = requestAnimationFrame(() => {
                frame = 0;
                if (!this.__dead) {
                    fn.apply(this, args);
                }
            });
        };
        this.__cleanups.push(() => cancelAnimationFrame(frame));
        return run;
    }

    /** A promise that settles only while the interaction lives. */
    waitFor(promise) {
        return new Promise((resolve, reject) => {
            Promise.resolve(promise).then(
                (value) => !this.__dead && resolve(value),
                (error) => !this.__dead && reject(error)
            );
        });
    }

    waitForTimeout(fn, delay) {
        const id = setTimeout(() => !this.__dead && fn.call(this), delay);
        this.__cleanups.push(() => clearTimeout(id));
        return id;
    }

    __attachDynamicContent() {
        const content = this.dynamicContent || {};
        const specials = { _root: this.el, _window: window, _document: document, _body: document.body };
        for (const [selector, entries] of Object.entries(content)) {
            for (const [key, handler] of Object.entries(entries)) {
                const match = key.match(/^t-on-([\w-]+)((?:\.[\w-]+)*)$/);
                if (!match || typeof handler !== "function") {
                    continue;
                }
                const [, event, modifiers] = match;
                const options = {
                    capture: false,
                    passive: modifiers.includes(".passive") ? true : undefined,
                };
                if (selector in specials) {
                    this.addListener(specials[selector], event, handler, options);
                    continue;
                }
                const bound = handler.bind(this);
                const listener = (ev) => {
                    const hit = ev.target.closest?.(selector);
                    if (hit && this.el.contains(hit)) {
                        bound(withTarget(ev, hit));
                    }
                };
                options.capture = NO_BUBBLE.has(event);
                this.el.addEventListener(event, listener, options);
                this.__cleanups.push(() => this.el.removeEventListener(event, listener, options));
            }
        }
    }

    __run() {
        this.setup();
        this.__attachDynamicContent();
        this.start();
    }

    __stop() {
        this.__dead = true;
        this.destroy();
        for (const cleanup of this.__cleanups.splice(0)) {
            cleanup();
        }
    }
}

export function registerInteraction(name, InteractionClass) {
    publicWidget.registry[name] = publicWidget.Widget.extend({
        selector: InteractionClass.selector,
        start() {
            this.__interaction = new InteractionClass(this.el);
            this.__interaction.__run();
            return this._super(...arguments);
        },
        destroy() {
            this.__interaction?.__stop();
            this._super(...arguments);
        },
    });
}
