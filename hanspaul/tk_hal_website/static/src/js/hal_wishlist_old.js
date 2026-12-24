/** @odoo-module **/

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

// keep the header wishlist counter in sync (does nothing if the header has none)
function updateHeaderCount(count) {
    document.querySelectorAll('.my_wish_quantity').forEach((el) => {
        el.textContent = count;
    });
    document.querySelectorAll('.o_wsale_my_wish').forEach((el) => {
        el.classList.toggle('d-none', !count);
    });
}

// every heart of the same product on the page (e.g. the two hearts of a deal card)
function heartsOf(productId) {
    return document.querySelectorAll('.hal-wish-btn[data-product-id="' + productId + '"]');
}

/* ---- fill the hearts of products already in the wishlist ---- */
let wishlistIds = null; // Set of product ids, loaded from the server

function applyHearts() {
    if (!wishlistIds) {
        return;
    }
    document.querySelectorAll('.hal-wish-btn').forEach((el) => {
        const id = parseInt(el.dataset.productId, 10);
        el.classList.toggle('is-active', wishlistIds.has(id));
    });
}

async function loadWishlist() {
    if (!document.querySelector('.hal-wish-btn')) {
        return;
    }
    try {
        const result = await rpc('/hal/wishlist/ids');
        wishlistIds = new Set(result.ids || []);
        applyHearts();
    } catch (error) {
        console.error('HAL wishlist:', error);
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadWishlist);
} else {
    loadWishlist();
}
// coming back with the browser's back button
window.addEventListener('pageshow', (ev) => {
    if (ev.persisted) {
        loadWishlist();
    }
});

// sliders (owl carousel) clone or add cards after the page loads: fill those too
let applyTimer = null;
new MutationObserver(() => {
    clearTimeout(applyTimer);
    applyTimer = setTimeout(applyHearts, 150);
}).observe(document.body, { childList: true, subtree: true });

/* ---- click: add / remove ---- */
document.addEventListener('click', async (ev) => {
    const btn = ev.target.closest('.hal-wish-btn');
    if (!btn) {
        return;
    }
    ev.preventDefault();
    const productId = parseInt(btn.dataset.productId, 10);
    if (!productId || btn.classList.contains('is-loading')) {
        return;
    }

    const wasActive = btn.classList.contains('is-active');
    heartsOf(productId).forEach((el) => {
        el.classList.toggle('is-active', !wasActive); // instant feedback
        el.classList.add('is-loading');
    });
    console.log("outside the try")
    try {
        const result = await rpc('/hal/wishlist/toggle', { product_id: productId });
        console.log(result)
        if (wishlistIds) {
            if (result.in_wishlist) {
                wishlistIds.add(productId);
            } else {
                wishlistIds.delete(productId);
            }
        }
        heartsOf(productId).forEach((el) => el.classList.toggle('is-active', !!result.in_wishlist));
        updateHeaderCount(result.count);
    } catch (error) {
        heartsOf(productId).forEach((el) => el.classList.toggle('is-active', wasActive)); // put it back
        console.error('HAL wishlist:', error);
    } finally {
        heartsOf(productId).forEach((el) => el.classList.remove('is-loading'));
    }
});
