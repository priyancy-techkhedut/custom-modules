/**
 * Small DOM helpers shared by the HAL interactions (no jQuery).
 */

/** jQuery's default "swing" easing, so animations keep the static template's feel. */
export function swing(p) {
    return 0.5 - Math.cos(p * Math.PI) / 2;
}

/** Equivalent of jQuery's `$(el).slideToggle(duration)`. */
export function slideToggle(el, duration = 200) {
    const hidden = getComputedStyle(el).display === "none";
    el.getAnimations().forEach((a) => a.cancel());
    if (hidden) {
        el.style.display = "";
        if (getComputedStyle(el).display === "none") {
            el.style.display = "block";
        }
    }
    const cs = getComputedStyle(el);
    const full = {
        height: `${el.scrollHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)}px`,
        paddingTop: cs.paddingTop,
        paddingBottom: cs.paddingBottom,
        marginTop: cs.marginTop,
        marginBottom: cs.marginBottom,
    };
    const empty = { height: "0px", paddingTop: "0px", paddingBottom: "0px", marginTop: "0px", marginBottom: "0px" };
    const overflow = el.style.overflow;
    el.style.overflow = "hidden";
    const animation = el.animate(hidden ? [empty, full] : [full, empty], {
        duration,
        easing: "cubic-bezier(0.37, 0, 0.63, 1)",
    });
    animation.onfinish = () => {
        el.style.overflow = overflow;
        if (!hidden) {
            el.style.display = "none";
        }
    };
    return animation;
}

/**
 * Window scroll position that shows `el` just below the sticky HAL header. The header
 * leaves the page flow once it sticks (HalStickyHeader: 120 px past its top), which
 * moves the page up by its height: counted when that will happen.
 */
export function topBelowHeader(el, gap = 16) {
    const header = document.querySelector(".hal-header");
    const height = header ? header.offsetHeight : 0;
    let top = el.getBoundingClientRect().top + window.scrollY - height - gap;
    if (header && !header.classList.contains("hal-is-sticky")
        && top > header.getBoundingClientRect().top + window.scrollY + 120) {
        top -= height;
    }
    return Math.max(0, top);
}

/** Smooth window scroll with jQuery's timing (`$('html,body').animate({scrollTop}, ms)`). */
export function animateScrollTo(top, duration) {
    const start = window.scrollY;
    const delta = top - start;
    const t0 = performance.now();
    const step = (now) => {
        const p = Math.min(1, (now - t0) / duration);
        window.scrollTo(0, start + delta * swing(p));
        if (p < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

/** Same result as jQuery's `$(el).width()` for the carousels: content-box width. */
export function contentWidth(el) {
    const cs = getComputedStyle(el);
    return el.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
        - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth);
}

/** `$(window).width()`: the layout viewport without the scrollbar. */
export function viewportWidth() {
    return document.documentElement.clientWidth;
}

export function escapeHtml(value) {
    const div = document.createElement("div");
    div.textContent = value == null ? "" : String(value);
    return div.innerHTML;
}

/** Build an element from an HTML string (trusted, module-owned markup only). */
export function htmlToElement(html) {
    const template = document.createElement("template");
    template.innerHTML = html.trim();
    return template.content.firstElementChild;
}
