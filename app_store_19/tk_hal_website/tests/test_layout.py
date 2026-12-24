import re

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import HttpCase, new_test_user, tagged

from odoo.addons.tk_hal_website.models import hal_defaults as D


@tagged("post_install", "-at_install")
class TestHalLayout(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.site = cls.website.hal_page("global")

    def _menu(self):
        return self.website.menu_id.child_id.sorted("sequence")

    def test_menu_is_the_design_menu_once(self):
        self.assertEqual([(m.name, m.url) for m in self._menu()], D.MENU_DEFAULTS)
        self._menu()[0].name = "Start"
        self.env["hal.page"]._hal_ensure_pages(self.website)
        self.assertEqual(self._menu()[0].name, "Start", "later menu edits must be kept")
        self.assertEqual(len(self._menu()), len(D.MENU_DEFAULTS))

    def test_header_menu_and_current_item(self):
        html = self.url_open("/financing").text
        self.assertRegex(html, r'<li class="hal-current"><a href="/financing">Financing</a></li>')
        self.assertIn('<li class=""><a href="/about-us">About Us</a></li>', html)
        self._menu().filtered(lambda m: m.url == "/about-us").name = "Who we are"
        self.assertIn(">Who we are</a>", self.url_open("/financing").text)

    def test_header_shop_hooks_for_odoo_cart_and_wishlist(self):
        html = self.url_open("/about-us").text
        self.assertRegex(html, r'<li class="hal-header__tool hal-header__tool--cart o_wsale_my_cart">')
        self.assertRegex(html, r'class="hal-header__count my_cart_quantity d-none"')
        self.assertIn("o_wsale_my_wish", html)
        self.assertIn('href="/web/login"', html)

    def test_footer_from_offices_and_settings(self):
        office = self.env["hal.office"].search([("name", "=", "Tanzania")], limit=1)
        office.phone_ids[0].number = "+255 700 111 222"
        office.hours_ids[0].write({"hour_from": 9.0, "hour_to": 18.0})
        self.site.site_contacts_title_accent = "Offices"
        html = self.url_open("/contact-us").text
        self.assertIn('<a href="tel:+255700111222">+255 700 111 222</a>', html)
        self.assertIn("<strong>Monday – Friday</strong>09:00 AM – 06:00 PM", html)
        self.assertIn("<h2>Our <span>Offices</span></h2>", html)
        self.assertIn('id="bottom"', html)
        self.site.site_contacts_title_accent = False
        self.assertIn("<h2>Our <span>Contacts</span></h2>", self.url_open("/contact-us").text)

    def test_defaults_when_no_data(self):
        self.env["hal.booking"].sudo().search([]).unlink()   # showroom visits keep their office (D5)
        self.env["hal.office"].search([]).unlink()
        self.env["hal.logo"].search([("placement", "=", "payment")]).unlink()
        html = self.url_open("/about-us").text
        for text in ("<h4>Tanzania</h4>", "<h4>Kenya</h4>", "auto@hanspaul.co.tz", 'alt="M-Pesa Tanzania"',
                     "HQ, 44 Hanspaul Road, Njiro Industrial Area, Arusha, Tanzania"):
            self.assertIn(text, html)
        self.assertIn("/hal/img/static/hal/pay-visa.png", html)

    def test_contacts_block_can_be_hidden(self):
        self.site.show_global_contacts = False
        self.assertNotIn('class="hal-contacts"', self.url_open("/about-us").text)

    def test_every_layout_image_loads(self):
        logo = self.env["hal.logo"].search([("placement", "=", "payment")], limit=1)
        html = self.url_open("/about-us").text
        self.assertIn("/hal/img/hal.logo/%s/image/" % logo.id, html)
        # every image of the header and footer must really be served (not only linked)
        header_footer = html.split('id="wrap"')[0] + html.split('id="bottom"')[1]
        for src in set(re.findall(r'<img[^>]+src="(/hal/img/[^"]+)"', header_footer)):
            res = self.url_open(src.replace("&amp;", "&"))
            self.assertEqual(res.status_code, 200, src)
            self.assertTrue(res.headers["Content-Type"].startswith("image/"), src)

    def test_safe_links_and_valid_data(self):
        with self.assertRaises(ValidationError):
            self.site.site_cta_url = "javascript:alert(1)"
        office = self.env["hal.office"].search([], limit=1)
        with self.assertRaises(ValidationError):
            office.email = "not-an-email"
        with self.assertRaises(ValidationError):
            office.hours_ids[0].hour_to = 30

    def test_access_rights(self):
        public = self.env.ref("base.public_user")
        office = self.env["hal.office"].search([], limit=1)
        self.assertTrue(office.with_user(public).name)
        with self.assertRaises(AccessError):
            office.with_user(public).write({"name": "x"})
        employee = new_test_user(self.env, login="hal_layout_emp", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.env["hal.logo"].with_user(employee).create({"name": "x", "placement": "payment", "image": False})

    def test_office_links(self):
        office = self.env["hal.office"].search([("name", "=", "Tanzania")], limit=1)
        self.assertEqual(office.directions_url,
                         "https://www.google.com/maps/dir/?api=1&destination=-3.4044619,36.7126719")
        self.assertTrue(re.match(r"https://maps\.google\.com/maps\?q=-3\.4044619,36\.7126719&z=16", office.map_embed_url))
        # CR35: without coordinates, directions to the search text (else the one-line address), not a map search
        kenya = self.env["hal.office"].search([("name", "=", "Kenya")], limit=1)
        kenya.write({"latitude": 0, "longitude": 0, "map_query": "Xylon Complex, Nairobi, Kenya"})
        self.assertEqual(kenya.directions_url,
                         "https://www.google.com/maps/dir/?api=1&destination=Xylon+Complex%2C+Nairobi%2C+Kenya")
        kenya.map_query = False
        self.assertTrue(kenya.directions_url.startswith("https://www.google.com/maps/dir/?api=1&destination=Xylon+Complex"))
        kenya.write({"latitude": -1.3, "longitude": 36.85})
        self.assertEqual(kenya.directions_url, "https://www.google.com/maps/dir/?api=1&destination=-1.3,36.85")

    def test_legal_row_only_when_configured(self):
        self.assertNotIn('class="hal-legal"', self.url_open("/about-us").text)
        self.site.site_privacy_url = "/privacy"
        self.website.cookies_bar = True
        html = self.url_open("/about-us").text
        self.assertIn('<a href="/privacy">Privacy Policy</a>', html)
        self.assertIn('<a href="/cookie-policy">Cookie Policy</a>', html)
        with self.assertRaises(ValidationError):
            self.site.site_terms_url = "javascript:void(0)"

    def test_hal_colours_are_the_website_palette(self):
        """Odoo's own pages (login, cart, checkout, wishlist, portal, blog) use the website palette:
        the HAL one is loaded with the style variables and selected by default."""
        paths = [p[0] for p in self.env["ir.asset"]._get_asset_paths("web._assets_primary_variables", {})]
        ours = [p for p in paths if p.endswith("tk_hal_website/static/src/scss/primary_variables.scss")]
        self.assertEqual(len(ours), 1)
        self.assertGreater(paths.index(ours[0]), paths.index(next(p for p in paths if p.endswith(
            "website/static/src/scss/primary_variables.scss"))), "after Odoo's palettes, so it can extend them")
        with open(__file__.replace("tests/test_layout.py", "static/src/scss/primary_variables.scss")) as fh:
            scss = fh.read()
        self.assertIn("'o-color-1': #E9282B", scss)
        self.assertIn("'color-palettes-name': 'hal-1'", scss)
        # Odoo's own pages: HAL page width and quantity buttons, after the HAL styles
        front = [p[0] for p in self.env["ir.asset"]._get_asset_paths("web.assets_frontend", {})]
        native = [i for i, p in enumerate(front) if p.endswith("tk_hal_website/static/src/css/hal_native.css")]
        extra = [i for i, p in enumerate(front) if p.endswith("tk_hal_website/static/src/css/hal_extra.css")]
        self.assertTrue(native and extra and native[0] > extra[0])

    def test_account_button_for_logged_in_users(self):
        """Visitors: "Sign in". Logged in: photo (or first letter) and a menu with Log out; Backend for staff."""
        html = self.url_open("/about-us").text
        self.assertIn('title="Sign in"', html)
        self.assertNotIn("/web/session/logout", html)

        portal = new_test_user(self.env, login="hal_acct_portal", name="Zawadi Customer", groups="base.group_portal")
        self.authenticate("hal_acct_portal", "hal_acct_portal")
        html = self.url_open("/about-us").text
        self.assertIn('<span class="hal-header__initial">Z</span>', html)
        self.assertIn('href="/web/session/logout?redirect=/"', html)
        self.assertIn("Zawadi Customer", html)
        self.assertNotIn('href="/odoo" role="menuitem"', html, "no backend link for customers")

        # 1x1 red PNG as the customer's photo
        portal.partner_id.image_1920 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==")
        html = self.url_open("/about-us").text
        self.assertIn('src="/web/image/res.partner/%d/image_128?unique=' % portal.partner_id.id, html)
        self.assertIn('class="hal-header__avatar"', html)
        self.assertNotIn("hal-header__initial", html)

        new_test_user(self.env, login="hal_acct_staff", name="Baraka Staff", groups="base.group_user")
        self.authenticate("hal_acct_staff", "hal_acct_staff")
        html = self.url_open("/about-us").text
        self.assertNotIn('href="/odoo" role="menuitem"', html, "no backend link in the account menu (user request)")
        self.assertIn('<span class="hal-header__initial">B</span>', html, "Odoo's generated initials picture is not a photo")

    def test_no_request_quotation_button_in_the_desktop_header(self):
        """CR8: the red button is only in the phone menu."""
        html = self.url_open("/about-us").text
        header = html.split('<header', 1)[1].split('</header>', 1)[0]
        self.assertNotIn('class="hal-btn hal-btn--red hal-btn--upper"', header)
        self.assertIn('hal-btn--upper hal-mobile-cta', html, "the phone menu keeps it")

    def test_loading_effects_switch(self):
        """CR12 / CR13: the effects marker is on every page while "Loading effects" is on; the sign-in card's
        photo side waits for its skeleton (data-hal-fx="pre", ended by the script), nothing else does."""
        for path in ("/about-us", "/shop/cart", "/web/login"):
            self.assertIn('class="hal-fx"', self.url_open(path).text, path)
        self.assertNotIn("data-hal-fx", self.url_open("/about-us").text, "other pages: the first screen at once")
        self.assertRegex(self.url_open("/web/login").text, r'class="hal-scope hal-npauth__panel"[^>]*data-hal-fx="pre"')
        self.site.show_site_effects = False
        html = self.url_open("/web/login").text
        self.assertNotIn('class="hal-fx"', html)
        self.assertNotIn("data-hal-fx", html, "nothing waits when the effects are off")

    def test_office_hours_weekdays(self):
        """D4 / D5: machine weekdays of the opening hours, from the fields or the English day names."""
        office = self.env["hal.office"].create({"name": "Weekday test", "website_id": self.website.id})
        Hours = self.env["hal.office.hours"]
        line = Hours.create({"office_id": office.id, "days": "Monday – Friday", "hour_from": 8, "hour_to": 17})
        self.assertEqual(line.hal_weekdays(), [0, 1, 2, 3, 4])
        line.days = "Mon – Sat"
        self.assertEqual(line.hal_weekdays(), [0, 1, 2, 3, 4, 5])
        line.days = "Jumamosi"                                  # not English: the fields decide
        self.assertEqual(line.hal_weekdays(), [])
        line.write({"weekday_from": "5", "weekday_to": False})
        self.assertEqual(line.hal_weekdays(), [5])
        line.write({"weekday_from": "5", "weekday_to": "0"})    # Saturday to Monday
        self.assertEqual(line.hal_weekdays(), [5, 6, 0])
