function initAccessoriesFilters() {
    var sortSelect = document.getElementById('hal-sort-select');
    var showSelect = document.getElementById('hal-show-select');
    var allCatCheckbox = document.querySelector('.hal-cat-checkbox[value="all"]');
    var allVehCheckbox = document.querySelector('.hal-veh-checkbox[value="all"]');
    var applyBtn = document.getElementById('hal-apply-filters');

    // builds the /accessories URL from sort, show, categories, vehicles,
    // availability and the price slider
    function buildFilterUrl() {

        // var url = new URL(window.location.origin + '/accessories');
        const base = window.location.pathname.replace(/\/page\/\d+\/?$/, '');
        var url = new URL(window.location.origin + base);

        var currentQuery = new URLSearchParams(window.location.search).get('q');
        if (currentQuery) {
            url.searchParams.set('q', currentQuery);
        }

        if (sortSelect) {
            url.searchParams.set('sort_by', sortSelect.value);
        }
        if (showSelect) {
            url.searchParams.set('show', showSelect.value);
        }

        document.querySelectorAll('.hal-cat-checkbox:checked').forEach(function (box) {
            if (box.value !== 'all') {
                url.searchParams.append('category_id', box.value);
            }
        });

        document.querySelectorAll('.hal-veh-checkbox:checked').forEach(function (box) {
            if (box.value !== 'all') {
                url.searchParams.append('vehicle_id', box.value);
            }
        });

        document.querySelectorAll('.hal-avail-checkbox:checked').forEach(function (box) {
            url.searchParams.append('availability', box.value);
        });

        // price slider: only send values that differ from the full range
        var $ = window.jQuery;
        var rangeEl = document.querySelector('.hal-price-range');
        if ($ && $.fn.slider && rangeEl && $(rangeEl).hasClass('ui-slider')) {
            var values = $(rangeEl).slider('values');
            var minBound = parseInt(rangeEl.getAttribute('data-min'), 10);
            var maxBound = parseInt(rangeEl.getAttribute('data-max'), 10);
            if (values[0] > minBound || values[1] < maxBound) {
                url.searchParams.set('price_min', values[0]);
                url.searchParams.set('price_max', values[1]);
            }
        }

        url.searchParams.set('page', '1');
        return url.toString();
    }

    // "All X" checkbox clears every specific box in its group when checked;
    // ticking a specific box unchecks "All X"
    function wireAllCheckbox(allBox, selector) {
        if (allBox) {
            allBox.addEventListener('change', function () {
                if (this.checked) {
                    document.querySelectorAll(selector).forEach(function (box) {
                        if (box.value !== 'all') {
                            box.checked = false;
                        }
                    });
                }
            });
        }
        document.querySelectorAll(selector + ':not([value="all"])').forEach(function (box) {
            box.addEventListener('change', function () {
                if (this.checked && allBox) {
                    allBox.checked = false;
                }
            });
        });
    }

    wireAllCheckbox(allCatCheckbox, '.hal-cat-checkbox');
    wireAllCheckbox(allVehCheckbox, '.hal-veh-checkbox');

    // Sort and Show navigate immediately, keeping the current filters
    if (sortSelect) {
        sortSelect.addEventListener('change', function () {
            window.location.href = buildFilterUrl();
        });
    }
    if (showSelect) {
        showSelect.addEventListener('change', function () {
            window.location.href = buildFilterUrl();
        });
    }

    // Apply Filters: one navigation with every current selection
    if (applyBtn) {
        applyBtn.addEventListener('click', function (e) {
            e.preventDefault();
            window.location.href = buildFilterUrl();
        });
    }
}

// hal.js creates the slider with the full range. After it exists, move the
// handles to the values currently in the URL.
function syncPriceSlider(tries) {
    var $ = window.jQuery;
    var rangeEl = document.querySelector('.hal-price-range');
    if (!rangeEl || !$) {
        return;
    }
    if ($.fn.slider && $(rangeEl).hasClass('ui-slider')) {
        var curMin = parseInt(rangeEl.getAttribute('data-current-min'), 10);
        var curMax = parseInt(rangeEl.getAttribute('data-current-max'), 10);
        if (!isNaN(curMin) && !isNaN(curMax)) {
            $(rangeEl).slider('values', [curMin, curMax]);
        }
        return;
    }
    if (tries < 40) {
        setTimeout(function () {
            syncPriceSlider(tries + 1);
        }, 250);
    }
}

function initVehicleFilters() {
    if (window.__halVehicleFiltersBound) {
        return;
    }
    window.__halVehicleFiltersBound = true;

    function buildVehicleUrl() {
        var url = new URL(window.location.origin + '/vehicles');
        document.querySelectorAll('.hal-seat-checkbox:checked').forEach(function (box) {
            if (box.value !== 'all') {
                url.searchParams.append('seat_id', box.value);
            }
        });
        document.querySelectorAll('.hal-type-checkbox:checked').forEach(function (box) {
            if (box.value !== 'all') {
                url.searchParams.append('type_id', box.value);
            }
        });
        return url.toString();
    }

    // Apply Filters click
    document.addEventListener('click', function (e) {
        var btn = e.target.closest('#hal-vehicle-apply');
        if (!btn) {
            return;
        }
        e.preventDefault();
        window.location.href = buildVehicleUrl();
    });

    // "All" clears the specific boxes in its group; ticking a specific box clears "All"
    document.addEventListener('change', function (e) {
        var box = e.target;
        ['.hal-seat-checkbox', '.hal-type-checkbox'].forEach(function (selector) {
            if (!box.matches || !box.matches(selector)) {
                return;
            }
            if (box.value === 'all') {
                if (box.checked) {
                    document.querySelectorAll(selector).forEach(function (other) {
                        if (other.value !== 'all') {
                            other.checked = false;
                        }
                    });
                }
            } else if (box.checked) {
                var allBox = document.querySelector(selector + '[value="all"]');
                if (allBox) {
                    allBox.checked = false;
                }
            }
        });
    });
}

function initAll() {
    initAccessoriesFilters();
    initVehicleFilters();
    syncPriceSlider(0);
   // document.addEventListener('click', function (e) {
   //      var btn = e.target.closest('.hal-pcard__fav.o_add_wishlist');
   //      if (btn) { btn.classList.add('is-active'); }
   //  });
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);

} else {
    initAll();
}