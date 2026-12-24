/** @odoo-module **/

/*
 * Compare: the heart-style button on a product card adds the product to a list,
 * a panel at the bottom of the page shows the list (like Odoo's own compare bar),
 * and its "Compare" button opens Odoo's compare page: /shop/compare?products=ID,ID
 */
const COMPARE_KEY = 'hal_compare_items';
const COMPARE_MAX = 4; // same limit as Odoo's compare tool
const PANEL_ID = 'hal-compare-panel';

function getItems() {
    try {
        const items = JSON.parse(sessionStorage.getItem(COMPARE_KEY));
        return Array.isArray(items) ? items : [];
    } catch (error) {
        return [];
    }
}

function saveItems(items) {
    try {
        sessionStorage.setItem(COMPARE_KEY, JSON.stringify(items));
    } catch (error) {
        // storage not available: the list just won't survive a page change
    }
}

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) {
        node.className = className;
    }
    if (text !== undefined && text !== null) {
        node.textContent = text;
    }
    return node;
}

// only toggles classes, so it is safe to call from the MutationObserver
function markCompareButtons() {
    const ids = getItems().map((item) => item.id);
    document.querySelectorAll('.hal-compare-btn').forEach((btn) => {
        btn.classList.toggle('is-active', ids.includes(parseInt(btn.dataset.productId, 10)));
    });
}

function flash(text) {
    const panel = document.getElementById(PANEL_ID);
    if (!panel) {
        return;
    }
    const msg = el('div', 'hal-compare-msg', text);
    panel.appendChild(msg);
    setTimeout(() => msg.remove(), 2500);
}

function renderPanel() {
    const items = getItems();
    let panel = document.getElementById(PANEL_ID);
    if (!items.length) {
        if (panel) {
            panel.remove();
        }
        return;
    }
    if (!panel) {
        panel = el('div');
        panel.id = PANEL_ID;
        document.body.appendChild(panel);
    }
    panel.replaceChildren();

    const inner = el('div', 'hal-compare-panel__inner');

    const list = el('div', 'hal-compare-panel__list');
    items.forEach((item) => {
        const row = el('div', 'hal-compare-item');
        if (item.image) {
            const img = el('img');
            img.src = item.image;
            img.alt = '';
            row.appendChild(img);
        }
        const info = el('div', 'info');
        info.appendChild(el('span', 'name', item.name));
        info.appendChild(el('span', 'price', item.price));
        row.appendChild(info);
        const remove = el('button', 'remove', '\u00d7');
        remove.type = 'button';
        remove.dataset.removeId = item.id;
        remove.setAttribute('aria-label', 'Remove ' + item.name);
        row.appendChild(remove);
        list.appendChild(row);
    });

    const actions = el('div', 'hal-compare-panel__actions');
    const go = el('a', 'go' + (items.length < 2 ? ' is-disabled' : ''), 'Compare');
    go.href = '/shop/compare?products=' + items.map((item) => item.id).join(',');
    go.appendChild(el('span', 'badge', String(items.length)));
    const clear = el('button', 'clear', 'Remove All');
    clear.type = 'button';
    actions.appendChild(go);
    actions.appendChild(clear);

    inner.appendChild(list);
    inner.appendChild(actions);
    panel.appendChild(inner);
}

function refresh() {
    markCompareButtons();
    renderPanel();
}

function initCompare() {
    refresh();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCompare);
} else {
    initCompare();
}
window.addEventListener('pageshow', (ev) => {
    if (ev.persisted) {
        initCompare();
    }
});

document.addEventListener('click', (ev) => {
    // "x" next to a product in the panel
    const removeBtn = ev.target.closest('#' + PANEL_ID + ' .remove');
    if (removeBtn) {
        const id = parseInt(removeBtn.dataset.removeId, 10);
        saveItems(getItems().filter((item) => item.id !== id));
        refresh();
        return;
    }

    // "Remove All"
    if (ev.target.closest('#' + PANEL_ID + ' .clear')) {
        saveItems([]);
        refresh();
        return;
    }

    // the compare button on a product card
    const btn = ev.target.closest('.hal-compare-btn');
    if (!btn) {
        return;
    }
    ev.preventDefault();
    ev.stopImmediatePropagation(); // Odoo's own compare script must not act on this button too
    const productId = parseInt(btn.dataset.productId, 10);
    if (!productId) {
        return;
    }

    let items = getItems();
    if (items.some((item) => item.id === productId)) {
        items = items.filter((item) => item.id !== productId);
    } else if (items.length >= COMPARE_MAX) {
        flash('You can compare up to ' + COMPARE_MAX + ' products');
        return;
    } else {
        items.push({
            id: productId,
            name: btn.dataset.name || '',
            image: btn.dataset.image || '',
            price: btn.dataset.price || '',
        });
    }
    saveItems(items);
    refresh();
}, true); // capture phase: runs before any other click handler

// sliders (owl carousel) clone cards after the page loads: mark those too
let compareTimer = null;
new MutationObserver(() => {
    clearTimeout(compareTimer);
    compareTimer = setTimeout(markCompareButtons, 150);
}).observe(document.body, { childList: true, subtree: true });
