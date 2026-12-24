import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

/**
 * CR12 loading effects (HAL Website > Global > Site Settings > Effects; css/hal_effects.css).
 *
 * Skeleton loading on scroll: every part of the page below the first screen (its sections, and the
 * grid cards of a section that starts on the first screen) waits as a skeleton shaped like its content:
 * a grey bar for each line of text, grey boxes for pictures, icons and buttons, while the section
 * background and the card outlines stay as they are. When a part scrolls into view its skeleton shimmers
 * for about a second, then the real content fades in at once (0.3 s), without any movement. A picture
 * still downloading keeps its shimmer until it has arrived. CR13: on the sign-in pages the photo side of
 * the card plays the skeleton as the page opens (until then the server's data-hal-fx="pre" keeps its text
 * and picture hidden, at most 3 s).
 *
 * The text bars are drawn on a layer of their own (no change to the page's elements, links stay
 * clickable); everything else only gets classes. The header, the first screen and forms are never touched,
 * visitors asking for reduced motion get nothing, and everything is undone when the interaction stops (e.g.
 * the website editor opens).
 */
const BLOCKS = "#wrap > *, #wrap > .oe_structure > *, #wrapwrap > footer > *";
const OPENING = ".hal-npauth__panel";    // CR13: plays as the page opens (the photo side of the sign-in card)
const CARDS = [
    ".hal-row > [class*='hal-col']", ".hal-bloggrid > *", ".hal-deptgrid > *", ".hal-officegrid > *",
    ".hal-relgrid > *", ".hal-logogrid > *", ".hal-prodgrid > *", ".hal-projectgrid > *", ".hal-vehgrid > *",
    ".hal-testi-grid > *", ".hal-optiongrid > *",
].join(", ");
const SKIP = "form, header, .hal-quotemodal, .hal-mobile-menu, .hal-fx-skip, [hidden]";
const FIELDS = "form input:not([type=hidden]), form textarea, form select";
const MEDIA = "img, video, iframe, canvas";
const NO_TEXT = "script, style, noscript, template, textarea, select, option, svg";
const NO_PILL = "td, th, tr, thead, tbody, table, input, select, textarea, option, br, hr, svg *";
const SKELETON_TIME = 1000;    // ms a part stays as skeleton once in view
const FADE_TIME = 300;         // then its content fades in (css: .hal-skl-fade, .hal-skl-layer--out)
const SHIMMER_TIME = 1500;     // one shimmer sweep (css: hal-shimmer), shared by all parts
const CLASSES = ["hal-skl", "hal-skl-measure", "hal-skl-fade", "hal-skl-pill", "hal-skl-pic", "hal-skl-ico", "hal-skl--dark", "hal-sk",
    "hal-sk-pop", "hal-sk-host", "hal-sk-host--dark", "hal-sk-wait", "hal-sk-in"];

/** [r, g, b, alpha] of a css colour */
function rgba(color) {
    const match = (color || "").match(/[\d.]+/g);
    return match ? [...match.map(Number), 1].slice(0, 4) : [0, 0, 0, 0];
}

const luminance = ([r, g, b]) => (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;

/** The first solid background colour behind `el` (white when none). */
function backgroundOf(el) {
    for (let node = el; node && node !== document.documentElement; node = node.parentElement) {
        const color = getComputedStyle(node).backgroundColor;
        if (rgba(color)[3] > 0.5) {
            return color;
        }
    }
    return "rgb(255, 255, 255)";
}

/** Dark background behind `el` (to use the dark skeleton)? */
const onDarkBackground = (el) => luminance(rgba(backgroundOf(el))) < 0.35;

export class HalEffects extends Interaction {
    static selector = ".hal-fx";

    setup() {
        this.parts = new Map();     // part -> { layer, pills, shown }
    }

    start() {
        try {
            this.prepare();
        } finally {
            this.ready();
        }
    }

    /** Parts that waited for their skeleton were hidden until now (css: data-hal-fx="pre"). */
    ready() {
        for (const el of document.querySelectorAll("[data-hal-fx='pre']")) {
            el.setAttribute("data-hal-fx", "ready");
        }
    }

    prepare() {
        const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
        if (reduce || !("IntersectionObserver" in window) || !("ResizeObserver" in window) || this.off()) {
            return;
        }
        this.registerCleanup(() => this.undoAll());
        const fold = window.innerHeight;
        const parts = [];
        const blocks = [...document.querySelectorAll(BLOCKS)];
        for (const block of blocks) {
            if (blocks.some((other) => other !== block && block.contains(other))   // a wrapper: its children are the parts
                || !block.offsetHeight || block.matches(SKIP) || getComputedStyle(block).position === "fixed") {
                continue;
            }
            if (block.getBoundingClientRect().top >= fold) {
                parts.push(block);
                continue;
            }
            // a section starting on the first screen: its grid cards further down wait as skeletons
            for (const card of block.querySelectorAll(CARDS)) {
                if (card.offsetHeight && !card.closest(SKIP) && card.getBoundingClientRect().top >= fold
                    && !parts.some((part) => part.contains(card))) {
                    parts.push(card);
                }
            }
        }
        const opening = [...document.querySelectorAll(OPENING)].filter((el) => el.offsetHeight);
        parts.push(...opening);
        // forms appear at once (nothing typed is ever hidden)
        const waiting = parts.filter((part) => !part.querySelector(FIELDS));
        if (!waiting.length) {
            return;
        }
        // the layer of the text bars: inside #wrapwrap, above the page content, below the header (z-index 99)
        this.root = document.createElement("div");
        this.root.className = "hal-skl-root";
        this.root.setAttribute("aria-hidden", "true");
        this.insert(this.root, this.el, "afterend");
        // built a little before a part comes into view, its content shown a second after it is in view
        this.near = new IntersectionObserver((entries) => this.onNear(entries), { rootMargin: "0px 0px 200px 0px" });
        this.seen = new IntersectionObserver((entries) => this.onSeen(entries));
        // pictures arriving, fonts, a resized window: the bars follow their part
        this.sizes = new WeakMap();
        this.resizer = new ResizeObserver((entries) => this.follow(entries));
        this.registerCleanup(() => {
            this.near.disconnect();
            this.seen.disconnect();
            this.resizer.disconnect();
        });
        this.resizer.observe(document.querySelector("#wrapwrap") || document.body);   // (body keeps the window's height)
        for (const part of waiting) {
            part.classList.add("hal-skl");
            this.parts.set(part, { layer: null, pills: null, shown: false });
            this.near.observe(part);
            this.seen.observe(part);
        }
        // the sign-in card's photo side at once, measured with its real colours: in the same step, so its
        // content never shows in between
        this.ready();
        for (const part of opening) {
            this.build(part);
        }
    }

    /** Pixel captures (qa/pixel/capture.mjs) switch the effects off. */
    off() {
        return document.documentElement.classList.contains("hal-fx-off");
    }

    onNear(entries) {
        for (const entry of entries) {
            if (entry.isIntersecting) {
                this.near.unobserve(entry.target);
                this.build(entry.target);
            }
        }
    }

    onSeen(entries) {
        for (const entry of entries) {
            if (entry.isIntersecting) {
                const part = entry.target;
                this.seen.unobserve(part);
                this.build(part);
                this.waitForTimeout(() => this.show(part), SKELETON_TIME);
            }
        }
    }

    /**
     * Turn a part into its skeleton: classes on its pictures, icons and buttons, bars for its text.
     * Everything is measured first and changed afterwards (one layout for the whole part).
     */
    build(part) {
        const state = this.parts.get(part);
        if (!state || state.layer || state.shown) {
            return;
        }
        if (this.off()) {
            this.undoAll();
            return;
        }
        part.classList.add("hal-skl-measure");     // measured with the real colours
        const box = part.getBoundingClientRect();
        const marks = state.pills ? [] : this.mark(part, box, (state.pills = new Set()));
        const bars = this.textBars(part, box, state.pills);
        for (const [el, ...classes] of marks) {
            if (classes.includes("hal-sk-wait") && !el.halFrame) {
                bars.push(...this.boxBar(el, box));         // a video / map without a frame of its own
            }
        }
        // changes
        for (const [el, ...classes] of marks) {
            el.classList.add(...classes);
            el.halFrame?.classList.add("hal-sk-host", ...(el.halFrame.halDark ? ["hal-sk-host--dark"] : []));
        }
        part.classList.remove("hal-skl-measure");
        // every part shimmers in step with the others
        const phase = `${-Math.round(performance.now() % SHIMMER_TIME)}ms`;
        part.style.setProperty("--hal-skl-phase", phase);
        const layer = document.createElement("div");
        layer.className = "hal-skl-layer";
        layer.style.setProperty("--hal-skl-phase", phase);
        for (const bar of bars) {
            const el = document.createElement("div");
            el.className = `hal-skl-bar${bar.dark ? " hal-skl-bar--dark" : ""}${bar.box ? " hal-skl-bar--box" : ""}`;
            el.style.cssText = `left:${bar.x}px;top:${bar.y}px;width:${bar.w}px;height:${bar.h}px`;
            layer.append(el);
        }
        this.root.append(layer);
        state.layer = layer;
        this.place(part, state, box);
        for (const el of [part, ...part.querySelectorAll(MEDIA)]) {
            this.resizer.observe(el);
        }
    }

    /**
     * The classes for the pictures, icons, buttons and background pictures of a part (decided once),
     * as [element, ...classes]; `pills` receives the buttons (their text gets no bars).
     */
    mark(part, box, pills) {
        const marks = [];
        const dark = new Map();
        const isDark = (el) => {
            if (!dark.has(el)) {
                dark.set(el, onDarkBackground(el));
            }
            return dark.get(el);
        };
        const inPill = (el) => {
            for (let node = el.parentElement; node && node !== part; node = node.parentElement) {
                if (pills.has(node)) {
                    return true;
                }
            }
            return false;
        };
        for (const el of part.querySelectorAll("*")) {
            if (el.matches("input[type=checkbox], input[type=radio]") && !inPill(el) && el.offsetWidth) {
                pills.add(el);
                marks.push([el, "hal-skl-pill", ...(isDark(el.parentElement) ? ["hal-skl--dark"] : [])]);
                continue;
            }
            if (el.matches(NO_PILL) || inPill(el)) {
                continue;
            }
            if (el.matches(MEDIA)) {
                const mark = this.markMedia(el, isDark);
                if (mark) {
                    marks.push(mark);
                }
                continue;
            }
            const rect = el.getBoundingClientRect();
            if (!rect.width || !rect.height) {
                continue;
            }
            const style = getComputedStyle(el);
            const tone = () => (isDark(el.parentElement) ? ["hal-skl--dark"] : []);
            if (el.matches("svg")) {
                if (rect.width <= 64 && rect.height <= 64) {
                    marks.push([el, "hal-skl-ico", ...tone()]);         // icons (larger drawings stay)
                }
            } else if (style.backgroundImage.includes("url(") && style.position !== "absolute"
                && rect.width * rect.height < box.width * box.height * 0.5) {
                marks.push([el, "hal-skl-pic", ...tone()]);             // a picture set as background
            } else if (rect.height <= 72 && rect.width <= 440 && this.isButton(el, style)) {
                pills.add(el);
                marks.push([el, "hal-skl-pill", ...tone()]);            // buttons, badges, icon circles
            }
        }
        return marks;
    }

    /** A small element standing out by its own background or a full border. */
    isButton(el, style) {
        if (style.backgroundImage.includes("gradient(")) {
            return true;
        }
        if (rgba(style.backgroundColor)[3] > 0.3 && style.backgroundColor !== backgroundOf(el.parentElement)) {
            return true;
        }
        return ["Top", "Right", "Bottom", "Left"].every((side) => parseFloat(style[`border${side}Width`]) >= 1
            && rgba(style[`border${side}Color`])[3] > 0.3);
    }

    /** The classes of a picture: its frame shimmers, or (no frame) the picture itself. */
    markMedia(media, isDark) {
        const frame = this.frameOf(media);
        media.halFrame = frame;
        if (frame) {
            if (isDark(frame)) {
                frame.halDark = true;
            }
            return [media, "hal-sk-wait"];
        }
        if (getComputedStyle(media).position === "absolute") {
            return null;                                                // a decoration: stays as it is
        }
        if (media.tagName === "IMG") {
            return [media, "hal-sk", ...(isDark(media.parentElement) ? ["hal-sk-host--dark"] : [])];
        }
        return [media, "hal-sk-wait"];
    }

    /** The frame that shows a picture's shimmer: the picture's own box (card image, gallery, logo cell...). */
    frameOf(media) {
        const frame = media.parentElement;
        if (!frame || frame.matches("p, li, span, label, h1, h2, h3, h4, h5, h6, #wrap, section")
            || frame.querySelectorAll(MEDIA).length !== 1) {
            return null;
        }
        const box = frame.getBoundingClientRect();
        const own = media.getBoundingClientRect();
        if (box.height <= 40 || box.width <= 40) {
            return null;
        }
        if (own.width && own.height) {
            return own.width * own.height >= box.width * box.height * 0.7 ? frame : null;
        }
        return frame.textContent.trim() ? null : frame;
    }

    /** One bar per line of text (part coordinates), cut to what is visible of it. */
    textBars(part, box, pills) {
        const bars = [];
        const inPill = (el) => {
            for (let node = el; node && node !== part; node = node.parentElement) {
                if (pills.has(node)) {
                    return true;
                }
            }
            return false;
        };
        const tones = new Map();
        const clips = new Map();
        const range = document.createRange();
        const walker = document.createTreeWalker(part, NodeFilter.SHOW_TEXT);
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
            const parent = node.parentElement;
            if (!node.data.trim() || !parent || parent.closest(NO_TEXT) || inPill(parent) || !this.isShown(parent)) {
                continue;
            }
            if (!tones.has(parent)) {
                // dark bars on a dark background, and for white text or a coloured word inside white text
                // (they sit on a dark photo)
                const light = (el) => !!el && luminance(rgba(getComputedStyle(el).color)) > 0.85;
                tones.set(parent, light(parent) || light(parent.parentElement) || onDarkBackground(parent));
            }
            const clip = this.clipOf(parent, part, clips);
            range.selectNodeContents(node);
            for (const rect of range.getClientRects()) {
                const left = Math.max(rect.left, clip.left);
                const right = Math.min(rect.right, clip.right);
                if (right - left < 2 || rect.height < 4 || rect.bottom <= clip.top || rect.top >= clip.bottom) {
                    continue;
                }
                const h = Math.round(Math.max(6, Math.min(26, rect.height * 0.6)));
                bars.push({
                    x: Math.round(left - box.left), y: Math.round(rect.top + (rect.height - h) / 2 - box.top),
                    w: Math.round(right - left), h, dark: tones.get(parent),
                });
            }
        }
        // pieces of one line (a word in bold, a price and its currency) make one bar
        bars.sort((a, b) => a.y - b.y || a.x - b.x);
        const lines = [];
        for (const bar of bars) {
            const last = lines.at(-1);
            if (last && Math.abs(bar.y - last.y) <= 3 && Math.abs(bar.h - last.h) <= 4 && bar.dark === last.dark
                && bar.x >= last.x && bar.x - (last.x + last.w) < 10) {
                last.w = Math.max(last.w, bar.x + bar.w - last.x);
            } else {
                lines.push(bar);
            }
        }
        return lines;
    }

    isShown(el) {
        return el.checkVisibility
            ? el.checkVisibility({ opacityProperty: true, visibilityProperty: true, checkOpacity: true, checkVisibilityCSS: true })
            : !!el.getClientRects().length;
    }

    /** What is visible of an element: cut by the ancestors (up to the part) that hide their overflow. */
    clipOf(el, part, clips) {
        if (clips.has(el)) {
            return clips.get(el);
        }
        let clip = { left: -Infinity, top: -Infinity, right: Infinity, bottom: Infinity };
        if (el !== part && el.parentElement) {
            clip = { ...this.clipOf(el.parentElement, part, clips) };
        }
        const style = getComputedStyle(el);
        if (style.overflowX !== "visible" || style.overflowY !== "visible") {
            const rect = el.getBoundingClientRect();
            clip = {
                left: Math.max(clip.left, rect.left), top: Math.max(clip.top, rect.top),
                right: Math.min(clip.right, rect.right), bottom: Math.min(clip.bottom, rect.bottom),
            };
        }
        clips.set(el, clip);
        return clip;
    }

    boxBar(el, box) {
        const rect = el.getBoundingClientRect();
        if (rect.width < 8 || rect.height < 8) {
            return [];
        }
        return [{
            x: Math.round(rect.left - box.left), y: Math.round(rect.top - box.top),
            w: Math.round(rect.width), h: Math.round(rect.height), dark: onDarkBackground(el.parentElement), box: true,
        }];
    }

    /** Put a part's bars over it. */
    place(part, state, rect = part.getBoundingClientRect()) {
        const origin = this.root.getBoundingClientRect();
        state.layer.style.left = `${Math.round(rect.left - origin.left)}px`;
        state.layer.style.top = `${Math.round(rect.top - origin.top)}px`;
    }

    /**
     * Something changed size: a part whose content changed (a picture arrived, fonts, a narrower
     * window) is measured again, the others only follow (something above them changed).
     */
    follow(entries) {
        const changed = [];
        for (const entry of entries) {
            const size = `${Math.round(entry.contentRect.width)}x${Math.round(entry.contentRect.height)}`;
            const known = this.sizes.get(entry.target);
            this.sizes.set(entry.target, size);
            if (known !== undefined && known !== size) {
                changed.push(entry.target);
            }
        }
        if (!changed.length) {
            return;
        }
        const origin = this.root.getBoundingClientRect();
        const todo = [];
        for (const [part, state] of this.parts) {
            if (state.layer && !state.shown) {
                todo.push([part, state, changed.some((el) => part.contains(el)), part.getBoundingClientRect()]);
            }
        }
        for (const [part, state, inside, rect] of todo) {
            if (inside) {
                state.layer.remove();
                state.layer = null;
                this.build(part);
            } else {
                state.layer.style.left = `${Math.round(rect.left - origin.left)}px`;
                state.layer.style.top = `${Math.round(rect.top - origin.top)}px`;
            }
        }
    }

    /** The skeleton has been seen: the content fades in, all at once. */
    show(part) {
        const state = this.parts.get(part);
        if (!state || state.shown) {
            return;
        }
        state.shown = true;
        for (const el of [part, ...part.querySelectorAll(MEDIA)]) {
            this.resizer.unobserve(el);
        }
        state.layer?.classList.add("hal-skl-layer--out");
        part.classList.add("hal-skl-fade");
        part.classList.remove("hal-skl");
        for (const media of part.querySelectorAll(".hal-sk, .hal-sk-wait")) {
            if (media.tagName !== "IMG" || media.naturalWidth) {      // (its size known: it has arrived)
                this.showMedia(media);
            } else {
                this.addListener(media, "load.once.noUpdate", () => this.showMedia(media));
                this.addListener(media, "error.once.noUpdate", () => this.clean(media.halFrame, media));
            }
        }
        this.waitForTimeout(() => {
            state.layer?.remove();
            part.classList.remove("hal-skl-fade");
            part.style.removeProperty("--hal-skl-phase");
            this.clean(...part.querySelectorAll(".hal-skl-pill, .hal-skl-pic, .hal-skl-ico"));
            this.parts.delete(part);
        }, FADE_TIME + 50);
    }

    /** A picture fades in over its shimmer. */
    showMedia(media) {
        if (media.classList.contains("hal-sk")) {
            media.classList.remove("hal-sk", "hal-sk-host--dark");
            media.classList.add("hal-sk-pop");
        } else {
            media.classList.add("hal-sk-in");
        }
        this.waitForTimeout(() => this.clean(media.halFrame, media), FADE_TIME + 50);
    }

    clean(...elements) {
        for (const el of elements) {
            el?.classList.remove(...CLASSES);
        }
    }

    undoAll() {
        for (const state of this.parts.values()) {
            state.layer?.remove();
        }
        this.parts.clear();
        for (const el of document.querySelectorAll(CLASSES.map((name) => `.${name}`).join(", "))) {
            el.classList.remove(...CLASSES);
            el.style.removeProperty("--hal-skl-phase");
        }
    }
}

registry.category("public.interactions").add("tk_hal_website.effects", HalEffects);
