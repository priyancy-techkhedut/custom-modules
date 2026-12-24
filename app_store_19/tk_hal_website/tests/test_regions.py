from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestHalRegions(HttpCase):
    """CR7: one website per country (Tanzania by default, Kenya), each with its own content and catalogue."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.Website = env["website"]
        cls.Website.search([]).write({"hal_country_id": False})
        cls.tz_site = cls.Website.get_current_website()
        cls.tz_site.write({"hal_country_id": env.ref("base.tz").id, "sequence": 1})
        kes = env.ref("base.KES")
        kes.active = True
        cls.ke_company = env["res.company"].create({"name": "HAL Kenya (test)", "currency_id": kes.id,
                                                    "country_id": env.ref("base.ke").id})
        env.user.company_ids |= cls.ke_company
        cls.ke_site = cls.Website.create({"name": "HAL Kenya (test)", "company_id": cls.ke_company.id,
                                          "hal_country_id": env.ref("base.ke").id, "sequence": 50})
        Vehicle = env["hal.vehicle"].sudo()
        cls.v_tz = Vehicle.create({"name": "HAL TZ Only", "is_published": True, "website_id": cls.tz_site.id})
        cls.v_ke = Vehicle.create({"name": "HAL KE Only", "is_published": True, "website_id": cls.ke_site.id})
        cls.v_all = Vehicle.create({"name": "HAL Both Countries", "is_published": True, "website_id": False})

    def test_default_whatsapp_number_per_country(self):
        self.assertEqual(self.ke_site.hal_page("global").site_wa_number, "+254 713 419 835")
        Page = self.env["hal.page"]
        self.assertEqual(Page._hal_default_whatsapp_number(self.tz_site), "+255 754 888 111")

    # ---------------------------------------------------------------- switcher
    def test_switcher_lists_the_countries(self):
        html = self.url_open("/about-us").text
        self.assertIn("hal-header__tool--region", html)
        self.assertIn("/base/static/img/country_flags/tz.png", html)
        self.assertIn('href="/hal/region/%s?path=/about-us"' % self.ke_site.id, html)
        self.assertIn('title="Tanzania (TZ)"', html, "Tanzania is the default (first) country")

    def test_no_switcher_with_a_single_country(self):
        self.ke_site.hal_country_id = False
        html = self.url_open("/about-us").text
        self.assertNotIn("hal-header__tool--region", html)
        self.assertNotIn("/hal/region/", html)

    def test_switching_country(self):
        res = self.url_open("/hal/region/%s?path=/vehicles" % self.ke_site.id)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.url.endswith("/vehicles"))
        self.assertIn('data-website-id="%s"' % self.ke_site.id, res.text)
        self.assertIn("HAL KE Only", res.text)
        self.assertIn("HAL Both Countries", res.text)
        self.assertNotIn("HAL TZ Only", res.text)
        self.assertIn('data-website-id="%s"' % self.ke_site.id, self.url_open("/about-us").text,
                      "the choice is kept for the visitor")
        res = self.url_open("/hal/region/%s?path=/" % self.tz_site.id)
        self.assertIn('data-website-id="%s"' % self.tz_site.id, res.text)

    def test_switch_route_is_safe(self):
        res = self.url_open("/hal/region/%s?path=//evil.example.com/x" % self.ke_site.id, allow_redirects=False)
        self.assertTrue(res.headers["Location"].endswith("/"), "only known page paths are kept")
        self.assertNotIn("evil", res.headers["Location"])
        no_region = self.Website.create({"name": "HAL No Region"})
        self.assertEqual(self.url_open("/hal/region/%s" % no_region.id).status_code, 404)
        self.ke_site.domain = "https://www.hal-kenya.example.com"
        res = self.url_open("/hal/region/%s?path=/financing" % self.ke_site.id, allow_redirects=False)
        self.assertEqual(res.headers["Location"], "https://www.hal-kenya.example.com/financing",
                         "a country with its own address is opened there")

    # ---------------------------------------------------------------- catalogue per country
    def test_vehicles_are_separate_per_country(self):
        html = self.url_open("/vehicles").text
        self.assertIn("HAL TZ Only", html)
        self.assertIn("HAL Both Countries", html)
        self.assertNotIn("HAL KE Only", html)
        self.assertEqual(self.url_open(self.v_ke.website_url).status_code, 404, "another country's vehicle")
        self.assertEqual(self.url_open(self.v_tz.website_url).status_code, 200)
        html = self.url_open("/vehicles/compare?v=%s&v=%s" % (self.v_ke.id, self.v_tz.id)).text
        self.assertNotIn("HAL KE Only</a>", html)
        self.assertNotIn("HAL KE Only", self.url_open("/request-quotation?vehicle=%s" % self.v_ke.id).text)

    def test_shop_country_filter_switches_country(self):
        html = self.url_open("/accessories").text
        self.assertIn('value="/hal/region/%s?path=/accessories"' % self.ke_site.id, html)

    # ---------------------------------------------------------------- backend
    def test_backend_edits_the_selected_company_website(self):
        Page = self.env["hal.page"]
        action = Page.with_company(self.ke_company)._hal_open("home")
        self.assertEqual(Page.browse(action["res_id"]).website_id, self.ke_site)
        self.assertTrue(action["name"].endswith("(Kenya)"))
        action = Page.with_company(self.tz_site.company_id)._hal_open("home")
        self.assertEqual(Page.browse(action["res_id"]).website_id, self.tz_site)

    def test_new_records_belong_to_the_selected_company_website(self):
        vehicle = self.env["hal.vehicle"].with_company(self.ke_company).create({"name": "HAL New KE"})
        self.assertEqual(vehicle.website_id, self.ke_site)
        self.assertEqual(vehicle.company_id, self.ke_company)
        product = self.env["product.template"].with_company(self.ke_company).with_context(hal_accessory=True).create(
            {"name": "HAL New KE Part"})
        self.assertEqual(product.website_id, self.ke_site)
        self.ke_site.hal_country_id = False                       # a single country: shared by default
        self.assertFalse(self.env["hal.vehicle"].create({"name": "HAL New Shared"}).website_id)

    def test_staff_lists_follow_the_selected_companies(self):
        clerk = new_test_user(self.env, login="hal_tz_clerk", groups="base.group_user,tk_hal_website.group_hal_website_editor",
                              company_id=self.tz_site.company_id.id,
                              company_ids=[(6, 0, self.tz_site.company_id.ids)])
        names = self.env["hal.vehicle"].with_user(clerk).search([]).mapped("name")
        self.assertIn("HAL TZ Only", names)
        self.assertIn("HAL Both Countries", names)
        self.assertNotIn("HAL KE Only", names)

    def test_staff_see_the_products_of_their_companies_websites(self):
        """CR23: record rule on the website: staff see the products of the websites of their selected companies,
        and the products shared by every website; Odoo's company_id stays empty."""
        Product = self.env["product.template"]
        tz = Product.create({"name": "HAL TZ Rack", "sale_ok": True, "website_id": self.tz_site.id})
        ke = Product.create({"name": "HAL KE Rack", "sale_ok": True, "website_id": self.ke_site.id})
        shared = Product.create({"name": "HAL Shared Rack", "sale_ok": True, "website_id": False})
        self.assertFalse(ke.company_id, "Odoo's own company field is not used")
        tz_company = self.tz_site.company_id
        clerk = new_test_user(self.env, login="hal_rack_clerk", groups="base.group_user,tk_hal_website.group_hal_website_editor",
                              company_id=tz_company.id, company_ids=[(6, 0, (tz_company | self.ke_company).ids)])
        mine = (tz | ke | shared).ids

        def seen(companies):
            return Product.with_user(clerk).with_context(allowed_company_ids=companies.ids).search([("id", "in", mine)])
        self.assertEqual(seen(tz_company), tz | shared)
        self.assertEqual(seen(self.ke_company), ke | shared)
        self.assertEqual(seen(tz_company | self.ke_company), tz | ke | shared)
        ke.website_id = self.tz_site
        self.assertIn(ke, seen(tz_company), "follows the website")
        self.assertEqual(Product.with_user(clerk).with_context(allowed_company_ids=tz_company.ids).sudo().search(
            [("id", "in", mine)]), tz | ke | shared, "the system (sudo) sees every product")

    # ---------------------------------------------------------------- copy a country's content
    def test_copy_country_content(self):
        Page = self.env["hal.page"]
        tz_home = Page.search([("website_id", "=", self.tz_site.id), ("key", "=", "home")])
        tz_home.write({"home_trust_title": "Tanzania trust title"})
        tz_about = Page.search([("website_id", "=", self.tz_site.id), ("key", "=", "about")])
        self.env["hal.section.item"].create({"page_id": tz_about.id, "section": "stats", "value": "77",
                                             "title": "Own figure"})
        sibling = self.env["hal.vehicle"].create({"name": "HAL TZ Sibling", "is_published": True,
                                                  "website_id": self.tz_site.id})
        part = self.env["product.template"].create({"name": "HAL TZ Part", "sale_ok": True, "is_published": True,
                                                    "website_id": self.tz_site.id})
        self.v_tz.write({
            "similar_vehicle_ids": [(6, 0, sibling.ids)], "option_product_ids": [(6, 0, part.ids)],
            "highlight_ids": [(0, 0, {"value": "7", "label": "Seats"})],
            "spec_line_ids": [(0, 0, {"column": "1", "label": "Drive", "value": "4x4"})]})
        part.hal_chip_ids = [(0, 0, {"icon": "check", "value": "Steel", "label": "Coated"})]

        wizard = self.env["hal.region.copy"].create({"source_website_id": self.tz_site.id,
                                                     "target_website_id": self.ke_site.id})
        wizard.action_copy()

        ke_home = Page.search([("website_id", "=", self.ke_site.id), ("key", "=", "home")])
        self.assertEqual(ke_home.home_trust_title, "Tanzania trust title")
        ke_about = Page.search([("website_id", "=", self.ke_site.id), ("key", "=", "about")])
        self.assertIn("Own figure", ke_about.item_ids.mapped("title"))
        Vehicle = self.env["hal.vehicle"].with_context(active_test=False)
        copy = Vehicle.search([("website_id", "=", self.ke_site.id), ("name", "=", "HAL TZ Only")])
        self.assertEqual(len(copy), 1)
        self.assertEqual(copy.highlight_ids.mapped("label"), ["Seats"])
        self.assertEqual(copy.spec_line_ids.mapped("value"), ["4x4"])
        self.assertEqual(copy.similar_vehicle_ids.website_id, self.ke_site, "links point to the copies")
        self.assertEqual(copy.option_product_ids.website_id, self.ke_site)
        self.assertEqual(copy.option_product_ids.hal_chip_ids.mapped("value"), ["Steel"])
        self.assertEqual(copy.currency_id, self.ke_company.currency_id)
        self.assertEqual(self.v_all.website_id, self.tz_site, "a shared vehicle became Tanzania's own")
        offices = self.env["hal.office"].search([("website_id", "=", self.ke_site.id)])
        self.assertTrue(offices and offices.phone_ids)
        self.assertEqual(self.ke_site.hal_page("global").site_wa_number, "+254 713 419 835",
                         "each country keeps its own WhatsApp number")
        pricelist = self.env["product.pricelist"].search([("website_id", "=", self.ke_site.id)])
        self.assertEqual(pricelist.currency_id, self.ke_company.currency_id)

        wizard = self.env["hal.region.copy"].create({"source_website_id": self.tz_site.id,
                                                     "target_website_id": self.ke_site.id})
        wizard.action_copy()
        self.assertEqual(Vehicle.search_count([("website_id", "=", self.ke_site.id), ("name", "=", "HAL TZ Only")]), 1,
                         "a second copy does not duplicate the catalogue")
