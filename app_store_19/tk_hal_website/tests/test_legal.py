from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, new_test_user, tagged

from odoo.addons.tk_hal_website.models import hal_defaults as D


@tagged("post_install", "-at_install")
class TestHalLegalPages(HttpCase):
    """D1: privacy policy and terms of service pages (hidden until switched on), and the HAL page not found."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.env["hal.page"]._hal_ensure_pages(cls.website)
        cls.site = cls.website.hal_page("global")
        cls.privacy = cls.website.hal_page("privacy")
        cls.terms = cls.website.hal_page("terms")
        cls.Item = cls.env["hal.section.item"]

    # ---------------------------------------------------------------- legal pages
    def test_pages_exist_hidden_by_default(self):
        for page, url in ((self.privacy, "/privacy-policy"), (self.terms, "/terms-of-service")):
            self.assertTrue(page, url)
            self.assertFalse(page.show_legal_page)
            self.assertEqual(page.url, url)
            self.assertEqual(self.url_open(url).status_code, 404, url)
        self.assertEqual(self.website.hal_legal_url("privacy"), "")
        html = self.url_open("/contact-us").text
        self.assertNotIn('class="hal-legal"', html)
        self.assertIn('<a href="#">Privacy Policy</a>', html, "the consent line keeps the design's words")
        self.assertNotIn("/privacy-policy", self.url_open("/sitemap.xml").text)

    def test_shown_page_content_links_and_sitemap(self):
        self.privacy.write({"show_legal_page": True, "legal_updated": "2026-10-09",
                            "legal_body": "<h2>Who we are</h2><p>HAL keeps your data safe.</p>"
                                          "<script>alert('x')</script>"})
        res = self.url_open("/privacy-policy")
        self.assertEqual(res.status_code, 200)
        html = res.text
        for text in ("<title>%s</title>" % D.PAGES["privacy"]["seo_title"], "<h1>Privacy Policy</h1>",
                     "How we collect, use and protect your personal data.", "<h2>Who we are</h2>",
                     "HAL keeps your data safe.", "Last updated:"):
            self.assertIn(text, html)
        self.assertNotIn("alert('x')", html, "the text is sanitized")
        self.assertNotIn("hal-legaldoc__hidden", html)
        for path in ("/contact-us", "/financing", "/request-quotation", "/after-sales-support"):
            self.assertIn('<a href="/privacy-policy">Privacy Policy</a>', self.url_open(path).text, path)
        footer = self.url_open("/about-us").text
        self.assertIn('class="hal-legal"', footer)
        self.assertIn('<li><a href="/privacy-policy">Privacy Policy</a></li>', footer)
        self.assertNotIn("/terms-of-service", footer, "the terms page is still hidden")
        sitemap = self.url_open("/sitemap.xml").text
        self.assertIn("/privacy-policy", sitemap)
        self.assertNotIn("/terms-of-service", sitemap)

    def test_link_in_site_settings_wins(self):
        self.terms.show_legal_page = True
        self.assertEqual(self.website.hal_legal_url("terms"), "/terms-of-service")
        self.site.site_terms_url = "https://hanspaul.example/terms"
        self.assertEqual(self.website.hal_legal_url("terms"), "https://hanspaul.example/terms")
        html = self.url_open("/contact-us").text
        self.assertIn('href="https://hanspaul.example/terms"', html)
        self.assertNotIn('href="/terms-of-service"', html)
        self.terms.show_legal_page = False
        self.assertEqual(self.website.hal_legal_url("terms"), "https://hanspaul.example/terms",
                         "a link set in Site Settings does not need the HAL page")

    def test_editors_preview_a_hidden_page(self):
        new_test_user(self.env, "hal_legal_editor", groups="base.group_user,tk_hal_website.group_hal_website_editor")
        new_test_user(self.env, "hal_legal_portal", groups="base.group_portal")
        self.authenticate("hal_legal_portal", "hal_legal_portal")
        self.assertEqual(self.url_open("/terms-of-service").status_code, 404)
        self.authenticate("hal_legal_editor", "hal_legal_editor")
        res = self.url_open("/terms-of-service")
        self.assertEqual(res.status_code, 200)
        self.assertIn("hal-legaldoc__hidden", res.text)
        self.assertIn("This page is being prepared.", res.text)

    def test_each_website_has_its_own_pages(self):
        other = self.env["website"].create({"name": "HAL Kenya (legal test)"})
        self.env["hal.page"]._hal_ensure_pages(other)
        self.privacy.show_legal_page = True
        self.assertEqual(self.website.hal_legal_url("privacy"), "/privacy-policy")
        self.assertEqual(other.hal_legal_url("privacy"), "")
        other.hal_page("privacy").show_legal_page = True
        self.assertEqual(other.hal_legal_url("privacy"), "/privacy-policy")

    def test_reset_banner_keeps_the_text(self):
        self.privacy.write({"legal_title": "Data Protection", "legal_body": "<p>Our own text</p>"})
        self.privacy.with_context(hal_section="privacy.banner").action_hal_reset_section()
        self.assertEqual(self.privacy.legal_title, "Privacy Policy")
        self.assertIn("Our own text", self.privacy.legal_body)

    # ---------------------------------------------------------------- page not found (404)
    def test_page_not_found_is_the_hal_page(self):
        res = self.url_open("/hal-no-such-page")
        self.assertEqual(res.status_code, 404)
        html = res.text
        for text in ('<div id="wrap" class="hal-scope hal-page">', "<title>Page Not Found</title>",
                     'class="hal-nf__code"', "We couldn’t find that page", 'action="/accessories"',
                     '<a class="hal-dept" href="/vehicles">', '<a class="hal-btn hal-btn--outline" href="/contact-us">',
                     'class="hal-header'):
            self.assertIn(text, html)
        self.assertNotIn("http_routing/404.svg", html, "Odoo's ghost page is replaced")

    def test_page_not_found_own_content(self):
        self.site.write({"nf_title": "Lost on the trail?", "show_nf_search": False})
        self.Item.create({"page_id": self.site.id, "section": "notfound", "title": "Spare Parts", "icon": "gear",
                          "url": "/accessories?q=parts", "btn_label": "Find parts"})
        html = self.url_open("/hal-no-such-page").text
        self.assertIn("Lost on the trail?", html)
        self.assertIn('<a class="hal-dept" href="/accessories?q=parts">', html)
        self.assertNotIn("Our Vehicles", html, "own cards replace the default ones")
        self.assertNotIn("hal-nf__search", html)
        self.site.show_nf_links = False
        self.assertNotIn("hal-deptgrid", self.url_open("/hal-no-such-page").text)

    def test_page_not_found_for_website_editors(self):
        new_test_user(self.env, "hal_nf_designer", groups="base.group_user,website.group_website_designer")
        self.authenticate("hal_nf_designer", "hal_nf_designer")
        res = self.url_open("/hal-no-such-page")
        self.assertEqual(res.status_code, 404)
        self.assertIn('class="hal-nf__code"', res.text)

    def test_page_not_found_links_are_checked(self):
        with self.assertRaises(ValidationError):
            self.site.nf_btn1_url = "javascript:alert(1)"
