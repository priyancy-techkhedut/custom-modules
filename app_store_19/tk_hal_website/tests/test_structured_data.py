import base64
import io
import json
import re

from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import float_repr

LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
SWITCHES = ("ld_organization", "ld_local_business", "ld_breadcrumbs", "ld_products", "ld_vehicles")


def _png():
    out = io.BytesIO()
    Image.new("RGB", (8, 8), (233, 40, 43)).save(out, "PNG")
    return base64.b64encode(out.getvalue())


@tagged("post_install", "-at_install")
class TestHalStructuredData(HttpCase):
    """D4: JSON-LD for Google in the <head> of the pages (Organization, offices, breadcrumbs, accessories,
    vehicles), each switched on / off in Site Settings › Google (Structured Data)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.env["hal.page"]._hal_ensure_pages(cls.website)
        cls.site = cls.website.hal_page("global")
        cls.base = cls.website.get_base_url()
        # prices as listed (no price list rule, no tax), like the accessories tests
        cls.env["product.pricelist.item"].search([]).unlink()
        cls.Product = cls.env["product.template"]
        cls.Vehicle = cls.env["hal.vehicle"]
        cls.other = cls.env["website"].create({"name": "HAL Kenya (structured data test)"})
        # the offices of this test: one in Arusha (head office), one in Nairobi
        cls.env["hal.office"].search([]).write({"active": False})
        cls.office = cls.env["hal.office"].create({
            "name": "Tanzania", "website_id": cls.website.id, "is_head_office": True, "sequence": 1,
            "city_label": "Arusha, Tanzania", "email": "auto@hal.example",
            "address": "HQ, 44 Hanspaul Road,\nNjiro Industrial Area\nArusha, Tanzania",
            "latitude": -3.4044619, "longitude": 36.7126719,
            "phone_ids": [(0, 0, {"number": "+255 756 888 864", "sequence": 1}),
                          (0, 0, {"number": "+255 682 247 020", "sequence": 2})],
            "hours_ids": [(0, 0, {"days": "Monday – Friday", "hour_from": 8, "hour_to": 17, "sequence": 1}),
                          (0, 0, {"days": "Jumamosi", "weekday_from": "5", "hour_from": 8, "hour_to": 13,
                                  "sequence": 2}),
                          (0, 0, {"days": "Public holidays", "hour_from": 9, "hour_to": 12, "sequence": 3})],
        })
        cls.office_ke = cls.env["hal.office"].create({
            "name": "Kenya", "website_id": cls.website.id, "sequence": 2, "city_label": "Nairobi, Kenya",
            "address": "Xylon Complex, ICD Road\nNairobi", "phone_ids": [(0, 0, {"number": "+254 713 419 835"})],
            "hours_ids": [(0, 0, {"days": "Every day", "hour_from": 0, "hour_to": 24})],
        })
        cls.env["hal.office"].create({"name": "HAL Other Site Office", "website_id": cls.other.id,
                                      "email": "other@hal.example"})
        cls.env["hal.office"].create({"name": "HAL Closed Office", "website_id": cls.website.id, "active": False,
                                      "email": "closed@hal.example"})

    # ---------------------------------------------------------------- helpers
    def _blocks(self, path, status=200):
        res = self.url_open(path)
        self.assertEqual(res.status_code, status, path)
        return [json.loads(raw) for raw in LD_RE.findall(res.text)]

    @staticmethod
    def _of(blocks, ld_type):
        return [block for block in blocks if block.get("@type") == ld_type]

    def _one(self, blocks, ld_type):
        found = self._of(blocks, ld_type)
        self.assertEqual(len(found), 1, "one %s block" % ld_type)
        return found[0]

    def _crumbs(self, path):
        trail = self._of(self._blocks(path), "BreadcrumbList")
        return [(item["name"], item["item"]) for item in trail[0]["itemListElement"]] if trail else []

    def _product(self, name, **vals):
        return self.Product.create({"name": name, "sale_ok": True, "is_published": True, "list_price": 100,
                                    "taxes_id": [(5, 0, 0)], **vals})

    # ---------------------------------------------------------------- Organization
    def test_organization_on_every_page(self):
        self.website.write({"social_facebook": "https://www.facebook.com/hal.example", "social_instagram": False,
                            "social_twitter": "", "social_youtube": "https://www.youtube.com/@hal.example"})
        self.site.write({"site_company_name": "Hanspaul Automechs Ltd", "site_brand_short": "HAL"})
        for path in ("/", "/about-us", "/accessories", "/vehicles", "/financing", "/shop/cart", "/web/login",
                     "/shop/wishlist"):
            org = self._one(self._blocks(path), "Organization")
            self.assertEqual(org["@context"], "https://schema.org")
            self.assertEqual((org["name"], org["alternateName"], org["url"]),
                             ("Hanspaul Automechs Ltd", "HAL", self.base + "/"), path)
        self.assertEqual(org["@id"], self.base + "/#organization")
        self.assertEqual(org["sameAs"],
                         ["https://www.facebook.com/hal.example", "https://www.youtube.com/@hal.example"],
                         "only the social links that are set")
        self.assertEqual(org["contactPoint"], [{"@type": "ContactPoint", "contactType": "customer service",
                                                "telephone": "+255 756 888 864", "email": "auto@hal.example"}],
                         "the head office's first phone and email")
        # the header logo, absolute, served as the uploaded PNG (not WebP only)
        self.assertTrue(self.site.site_logo)
        self.assertTrue(org["logo"].startswith(self.base + "/web/image/hal.page/%s/site_logo" % self.site.id))
        res = self.url_open(org["logo"][len(self.base):], headers={"Accept": "image/png"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Content-Type"], "image/png")
        self.site.site_logo = False
        org = self._one(self._blocks("/"), "Organization")
        self.assertEqual(org["logo"], self.base + "/tk_hal_website/static/src/images/hal/logo-hal.png")
        self.assertEqual(self.url_open(org["logo"][len(self.base):]).status_code, 200)

    def test_odoo_company_markup_replaced(self):
        """The eCommerce app's own Organization (Odoo company name and logo) is not added next to HAL's."""
        html = self.url_open("/").text
        self.assertEqual(html.count('"@type":"Organization"'), 1)
        self.assertNotIn("/logo.png?company=", html)

    # ---------------------------------------------------------------- LocalBusiness
    def test_offices_on_home_and_contact(self):
        for path in ("/", "/contact-us"):
            offices = self._of(self._blocks(path), self.site.ld_business_type)
            self.assertEqual([o["name"] for o in offices], ["Hanspaul Automechs Ltd — Arusha, Tanzania",
                                                            "Hanspaul Automechs Ltd — Nairobi, Kenya"], path)
        arusha, nairobi = offices
        self.assertEqual(arusha["address"], {"@type": "PostalAddress",
                                             "streetAddress": "HQ, 44 Hanspaul Road, Njiro Industrial Area",
                                             "addressLocality": "Arusha", "addressCountry": "TZ"})
        self.assertEqual(arusha["telephone"], ["+255 756 888 864", "+255 682 247 020"])
        self.assertEqual(arusha["email"], "auto@hal.example")
        self.assertEqual(arusha["geo"], {"@type": "GeoCoordinates", "latitude": -3.4044619, "longitude": 36.7126719})
        self.assertEqual(arusha["url"], self.base + "/contact-us")
        self.assertEqual(arusha["parentOrganization"], {"@id": self.base + "/#organization"})
        self.assertTrue(arusha["image"].startswith(self.base))
        self.assertNotIn("priceRange", arusha)
        # opening hours: Monday – Friday 08:00 – 17:00 from the day names, Saturday from the day fields, a line with
        # unknown days is left out
        self.assertEqual(arusha["openingHoursSpecification"], [
            {"@type": "OpeningHoursSpecification", "dayOfWeek": WEEK, "opens": "08:00", "closes": "17:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Saturday"], "opens": "08:00", "closes": "13:00"},
        ])
        # the country named by the office when its address does not; one phone = one text; open all day
        self.assertEqual(nairobi["address"], {"@type": "PostalAddress", "addressCountry": "KE",
                                              "streetAddress": "Xylon Complex, ICD Road, Nairobi"})
        self.assertEqual(nairobi["telephone"], "+254 713 419 835")
        self.assertNotIn("geo", nairobi)
        self.assertNotIn("openingHoursSpecification", nairobi, "'Every day' names no weekday")
        self.office_ke.hours_ids.weekday_from = "0"
        self.office_ke.hours_ids.weekday_to = "6"
        nairobi = self._of(self._blocks("/contact-us"), self.site.ld_business_type)[1]
        self.assertEqual(nairobi["openingHoursSpecification"], [{
            "@type": "OpeningHoursSpecification", "dayOfWeek": WEEK + ["Saturday", "Sunday"], "opens": "00:00",
            "closes": "23:59"}])
        # only this website's active offices; not on the other pages
        html = self.url_open("/contact-us").text
        self.assertNotIn("other@hal.example", html)
        self.assertNotIn("closed@hal.example", html)
        for path in ("/about-us", "/vehicles", "/financing"):
            self.assertFalse([b for b in self._blocks(path) if "address" in b], path)

    def test_business_type_and_price_range(self):
        before = self.site.ld_business_type
        self.site.write({"ld_business_type": "AutoRepair", "ld_price_range": "USD 500 – 150,000"})
        blocks = self._blocks("/contact-us")
        self.assertFalse(self._of(blocks, before))
        offices = self._of(blocks, "AutoRepair")
        self.assertEqual(len(offices), 2)
        self.assertEqual(offices[0]["priceRange"], "USD 500 – 150,000")
        with self.assertRaises(ValidationError):
            self.site.ld_price_range = "x" * 101

    # ---------------------------------------------------------------- BreadcrumbList
    def test_breadcrumbs_follow_the_page_banners(self):
        def trail(*crumbs):
            return [(name, self.base + path) for name, path in (("Home", "/"),) + crumbs]
        vehicles, accessories = ("Vehicles", "/vehicles"), ("Accessories", "/accessories")
        about = ("About Us", "/about-us")
        expected = {
            "/about-us": trail(about),
            "/vehicles": trail(vehicles),
            "/vehicles/compare": trail(vehicles, ("Compare", "/vehicles/compare")),
            "/accessories": trail(accessories),
            "/accessories/compare": trail(accessories, ("Compare", "/accessories/compare")),
            "/financing": trail(("Financing", "/financing")),
            "/after-sales-support": trail(about, ("After-Sales Support", "/after-sales-support")),
            "/request-quotation": trail(("Request Quotation", "/request-quotation")),
            "/contact-us": trail(("Contact", "/contact-us")),
        }
        for path, crumbs in expected.items():
            self.assertEqual(self._crumbs(path), crumbs, path)
        positions = [item["position"] for item in self._of(self._blocks("/vehicles/compare"),
                                                            "BreadcrumbList")[0]["itemListElement"]]
        self.assertEqual(positions, [1, 2, 3])
        self.assertEqual(self._crumbs("/"), [], "no breadcrumb on the home page")
        vehicle = self.Vehicle.create({"name": "HAL Crumb 7SX", "is_published": True})
        self.assertEqual(self._crumbs(vehicle.website_url), trail(vehicles, ("HAL Crumb 7SX", vehicle.website_url)))
        product = self._product("HAL Crumb Bar")
        self.assertEqual(self._crumbs(product.website_url), trail(accessories, ("HAL Crumb Bar", product.website_url)))
        # D1 legal pages: once shown, with their own title
        privacy = self.website.hal_page("privacy")
        privacy.write({"show_legal_page": True, "legal_title": "Data Protection"})
        self.assertEqual(self._crumbs("/privacy-policy"), trail(("Data Protection", "/privacy-policy")))

    # ---------------------------------------------------------------- Product
    def test_accessory_product(self):
        product = self._product("HAL Bull Bar", list_price=1250, default_code="HAL-BB-01", image_1920=_png(),
                                description_sale="  Steel bull bar\n  for the Land Cruiser 79.  ",
                                product_template_image_ids=[(0, 0, {"name": "Side", "image_1920": _png()})])
        product_ld = self._one(self._blocks(product.website_url), "Product")
        url = self.base + product.website_url
        currency = self.website.currency_id
        self.assertEqual(product_ld["name"], "HAL Bull Bar")
        self.assertEqual(product_ld["url"], url)
        self.assertEqual(product_ld["sku"], "HAL-BB-01")
        self.assertEqual(product_ld["description"], "Steel bull bar for the Land Cruiser 79.")
        self.assertEqual(product_ld["brand"], {"@type": "Brand", "name": "HAL"})
        self.assertEqual(product_ld["offers"], {"@type": "Offer", "url": url, "priceCurrency": currency.name,
                                                "price": float_repr(1250, currency.decimal_places),
                                                "availability": "https://schema.org/InStock"})
        self.assertEqual(len(product_ld["image"]), 2)
        self.assertTrue(product_ld["image"][0].startswith(self.base + "/web/image/product.template/%s/image_1920"
                                                          % product.id))
        res = self.url_open(product_ld["image"][0][len(self.base):], headers={"Accept": "image/png"})
        self.assertEqual(res.headers["Content-Type"], "image/png")
        self.assertNotIn("aggregateRating", product_ld, "no review yet")
        # brand from the settings; no description, no reference, no picture: left out
        self.site.ld_brand = "Hanspaul"
        bare = self._one(self._blocks(self._product("HAL Bare Mat").website_url), "Product")
        self.assertEqual(bare["brand"]["name"], "Hanspaul")
        for key in ("sku", "description", "image", "aggregateRating"):
            self.assertNotIn(key, bare)

    def test_accessory_stock_and_reviews(self):
        product = self._product("HAL Stored Winch", type="consu", is_storable=True,
                                description_ecommerce="<p>Electric <b>winch</b></p>")
        product_ld = self._one(self._blocks(product.website_url), "Product")
        self.assertEqual(product_ld["offers"]["availability"], "https://schema.org/OutOfStock")
        self.assertEqual(product_ld["description"], "Electric winch", "plain text of the description tab")
        Review = self.env["hal.product.review"]
        Review.create([
            {"product_tmpl_id": product.id, "author_name": "Amina M.", "rating": 5, "comment": "Strong winch.",
             "date": "2026-10-01 10:00:00"},
            {"product_tmpl_id": product.id, "author_name": "Juma K.", "rating": 4, "comment": "Good value.",
             "date": "2026-10-02 10:00:00"},
            {"product_tmpl_id": product.id, "author_name": "Hidden H.", "rating": 1, "comment": "Hidden review.",
             "is_published": False},
        ])
        html = self.url_open(product.website_url).text
        product_ld = self._one([json.loads(raw) for raw in LD_RE.findall(html)], "Product")
        self.assertEqual(product_ld["aggregateRating"], {"@type": "AggregateRating", "ratingValue": 4.5,
                                                         "reviewCount": 2, "bestRating": 5, "worstRating": 1})
        self.assertEqual([(r["author"]["name"], r["reviewRating"]["ratingValue"], r["reviewBody"], r["datePublished"])
                          for r in product_ld["review"]],
                         [("Juma K.", 4, "Good value.", "2026-10-02"), ("Amina M.", 5, "Strong winch.", "2026-10-01")])
        self.assertNotIn("Hidden review.", html)
        # the Reviews tab off for every accessory: the stars stay, the reviews go
        self.website.hal_page("accessory_detail").show_ad_reviews = False
        product_ld = self._one(self._blocks(product.website_url), "Product")
        self.assertIn("aggregateRating", product_ld)
        self.assertNotIn("review", product_ld)
        product.hal_review_enabled = False
        self.assertNotIn("aggregateRating", self._one(self._blocks(product.website_url), "Product"))

    def test_texts_cannot_leave_the_json(self):
        name = 'HAL Bar </script><script>alert(1)</script> <!-- "x" & y'
        product = self._product(name, description_sale="<img src=x onerror=alert(2)>")
        html = self.url_open(product.website_url).text
        self.assertNotIn("<script>alert(1)", html)
        self.assertNotIn("<img src=x", html.split("</head>")[0])
        # "<" and ">" as JSON escapes (backslash u003c / u003e): the text cannot close the <script> element
        self.assertIn("{0}u003c/script{0}u003e{0}u003cscript{0}u003ealert(1)".format(chr(92)), html)
        self.assertIn("{0}u003c!--".format(chr(92)), html)
        product_ld = self._one([json.loads(raw) for raw in LD_RE.findall(html)], "Product")
        self.assertEqual(product_ld["name"], name, "the visitor's text is intact once read as JSON")
        self.assertEqual(product_ld["description"], "<img src=x onerror=alert(2)>")
        crumbs = self._of([json.loads(raw) for raw in LD_RE.findall(html)], "BreadcrumbList")[0]
        self.assertEqual(crumbs["itemListElement"][-1]["name"], name)

    def test_only_visible_records(self):
        hidden = self._product("HAL Secret Part", is_published=False)
        new_test_user(self.env, "hal_ld_editor", groups="base.group_user,tk_hal_website.group_hal_website_editor")
        self.authenticate("hal_ld_editor", "hal_ld_editor")
        res = self.url_open(hidden.website_url)
        self.assertEqual(res.status_code, 200, "editors preview an unpublished accessory")
        blocks = [json.loads(raw) for raw in LD_RE.findall(res.text)]
        self.assertFalse(self._of(blocks, "Product"))
        self.assertNotIn("HAL Secret Part", json.dumps(blocks))
        draft = self.Vehicle.create({"name": "HAL Draft 9SX", "is_published": False})
        res = self.url_open(draft.website_url)
        self.assertEqual(res.status_code, 200)
        self.assertNotIn("HAL Draft 9SX", json.dumps([json.loads(raw) for raw in LD_RE.findall(res.text)]))
        # records of the other country's website are never described on this one
        product_ke = self._product("HAL KE Part", website_id=self.other.id)
        vehicle_ke = self.Vehicle.create({"name": "HAL KE 7SX", "is_published": True, "website_id": self.other.id})
        self.assertEqual(self.website._hal_ld_page(product_ke), (None, None))
        self.assertEqual(self.website._hal_ld_page(vehicle_ke), (None, None))
        self.assertEqual(self.website._hal_ld_page(self._product("HAL TZ Part"))[0], "accessory_detail")

    # ---------------------------------------------------------------- Car (vehicles)
    def test_vehicle(self):
        chassis = self.env["hal.vehicle.chassis"].create({"name": "Toyota Land Cruiser 79", "make": "Toyota"})
        seats = self.env["hal.vehicle.seats"].create({"name": "7 Seater"})
        vehicle = self.Vehicle.create({
            "name": "HAL LD 7SX", "is_published": True, "chassis_ids": [(6, 0, chassis.ids)], "seat_id": seats.id,
            "description": "Pop-up roof safari conversion.", "show_price": False, "price": 85000,
            "gallery_image_ids": [(0, 0, {"image": _png(), "title": "Front"})],
        })
        url = self.base + vehicle.website_url
        car = self._one(self._blocks(vehicle.website_url), "Car")
        self.assertEqual((car["name"], car["url"], car["description"]),
                         ("HAL LD 7SX", url, "Pop-up roof safari conversion."))
        self.assertEqual(car["brand"], {"@type": "Brand", "name": "Toyota"})
        self.assertEqual(car["model"], "Land Cruiser 79")
        self.assertEqual(car["seatingCapacity"], 7, "from the seating filter when Seats is empty")
        self.assertEqual(len(car["image"]), 1)
        self.assertTrue(car["image"][0].startswith(self.base + "/web/image/hal.vehicle.image/"))
        self.assertNotIn("offers", car, "the page shows no price")
        vehicle.write({"show_price": True, "seats": 6})
        car = self._one(self._blocks(vehicle.website_url), "Car")
        currency = vehicle.currency_id
        self.assertEqual(car["offers"], {"@type": "Offer", "url": url, "priceCurrency": currency.name,
                                         "price": float_repr(85000, currency.decimal_places)})
        self.assertEqual(car["seatingCapacity"], 6)
        vehicle.price = 0          # "On request"
        self.assertNotIn("offers", self._one(self._blocks(vehicle.website_url), "Car"))
        # no make: no brand, the chassis name is the model
        chassis.make = False
        car = self._one(self._blocks(vehicle.website_url), "Car")
        self.assertNotIn("brand", car)
        self.assertEqual(car["model"], "Toyota Land Cruiser 79")

    # ---------------------------------------------------------------- switches, settings, Odoo pages
    def test_switches_off(self):
        vehicle = self.Vehicle.create({"name": "HAL Off 5SX", "is_published": True})
        product = self._product("HAL Off Bar")
        paths = ("/", "/contact-us", "/about-us", vehicle.website_url, product.website_url)
        self.site.write(dict.fromkeys(SWITCHES, False))
        for path in paths:
            self.assertEqual(self._blocks(path), [], path)
        self.site.ld_products = True
        self.assertEqual([b["@type"] for b in self._blocks(product.website_url)], ["Product"])
        self.assertEqual(self._blocks(vehicle.website_url), [])
        self.site.write({"ld_products": False, "ld_breadcrumbs": True})
        self.assertEqual([b["@type"] for b in self._blocks(vehicle.website_url)], ["BreadcrumbList"])
        self.site.write({"ld_breadcrumbs": False, "ld_local_business": True})
        self.assertEqual([b["@type"] for b in self._blocks("/contact-us")], [self.site.ld_business_type] * 2)
        self.assertNotIn("parentOrganization", self._blocks("/contact-us")[0], "no Organization to point to")

    def test_settings_defaults_and_reset(self):
        site = self.other.hal_page("global")
        self.assertTrue(all(site[fname] for fname in SWITCHES), "every description is on for a new website")
        self.assertEqual((site.ld_business_type, site.ld_brand, site.ld_price_range), ("AutomotiveBusiness", "HAL", False))
        site.write({**dict.fromkeys(SWITCHES, False), "ld_business_type": "Store", "ld_brand": "Own",
                    "ld_price_range": "$$"})
        site.with_context(hal_section="global.google").action_hal_reset_section()
        self.assertTrue(all(site[fname] for fname in SWITCHES))
        self.assertEqual((site.ld_business_type, site.ld_brand, site.ld_price_range), ("AutomotiveBusiness", "HAL", False))
        arch = self.env["hal.page"].get_views([(self.env.ref("tk_hal_website.view_hal_page_form_global").id, "form")])
        form = arch["views"]["form"]["arch"]
        for fname in SWITCHES + ("ld_business_type", "ld_price_range", "ld_brand"):
            self.assertIn('name="%s"' % fname, form)
        self.assertIn('string="Business Type"', form, "the section prefix is cut in the form")
        self.assertIn("Rich Results Test", form)

    def test_odoo_pages_keep_working(self):
        """Odoo's own pages get the Organization only, and still open."""
        for path, status in (("/shop/cart", 200), ("/web/login", 200), ("/web/signup", 200),
                             ("/hal-no-such-page", 404)):
            blocks = self._blocks(path, status)
            self.assertEqual([b["@type"] for b in blocks], ["Organization"], path)

    def test_land_cruiser_chassis_get_their_make(self):
        """On update, Land Cruiser chassis left without a make get Toyota; a make typed in the backend stays."""
        Chassis = self.env["hal.vehicle.chassis"]
        lc = Chassis.create({"name": "Toyota Land Cruiser 70"})
        short = Chassis.create({"name": "LC 300"})
        own = Chassis.create({"name": "Land Cruiser 79 Pick-up", "make": "Toyota Motor"})
        other = Chassis.create({"name": "Unimog U4000"})
        Chassis._hal_fill_default_make()
        self.assertEqual((lc.make, short.make, own.make, other.make), ("Toyota", "Toyota", "Toyota Motor", False))
