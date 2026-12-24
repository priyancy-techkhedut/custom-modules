/** @odoo-module **/

/*
 * Cart button on the product cards (.hal-cart-btn):
 * click once = add the product to Odoo's cart, click again = remove it.
 * The cart badge in the header follows the cart quantity.
 */
async function rpc(url, params) {
    const response = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ jsonrpc: '2.0', method: 'call', params: params || {} }),
    });
    const data = await response.json();
    if (data.error) {
        throw new Error(data.error.data ? data.error.data.message : 'RPC error');
    }
    return data.result;
}

// header cart badge (.my_cart_quantity is also the class Odoo's own script updates)
function updateCartBadge(count) {
    document.querySelectorAll('.my_cart_quantity').forEach((el) => {
        el.textContent = count;
        el.classList.toggle('d-none', !count);
    });
}

// every cart button of the same product on the page
function buttonsOf(productId) {
    return document.querySelectorAll('.hal-cart-btn[data-product-id="' + productId + '"]');
}

/* ---- fill the buttons of products already in the cart ---- */
let cartIds = null; // Set of product ids, loaded from the server

function applyCartButtons() {
    if (!cartIds) {
        return;
    }
    document.querySelectorAll('.hal-cart-btn').forEach((el) => {
        el.classList.toggle('is-active', cartIds.has(parseInt(el.dataset.productId, 10)));
    });
}

async function loadCart() {
    if (!document.querySelector('.hal-cart-btn')) {
        return;
    }
    try {
        console.log("inside the fetch carts item...")
        const result = await rpc('/hal/cart/ids');
        cartIds = new Set(result.ids || []);
        applyCartButtons();
    } catch (error) {
        console.error('HAL cart:', error);
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadCart);
} else {
    loadCart();
}
// coming back with the browser's back button
window.addEventListener('pageshow', (ev) => {
    if (ev.persisted) {
        loadCart();
    }
});

// sliders (owl carousel) clone cards after the page loads: mark those too
let cartTimer = null;
new MutationObserver(() => {
    clearTimeout(cartTimer);
    cartTimer = setTimeout(applyCartButtons, 150);
}).observe(document.body, { childList: true, subtree: true });

/* ---- click: add / remove ---- */
document.addEventListener('click', async (ev) => {
    const btn = ev.target.closest('.hal-cart-btn');
    if (!btn) {
        return;
    }
    ev.preventDefault();
    ev.stopImmediatePropagation();
    const productId = parseInt(btn.dataset.productId, 10);
    if (!productId || btn.classList.contains('is-loading')) {
        return;
    }

    const wasActive = btn.classList.contains('is-active');
    buttonsOf(productId).forEach((el) => {
        el.classList.toggle('is-active', !wasActive); // instant feedback
        el.classList.add('is-loading');
    });
    try {
        const result = await rpc('/hal/cart/toggle', { product_id: productId });
        if (cartIds) {
            if (result.in_cart) {
                cartIds.add(productId);
            } else {
                cartIds.delete(productId);
            }
        }
        buttonsOf(productId).forEach((el) => el.classList.toggle('is-active', !!result.in_cart));
        updateCartBadge(result.count);
    } catch (error) {
        buttonsOf(productId).forEach((el) => el.classList.toggle('is-active', wasActive)); // put it back
        console.error('HAL cart:', error);
    } finally {
        buttonsOf(productId).forEach((el) => el.classList.remove('is-loading'));
    }
}, true); // capture phase: runs before any other click handler
