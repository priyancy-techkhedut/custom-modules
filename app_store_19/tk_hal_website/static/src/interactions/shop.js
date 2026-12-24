import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";
import wishlistUtils from "@website_sale_wishlist/js/website_sale_wishlist_utils";

/**
 * HAL product cards -> Odoo eCommerce.
 *
 * Add to cart goes through Odoo's `cart` service (same request, notification,
 * product configurator for variants / optional products, header counter);
 * the wishlist through /shop/wishlist/add and Odoo's wishlist helpers.
 */
export class HalAddToCart extends Interaction {
    static selector = "[data-hal-add-to-cart]";
    dynamicContent = {
        _root: { "t-on-click.prevent": this.locked(this.onClick, true) },
    };

    async onClick() {
        const data = this.el.dataset;
        const qtyInput = data.halQtySelector ? document.querySelector(data.halQtySelector) : null;
        await this.waitFor(this.services.cart.add({
            productTemplateId: parseInt(data.productTemplateId, 10),
            productId: parseInt(data.productId, 10) || undefined,
            quantity: Math.max(1, parseInt(qtyInput?.value, 10) || 1),
        }, {
            isConfigured: data.halConfigured === "1",
        }));
    }
}

export class HalWishlist extends Interaction {
    static selector = "[data-hal-wishlist]";
    dynamicContent = {
        _root: {
            "t-on-click.prevent": this.locked(this.onClick),
            "t-att-class": () => ({ "hal-is-active": this.isActive }),
            "t-att-aria-pressed": () => (this.isActive ? "true" : "false"),
        },
        // CR31: every heart of the same product follows (resting heart, overlay, carousel copies)
        _document: { "t-on-hal-wishlist-change": this.onChange },
    };

    setup() {
        this.productId = parseInt(this.el.dataset.productId, 10);
        this.isActive = this.el.classList.contains("hal-is-active")
            || wishlistUtils.getWishlistProductIds().includes(this.productId);
    }

    async onClick() {
        if (!this.productId) {
            return;
        }
        // CR31: a filled heart removes the product from the wishlist (it used to open the wishlist page)
        if (this.isActive) {
            await this.waitFor(rpc("/hal/wishlist/remove", { product_id: this.productId }));
            wishlistUtils.removeWishlistProduct(this.productId);
        } else {
            await this.waitFor(rpc("/shop/wishlist/add", { product_id: this.productId }));
            wishlistUtils.addWishlistProduct(this.productId);
        }
        wishlistUtils.updateWishlistNavBar();
        this.el.ownerDocument.dispatchEvent(new CustomEvent("hal-wishlist-change", {
            detail: { productId: this.productId, active: !this.isActive },
        }));
    }

    onChange(ev) {
        if (ev.detail?.productId === this.productId) {
            this.isActive = ev.detail.active;
        }
    }
}

registry
    .category("public.interactions")
    .add("tk_hal_website.add_to_cart", HalAddToCart)
    .add("tk_hal_website.wishlist", HalWishlist);
