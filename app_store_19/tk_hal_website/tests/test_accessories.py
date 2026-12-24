import re

from odoo.tests import HttpCase, new_test_user, tagged

from odoo.addons.tk_hal_website.models import hal_defaults as D


@tagged("post_install", "-at_install")
class TestHalAccessories(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Product = cls.env["product.template"]
        # list prices as shown: no price list rule (Odoo's demo data adds a 10 % "Christmas" discount)
        cls.env["product.pricelist.item"].search([]).unlink()
        # the tests start from a website without published accessory
        cls.Product.search([("is_published", "=", True)]).write({"is_published": False})
        cls.website = cls.env["website"].get_current_website()
        cls.cat_ext = cls.env.ref("tk_hal_website.public_category_exterior")
        cls.cat_int = cls.env.ref("tk_hal_website.public_category_interior")
        cls.cat_sub = cls.env["product.public.category"].create({"name": "HAL Bars", "parent_id": cls.cat_ext.id})

    def _product(self, name, **vals):
        # no tax: the shown price does not depend on the database's taxes (Odoo's demo data adds 15 %)
        return self.Product.create({"name": name, "sale_ok": True, "is_published": True, "list_price": 100,
                                    "taxes_id": [(5, 0, 0)], **vals})

    # ---------------------------------------------------------------- listing
    def test_shop_shows_the_design_without_accessories(self):
        html = self.url_open("/accessories").text
        for text in ("High Lift Jack", "Life Saver Jerrycan", "Tanzania", "HAL 5SX", "TZS 5,000,000+",
                     "<b>1–9</b> of <b>96</b>", "24 products", "Premium Accessories", "Durable &amp; Reliable",
                     "Can&#39;t find the part you need?", "3 active", "Roof rack"):
            self.assertIn(text, html)
        self.assertIn('class="hal-pagination"', html)

    def test_published_accessories_replace_the_design(self):
        bar = self._product("HAL Test Bar", list_price=1250, public_categ_ids=[(6, 0, self.cat_sub.ids)])
        html = self.url_open("/accessories").text
        self.assertIn("HAL Test Bar", html)
        self.assertIn("%s 1,250" % self.website.currency_id.name, html)
        self.assertIn(bar.website_url, html)
        self.assertTrue(bar.website_url.startswith("/accessories/"))
        self.assertIn("HAL Bars", html, "category label of the card")
        self.assertNotIn("High Lift Jack", html)
        self.assertIn("1 product", html, "tile count includes sub-categories")
        self.assertNotIn("hal-pagination", html)

    def test_in_stock_by_default(self):
        in_stock = self._product("HAL Service Kit", type="service")
        out = self._product("HAL Stored Winch", type="consu", is_storable=True)
        html = self.url_open("/accessories").text
        self.assertIn(in_stock.name, html)
        self.assertNotIn(out.name, html)
        self.assertIn('value="in_stock" checked', html.replace('checked="checked"', "checked"))
        html = self.url_open("/accessories?availability=all").text
        self.assertIn(out.name, html)
        self.assertIn("Out of stock", html)
        html = self.url_open("/accessories?availability=out_of_stock").text
        self.assertIn(out.name, html)
        self.assertNotIn(in_stock.name, html)

    def test_stock_badge_only_when_tracked(self):
        """CR21: the In stock / Out of stock badge only for products tracked in inventory (Track Inventory)."""
        untracked = self._product("HAL Untracked Mat", type="consu", is_storable=False)
        tracked = self._product("HAL Tracked Winch", type="consu", is_storable=True)
        html = self.url_open(untracked.website_url).text
        self.assertNotIn("hal-vd__stock", html)
        self.assertNotIn("hal-dot", html)
        self.assertIn("Out of stock", self.url_open(tracked.website_url).text)
        warehouse = self.website.warehouse_id or self.env["stock.warehouse"].search(
            [("company_id", "=", self.website.company_id.id)], limit=1)
        self.env["stock.quant"].sudo()._update_available_quantity(tracked.product_variant_id, warehouse.lot_stock_id, 5)
        self.assertIn('class="hal-vd__stock"', self.url_open(tracked.website_url).text)
        cards = self.url_open("/accessories?availability=all&q=HAL+Untracked+Mat").text
        self.assertIn(untracked.name, cards)
        self.assertNotIn('class="hal-stock', cards, "no badge on the card either")

    def test_out_of_stock_cannot_be_added(self):
        """CR32: an accessory tracked in inventory and out of stock: its "Add" buttons are disabled (card, home card,
        accessory page with its quantity); Request Quotation stays. In stock or not tracked: unchanged."""
        tracked = self._product("HAL Empty Winch", type="consu", is_storable=True, hal_home_featured=True)
        untracked = self._product("HAL Free Mat", type="consu", is_storable=False)
        html = self.url_open(tracked.website_url).text
        self.assertIn('class="hal-btn hal-btn--red hal-btn--upper hal-is-disabled" aria-disabled="true"', html)
        self.assertEqual(len(re.findall(r'<(?:button|input)[^>]*disabled="disabled"', html)), 3, "quantity - / field / +")
        self.assertNotIn('data-hal-add-to-cart="1"', html.split('class="hal-vd__actions"')[1].split("</div>")[1])
        self.assertIn("/request-quotation?product=%s" % tracked.id, html)
        cards = self.url_open("/accessories?availability=all&q=HAL+Empty+Winch").text
        card = cards[cards.index("HAL Empty Winch"):]
        self.assertRegex(card, r'<a class="hal-btn hal-btn--red hal-pcard__cart hal-is-disabled" aria-disabled="true"')
        self.assertNotIn('data-hal-add-to-cart="1" data-product-template-id="%s"' % tracked.id, cards)
        html = self.url_open(untracked.website_url).text
        self.assertNotIn("hal-is-disabled", html)
        self.assertIn('data-hal-add-to-cart="1"', html)
        warehouse = self.website.warehouse_id or self.env["stock.warehouse"].search(
            [("company_id", "=", self.website.company_id.id)], limit=1)
        self.env["stock.quant"].sudo()._update_available_quantity(tracked.product_variant_id, warehouse.lot_stock_id, 3)
        self.assertNotIn("hal-is-disabled", self.url_open(tracked.website_url).text, "back in stock")

    def test_wishlist_heart_removes(self):
        """CR31: a tap on a filled heart removes the accessory from the wishlist (it opened the wishlist page);
        only the visitor's own lines."""
        product = self._product("HAL Wished Bar")
        variant = product.product_variant_id
        Wish = self.env["product.wishlist"].sudo()
        # a guest: lines of the session
        self.make_jsonrpc_request("/shop/wishlist/add", {"product_id": variant.id})
        self.assertIn('class="hal-pcard__fav hal-is-active"', self.url_open("/accessories?availability=all&q=HAL+Wished+Bar").text)
        self.assertTrue(self.make_jsonrpc_request("/hal/wishlist/remove", {"product_id": variant.id}))
        self.assertFalse(Wish.search([("product_id", "=", variant.id)]))
        self.assertNotIn("hal-pcard__fav hal-is-active", self.url_open("/accessories?availability=all&q=HAL+Wished+Bar").text)
        # a customer: own lines only
        other = new_test_user(self.env, "hal_wish_other", groups="base.group_portal")
        theirs = Wish.create({"partner_id": other.partner_id.id, "product_id": variant.id, "website_id": self.website.id,
                              "price": 100})
        new_test_user(self.env, "hal_wish_me", groups="base.group_portal")
        self.authenticate("hal_wish_me", "hal_wish_me")
        self.make_jsonrpc_request("/shop/wishlist/add", {"product_id": variant.id})
        self.assertTrue(self.make_jsonrpc_request("/hal/wishlist/remove", {"product_id": variant.id}))
        self.assertEqual(Wish.search([("product_id", "=", variant.id)]), theirs, "another customer's line stays")

    def test_filters_search_sort_and_pages(self):
        vehicle = self.env["hal.vehicle"].create({"name": "HAL Fit 7SX", "is_published": True})
        a = self._product("HAL Alpha Rack", list_price=50, public_categ_ids=[(6, 0, self.cat_sub.ids)],
                          hal_vehicle_ids=[(6, 0, vehicle.ids)])
        b = self._product("HAL Bravo Seat", list_price=900, public_categ_ids=[(6, 0, self.cat_int.ids)])
        html = self.url_open("/accessories?category_id=%s" % self.cat_ext.id).text
        self.assertIn(a.name, html)
        self.assertNotIn(b.name, html)
        self.assertIn("Exterior Accessories", html.split('class="hal-activefilters"')[1][:600], "category chip")
        html = self.url_open("/accessories?vehicle_id=%s" % vehicle.id).text
        self.assertIn(a.name, html)
        self.assertNotIn(b.name, html)
        html = self.url_open("/accessories?price_min=500&price_max=900").text
        self.assertIn(b.name, html)
        self.assertNotIn(a.name, html)
        html = self.url_open("/accessories?q=bravo").text
        self.assertIn(b.name, html)
        self.assertNotIn(a.name, html)
        self.assertIn("“bravo”", html)
        html = self.url_open("/accessories?sort_by=price_high").text
        self.assertLess(html.index(b.name), html.index(a.name))
        for i in range(13):
            self._product("HAL Paged %02d" % i, website_sequence=i)
        html = self.url_open("/accessories").text
        self.assertIn("/accessories/page/2", html)
        self.assertIn("<b>1–12</b>", html)
        self.assertNotIn("/accessories/page/2", self.url_open("/accessories?show=24").text)

    def test_view_all_resets_the_filters(self):
        """CR34: "View All Accessories" (Shop by Category) opens the shop without filters, like "Reset Filters"."""
        self._product("HAL Any Part", public_categ_ids=[(6, 0, self.cat_ext.ids)])
        html = self.url_open("/accessories?category_id=%s&availability=all&q=HAL" % self.cat_ext.id).text
        self.assertIn('<a href="/accessories#hal-shop" class="hal-link-pill">View All Accessories', html)
        self.assertNotIn('<a href="#hal-shop" class="hal-link-pill">', html)

    def test_country_price_lists(self):
        eur = self.env.ref("base.EUR")
        eur.active = True
        self._product("HAL Priced", list_price=100)
        self.env["product.pricelist"].search([]).write({"selectable": False})
        public = self.website.pricelist_ids[:1] or self.env["product.pricelist"].create({"name": "Tanzania"})
        public.write({"name": "Tanzania", "selectable": True, "website_id": self.website.id})
        kenya = self.env["product.pricelist"].create({
            "name": "Kenya", "currency_id": eur.id, "selectable": True, "website_id": self.website.id})
        html = self.url_open("/accessories").text
        self.assertIn('id="hal-country-select"', html)
        self.assertIn(">Kenya<", html)
        res = self.url_open("/accessories/pricelist/%s?category_id=%s&price_min=5" % (kenya.id, self.cat_ext.id),
                            allow_redirects=False)
        self.assertEqual(res.status_code, 303)
        self.assertNotIn("price_min", res.headers["Location"], "the price range restarts in the new currency")
        self.assertIn("EUR ", self.url_open("/accessories").text)

    # ---------------------------------------------------------------- native shop -> HAL pages
    def test_native_shop_redirects(self):
        product = self._product("HAL Redirected", public_categ_ids=[(6, 0, self.cat_int.ids)])
        res = self.url_open("/shop", allow_redirects=False)
        self.assertEqual(res.status_code, 301)
        self.assertTrue(res.headers["Location"].endswith("/accessories"))
        res = self.url_open("/shop/category/%s" % self.env["ir.http"]._slug(self.cat_int), allow_redirects=False)
        self.assertIn("category_id=%s" % self.cat_int.id, res.headers["Location"])
        res = self.url_open("/shop/%s" % self.env["ir.http"]._slug(product), allow_redirects=False)
        self.assertTrue(res.headers["Location"].endswith(product.website_url))
        self.assertEqual(self.url_open("/shop/cart").status_code, 200)
        res = self.url_open("/accessory-details/%s" % product.id, allow_redirects=False)
        self.assertEqual(res.status_code, 301)
        self.assertTrue(res.headers["Location"].endswith(product.website_url))

    # ---------------------------------------------------------------- detail
    def test_detail_shows_only_what_is_filled(self):
        """CR14: an empty block or tab is hidden, no picture = the HAL grey frame (never the Bullbar sample)."""
        product = self._product("HAL Bare Part", list_price=75)
        html = self.url_open(product.website_url).text
        for text in ("HAL Bare Part", "Not sure this fits your vehicle?", "12-Month <br/>Part Warranty",
                     "%s 75" % self.website.currency_id.name, "hal-card-placeholder.jpg", 'class="hal-vd__nopic"'):
            self.assertIn(text, html)
        for sample in ("Genuine HAL Part", "Powder coated", "Construction", "Winch mount", "Confirmed Fitment",
                       "Bolt-on", "Rated recovery points", "eTngineered", "Ex-works Arusha", "gallery-bullbar-1.jpg",
                       "hal-vd__flag", "hal-vd__thumbs", "data-fancybox", "hal-specchips", "hal-vd__highlights",
                       'data-tab="#hal-ad-desc"', 'data-tab="#hal-ad-specs"', 'data-tab="#hal-ad-fit"', "hal-relgrid"):
            self.assertNotIn(sample, html)
        active = re.findall(r'<a [^>]*hal-tabs__link hal-is-active[^>]*>', html)
        self.assertEqual(len(active), 1)
        self.assertIn('data-tab="#hal-ad-support"', active[0], "the only tab left (page-wide content) is open")
        self.assertIn('data-hal-add-to-cart="1"', html)
        self.assertIn("/request-quotation?product=%s" % product.id, html)
        # its card: the grey frame fills the picture like a photo
        html = self.url_open("/accessories?availability=all&q=HAL+Bare+Part").text
        self.assertRegex(html, r'class="hal-pcard__img hal-pcard__img--photo" href="%s"><img src="[^"]*hal-card-placeholder\.jpg'
                         % re.escape(product.website_url))

    def test_detail_shows_the_product_data(self):
        other = self._product("HAL Paired Light", public_categ_ids=[(6, 0, self.cat_ext.ids)])
        product = self._product(
            "HAL Rich Bar", public_categ_ids=[(6, 0, self.cat_ext.ids)], description_sale="Own summary",
            description_ecommerce="<p>Own description</p>", hal_badge_text="Made in Arusha",
            hal_chip_ids=[(0, 0, {"icon": "factory", "value": "Aluminium", "label": "Anodised"})],
            hal_highlight_ids=[(0, 0, {"value": "3", "label": "Own figure"})],
            hal_spec_title_1="Build", hal_spec_line_ids=[(0, 0, {"column": "1", "label": "Mass", "value": "12 kg"})],
            hal_fitment_ids=[(0, 0, {"text": "Land Cruiser 70"})],
            alternative_product_ids=[(6, 0, other.ids)])
        html = self.url_open(product.website_url).text
        for text in ("Own summary", "Own description", "Made in Arusha", "Aluminium", "Own figure", "Build", "Mass",
                     "12 kg", "Land Cruiser 70", "HAL Paired Light", "Exterior Accessories"):
            self.assertIn(text, html)
        for sample in ("Powder coated", "Winch mount", "Bolt-on", "Rated recovery points", "Pop-up Roof",
                       "eTngineered", "Chassis mounting brackets"):
            self.assertNotIn(sample, html)

    def test_detail_shows_four_key_figures(self):
        """CR27: one row of the design's 4 boxes: the first 4 key figures of the list, in its order."""
        product = self._product("HAL Five Figures", hal_highlight_ids=[
            (0, 0, {"sequence": i, "value": str(i), "label": "Figure %s" % i}) for i in range(1, 6)])
        html = self.url_open(product.website_url).text
        for i in range(1, 5):
            self.assertIn("Figure %s" % i, html)
        self.assertNotIn("Figure 5", html)
        self.assertEqual(len(product.hal_highlights()), 4)

    def _review_token(self, html):
        return re.search(r'<form class="hal-reviews__form"[^>]*>\s*<input type="hidden" name="csrf_token" value="([^"]+)"',
                         html).group(1)

    def _post_review(self, product, token, rating, comment):
        res = self.url_open("%s/review" % product.website_url, allow_redirects=False,
                            data={"csrf_token": token, "rating": rating, "comment": comment})
        self.env.invalidate_all()
        return res

    def test_reviews_tab(self):
        """CR26 / CR30: HAL customer reviews (own model, not Odoo's chatter): signed-in customers give 1 to 5 stars
        and a comment once per accessory; visitors get a sign-in box back to the tab; the stars under the name
        and on the cards show the average of the reviews shown."""
        product = self._product("HAL Reviewed Bar")
        slug = product.website_url.split("/")[-1]
        html = self.url_open(product.website_url).text
        self.assertRegex(html, r'<li data-hal-extra="1"><a href="#" class="hal-tabs__link" data-tab="#hal-ad-reviews">'
                               r'<h6>Reviews</h6></a></li>')
        self.assertIn('data-hal-open-reviews="1"', html)
        self.assertIn("0.0 (0)", html)
        self.assertIn("No reviews yet. Be the first to review this accessory.", html)
        self.assertIn('href="/web/login?redirect=%%2Faccessories%%2F%s%%23reviews"' % slug, html)
        self.assertNotIn("hal-reviews__form", html, "visitors sign in first")
        self.assertNotIn("o_portal_chatter", html)
        active = re.findall(r'<a [^>]*hal-tabs__link hal-is-active[^>]*>', html)
        self.assertNotIn("#hal-ad-reviews", "".join(active), "the Reviews tab is never the one open on load")

        # a signed-in customer writes a 4-star review, shown at once
        new_test_user(self.env, "hal_acc_reviewer", groups="base.group_portal", name="Amina Mushi")
        self.authenticate("hal_acc_reviewer", "hal_acc_reviewer")
        html = self.url_open(product.website_url).text
        self.assertNotIn("hal-reviews__login", html)
        token = self._review_token(html)
        res = self._post_review(product, token, "4", "Fits our LC 79.\nSolid.")
        self.assertEqual(res.status_code, 303)
        self.assertTrue(res.headers["Location"].endswith("%s?review=thanks#reviews" % product.website_url))
        review = self.env["hal.product.review"].search([("product_tmpl_id", "=", product.id)])
        self.assertRecordValues(review, [{"author_name": "Amina M.", "rating": 4, "comment": "Fits our LC 79.\nSolid.",
                                          "is_published": True}])
        self.assertEqual((product.hal_rating_avg, product.hal_rating_count), (4.0, 1))
        html = self.url_open("%s?review=thanks" % product.website_url).text
        for text in ("4.0 (1)", "<h6>Reviews (1)</h6>", "Fits our LC 79.", "Amina M.", "Based on 1 review",
                     "Thank you! Your review is now on this page."):
            self.assertIn(text, html)
        self.assertEqual(len(re.findall(r'<svg width="16" height="16" class="hal-is-off">', html)), 1, "4 of 5 stars on")
        self.assertNotIn("No reviews yet", html)
        self.assertNotIn("hal-reviews__form", html, "one review per accessory")
        res = self._post_review(product, token, "1", "Once more")
        self.assertEqual(res.status_code, 303)
        self.assertEqual(len(product.hal_review_ids), 1, "a second review of the same customer is ignored")

        # hidden by the staff: off the page and out of the stars; visitors cannot read it
        review.is_published = False
        self.assertEqual((product.hal_rating_avg, product.hal_rating_count), (0.0, 0))
        html = self.url_open(product.website_url).text
        self.assertIn("0.0 (0)", html)
        self.assertNotIn("Fits our LC 79.", html)
        self.assertIn("You have reviewed this accessory. Thank you!", html)
        public = self.env.ref("base.public_user")
        self.assertFalse(self.env["hal.product.review"].with_user(public).search([("product_tmpl_id", "=", product.id)]))

        # a wrong review is refused; reviews waiting for a check (Detail Page › Reviews) are not shown
        page = self.website.hal_page("accessory_detail")
        page.ad_reviews_auto_publish = False
        new_test_user(self.env, "hal_acc_reviewer2", groups="base.group_portal", name="Peter Kamau")
        self.authenticate("hal_acc_reviewer2", "hal_acc_reviewer2")
        token = self._review_token(self.url_open(product.website_url).text)
        for rating, comment in (("9", "Too many stars"), ("5", "   "), ("x", "No stars")):
            res = self._post_review(product, token, rating, comment)
            self.assertTrue(res.headers["Location"].endswith("?review=error#reviews"), (rating, comment))
        res = self._post_review(product, token, "5", "Great")
        self.assertTrue(res.headers["Location"].endswith("?review=pending#reviews"))
        self.assertRecordValues(product.hal_review_ids.filtered(lambda r: r.author_name == "Peter K."),
                                [{"rating": 5, "is_published": False}])
        html = self.url_open("%s?review=pending" % product.website_url).text
        self.assertIn("Thank you! Your review will appear here once it has been checked.", html)
        self.assertNotIn(">Great<", html)

        # reviews off for this accessory: no tab, no stars, no new review; its card keeps an empty stars line
        product.hal_review_enabled = False
        html = self.url_open(product.website_url).text
        for text in ("#hal-ad-reviews", "data-hal-open-reviews", "0.0 (0)"):
            self.assertNotIn(text, html)
        self.assertEqual(self._post_review(product, token, "5", "Great").status_code, 404)
        html = self.url_open("/accessories?availability=all&q=HAL+Reviewed+Bar").text
        self.assertIn('class="hal-rating hal-is-hidden" aria-hidden="true"', html)

        # the tab switched off for every accessory: the average stays under the name; reset brings it back
        product.hal_review_enabled = True
        page.show_ad_reviews = False
        html = self.url_open(product.website_url).text
        self.assertNotIn("#hal-ad-reviews", html)
        self.assertIn("0.0 (0)", html)
        page.write({"ad_tab_reviews": "Own Reviews"})
        page.with_context(hal_section="accessory_detail.reviews").action_hal_reset_section()
        self.assertRecordValues(page, [{"show_ad_reviews": True, "ad_reviews_auto_publish": True}])
        self.assertEqual(page.hal_v("ad_tab_reviews"), "Reviews")

    def test_top_rated_sort(self):
        """CR30: "Top rated" = average of the reviews shown, then their number."""
        low, high, none = self._product("HAL Rated Low"), self._product("HAL Rated High"), self._product("HAL Not Rated")
        Review = self.env["hal.product.review"]
        Review.create([{"product_tmpl_id": low.id, "author_name": "A", "rating": 3, "comment": "ok"},
                       {"product_tmpl_id": high.id, "author_name": "B", "rating": 5, "comment": "top"},
                       {"product_tmpl_id": none.id, "author_name": "C", "rating": 5, "comment": "hidden",
                        "is_published": False}])
        html = self.url_open("/accessories?availability=all&q=HAL+Rated&sort_by=top_rated").text
        positions = [html.index(name) for name in ("HAL Rated High", "HAL Rated Low")]
        self.assertLess(positions[0], positions[1])
        html = self.url_open("/accessories?availability=all&q=HAL+Not+Rated").text
        self.assertIn("(0)", html, "a hidden review does not count")

    def test_compare(self):
        """CR33: /accessories/compare shows up to three published accessories of the website side by side (overview,
        key figures, specifications, fitment lists); the Accessories page button and the home cards open it."""
        bar = self._product("HAL Cmp Bar", public_categ_ids=[(6, 0, self.cat_ext.ids)], hal_home_featured=True,
                            hal_highlight_ids=[(0, 0, {"value": "2", "label": "Recovery points"})],
                            hal_spec_title_1="Build",
                            hal_spec_line_ids=[(0, 0, {"column": "1", "label": "Mass", "value": "12 kg"})],
                            hal_fitment_ids=[(0, 0, {"text": "Land Cruiser 79"})])
        rack = self._product("HAL Cmp Rack", hal_spec_title_1="Build", hal_spec_line_ids=[
            (0, 0, {"column": "1", "label": "Mass", "value": "30 kg"}),
            (0, 0, {"column": "1", "label": "Finish", "value": "Satin black"})])
        light = self._product("HAL Cmp Light")
        extra = self._product("HAL Cmp Extra")
        hidden = self._product("HAL Cmp Hidden", is_published=False)

        html = self.url_open("/accessories/compare").text
        self.assertIn("Choose up to three accessories above to see them side by side.", html)
        self.assertIn('<option value="%s">HAL Cmp Bar</option>' % bar.id, html)
        self.assertNotIn("HAL Cmp Hidden", html, "only published accessories")
        self.assertIn("<title>Compare Accessories", html)

        html = self.url_open("/accessories/compare?p=%s&p=%s&p=%s&p=%s&p=%s" % (
            bar.id, hidden.id, rack.id, light.id, extra.id)).text
        for text in ("Exterior Accessories", "Recovery points", "Build", "Mass", "12 kg", "30 kg", "Finish",
                     "Satin black", "Land Cruiser 79", "Confirmed Fitment", "Available"):
            self.assertIn(text, html)
        self.assertEqual(html.count('class="hal-compare__remove"'), 3, "at most three, the hidden one left out")
        self.assertNotIn('<h3><a href="%s">HAL Cmp Extra</a></h3>' % extra.website_url, html)
        self.assertIn('href="/accessories/compare?p=%s&amp;p=%s"' % (rack.id, light.id), html, "Remove of the first")
        self.assertEqual(html.count('class="hal-compare__yes"'), 1, "the fitment item: only the bar")
        self.assertEqual(html.count('data-hal-add-to-cart="1"'), 3)

        self.assertIn('href="/accessories/compare"', self.url_open("/accessories").text)
        self.assertIn("/accessories/compare?p=%s" % bar.id, self.url_open("/").text, "home card Compare")
        self.website.hal_page("accessories").show_acc_compare = False
        self.assertNotIn('href="/accessories/compare"', self.url_open("/accessories").text)

    def test_detail_access(self):
        hidden = self._product("HAL Hidden Part", is_published=False)
        self.assertEqual(self.url_open(hidden.website_url).status_code, 404)
        new_test_user(self.env, "hal_acc_portal", groups="base.group_portal")
        self.authenticate("hal_acc_portal", "hal_acc_portal")
        res = self.url_open(hidden.website_url)
        self.assertEqual(res.status_code, 404)
        self.assertNotIn(hidden.name, res.text)
        new_test_user(self.env, "hal_acc_editor", groups="base.group_user,tk_hal_website.group_hal_website_editor")
        self.authenticate("hal_acc_editor", "hal_acc_editor")
        self.assertEqual(self.url_open(hidden.website_url).status_code, 200)

    def test_visitors_only_read_published_accessory_content(self):
        hidden = self._product("HAL Secret Part", is_published=False,
                               hal_chip_ids=[(0, 0, {"icon": "check", "value": "x"})],
                               hal_spec_line_ids=[(0, 0, {"label": "Secret", "value": "x"})])
        public = self.env.ref("base.public_user")
        self.assertFalse(self.env["hal.product.chip"].with_user(public).search([("product_tmpl_id", "=", hidden.id)]))
        self.assertFalse(self.env["hal.spec.line"].with_user(public).search([("product_tmpl_id", "=", hidden.id)]))
        shown = self._product("HAL Shown Part", hal_spec_line_ids=[(0, 0, {"label": "Open", "value": "y"})])
        self.assertTrue(self.env["hal.spec.line"].with_user(public).search([("product_tmpl_id", "=", shown.id)]))

    def test_spec_template_and_backend(self):
        product = self._product("HAL Templated Part",
                                hal_spec_template_id=self.env.ref("tk_hal_website.spec_template_bullbar").id)
        product.action_hal_apply_spec_template()
        self.assertEqual(len(product.hal_spec_line_ids), len(D.ACCESSORY_SAMPLE_SPECS))
        self.assertEqual(product.hal_spec_title_3, "Supply")
        arch = self.Product.get_views([(self.env.ref("product.product_template_form_view").id, "form")])
        self.assertNotIn('placeholder="Genuine HAL Part"', arch["views"]["form"]["arch"], "CR14: no sample shown")
        action = self.env["hal.page"]._hal_open("accessories", "tk_hal_website.view_hal_page_form_accessories_shop")
        self.assertTrue(action["name"].startswith("Accessories · Shop & Filters"), action["name"])
