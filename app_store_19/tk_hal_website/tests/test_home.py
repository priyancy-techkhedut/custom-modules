import base64
import io
import re

from PIL import Image

from odoo.exceptions import AccessError
from odoo.fields import Datetime
from odoo.tests import HttpCase, tagged

from odoo.addons.tk_hal_website.models import hal_defaults as D


def _img():
    buf = io.BytesIO()
    Image.new("RGB", (60, 40), (200, 30, 30)).save(buf, format="JPEG")
    return base64.b64encode(buf.getvalue())


@tagged("post_install", "-at_install")
class TestHalHome(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.home = cls.website.hal_page("home")
        # list prices as shown: no price list rule (Odoo's demo data adds a 10 % "Christmas" discount)
        cls.env["product.pricelist.item"].search([]).unlink()
        # a clean slate for the data-driven sections
        cls.env["hal.vehicle"].search([]).write({"show_on_home": False})
        cls.env["product.template"].search([]).write({"hal_home_featured": False})
        cls.env["blog.post"].search([]).write({"website_published": False})
        cls.cat_ext = cls.env["product.public.category"].create({"name": "HAL Exterior", "hal_show_on_home": True})
        cls.cat_safe = cls.env["product.public.category"].create({"name": "HAL Safety", "hal_show_on_home": True})
        cls.cat_hidden = cls.env["product.public.category"].create({"name": "HAL Hidden"})

    def _home(self):
        return self.url_open("/").text

    def test_design_defaults_without_data(self):
        html = self._home()
        for name in ("LC 7SX", "LC 5 SXL", "LC OPG Phantom 6", "High Lift Jack", "Exterior Accessories",
                     "Top 5 Accessories Every Safari Vehicle Needs", "Europe (Czech Republic)", "Mwanga Hakika Bank"):
            self.assertIn(name, html)
        self.assertEqual(html.count('class="hal-testi"'), 12)
        self.assertEqual(html.count('class="hal-testi-grid"'), 3)
        self.assertIn("USD 0000", html)
        self.assertEqual(html.count('class="hal-hero hal-hero--home'), len(D.HERO_SLIDE_DEFAULTS))

    def test_vehicles_shown_on_home(self):
        vehicles = self.env["hal.vehicle"].create([
            {"name": "HAL Home V%s" % i, "home_description": "Desc %s" % i, "is_published": True,
             "show_on_home": True, "sequence": i, "image_1920": _img()} for i in range(4)])
        vehicles[3].is_published = False
        html = self._home()
        self.assertIn("HAL Home V0", html)
        self.assertIn(vehicles[0].website_url, html)
        self.assertNotIn("HAL Home V3", html, "unpublished vehicles never show")
        self.assertNotIn("LC OPG Phantom 6", html)
        self.home.home_veh_limit = 1
        html = self._home()
        self.assertIn("HAL Home V0", html)
        self.assertNotIn("HAL Home V1", html)

    def test_featured_products_and_tabs(self):
        Product = self.env["product.template"]
        bullbar = Product.create({"name": "HAL Test Bullbar", "sale_ok": True, "is_published": True, "taxes_id": [(5, 0, 0)],
                                  "hal_home_featured": True, "list_price": 1250,
                                  "public_categ_ids": [(6, 0, [self.cat_ext.id, self.cat_safe.id])]})
        Product.create({"name": "HAL Test Seat", "sale_ok": True, "is_published": True, "taxes_id": [(5, 0, 0)],
                               "hal_home_featured": True, "list_price": 99.5,
                               "public_categ_ids": [(6, 0, [self.cat_hidden.id])]})
        Product.create({"name": "HAL Test Draft", "sale_ok": True, "is_published": False,
                        "hal_home_featured": True, "public_categ_ids": [(6, 0, [self.cat_ext.id])]})
        html = self._home()
        self.assertIn('data-tab="#hal-acc-cat-%s"' % self.cat_ext.id, html)
        self.assertIn('data-tab="#hal-acc-cat-%s"' % self.cat_safe.id, html)
        self.assertNotIn('data-tab="#hal-acc-cat-%s"' % self.cat_hidden.id, html, "not ticked Show on Home")
        self.assertEqual(html.count(">HAL Test Bullbar</a>"), 3, "All tab + both of its categories")
        self.assertNotIn("HAL Test Draft", html)
        self.assertIn('data-hal-add-to-cart="1" data-product-template-id="%s"' % bullbar.id, html)
        self.assertNotIn("High Lift Jack", html)
        self.assertRegex(html, r"<span>%s 1,2\d\d(\.\d\d)?</span>" % self.website.currency_id.name)
        self.assertIn(">HAL Test Seat</a>", html)

    def test_money_format(self):
        usd = self.env.ref("base.USD")
        self.assertEqual(self.website.hal_money(1250, usd), "USD 1,250")
        self.assertEqual(self.website.hal_money(1250.5, usd), "USD 1,250.50")
        self.assertEqual(self.website.hal_money(0, usd), "USD 0")

    def test_blog_cards(self):
        blog = self.env["blog.blog"].search([], limit=1) or self.env["blog.blog"].create({"name": "News"})
        tag = self.env["blog.tag"].create({"name": "HAL Safari Tips"})
        post = self.env["blog.post"].create({
            "name": "HAL Test Post", "blog_id": blog.id, "tag_ids": [(6, 0, tag.ids)],
            "content": "<p>%s</p>" % ("word " * 450), "website_published": True,
            "post_date": Datetime.now()})
        html = self._home()
        self.assertIn(">HAL Test Post</a>", html)
        self.assertIn(">HAL Safari Tips</span>", html)
        self.assertIn("3 min read", html)
        self.assertIn(post.website_url, html)
        self.assertNotIn("Inside Our Workshop", html)

    def test_sections_can_be_hidden(self):
        self.home.write({"show_home_reach": False, "show_home_blog": False})
        html = self._home()
        self.assertNotIn('class="hal-reach"', html)
        self.assertNotIn('class="hal-blogsection"', html)

    def test_hero_slides_from_backend_and_schedule(self):
        Slide = self.env["hal.hero.slide"]
        Slide.search([]).write({"active": False})
        Slide.create({"heading": "HAL Line 1\nLine 2", "theme": "light", "image": _img(),
                      "btn2_label": "More", "btn2_url": "/vehicles"})
        Slide.create({"heading": "HAL Future", "image": _img(), "date_start": "2999-01-01 00:00:00"})
        html = self._home()
        self.assertIn("<h1>HAL Line 1<br/>Line 2</h1>", html)
        self.assertIn("hal-btn--ghost-dark", html, "light slides use the dark outline button")
        self.assertNotIn("HAL Future", html)
        self.assertRegex(html, r"background-image:url\(/hal/img/hal\.hero\.slide/\d+/image/0/\w+\)")

    def test_logo_links(self):
        """CR17: a logo with a Link is a link (home trust band, about key customers, footer payment logos)."""
        Logo = self.env["hal.logo"]
        domain = ["|", ("website_id", "=", self.website.id), ("website_id", "=", False)]
        for placement in ("trust_home", "payment"):
            Logo.search([("placement", "=", placement)] + domain, limit=1).url = "https://example.com/%s" % placement
        Logo.search([("placement", "=", "key_customer")] + domain, limit=1).url = "https://example.com/key_customer"
        html = self._home()
        self.assertRegex(html, r'<div class="hal-trustcard__item"><a href="https://example.com/trust_home"><img ')
        self.assertRegex(html, r'<div class="hal-paybar__item"><a href="https://example.com/payment"><img ')
        self.assertRegex(self.url_open("/about-us").text,
                         r'<div class="hal-clientrow__item"><a href="https://example.com/key_customer"><img ')
        self.assertIn('<div class="hal-trustcard__item"><img ', html, "a logo without link stays a picture")

    def test_trust_card_shows_three_logos(self):
        """CR25: the trust card has 3 cells: the first 3 logos switched on, in order, are shown."""
        Logo = self.env["hal.logo"]
        Logo.search([("placement", "=", "trust_home")]).write({"active": False})
        for i in range(4):
            Logo.create({"name": "HAL Trust %s" % i, "placement": "trust_home", "image": _img(),
                         "website_id": self.website.id, "sequence": 10 + i})
        html = self._home()
        self.assertEqual(html.count('<div class="hal-trustcard__item">'), 3)
        self.assertIn('alt="HAL Trust 2"', html)
        self.assertNotIn('alt="HAL Trust 3"', html, "the 4th logo is not shown")
        action = self.home.with_context(hal_placement="trust_home").action_hal_open_logos()
        self.assertIn("(the first 3 are shown)", action["name"])

    def test_switched_off_slides_and_logos_show_nothing(self):
        """CR15: when every slide / logo is switched off, none is shown (not the design's)."""
        self.env["hal.hero.slide"].search([]).write({"active": False})
        self.env["hal.logo"].search([("placement", "=", "trust_home")]).write({"active": False})
        html = self._home()
        self.assertNotIn('class="hal-hero-wrap"', html, "no slide: no hero")
        self.assertNotIn("hal-trustcard__item", html)
        self.assertTrue(self.env["hal.hero.slide"].with_context(active_test=False).search_count([]))

    def test_home_images_are_served(self):
        html = self._home()
        for src in sorted(set(re.findall(r'(?:src="|url\()(/hal/img/[^")]+)', html)))[:12]:
            res = self.url_open(src.replace("&amp;", "&"))
            self.assertEqual(res.status_code, 200, src)

    def test_access_rights(self):
        public = self.env.ref("base.public_user")
        slide = self.env["hal.hero.slide"].search([], limit=1)
        with self.assertRaises(AccessError):
            slide.with_user(public).write({"heading": "x"})
