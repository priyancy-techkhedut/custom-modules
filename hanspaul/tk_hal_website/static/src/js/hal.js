/* Loaded dynamically via loadJS() from script.js's JS_FILES list,
 * as the LAST vendor-dependent file -- NOT declared in the manifest's
 * assets list. Do not add it there too, it would load a second time. */
(function ($) {
    'use strict';

    $(document).ready(function () {

        /* ---- sticky header ---------------------------------------------- */
        var $header = $('.hal-header');
        if ($header.length) {
            var offset = $header.offset().top + 120;
            $(window).on('scroll', function () {
                $header.toggleClass('is-sticky', $(window).scrollTop() > offset);
            });
        }

        /* ---- mobile off-canvas menu -------------------------------------- */
        /* script.js clones from `.main-header .menu-area .main-menu`, a wrapper
           the HAL header does not use, so the panel was shipping empty. Build it
           here from our own markup instead of bending the header to the vendor
           selector. */
        var $panel = $('.mobile-menu .menu-outer');
        if ($panel.length && !$panel.children().length) {
            var $nav = $('.hal-header .main-menu .hal-nav').first().clone();
            // .hal-nav is the desktop flex row; the panel wants the stacked list
            $panel.append($nav.removeClass('hal-nav'));
            // the header CTA is hidden below 992, so it needs a home in the panel
            $panel.append(
                '<a href="request-quotation.html" class="hal-btn hal-btn--red hal-btn--upper hal-mobile-cta">' +
                'Request Quotation</a>'
            );
        }

        function halCloseMenu() {
            $('body').removeClass('mobile-menu-visible');
            $('.hal-mobile-toggler').attr('aria-expanded', 'false');
        }

        $(document).on('click', '.hal-mobile-toggler', function () {
            $(this).attr('aria-expanded', 'true');
        });
        // in-page anchors leave the panel open over the target otherwise
        $(document).on('click', '.mobile-menu .navigation a, .mobile-menu .hal-mobile-cta', halCloseMenu);
        $(document).on('click', '.mobile-menu .menu-backdrop, .mobile-menu .close-btn', halCloseMenu);
        $(document).on('keyup', function (e) {
            if (e.key === 'Escape') {
                halCloseMenu();
            }
        });
        // the vendor close button is a div, so it needs its own key handling
        $(document).on('keydown', '.mobile-menu .close-btn', function (e) {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                halCloseMenu();
            }
        });
        // a panel left open while resizing back to desktop traps the scroll
        $(window).on('resize', function () {
            if ($(window).width() > 991 && $('body').hasClass('mobile-menu-visible')) {
                halCloseMenu();
            }
        });

        /* ---- vehicle / blog lists: slider dots (phones only) --------------- */
        /* The slider itself is pure CSS scroll-snap, so this only draws the
           position indicator. The dots are always built and hidden by CSS above
           767, which keeps the whole thing free of resize teardown. */
        $('.hal-vehgrid, .hal-bloggrid, .hal-vehgrid-row').each(function () {
            var el = this,
                $track = $(this),
                $cards = $track.children();
            if ($cards.length < 2) {
                return;
            }

            var dots = '';
            $cards.each(function (i) {
                dots += '<button type="button" class="hal-slider-dot' + (i ? '' : ' is-active') +
                    '" data-i="' + i + '" aria-label="Go to slide ' + (i + 1) + '"></button>';
            });
            var $dots = $('<div class="hal-slider-dots"></div>').html(dots);
            $track.after($dots);

            // rect-based rather than offsetLeft: the cards' offsetParent differs
            // between the plain grid and the Bootstrap row
            function activeIndex() {
                var left = el.getBoundingClientRect().left, best = 0, min = Infinity;
                $cards.each(function (i) {
                    var d = Math.abs(this.getBoundingClientRect().left - left);
                    if (d < min) {
                        min = d;
                        best = i;
                    }
                });
                return best;
            }

            function mark(i) {
                $dots.children().removeClass('is-active').eq(i).addClass('is-active');
            }

            function sync() {
                mark(activeIndex());
            }

            var pending = false;
            $track.on('scroll', function () {
                // touch scrolling fires this every frame; coalesce to one measure
                if (pending) {
                    return;
                }
                pending = true;
                window.requestAnimationFrame(function () {
                    pending = false;
                    sync();
                });
            });

            $dots.on('click', '.hal-slider-dot', function () {
                var i = +$(this).data('i');
                // mark straight away: the smooth scroll throttles scroll events,
                // so waiting on sync() leaves the tap feeling unacknowledged
                mark(i);
                var card = $cards.get(i);
                el.scrollLeft += card.getBoundingClientRect().left - el.getBoundingClientRect().left;
            });

            $(window).on('resize', sync);
        });

        /* ---- quantity stepper ------------------------------------------- */
        $(document).on('click', '.hal-qty button', function (e) {
            e.preventDefault();
            var $input = $(this).closest('.hal-qty').find('input');
            var val = parseInt($input.val(), 10) || 1;
            val += $(this).hasClass('plus') ? 1 : -1;
            $input.val(Math.max(1, val));
        });

        /* ---- collapsible sidebar filter groups -------------------------- */
        $(document).on('click', '.hal-filter__head', function () {
            var $g = $(this).closest('.hal-filter__group');
            $g.find('.hal-filter__body').slideToggle(200);
            $(this).find('svg use').each(function () {
                var cur = $(this).attr('href');
                $(this).attr('href', cur === '#i-chevron-up' ? '#i-chevron-down' : '#i-chevron-up');
            });
        });

        /* ---- shop sidebar: collapse behind a toggle below 991 ------------- */
        $(document).on('click', '.hal-filter-toggle', function () {
            var $btn = $(this).toggleClass('is-open'),
                open = $btn.hasClass('is-open');
            $('#' + $btn.attr('aria-controls')).toggleClass('is-open', open);
            $btn.attr('aria-expanded', open ? 'true' : 'false');
        });

        /* ---- mobile: sticky filter bar + bottom sheet --------------------- */
        /* Below 992 the sidebar used to collapse behind an inline toggle that
           scrolled away with the page. The bar keeps the control within thumb
           reach for the whole grid, and opens the same panel as a sheet. All of
           the chrome is built here so neither shop page needs new markup. */
        $('.hal-filter').first().each(function () {
            var $panel = $(this),
                $toggle = $('.hal-filter-toggle[aria-controls="' + this.id + '"]'),
                $section = $panel.closest('section');

            var $backdrop = $('<div class="hal-sheet-backdrop"></div>').appendTo('body');

            $panel.find('.hal-filter__title').append(
                '<button type="button" class="hal-filter__close" aria-label="Close filters">' +
                '<svg width="13" height="13"><use href="#i-close"/></svg></button>');
            $panel.append(
                '<div class="hal-filter__apply">' +
                '<button type="button" class="hal-btn hal-btn--outline" data-filter="reset">Reset</button>' +
                '<button type="button" class="hal-btn hal-btn--red" data-filter="apply">Show results</button>' +
                '</div>');

            // the accessories toolbar already states the result count; the
            // vehicles page has none, so fall back to counting its cards
            var meta = $.trim($('.hal-toolbar__count').first().text()) ||
                ($section.find('.hal-vcard').length + ' vehicles');
            var $bar = $(
                '<div class="hal-filterbar">' +
                '<span class="hal-filterbar__meta"></span>' +
                '<button type="button" class="hal-filterbar__btn">' +
                '<svg width="15" height="15"><use href="#i-sliders"/></svg>Filters' +
                '<span class="n" hidden></span>' +
                '</button>' +
                '</div>').appendTo('body');
            $bar.find('.hal-filterbar__meta').text(meta);
            $bar.find('.hal-filterbar__btn')
                .attr({'aria-controls': this.id, 'aria-expanded': 'false'});

            // the badge is derived from the boxes rather than hard-coded, so it
            // stays honest as the visitor ticks things in the sheet
            function syncCount() {
                var n = $panel.find('input[type=checkbox]:checked').length;
                $bar.find('.n').text(n).prop('hidden', n === 0);
                $toggle.find('.n').text(n + ' active').prop('hidden', n === 0);
            }

            syncCount();
            $panel.on('change', 'input[type=checkbox]', syncCount);

            function openSheet() {
                $panel.addClass('is-open is-sheet');
                $backdrop.addClass('is-visible');
                $('body').addClass('hal-sheet-open');
                $bar.find('.hal-filterbar__btn').attr('aria-expanded', 'true');
            }

            function closeSheet() {
                $panel.removeClass('is-open is-sheet');
                $backdrop.removeClass('is-visible');
                $('body').removeClass('hal-sheet-open');
                $bar.find('.hal-filterbar__btn').attr('aria-expanded', 'false');
            }

            $bar.on('click', '.hal-filterbar__btn', openSheet);
            $backdrop.on('click', closeSheet);
            $panel.on('click', '.hal-filter__close, [data-filter=apply]', closeSheet);
            $panel.on('click', '[data-filter=reset]', function () {
                $panel.find('input[type=checkbox]').prop('checked', false);
                syncCount();
            });
            $(document).on('keyup', function (e) {
                if (e.key === 'Escape') {
                    closeSheet();
                }
            });

            // the sheet is a phone/tablet affordance; leaving it fixed over a
            // desktop layout after a resize would strand the scroll lock
            $(window).on('resize', function () {
                if ($(window).width() > 991) {
                    closeSheet();
                }
            });

            // keep the bar to the section it filters instead of floating it
            // over the hero and the footer
            if (window.IntersectionObserver && $section.length) {
                new IntersectionObserver(function (entries) {
                    $bar.toggleClass('is-hidden', !entries[0].isIntersecting);
                }, {rootMargin: '-80px 0px -60px 0px'}).observe($section[0]);
            }
        });

        /* ---- multi-select dropdown (Extras / Add-ons) -------------------- */
        $(document).on('click', '.hal-multiselect__toggle', function (e) {
            e.preventDefault();
            $(this).closest('.hal-multiselect').toggleClass('is-open');
        });
        $(document).on('click', function (e) {
            if (!$(e.target).closest('.hal-multiselect').length) {
                $('.hal-multiselect').removeClass('is-open');
            }
        });


        /* ---- carousels (all autoplay, all pause on hover) ---------------- */
        if ($.fn.owlCarousel) {

            // Home hero — 3 slides, cross-fade
            $('.hal-hero-carousel').owlCarousel({
                items: 1, loop: true, nav: true, dots: true, margin: 0,
                navText: ['', ''],
                autoplay: true, autoplayTimeout: 6000, autoplaySpeed: 900,
                autoplayHoverPause: true, smartSpeed: 900,
                animateOut: 'fadeOut', animateIn: 'fadeIn'
            });


            // Happy Clients — 3 slides of four testimonials
            $('.hal-testi-carousel').owlCarousel({
                items: 1, loop: true, nav: false, dots: true, margin: 0,
                autoplay: true, autoplayTimeout: 7000, autoplaySpeed: 700,
                autoplayHoverPause: true, smartSpeed: 700
            });


            // Our Key Customers — continuous horizontal marquee.
            // Desktop shows 5 of the 6 logos: Owl only enables loop when items
            // exceed visible slots, and keeping one in reserve means the same
            // logo is never on screen twice. slideBy:1 keeps it drifting.
            $('.hal-client-carousel').owlCarousel({
                loop: true, nav: false, dots: false, margin: 0, slideBy: 1,
                autoplay: true, autoplayTimeout: 2200, autoplaySpeed: 1400,
                autoplayHoverPause: true, smartSpeed: 1400,
                mouseDrag: true, touchDrag: true,
                responsive: {0: {items: 2}, 576: {items: 3}, 768: {items: 4}, 992: {items: 5}}
            });

            // Featured Products — one carousel per category tab
            $('.hal-featured-carousel').each(function () {
                $(this).owlCarousel({
                    loop: true, margin: 24, nav: false, dots: true,
                    autoplay: true, autoplayTimeout: 6000, autoplaySpeed: 800,
                    autoplayHoverPause: true, smartSpeed: 800,
                    // Two up on phones, like the shop grid: one 455px-wide
                    // card per swipe meant eight dots to reach eight products.
                    responsive: {
                        0: {items: 2, margin: 12}, 600: {items: 2, margin: 12},
                        768: {items: 2}, 992: {items: 3}, 1200: {items: 4}
                    }
                });
            });


            // Any additional carousel added later picks up sane defaults
            $('.hal-auto-carousel').each(function () {
                $(this).owlCarousel({
                    items: 1, loop: true, nav: false, dots: true,
                    autoplay: true, autoplayTimeout: 6000, autoplayHoverPause: true, smartSpeed: 800
                });
            });
        }

        /* ---- scrollable tab strips ---------------------------------------- */
        /* The strip scrolls on phones; these two keep it legible: the fade only
           shows while there is more to reach, and a tapped tab pulls itself
           fully into view instead of staying half cut off. */
        $('.hal-tabs').each(function () {
            var el = this, $el = $(this);

            // the last link, not the last <li>: the li carries the link's
            // trailing margin, which would read as "more to reach"
            var $links = $el.find('.hal-tabs__link');
            var last = $links.last()[0] || el.lastElementChild;

            function syncFade() {
                // "is a tab still out of reach", not "is there scroll left":
                // the strip's trailing padding otherwise kept the fade on
                $el.toggleClass('has-more', !!last &&
                    last.getBoundingClientRect().right > el.getBoundingClientRect().right + 1);
            }

            syncFade();
            $el.on('scroll', syncFade);
            $(window).on('resize', syncFade);

            $el.on('click', '.hal-tabs__link', function () {
                var r = this.getBoundingClientRect(), b = el.getBoundingClientRect();
                if (r.right > b.right) {
                    el.scrollLeft += r.right - b.right + 20;
                } else if (r.left < b.left) {
                    el.scrollLeft -= b.left - r.left + 20;
                }
                syncFade();
            });
        });

        /* ---- category tabs (Featured Products) --------------------------- */
        $(document).on('click', '.hal-tabs__link', function (e) {
            e.preventDefault();
            var target = $(this).data('tab');
            var $scope = $(this).closest('section');
            $scope.find('.hal-tabs__link').removeClass('is-active');
            $(this).addClass('is-active');
            $scope.find('.hal-tabpane').removeClass('is-active');
            var $pane = $scope.find(target).addClass('is-active');
            // Owl mis-measures while a pane is hidden, so re-measure on reveal
            $pane.find('.owl-carousel').trigger('refresh.owl.carousel');
        });


        /* ---- single-step forms: same validation as the wizard -------------- */
        $('.hal-simpleform').each(function () {
            var $form = $(this);

            function host($f) {
                var $h = $f.closest('.hal-field');
                if (!$h.length) {
                    $h = $f.closest('label').parent();
                }
                return $h;
            }

            function mark($f, msg) {
                $f.addClass('is-invalid');
                var $h = host($f);
                if (!$h.children('.hal-error').length) {
                    $h.append('<span class="hal-error">' + msg + '</span>');
                }
            }

            function unmark($f) {
                $f.removeClass('is-invalid');
                host($f).children('.hal-error').remove();
            }

            $form.on('input change', '.is-invalid', function () {
                unmark($(this));
            });

            $form.on('submit', function (e) {
                e.preventDefault();
                var ok = true, $first = null, seen = {};
                $form.find('[required]').each(function () {
                    var $f = $(this), val = $.trim($f.val() || ''), name = this.name;
                    unmark($f);
                    if (this.type === 'radio') {
                        // one message per radio group, hung off the first control
                        if (seen[name]) {
                            return;
                        }
                        seen[name] = true;
                        var $group = $form.find('input[name="' + name + '"]');
                        if (!$group.filter(':checked').length) {
                            mark($group.first(), 'Please choose an option');
                            ok = false;
                        }
                        return;
                    }
                    if (this.type === 'checkbox') {
                        if (!this.checked) {
                            mark($f, 'Please tick this to continue');
                            ok = false;
                        }
                    } else if (!val) {
                        mark($f, 'This field is required');
                        ok = false;
                    } else if (this.type === 'email' && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(val)) {
                        mark($f, 'Enter a valid email address');
                        ok = false;
                    }
                    if (!ok && !$first) {
                        $first = $f;
                    }
                });
                if (!ok) {
                    if ($first) {
                        $first.trigger('focus');
                    }
                    return;
                }
                $form.find('.hal-wizard__sent').prop('hidden', false);
                $form.find('button[type=submit]').prop('disabled', true);
            });
        });

        /* ---- multi-step quotation wizard --------------------------------- */
        /* Class-based rather than id-based so more than one page can carry a
           wizard; the stepper is located relative to the form it belongs to. */
        $('.hal-wizard').each(function () {
            var $wiz = $(this),
                $steps = $wiz.find('.hal-wizard__step'),
                $stepper = $wiz.closest('.hal-panel').find('.hal-stepper .hal-stepper__step'),
                $back = $wiz.find('[data-wizard=back]'),
                $next = $wiz.find('[data-wizard=next]'),
                $submit = $wiz.find('[data-wizard=submit]'),
                total = $steps.length,
                current = 1;

            // the consent box lives in a bare .hal-check label, not a .hal-field,
            // so fall back to the label or its column — otherwise the submit was
            // blocked with no visible reason
            function errorHost($f) {
                var $h = $f.closest('.hal-field');
                if (!$h.length) {
                    $h = $f.closest('label').parent();
                }
                return $h;
            }

            function fieldError($f, msg) {
                $f.addClass('is-invalid');
                var $wrap = errorHost($f);
                if (!$wrap.children('.hal-error').length) {
                    $wrap.append('<span class="hal-error">' + msg + '</span>');
                }
            }

            function clearError($f) {
                $f.removeClass('is-invalid');
                errorHost($f).children('.hal-error').remove();
            }

            // validate only the step being left, so the visitor is never told
            // about fields they have not reached yet
            function validate(step) {
                var ok = true, $first = null, seen = {};
                $steps.filter('[data-step=' + step + ']').find('[required]').each(function () {
                    var $f = $(this), val = $.trim($f.val() || ''), name = this.name;
                    clearError($f);
                    if (this.type === 'checkbox' || this.type === 'radio') {
                        var $group = $wiz.find('input[name="' + name + '"]');
                        // a named group means "choose at least one", not "tick this one"
                        if ($group.length > 1) {
                            if (seen[name]) {
                                return;
                            }
                            seen[name] = true;
                            clearError($group.first());
                            if (!$group.filter(':checked').length) {
                                fieldError($group.first(), 'Please choose at least one option');
                                ok = false;
                            }
                            return;
                        }
                        if (!this.checked) {
                            fieldError($f, 'Please tick this to continue');
                            ok = false;
                        }
                    } else if (!val) {
                        fieldError($f, 'This field is required');
                        ok = false;
                    } else if (this.type === 'email' && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(val)) {
                        fieldError($f, 'Enter a valid email address');
                        ok = false;
                    }
                    if (!ok && !$first) {
                        $first = $f;
                    }
                });
                if ($first) {
                    $first.trigger('focus');
                }
                return ok;
            }

            function readable($scope) {
                // one label/value pair per labelled control in this step
                var rows = [];
                $scope.find('[data-label]').each(function () {
                    var $el = $(this), label = $el.data('label'), val = '';
                    if ($el.is('input[type=checkbox]')) {
                        val = this.checked ? 'Yes' : 'No';
                    } else if ($el.is('.hal-radiogroup, .hal-pickgrid')) {
                        // a pickgrid can be radios (one answer) or checkboxes (several)
                        val = $el.find('input:checked').map(function () {
                            return this.value;
                        }).get().join(', ');
                    } else if ($el.is('.hal-tagpick')) {
                        val = $el.find('input:checked').map(function () {
                            return this.value;
                        }).get().join(', ');
                    } else {
                        val = $.trim($el.val() || '');
                    }
                    rows.push({label: label, value: val});
                });
                return rows;
            }

            function buildReview() {
                // step legends supply the group titles, so a wizard's review
                // stays in sync with whatever its steps are actually called
                var titles = {}, html = '';
                $steps.not('[data-step=' + total + ']').each(function () {
                    titles[$(this).data('step')] = $.trim($(this).find('.hal-wizard__head h3').text());
                });
                $.each(titles, function (step, title) {
                    var rows = readable($steps.filter('[data-step=' + step + ']'));
                    html += '<div class="hal-review__group"><div class="hal-review__head">' +
                        '<h5>' + title + '</h5>' +
                        '<button type="button" class="hal-review__edit" data-goto="' + step + '">Edit</button>' +
                        '</div><dl class="hal-review__list">';
                    $.each(rows, function (i, r) {
                        var empty = !r.value;
                        html += '<div><dt>' + r.label + '</dt><dd' + (empty ? ' class="is-empty"' : '') + '>' +
                            (empty ? 'Not provided' : $('<div>').text(r.value).html()) + '</dd></div>';
                    });
                    html += '</dl></div>';
                });
                $wiz.find('.hal-review').html(html);
            }

            function show(step) {
                current = step;
                $steps.removeClass('is-active').filter('[data-step=' + step + ']').addClass('is-active');
                $stepper.each(function () {
                    var n = +$(this).data('step');
                    $(this).toggleClass('is-active', n === step).toggleClass('is-done', n < step);
                });
                $back.prop('hidden', step === 1);
                $next.prop('hidden', step === total);
                $submit.prop('hidden', step !== total);
                $wiz.find('.hal-wizard__progress b').text(step);
                if (step === total) {
                    buildReview();
                }
                // keep the panel head in view rather than leaving the visitor
                // staring at the middle of a step they just switched to
                var $anchor = $stepper.length ? $stepper.first() : $wiz;
                var top = $anchor.offset().top - 130;
                if ($(window).scrollTop() > top) {
                    $('html,body').animate({scrollTop: top}, 300);
                }
            }

            $next.on('click', function () {
                if (validate(current)) {
                    show(Math.min(total, current + 1));
                }
            });
            $back.on('click', function () {
                show(Math.max(1, current - 1));
            });
            $stepper.on('click', function () {
                if ($(this).hasClass('is-done')) {
                    show(+$(this).data('step'));
                }
            });
            $wiz.on('click', '.hal-review__edit', function () {
                show(+$(this).data('goto'));
            });
            $wiz.on('input change', '.is-invalid', function () {
                clearError($(this));
            });

            $wiz.on('submit', function (e) {
                e.preventDefault();
                if (!validate(total)) {
                    return;
                }
                $wiz.find('.hal-wizard__sent').prop('hidden', false);
                $submit.prop('disabled', true);
            });

            show(1);
        });

        /* ---- financing repayment estimator -------------------------------- */
        var $est = $('#halEstimator');
        if ($est.length) {
            var usd = function (n) {
                return 'USD ' + Math.round(n).toLocaleString('en-US');
            };
            var recalc = function () {
                var price = +$('#estPrice').val(),
                    depPct = +$('#estDeposit').val(),
                    months = +$('#estTerm').val(),
                    rate = +$('#estRate').val(),
                    deposit = price * depPct / 100,
                    principal = price - deposit,
                    i = rate / 100 / 12,
                    // standard annuity payment; i === 0 degrades to a plain split
                    monthly = i === 0
                        ? principal / months
                        : principal * i / (1 - Math.pow(1 + i, -months)),
                    total = monthly * months;

                $est.find('[data-out=price]').text(usd(price));
                $est.find('[data-out=deposit]').text(depPct + '% · ' + usd(deposit));
                $est.find('[data-out=term]').text(months + ' months');
                $est.find('[data-out=rate]').text(rate.toFixed(1) + '% a year');
                $est.find('[data-out=financed]').text(usd(principal));
                $est.find('[data-out=monthly]').text(principal > 0 ? usd(monthly) : usd(0));
                $est.find('[data-out=interest]').text(usd(Math.max(0, total - principal)));
                $est.find('[data-out=total]').text(usd(Math.max(0, total)));
            };
            $est.on('input change', 'input[type=range]', recalc);
            recalc();
        }

        /* ---- price range slider ----------------------------------------- */
        var $range = $('.hal-price-range');
        if ($range.length && $.fn.slider) {
            $range.each(function () {
                var $el = $(this),
                    min = parseInt($el.data('min'), 10) || 0,
                    max = parseInt($el.data('max'), 10) || 5000000,
                    prefix = $el.data('prefix') || '',
                    suffix = $el.data('suffix') || '',
                    $lo = $el.siblings('.vals').find('.lo'),
                    $hi = $el.siblings('.vals').find('.hi');
                $el.slider({
                    range: true, min: min, max: max, values: [min, max],
                    slide: function (event, ui) {
                        $lo.text(prefix + ui.values[0].toLocaleString() + suffix);
                        $hi.text(prefix + ui.values[1].toLocaleString() + suffix);
                    }
                });
            });
        }

        /* ---- vehicle detail: thumbnail rail swaps the main stage --------- */
        $(document).on('click', '.hal-vd__thumb', function () {
            var $btn = $(this),
                full = $btn.data('full'),
                $stage = $('#vdStage');
            if (!full || $btn.hasClass('is-active')) {
                return;
            }
            $btn.addClass('is-active').siblings().removeClass('is-active');
            // fade out, swap once the new file has decoded, fade back in
            $stage.addClass('is-swapping');
            var pre = new Image();
            pre.onload = pre.onerror = function () {
                $stage.attr('src', full).removeClass('is-swapping');
                // keep the lightbox pointing at whatever is on the stage
                $stage.closest('a').attr('href', full);
            };
            pre.src = full;
        });

        /* ---- vehicle detail: extra-options selection summary -------------- */
        function halSyncOptions($form) {
            var $boxes = $form.find('.hal-option > input[type=checkbox]'),
                n = $boxes.filter(':checked').length;
            // :has() drives the visual state in modern browsers; this mirrors it
            $boxes.each(function () {
                $(this).closest('.hal-option').toggleClass('is-selected', this.checked);
            });
            $form.find('[data-count]').html(
                n === 0 ? 'No options selected'
                    : '<b>' + n + '</b> option' + (n > 1 ? 's' : '') + ' selected'
            );
        }

        $('.hal-optionform').each(function () {
            halSyncOptions($(this));
        });
        $(document).on('change', '.hal-optionform input[type=checkbox]', function () {
            halSyncOptions($(this).closest('.hal-optionform'));
        });

        /* ---- gallery lightbox -------------------------------------------- */
        if ($.fn.fancybox) {
            $('.hal-lightbox').fancybox({openEffect: 'fade', closeEffect: 'fade'});
        }

        /* ---- simple dot pagination (static testimonial grid) ------------- */
        $(document).on('click', '.hal-dots span', function () {
            $(this).addClass('is-active').siblings().removeClass('is-active');
        });

    });
})(window.jQuery);