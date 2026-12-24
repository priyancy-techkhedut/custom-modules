import { Interaction } from "@web/public/interaction";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

const SEARCH_FROM = 10; // lists with this many choices or more get a search box
const TYPE_AHEAD_MS = 700;
const CHECK_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7" fill="none" '
    + 'stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const SEARCH_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" '
    + 'stroke="currentColor" stroke-width="2"/><path d="M20 20l-3.5-3.5" fill="none" stroke="currentColor" '
    + 'stroke-width="2" stroke-linecap="round"/></svg>';

let counter = 0;
let current = null; // the list open on the page (one at a time)

/** Text without accents, lower case (search and type-ahead). */
const fold = (text) => text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** addEventListener that returns its own remover. */
function on(target, event, handler, options) {
    target.addEventListener(event, handler, options);
    return () => target.removeEventListener(event, handler, options);
}

/**
 * CR24: the HAL dropdown list of every single-choice <select> of the website (HAL pages and Odoo's own
 * pages: checkout address, account). The <select> stays the field: its look, value, validation, form
 * posting and the other scripts' change listeners are untouched; only the browser's list is replaced by
 * a HAL list (mouse, touch, keyboard, type-ahead, a search box from 10 choices). A choice sets the
 * select's value and dispatches `input` + `change`, like the browser does. Options added or removed by
 * other scripts (e.g. the states of the chosen country) are followed. `.hal-native-select` opts out.
 */
export class HalSelect extends Interaction {
    static selector = "select:not([multiple]):not(.hal-native-select)";

    setup() {
        this.panel = null;
        this.items = [];
        this.active = -1;
        this.query = "";
        this.typed = "";
        this.typedAt = 0;
        this.touch = null;
        this.offs = [];
    }

    start() {
        if (this.el.size > 1) {
            return;
        }
        this.el.classList.add("hal-sel");
        this.addListener(this.el, "mousedown.noUpdate", this.onMouseDown);
        this.addListener(this.el, "touchstart.noUpdate", this.onTouchStart, { passive: true });
        this.addListener(this.el, "touchmove.noUpdate", this.onTouchMove, { passive: true });
        this.addListener(this.el, "touchend.noUpdate", this.onTouchEnd, { passive: false });
        this.addListener(this.el, "keydown.noUpdate", this.onKeyDown);
        this.addListener(this.el, "blur.noUpdate", this.onBlur);
        this.registerCleanup(() => {
            this.close(false);
            this.el.classList.remove("hal-sel");
        });
    }

    // ------------------------------------------------------------------ opening (the browser's list never opens)
    onMouseDown(ev) {
        if (ev.button !== 0) {
            return;
        }
        ev.preventDefault();
        if (this.el.disabled) {
            return;
        }
        this.el.focus({ preventScroll: true });
        this.panel ? this.close() : this.open();
    }

    onTouchStart(ev) {
        const t = ev.touches[0];
        this.touch = { x: t.clientX, y: t.clientY, moved: false };
    }

    onTouchMove(ev) {
        const t = ev.touches[0];
        if (this.touch && Math.hypot(t.clientX - this.touch.x, t.clientY - this.touch.y) > 10) {
            this.touch.moved = true;
        }
    }

    onTouchEnd(ev) {
        const touch = this.touch;
        this.touch = null;
        if (!touch || touch.moved) {
            return; // the page was scrolled
        }
        ev.preventDefault(); // no click, no focus: the phone's own picker stays closed
        if (!this.el.disabled) {
            this.panel ? this.close(false) : this.open(true);
        }
    }

    onKeyDown(ev) {
        if (this.panel) {
            this.onListKey(ev, false);
            return;
        }
        const opens = [" ", "Enter", "F4"].includes(ev.key)
            || ["ArrowDown", "ArrowUp"].includes(ev.key) && !ev.ctrlKey && !ev.metaKey;
        if (opens && !this.el.disabled) {
            ev.preventDefault();
            this.open();
        }
    }

    onBlur(ev) {
        if (this.panel && !this.panel.contains(ev.relatedTarget)) {
            this.close(false);
        }
    }

    // ------------------------------------------------------------------ the list
    open(byTouch = false) {
        if (this.panel || this.el.disabled) {
            return;
        }
        current?.close(false);
        current = this;
        this.byTouch = byTouch;
        const rect = this.el.getBoundingClientRect();
        if (rect.bottom < 0 || rect.top > window.innerHeight) {
            this.el.scrollIntoView({ block: "nearest", behavior: "instant" }); // opened while off-screen (e.g. by a script)
        }
        const id = `hal-sel-${++counter}`;
        const panel = document.createElement("div");
        panel.className = "hal-sel-panel";
        panel.id = id;
        panel.style.fontFamily = getComputedStyle(this.el).fontFamily;
        this.search = null;
        if (this.choiceCount() >= SEARCH_FROM) {
            const box = document.createElement("div");
            box.className = "hal-sel-panel__search";
            box.innerHTML = SEARCH_ICON;
            const input = document.createElement("input");
            input.type = "text";
            input.autocomplete = "off";
            input.spellcheck = false;
            input.placeholder = _t("Search…");
            input.setAttribute("aria-label", _t("Search"));
            input.setAttribute("aria-controls", `${id}-list`);
            box.append(input);
            panel.append(box);
            this.search = input;
        }
        const list = document.createElement("ul");
        list.className = "hal-sel-panel__list";
        list.id = `${id}-list`;
        list.setAttribute("role", "listbox");
        const label = this.el.labels?.[0]?.textContent.trim() || this.el.getAttribute("aria-label")
            || this.el.dataset.label;
        if (label) {
            list.setAttribute("aria-label", label);
        }
        panel.append(list);
        document.body.append(panel);
        this.panel = panel;
        this.list = list;
        this.query = "";
        this.render();
        this.place();
        this.scrollToActive();
        this.el.classList.add("hal-sel--open");
        this.el.setAttribute("aria-expanded", "true");
        this.el.setAttribute("aria-controls", list.id);

        // a choice keeps the focus where it is (the select or the search box)
        this.offs.push(
            on(list, "mousedown", (ev) => ev.preventDefault()),
            on(list, "click", (ev) => {
                const li = ev.target.closest(".hal-sel-panel__opt");
                const item = li && this.items.find((i) => i.el === li);
                if (item) {
                    this.choose(item, !byTouch);
                }
            }),
            on(list, "mousemove", (ev) => {
                const li = ev.target.closest(".hal-sel-panel__opt");
                const index = this.items.findIndex((i) => i.el === li);
                if (index >= 0 && index !== this.active && !this.items[index].disabled) {
                    this.setActive(index, false);
                }
            }),
            on(document, "pointerdown", (ev) => {
                if (!panel.contains(ev.target) && ev.target !== this.el) {
                    this.close(false);
                }
            }, true),
            on(window, "scroll", (ev) => {
                if (!panel.contains(ev.target)) {
                    this.place();
                }
            }, true),
            on(window, "resize", () => this.place()),
        );
        if (this.search) {
            this.offs.push(
                on(this.search, "input", () => {
                    this.query = this.search.value;
                    this.render();
                    this.place();
                    this.list.scrollTop = 0;
                }),
                on(this.search, "keydown", (ev) => this.onListKey(ev, true)),
                on(this.search, "blur", (ev) => {
                    if (ev.relatedTarget !== this.el && !panel.contains(ev.relatedTarget)) {
                        this.close(false);
                    }
                }),
            );
        }
        // the states of a country, options added by a script...: the list follows
        this.observer = new MutationObserver(() => {
            this.render();
            this.place();
        });
        // (only the options' own attributes: the list's aria-* / class changes on the select are not followed)
        this.observer.observe(this.el, {
            childList: true, subtree: true, characterData: true,
            attributes: true, attributeFilter: ["disabled", "hidden", "label", "style", "value"],
        });
        requestAnimationFrame(() => panel.classList.add("hal-is-in"));
        if (this.search && !byTouch) {
            this.search.focus({ preventScroll: true });
        }
    }

    close(refocus = true) {
        if (!this.panel) {
            return;
        }
        const hadFocus = this.panel.contains(document.activeElement);
        this.observer?.disconnect();
        this.offs.forEach((off) => off());
        this.offs = [];
        this.panel.remove();
        this.panel = this.list = this.search = null;
        this.items = [];
        this.active = -1;
        this.el.classList.remove("hal-sel--open");
        this.el.setAttribute("aria-expanded", "false");
        this.el.removeAttribute("aria-activedescendant");
        if (current === this) {
            current = null;
        }
        // (never after a touch: on a phone the focus could open its own picker)
        if ((refocus || hadFocus) && !this.byTouch) {
            this.el.focus({ preventScroll: true });
        }
    }

    /** Number of choices the visitor can see (hidden options left out). */
    choiceCount() {
        return [...this.el.options].filter((o) => !o.hidden && o.style.display !== "none").length;
    }

    render() {
        const query = fold(this.query.trim());
        const list = this.list;
        list.replaceChildren();
        this.items = [];
        let group = null;
        for (const option of this.el.options) {
            if (option.hidden || option.style.display === "none") {
                continue;
            }
            const text = option.label || option.textContent;
            if (query && !fold(text).includes(query)) {
                continue;
            }
            const optgroup = option.parentElement.tagName === "OPTGROUP" ? option.parentElement : null;
            if (optgroup !== group) {
                group = optgroup;
                if (optgroup) {
                    const head = document.createElement("li");
                    head.className = "hal-sel-panel__group";
                    head.setAttribute("role", "presentation");
                    head.textContent = optgroup.label;
                    list.append(head);
                }
            }
            const li = document.createElement("li");
            li.className = "hal-sel-panel__opt";
            li.id = `${this.panel.id}-o${option.index}`;
            li.setAttribute("role", "option");
            li.setAttribute("aria-selected", option.selected ? "true" : "false");
            const disabled = option.disabled || !!optgroup?.disabled;
            if (disabled) {
                li.setAttribute("aria-disabled", "true");
            }
            const span = document.createElement("span");
            span.className = "hal-sel-panel__txt";
            span.textContent = text;
            li.append(span);
            li.insertAdjacentHTML("beforeend", CHECK_ICON);
            list.append(li);
            this.items.push({ option, el: li, text: fold(text), disabled });
        }
        if (!this.items.length) {
            const empty = document.createElement("li");
            empty.className = "hal-sel-panel__empty";
            empty.setAttribute("role", "presentation");
            empty.textContent = _t("No results");
            list.append(empty);
        }
        const selected = this.items.findIndex((i) => i.option.selected);
        this.setActive(query || selected < 0 ? this.items.findIndex((i) => !i.disabled) : selected, false);
    }

    /** Below the field (above when there is more room there), as wide as the field at least, in the window. */
    place() {
        if (!this.panel) {
            return;
        }
        const rect = this.el.getBoundingClientRect();
        const vw = document.documentElement.clientWidth;
        const vh = window.innerHeight;
        if (!rect.width || rect.bottom < 0 || rect.top > vh) {
            this.close(false); // the field left the screen (or was hidden)
            return;
        }
        const gap = 6;
        const margin = 8;
        const panel = this.panel;
        panel.style.minWidth = `${Math.min(rect.width, vw - 2 * margin)}px`;
        panel.style.maxWidth = `${vw - 2 * margin}px`;
        this.list.style.maxHeight = "";
        const chrome = panel.offsetHeight - this.list.offsetHeight; // search box + padding
        const wanted = Math.min(this.list.scrollHeight, 300);
        const below = vh - rect.bottom - gap - margin - chrome;
        const above = rect.top - gap - margin - chrome;
        const up = below < Math.min(wanted, 180) && above > below;
        this.list.style.maxHeight = `${Math.max(Math.min(wanted, up ? above : below), 96)}px`;
        const left = Math.min(Math.max(margin, rect.left), vw - margin - panel.offsetWidth);
        panel.style.left = `${Math.max(margin, left)}px`;
        panel.style.top = `${up ? rect.top - gap - panel.offsetHeight : rect.bottom + gap}px`;
        panel.classList.toggle("hal-sel-panel--up", up);
    }

    setActive(index, scroll = true) {
        this.items[this.active]?.el.classList.remove("hal-is-active");
        this.active = index;
        const item = this.items[index];
        const owner = this.search || this.el;
        if (!item) {
            owner.removeAttribute("aria-activedescendant");
            return;
        }
        item.el.classList.add("hal-is-active");
        owner.setAttribute("aria-activedescendant", item.el.id);
        if (scroll) {
            this.scrollToActive();
        }
    }

    scrollToActive() {
        const li = this.items[this.active]?.el;
        if (!li) {
            return;
        }
        const list = this.list;
        if (li.offsetTop < list.scrollTop) {
            list.scrollTop = li.offsetTop;
        } else if (li.offsetTop + li.offsetHeight > list.scrollTop + list.clientHeight) {
            list.scrollTop = li.offsetTop + li.offsetHeight - list.clientHeight;
        }
    }

    /** The next / previous choice that can be chosen, from `index`. */
    step(index, delta) {
        let i = index;
        for (let n = 0; n < this.items.length; n++) {
            i += delta;
            if (i < 0 || i >= this.items.length) {
                return index;
            }
            if (!this.items[i].disabled) {
                return i;
            }
        }
        return index;
    }

    onListKey(ev, inSearch) {
        const last = this.items.length - 1;
        switch (ev.key) {
            case "ArrowDown":
                ev.preventDefault();
                this.setActive(this.active < 0 ? this.step(-1, 1) : this.step(this.active, 1));
                return;
            case "ArrowUp":
                ev.preventDefault();
                this.setActive(this.active < 0 ? this.step(last + 1, -1) : this.step(this.active, -1));
                return;
            case "PageDown":
            case "PageUp": {
                ev.preventDefault();
                let index = this.active;
                for (let n = 0; n < 8; n++) {
                    index = this.step(index, ev.key === "PageDown" ? 1 : -1);
                }
                this.setActive(index);
                return;
            }
            case "Home":
            case "End":
                if (inSearch) {
                    return; // moves the caret in the search box
                }
                ev.preventDefault();
                this.setActive(ev.key === "Home" ? this.step(-1, 1) : this.step(last + 1, -1));
                return;
            case "Enter":
                ev.preventDefault();
                if (this.items[this.active]) {
                    this.choose(this.items[this.active], true);
                }
                return;
            case " ":
                if (inSearch) {
                    return; // a space in the search text
                }
                ev.preventDefault();
                if (this.items[this.active]) {
                    this.choose(this.items[this.active], true);
                }
                return;
            case "Escape":
                ev.preventDefault();
                ev.stopPropagation(); // e.g. the WhatsApp pop-up stays open
                this.close();
                return;
            case "Tab":
                this.close(false);
                return;
        }
        if (!inSearch && ev.key.length === 1 && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
            // type-ahead: the first choice starting with the letters typed
            ev.preventDefault();
            const now = Date.now();
            this.typed = now - this.typedAt > TYPE_AHEAD_MS ? fold(ev.key) : this.typed + fold(ev.key);
            this.typedAt = now;
            const start = this.typed.length === 1 ? this.active + 1 : this.active;
            const order = [...this.items.keys()].map((n) => (n + Math.max(start, 0)) % this.items.length);
            const found = order.find((n) => !this.items[n].disabled && this.items[n].text.startsWith(this.typed));
            if (found !== undefined) {
                this.setActive(found);
            }
        }
    }

    choose(item, refocus) {
        if (item.disabled) {
            return;
        }
        const changed = !item.option.selected;
        this.close(refocus);
        if (changed) {
            this.el.selectedIndex = item.option.index;
            this.el.dispatchEvent(new Event("input", { bubbles: true }));
            this.el.dispatchEvent(new Event("change", { bubbles: true }));
        }
    }
}

registry.category("public.interactions").add("tk_hal_website.select", HalSelect);
