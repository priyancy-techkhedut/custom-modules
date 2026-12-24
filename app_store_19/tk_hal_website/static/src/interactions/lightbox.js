import { Interaction } from "@web/public/interaction";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";

import { htmlToElement } from "./utils";

/**
 * Image lightbox for `.hal-lightbox` (detail page stage) and
 * `.hal-lightbox-image` (home quick links). It builds the same DOM as the
 * fancyBox 3 plugin of the static template so it looks the same, without the
 * GPL library: fit-to-screen image, caption, full screen and close buttons,
 * closes on backdrop click and Escape.
 */
const MARGIN = 44;

export class HalLightbox extends Interaction {
    static selector = ".hal-lightbox, .hal-lightbox-image";
    dynamicContent = {
        _root: { "t-on-click.prevent": this.open },
    };

    open() {
        const src = this.el.getAttribute("href");
        if (!src || src === "#") {
            return;
        }
        const caption = this.el.dataset.caption || "";
        const box = htmlToElement(
            '<div class="hal-fancybox-container hal-fancybox-is-open hal-fancybox-show-toolbar hal-fancybox-can-drag" role="dialog" tabindex="-1">'
            + '<div class="hal-fancybox-bg"></div>'
            + '<div class="hal-fancybox-inner">'
            + '<div class="hal-fancybox-toolbar">'
            + '<button type="button" data-hal-fullscreen="" class="hal-fancybox-button hal-fancybox-button--fullscreen">'
            + '<svg viewBox="0 0 40 40"><path d="M9,12 h22 v16 h-22 v-16 v16 h22 v-16 Z"/></svg></button>'
            + '<button type="button" data-hal-close="" class="hal-fancybox-button hal-fancybox-button--close">'
            + '<svg viewBox="0 0 40 40"><path d="M10,10 L30,30 M30,10 L10,30"/></svg></button>'
            + "</div>"
            + '<div class="hal-fancybox-stage"><div class="hal-fancybox-slide hal-fancybox-slide--image hal-fancybox-slide--current hal-fancybox-slide--complete">'
            + '<div class="hal-fancybox-image-wrap"><img class="hal-fancybox-image" alt=""/></div></div></div>'
            + '<div class="hal-fancybox-caption-wrap"><div class="hal-fancybox-caption"></div></div>'
            + "</div></div>"
        );
        if (caption) {
            box.classList.add("hal-fancybox-show-caption");
            box.querySelector(".hal-fancybox-caption").textContent = caption;
        }
        const img = box.querySelector(".hal-fancybox-image");
        img.alt = this.el.querySelector("img")?.alt || caption;
        const wrap = box.querySelector(".hal-fancybox-image-wrap");
        const slide = box.querySelector(".hal-fancybox-slide");
        const fit = () => {
            if (!img.naturalWidth) {
                return;
            }
            const w = slide.clientWidth;
            const h = slide.clientHeight - MARGIN * 2;
            const scale = Math.min(1, w / img.naturalWidth, h / img.naturalHeight);
            const width = Math.floor(img.naturalWidth * scale);
            const height = Math.floor(img.naturalHeight * scale);
            const left = Math.floor((w - width) * 0.5);
            const top = Math.floor((h - height) * 0.5) + MARGIN;
            wrap.style.width = `${width}px`;
            wrap.style.height = `${height}px`;
            wrap.style.transform = `translate(${left}px, ${top}px) scale(1, 1)`;
        };
        img.addEventListener("load", fit);
        img.src = src;

        const close = () => {
            window.removeEventListener("resize", fit);
            document.removeEventListener("keyup", onKey);
            document.body.classList.remove("hal-fancybox-active");
            box.remove();
            this.el.focus();
        };
        const onKey = (ev) => ev.key === "Escape" && close();
        box.addEventListener("click", (ev) => {
            if (ev.target.closest("[data-hal-close]") || ev.target.classList.contains("hal-fancybox-slide")
                || ev.target.classList.contains("hal-fancybox-bg")) {
                close();
            } else if (ev.target.closest("[data-hal-fullscreen]")) {
                if (document.fullscreenElement) {
                    document.exitFullscreen();
                } else {
                    box.requestFullscreen?.();
                }
            }
        });
        window.addEventListener("resize", fit);
        document.addEventListener("keyup", onKey);
        document.body.classList.add("hal-fancybox-active");
        box.querySelector("[data-hal-fullscreen]")?.setAttribute("title", _t("Full screen"));
        box.querySelector("[data-hal-close]")?.setAttribute("title", _t("Close"));
        document.body.appendChild(box);
        this.registerCleanup(() => box.isConnected && close());
        box.focus();
    }
}

/**
 * Video buttons (`data-hal-video` = YouTube / Vimeo embed address built by the server from
 * the video id): the video plays in the same lightbox frame, stopped when it closes.
 */
export class HalVideo extends Interaction {
    static selector = "[data-hal-video]";
    dynamicContent = {
        _root: { "t-on-click.prevent": this.open },
    };

    open() {
        const src = this.el.dataset.halVideo;
        if (!/^https:\/\/(www\.youtube-nocookie\.com\/embed\/|player\.vimeo\.com\/video\/)/.test(src || "")) {
            return;
        }
        const box = htmlToElement(
            '<div class="hal-fancybox-container hal-fancybox-is-open hal-fancybox-show-toolbar" role="dialog" tabindex="-1">'
            + '<div class="hal-fancybox-bg"></div>'
            + '<div class="hal-fancybox-inner">'
            + '<div class="hal-fancybox-toolbar">'
            + '<button type="button" data-hal-close="" class="hal-fancybox-button hal-fancybox-button--close">'
            + '<svg viewBox="0 0 40 40"><path d="M10,10 L30,30 M30,10 L10,30"/></svg></button>'
            + "</div>"
            + '<div class="hal-fancybox-stage"><div class="hal-fancybox-slide hal-fancybox-slide--current">'
            + '<div class="hal-fancybox-video"></div></div></div>'
            + "</div></div>"
        );
        const frame = document.createElement("iframe");
        frame.src = src;
        frame.title = this.el.getAttribute("aria-label") || this.el.textContent.trim() || "Video";
        frame.allow = "autoplay; fullscreen; picture-in-picture; encrypted-media";
        frame.allowFullscreen = true;
        frame.referrerPolicy = "strict-origin-when-cross-origin";
        box.querySelector(".hal-fancybox-video").appendChild(frame);

        const close = () => {
            document.removeEventListener("keyup", onKey);
            document.body.classList.remove("hal-fancybox-active");
            box.remove();
            this.el.focus();
        };
        const onKey = (ev) => ev.key === "Escape" && close();
        box.addEventListener("click", (ev) => {
            if (ev.target.closest("[data-hal-close]") || ev.target.classList.contains("hal-fancybox-slide")
                || ev.target.classList.contains("hal-fancybox-bg")) {
                close();
            }
        });
        document.addEventListener("keyup", onKey);
        document.body.classList.add("hal-fancybox-active");
        box.querySelector("[data-hal-fullscreen]")?.setAttribute("title", _t("Full screen"));
        box.querySelector("[data-hal-close]")?.setAttribute("title", _t("Close"));
        document.body.appendChild(box);
        this.registerCleanup(() => box.isConnected && close());
        box.focus();
    }
}

registry
    .category("public.interactions")
    .add("tk_hal_website.lightbox", HalLightbox)
    .add("tk_hal_website.video", HalVideo);
