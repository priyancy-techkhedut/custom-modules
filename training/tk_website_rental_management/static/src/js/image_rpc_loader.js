/** @odoo-module **/

/**
 * ╔══════════════════════════════════════════════════════════════════════════╗
 * ║  Home-page skeleton — complete image loading pipeline                   ║
 * ╠══════════════════════════════════════════════════════════════════════════╣
 * ║                                                                          ║
 * ║  PHILOSOPHY                                                              ║
 * ║    The skeleton stays visible until ALL of the following are true:       ║
 * ║      1. Every above-fold img.rpc-lazy-img has either painted OR failed   ║
 * ║      2. The hero background image(s) are decoded and paint-ready         ║
 * ║    There is NO page-level timeout that forces early dismissal.           ║
 * ║    Per-image timeouts (IMAGE_TIMEOUT) prevent a single broken RPC        ║
 * ║    from stalling the queue forever, but they do NOT dismiss the          ║
 * ║    skeleton — they just move on to the next image.                       ║
 * ║                                                                          ║
 * ║  PHASE 0  (immediate, parallel)                                          ║
 * ║    Read every .bg[data-bg] inside .hero-section and:                     ║
 * ║    a) Set background-image CSS right now (no scripts.js dependency)      ║
 * ║    b) Decode/download into browser cache so it renders instantly         ║
 * ║                                                                          ║
 * ║  PHASE 1  (under the skeleton overlay)                                   ║
 * ║    Load every above-fold img.rpc-lazy-img one-by-one via JSON-RPC.       ║
 * ║    Per-image cap: IMAGE_TIMEOUT ms — a single slow/failed RPC skips      ║
 * ║    that image and moves on; it does NOT dismiss the skeleton early.      ║
 * ║    Carousel images (.listing-slider) are excluded — see CAROUSEL phase.  ║
 * ║                                                                          ║
 * ║  PHASE 2  (single moment — content-gated, not time-gated)               ║
 * ║    Hero bg ready AND ALL above-fold images ready → fade out skeleton.    ║
 * ║    This fires in 1 ms if everything is cached, or after 5 minutes if     ║
 * ║    the network is slow. The user always sees a fully painted page.       ║
 * ║                                                                          ║
 * ║  PHASE 3  (ongoing, user-driven)                                         ║
 * ║    IntersectionObserver queues below-fold images as they scroll in.      ║
 * ║    Each image waits for the previous to finish → visible pop-in flow.    ║
 * ║                                                                          ║
 * ║  CAROUSEL  (after skeleton dismissed)                                    ║
 * ║    Polls for the Swiper instance created by scripts.js.                  ║
 * ║    Loads every real (non-clone) slide sequentially, 1 by 1.              ║
 * ║    Each card's skeleton shimmer clears the moment its image paints.      ║
 * ║    After loading a real slide, syncs the src to its Swiper clone(s).     ║
 * ║                                                                          ║
 * ║  Rules                                                                   ║
 * ║    • img.rpc-lazy-img  → this file (property images via RPC)             ║
 * ║    • img.lazy          → scripts.js  (OWL snippets, landlord avatars)    ║
 * ║    • ONE overlay at a time: property-skeleton shimmer clears only after  ║
 * ║      the real image paints — never overlaps with the page overlay.       ║
 * ╚══════════════════════════════════════════════════════════════════════════╝
 */

import { rpc } from "@web/core/network/rpc";

// ─── Tuning constants ─────────────────────────────────────────────────────────
//
// IMAGE_TIMEOUT   — per-image safety net. If a single RPC or image decode
//                   takes longer than this, that image is skipped (shimmer
//                   cleared) and the queue moves on.  The skeleton itself
//                   stays up until every above-fold slot has resolved.
//
// HERO_TIMEOUT    — per-hero-background safety net. Same idea: if the hero
//                   image cannot be decoded within this window, we treat it
//                   as "ready" so it doesn't hold the page hostage forever.
//
// SWIPER_POLL_MAX — how long to wait for scripts.js to mount the Swiper
//                   instance before giving up on carousel loading.
//
// There is intentionally NO page-level timeout that forces the skeleton off.
// The skeleton dismisses when content is ready — always.

const IMAGE_TIMEOUT    = 8000;   // ms — per above-fold image (RPC + decode)
const HERO_TIMEOUT     = 10000;  // ms — per hero background image (download + decode)
const SWIPER_POLL_MAX  = 6000;   // ms — give up waiting for Swiper instance

// ═════════════════════════════════════════════════════════════════════════════
// PHASE 0 — Hero background images
// ═════════════════════════════════════════════════════════════════════════════

/**
 * Resolves when the image at `src` is fully decoded and paint-ready,
 * or after HERO_TIMEOUT ms (whichever comes first).
 *
 * Works for both URL-based images (network + decode) and base64 data URIs
 * (decode only — can still take 1–4 s for large blobs on slow hardware).
 */
function preloadSrc(src) {
    if (!src) return Promise.resolve();
    return Promise.race([
        new Promise((resolve) => {
            const probe = new Image();
            probe.onload = probe.onerror = resolve;
            probe.src = src;
        }),
        new Promise((r) => setTimeout(r, HERO_TIMEOUT)),
    ]);
}

/**
 * Applies all hero background images immediately (no scripts.js dependency),
 * then returns a Promise that resolves only when every critical background
 * is decoded and paint-ready (or timed out).
 *
 * "Critical" = data-bg backgrounds + the active tab's data-bgtab background.
 * Non-active tab backgrounds are warmed into cache as fire-and-forget.
 */
function applyHeroBg() {
    const criticalWaits = [];

    // ── 1. data-bg / data-bgtab / par-elem backgrounds ───────────────────────
    const dataBgEls = Array.from(document.querySelectorAll([
        ".hero-section .bg[data-bg]",
        ".hero-section .bg_tabs[data-bg]",
        ".hero-section .par-elem[data-bg]",
    ].join(",")));

    dataBgEls.forEach((el) => {
        const src = el.getAttribute("data-bg") || "";
        if (!src) return;
        el.style.backgroundImage = `url(${src})`;     // apply immediately
        criticalWaits.push(preloadSrc(src));           // wait until paint-ready
    });

    // ── 2. data-bgtab backgrounds (hero search tabs) ─────────────────────────
    const tabLinks = Array.from(
        document.querySelectorAll(".hero-section .change_bg a[data-bgtab]")
    );

    // Active tab: apply + wait for paint-ready
    const activeLink = document.querySelector(
        ".hero-section .tabs-menu li.current a[data-bgtab]"
    ) || tabLinks[0];

    if (activeLink) {
        const activeSrc = activeLink.getAttribute("data-bgtab") || "";
        if (activeSrc) {
            const bgTabsEl = document.querySelector(".hero-section .bg_tabs");
            if (bgTabsEl) bgTabsEl.style.backgroundImage = `url(${activeSrc})`;
            criticalWaits.push(preloadSrc(activeSrc));  // critical — must await
        }
    }

    // Non-active tabs: warm cache, don't block dismissal
    tabLinks.forEach((link) => {
        if (link === activeLink) return;
        const src = link.getAttribute("data-bgtab") || "";
        if (src) preloadSrc(src);  // fire-and-forget
    });

    if (!criticalWaits.length) return Promise.resolve();

    // Resolve only when ALL critical hero images are truly paint-ready
    // (or each has hit its own HERO_TIMEOUT safety net).
    return Promise.all(criticalWaits);
}

// ═════════════════════════════════════════════════════════════════════════════
// PHASE 1 — Single property image via JSON-RPC
//
// Returns a Promise that resolves when the image has painted (or failed /
// timed out).  The per-image IMAGE_TIMEOUT prevents one bad RPC from stalling
// the entire above-fold queue — it does NOT cause the skeleton to dismiss
// early; the calling loop simply moves on to the next image.
// ═════════════════════════════════════════════════════════════════════════════

async function loadOneImage(img) {
    const token = img.dataset.accessToken;
    if (!token) return;

    const clearShimmer = () => {
        const wrap = img.closest(".property-skeleton, .skeleton");
        if (wrap) wrap.classList.remove("property-skeleton", "skeleton");
    };

    // Per-image timeout: skip this image if RPC + decode exceeds IMAGE_TIMEOUT.
    // The skeleton stays up — we just move to the next slot.
    await Promise.race([
        (async () => {
            try {
                const result = await rpc("/get-property-image", { access_token: token });
                const src    = result && result.image;

                if (src) {
                    await new Promise((resolve) => {
                        img.addEventListener("load",  () => { clearShimmer(); resolve(); }, { once: true });
                        img.addEventListener("error", () => { clearShimmer(); resolve(); }, { once: true });
                        img.src = src;
                        img.classList.remove("rpc-lazy-img");
                    });
                } else {
                    clearShimmer();
                }
            } catch (_) {
                clearShimmer();
            }
        })(),
        // Safety net: if this single image takes too long, stop waiting for it
        // and clear its shimmer so the queue can advance.  The skeleton stays.
        new Promise((resolve) => {
            setTimeout(() => { clearShimmer(); resolve(); }, IMAGE_TIMEOUT);
        }),
    ]);
}

// ═════════════════════════════════════════════════════════════════════════════
// PHASE 2 — Skeleton dismissal
//
// Called exactly once, after ALL above-fold content is confirmed ready.
// CSS transition handles the fade; transitionend removes the node.
// A 600 ms setTimeout acts as a failsafe if transitionend never fires.
// ═════════════════════════════════════════════════════════════════════════════

function dismissSkeleton() {
    const el = document.getElementById("tk-page-skeleton");
    if (!el) return;
    el.classList.add("tk-skeleton-fade-out");
    el.addEventListener("transitionend", () => el.remove(), { once: true });
    setTimeout(() => { if (el.parentNode) el.remove(); }, 600);
}

// ═════════════════════════════════════════════════════════════════════════════
// PHASE 3 — Below-fold sequential queue
// ═════════════════════════════════════════════════════════════════════════════

const queue = [];
let   busy  = false;

async function drainQueue() {
    if (busy) return;
    busy = true;
    while (queue.length) {
        await loadOneImage(queue.shift());
    }
    busy = false;
}

function watchBelowFold(imgs) {
    if (!imgs.length) return;

    if ("IntersectionObserver" in window) {
        const io = new IntersectionObserver(
            (entries, obs) => {
                entries.forEach((entry) => {
                    if (!entry.isIntersecting) return;
                    obs.unobserve(entry.target);
                    queue.push(entry.target);
                    drainQueue();
                });
            },
            { rootMargin: "80px", threshold: 0.01 }
        );
        imgs.forEach((img) => io.observe(img));
    } else {
        queue.push(...imgs);
        drainQueue();
    }
}

// ═════════════════════════════════════════════════════════════════════════════
// CAROUSEL — Swiper-aware image loader for .listing-slider
// ═════════════════════════════════════════════════════════════════════════════

async function loadSwiperSlide(img) {
    const token = img.dataset.accessToken;
    if (!token) return;

    const clearShimmer = (target) => {
        const wrap = target.closest(".property-skeleton, .skeleton");
        if (wrap) wrap.classList.remove("property-skeleton", "skeleton");
    };

    try {
        const result = await rpc("/get-property-image", { access_token: token });
        const src    = result && result.image;

        if (src) {
            await new Promise((resolve) => {
                img.addEventListener("load",  () => { clearShimmer(img); resolve(); }, { once: true });
                img.addEventListener("error", () => { clearShimmer(img); resolve(); }, { once: true });
                img.src = src;
                img.classList.remove("rpc-lazy-img");
            });

            // Sync to clone slides — no extra RPC needed
            document.querySelectorAll(
                `.listing-slider img.rpc-lazy-img[data-access-token="${CSS.escape(token)}"]`
            ).forEach((clone) => {
                clone.src = src;
                clone.classList.remove("rpc-lazy-img");
                clearShimmer(clone);
            });
        } else {
            clearShimmer(img);
        }
    } catch (_) {
        clearShimmer(img);
    }
}

async function bootSwiperCarousel() {
    const swiperEl = document.querySelector(".listing-slider .swiper-container");
    if (!swiperEl) return;

    let swiper = null;
    const stop = Date.now() + SWIPER_POLL_MAX;
    while (Date.now() < stop) {
        if (swiperEl.swiper) { swiper = swiperEl.swiper; break; }
        await new Promise((r) => setTimeout(r, 80));
    }
    if (!swiper) return;

    for (const slide of Array.from(swiper.slides)) {
        if (slide.classList.contains("swiper-slide-duplicate")) continue;
        const img = slide.querySelector("img.rpc-lazy-img");
        if (!img) continue;
        await loadSwiperSlide(img);
    }
}

// ═════════════════════════════════════════════════════════════════════════════
// Boot — orchestrates all phases
//
// KEY CHANGE vs. previous version:
//   • No page-level timeout races against content loading.
//   • dismissSkeleton() is called only after BOTH of these complete:
//       - heroBgReady  (all critical hero backgrounds decoded)
//       - aboveFoldReady (all above-fold images loaded or individually timed out)
//   • Per-image IMAGE_TIMEOUT inside loadOneImage() ensures a single bad
//     image can't stall the queue indefinitely — but the skeleton stays up
//     while the rest of the above-fold images continue loading.
// ═════════════════════════════════════════════════════════════════════════════

async function boot() {
    // ── Partition RPC images — exclude carousel (handled by bootSwiperCarousel)
    const allImgs      = Array.from(document.querySelectorAll("img.rpc-lazy-img"));
    const carouselImgs = new Set(
        document.querySelectorAll(".listing-slider img.rpc-lazy-img")
    );
    const pageImgs  = allImgs.filter((img) => !carouselImgs.has(img));

    const vh        = window.innerHeight;
    const aboveFold = pageImgs.filter((img) => img.getBoundingClientRect().top < vh);
    const belowFold = pageImgs.filter((img) => !aboveFold.includes(img));

    // ── Phase 0: kick off hero background loading in parallel ─────────────────
    // This runs concurrently with Phase 1. Both must finish before Phase 2.
    const isHomePage  = !!document.querySelector(".hero-section");
    const heroBgReady = isHomePage ? applyHeroBg() : Promise.resolve();

    // ── Phase 1: load every above-fold image — skeleton stays up the whole time
    // Each image has its own IMAGE_TIMEOUT safety net inside loadOneImage().
    // This loop does NOT resolve until every above-fold slot has either:
    //   a) painted successfully, b) returned an error, or c) hit IMAGE_TIMEOUT.
    const aboveFoldReady = (async () => {
        for (const img of aboveFold) {
            await loadOneImage(img);
        }
    })();

    // ── Phase 2: wait for BOTH hero AND above-fold to be truly ready ──────────
    // The skeleton will NOT dismiss until this line resolves.
    // If there are no above-fold images and no hero, this resolves immediately.
    await Promise.all([heroBgReady, aboveFoldReady]);

    // Every visible pixel above the fold is now fully painted.
    dismissSkeleton();

    // ── Phase 3: below-fold images load as user scrolls ───────────────────────
    watchBelowFold(belowFold);

    // ── Carousel: runs independently after skeleton is gone ───────────────────
    bootSwiperCarousel();
}

// Odoo bundles run after DOMContentLoaded — call boot() directly.
if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
} else {
    boot();
}