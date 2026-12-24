import { registry } from "@web/core/registry";

/**
 * P11 browser tours (tests/test_tours.py creates their data): the visitor's main flows on the real
 * pages, in Odoo's test browser.
 */

/** A step that fails the tour when `condition` is false. */
function check(content, condition) {
    return {
        content,
        trigger: "body",
        run() {
            if (!condition()) {
                throw new Error(`HAL tour check failed: ${content}`);
            }
        },
    };
}

function goTo(content, url) {
    return { content, trigger: "body", run: () => (window.location.href = url), expectUnloadPage: true };
}

function setRange(selector, value) {
    const input = document.querySelector(selector);
    input.value = value;
    input.dispatchEvent(new Event("input", { bubbles: true }));
}

const CARD = ".hal-pcard:contains('HAL Tour Bullbar')";

registry.category("web_tour.tours").add("hal_tour_shop", {
    url: "/accessories?availability=all",
    steps: () => [
        // (a new database lists the design's sample accessories first: the category narrows the list)
        { content: "tick its category", trigger: "label.hal-check:contains('HAL Tour Exterior') input", run: "click" },
        { content: "apply the filters", trigger: "#hal-apply-filters", run: "click", expectUnloadPage: true },
        { content: "the category's accessories are listed", trigger: `#hal-shop ${CARD}` },
        check("the address keeps the category", () => /category_id=\d+/.test(window.location.search)),
        { content: "add the accessory to the cart", trigger: `${CARD} [data-hal-add-to-cart]`, run: "click" },
        { content: "the header counts it", trigger: ".hal-header__tool--cart .my_cart_quantity:contains(1)" },
        // (the heart shows on hover, which a test browser does not do)
        { content: "save it in the wishlist", trigger: `${CARD} .hal-pcard__fav:not(:visible)`, run: "click" },
        { content: "the header counts the wish", trigger: ".hal-header__tool--wish .my_wish_quantity:contains(1)" },
        goTo("open the cart", "/shop/cart"),
        { content: "the accessory is in the cart (HAL panel)", trigger: ".hal-npshop__panel .o_cart_product:contains('HAL Tour Bullbar')" },
        {
            content: "one more",
            trigger: ".o_cart_product:contains('HAL Tour Bullbar') .css_quantity a[aria-label='Add one']",
            run: "click",
        },
        { content: "two in the cart", trigger: ".hal-header__tool--cart .my_cart_quantity:contains(2)" },
        goTo("open the wishlist", "/shop/wishlist"),
        { content: "remove the wish", trigger: ".o_wishlist_item:contains('HAL Tour Bullbar') .o_wish_rm", run: "click" },
        { content: "the wishlist is empty", trigger: "#empty-wishlist-message:not(.d-none)" },
    ],
});

registry.category("web_tour.tours").add("hal_tour_vehicles", {
    url: "/vehicles",
    steps: () => [
        { content: "tick a seating capacity", trigger: "#hal-vehicleFilters .hal-vfilter--seat_id:not([value=all])", run: "click" },
        { content: "apply the filters", trigger: "#hal-vehicle-apply", run: "click", expectUnloadPage: true },
        check("the address keeps the filter", () => /seat_id=\d+/.test(window.location.search)),
        goTo("all vehicles again", "/vehicles"),
        { content: "open the vehicle", trigger: ".hal-vcard:contains('HAL Tour 7SX') a.hal-vcard__img", run: "click", expectUnloadPage: true },
        { content: "its specifications tab", trigger: ".hal-tabs__link[data-tab='#hal-vd-specs']", run: "click" },
        { content: "the specifications show", trigger: "#hal-vd-specs:visible" },
        { content: "choose an option", trigger: ".hal-optiongrid .hal-option", run: "click" },
        { content: "it is counted", trigger: "[data-count]:contains('1 option selected')" },
    ],
});

const QUOTE = "form[data-hal-form=quotation]";

registry.category("web_tour.tours").add("hal_tour_quotation", {
    url: "/request-quotation",
    steps: () => [
        { content: "name", trigger: `${QUOTE} input[name='full-name']`, run: "edit HAL Tour Visitor" },
        { content: "email", trigger: `${QUOTE} input[name=email]`, run: "edit tour@example.com" },
        { content: "phone", trigger: `${QUOTE} input[name=phone]`, run: "edit +255 700 000 000" },
        { content: "country", trigger: `${QUOTE} select[name=country]`, run: "select Tanzania" },
        { content: "next step", trigger: `${QUOTE} [data-wizard=next]:visible`, run: "click" },
        { content: "what it is about (its card)", trigger: `${QUOTE} label.hal-pick:has(input[name=interest])`, run: "click" },
        { content: "next step", trigger: `${QUOTE} [data-wizard=next]:visible`, run: "click" },
        { content: "the details", trigger: `${QUOTE} textarea[name=details]`, run: "edit Two game viewers, tour test." },
        { content: "to the review", trigger: `${QUOTE} [data-wizard=next]:visible`, run: "click" },
        { content: "the review lists the answers", trigger: `${QUOTE} .hal-review__group:contains('HAL Tour Visitor')` },
        { content: "agree", trigger: `${QUOTE} input[name=agree]`, run: "click" },
        { content: "send", trigger: `${QUOTE} [data-wizard=submit]:visible`, run: "click" },
        { content: "the thank-you shows", trigger: `${QUOTE} .hal-wizard__sent:visible` },
    ],
});

const FINANCE = "form[data-hal-form=financing]";

registry.category("web_tour.tours").add("hal_tour_financing", {
    url: "/financing",
    steps: () => [
        { content: "48 months", trigger: "#hal-estTerm", run: () => setRange("#hal-estTerm", 48) },
        { content: "the estimator follows", trigger: "[data-out=term]:contains('48 months')" },
        { content: "apply these figures", trigger: "[data-hal-estimator-apply]", run: "click" },
        check("the request takes the estimate",
            () => document.querySelector(`${FINANCE} input[name=estimator]`).value.includes("48 months")),
        { content: "name", trigger: `${FINANCE} input[name='full-name']`, run: "edit HAL Tour Borrower" },
        { content: "email", trigger: `${FINANCE} input[name=email]`, run: "edit borrower@example.com" },
        { content: "phone", trigger: `${FINANCE} input[name=phone]`, run: "edit +255 700 000 001" },
        { content: "next step", trigger: `${FINANCE} [data-wizard=next]:visible`, run: "click" },
        { content: "next step", trigger: `${FINANCE} [data-wizard=next]:visible`, run: "click" },
        { content: "the details", trigger: `${FINANCE} textarea[name=details]`, run: "edit Financing tour test." },
        { content: "to the review", trigger: `${FINANCE} [data-wizard=next]:visible`, run: "click" },
        { content: "agree", trigger: `${FINANCE} input[name=agree]`, run: "click" },
        { content: "send", trigger: `${FINANCE} [data-wizard=submit]:visible`, run: "click" },
        { content: "the thank-you shows", trigger: `${FINANCE} .hal-wizard__sent:visible` },
    ],
});

registry.category("web_tour.tours").add("hal_tour_phone_filters", {
    url: "/accessories?availability=all",
    steps: () => [
        { content: "open the filters (phone bar)", trigger: ".hal-filterbar__btn", run: "click" },
        { content: "the filter sheet is open", trigger: ".hal-filter.hal-is-sheet" },
        { content: "tick the category", trigger: ".hal-is-sheet label.hal-check:contains('HAL Tour Exterior') input", run: "click" },
        { content: "show the results", trigger: ".hal-is-sheet [data-filter=apply]", run: "click", expectUnloadPage: true },
        { content: "the accessory is listed", trigger: `#hal-shop ${CARD}` },
        check("the address keeps the category", () => /category_id=\d+/.test(window.location.search)),
    ],
});

const COUNTRY = "form[data-hal-form=financing] select[name=country]";

/** CR24: the HAL dropdown list replaces the browser's list of the selects (mouse and keyboard). */
registry.category("web_tour.tours").add("hal_tour_dropdown", {
    url: "/financing",
    steps: () => [
        { content: "open the country list", trigger: COUNTRY, run: "click" },
        { content: "the HAL list is open", trigger: ".hal-sel-panel .hal-sel-panel__opt:contains('Kenya')" },
        check("the select shows it is open", () => document.querySelector(COUNTRY).getAttribute("aria-expanded") === "true"),
        { content: "choose Kenya", trigger: ".hal-sel-panel .hal-sel-panel__opt:contains('Kenya')", run: "click" },
        { content: "the list closes", trigger: "body:not(:has(.hal-sel-panel))" },
        check("the select has the choice", () => {
            const select = document.querySelector(COUNTRY);
            return select.options[select.selectedIndex].text === "Kenya";
        }),
        { content: "the keyboard opens it again", trigger: COUNTRY, run: "press ArrowDown" },
        { content: "the list is open", trigger: ".hal-sel-panel .hal-is-active" },
        { content: "Escape closes it", trigger: COUNTRY, run: "press Escape" },
        { content: "closed", trigger: "body:not(:has(.hal-sel-panel))" },
    ],
});
