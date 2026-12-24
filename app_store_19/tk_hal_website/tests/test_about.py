from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestHalAboutAfterSales(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.about = cls.website.hal_page("about")
        cls.after = cls.website.hal_page("after_sales")
        cls.Item = cls.env["hal.section.item"]
        # start from the design's content (a database may already hold items, e.g. after "Reset to default")
        (cls.about.item_ids | cls.after.item_ids).with_context(active_test=False).unlink()

    # ---------------------------------------------------------------- about
    def test_about_shows_the_design_by_default(self):
        html = self.url_open("/about-us").text
        for text in ("Built in Africa.<br/>Built for Africa.", "10,000+", "Countries Served", "Serena Hotels",
                     "Toyota Approved Converter", "Warranty<br/>You Can Rely On", "Our Support Network",
                     "Committed to Africa", "Made in Africa.<br/>Made for Africa.", "Our Key Customers",
                     "about-strip-2.jpg"):
            self.assertIn(text, html)
        self.assertNotIn("data-hal-video", html, "no video link: the buttons do nothing, as in the design")

    def test_about_items_and_toggles(self):
        self.Item.create({"page_id": self.about.id, "section": "stats", "icon": "trophy", "value": "77",
                          "title": "Own awards"})
        self.about.write({"ab_her_title": "Own\nheritage", "show_ab_band": False, "show_ab_values": False})
        html = self.url_open("/about-us").text
        self.assertIn("Own awards", html)
        self.assertIn("Own<br/>heritage", html)
        self.assertNotIn("10,000+", html, "own figures replace the design's")
        self.assertNotIn("hal-videoband", html)
        self.assertNotIn("hal-valuerow", html)
        self.assertIn("Serena Hotels", html)

    def test_about_video(self):
        with self.assertRaises(ValidationError):
            self.about.ab_video_url = "https://evil.example.com/watch?v=abcdefgh"
        self.about.ab_video_url = "https://youtu.be/dQw4w9WgXcQ"
        html = self.url_open("/about-us").text
        self.assertEqual(html.count('data-hal-video="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ'), 3)

    def test_story_band_button_link(self):
        """CR19: the Story Band button has its own link (video in the window, or a page), else the Heritage video."""
        self.about.ab_video_url = "https://youtu.be/dQw4w9WgXcQ"
        self.about.ab_band_btn_url = "https://vimeo.com/76979871"
        html = self.url_open("/about-us").text
        self.assertEqual(html.count('data-hal-video="https://player.vimeo.com/video/76979871'), 2, "picture + button")
        self.assertEqual(html.count('data-hal-video="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ'), 1,
                         "the Heritage button keeps its video")
        self.about.ab_band_btn_url = "/contact-us"
        html = self.url_open("/about-us").text
        self.assertIn('<a class="hal-btn hal-btn--red hal-btn--upper" href="/contact-us">', html)
        self.assertNotIn("player.vimeo.com", html)
        self.about.ab_band_btn_url = False
        html = self.url_open("/about-us").text
        self.assertEqual(html.count('data-hal-video="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ'), 3)
        with self.assertRaises(ValidationError):
            self.about.ab_band_btn_url = "javascript:alert(1)"

    def test_card_without_picture_shows_the_hal_placeholder(self):
        """CR19: a card (Cards & Values) without picture shows the HAL placeholder picture."""
        self.Item.create({"page_id": self.about.id, "section": "splitcards", "title": "HAL Card", "text": "No picture"})
        self.Item.create({"page_id": self.about.id, "section": "strip", "image_alt": "HAL strip without picture"})
        html = self.url_open("/about-us").text
        self.assertIn("HAL Card", html)
        self.assertEqual(html.count("/hal/img/static/hal/hal-card-placeholder.jpg"), 2, "card + strip (CR22)")
        self.assertEqual(self.url_open("/hal/img/static/hal/hal-card-placeholder.jpg").status_code, 200)

    def test_about_logos_are_seeded_and_served(self):
        for placement, count in (("trust_about", 3), ("key_customer", 6)):
            logos = self.env["hal.logo"].search([("placement", "=", placement), ("website_id", "=", self.website.id)])
            self.assertEqual(len(logos), count, placement)
            self.assertEqual(self.url_open(self.website.hal_img(logos[0], "image")).status_code, 200)

    # ---------------------------------------------------------------- after-sales
    def test_after_sales_shows_the_design_by_default(self):
        self.env["hal.vehicle"].search([]).write({"is_published": False})
        html = self.url_open("/after-sales-support").text
        for text in ("EXPERT SUPPORT", "We Are Here to Help", 'href="tel:+255754888111"', "info@hanspaul.co.tz",
                     "Need Immediate Assistance?", "Warranty Claim", "LC OPG Phantom 6", "Leave a Message"):
            self.assertIn(text, html)

    def test_after_sales_own_content(self):
        self.env["hal.vehicle"].create({"name": "HAL Own Model", "is_published": True})
        self.Item.create({"page_id": self.after.id, "section": "subjects", "title": "Fleet contract"})
        self.after.write({"as_phone": "+255 700 000 001", "as_email": "support@hal.example"})
        self.website.hal_page("global").site_privacy_url = "/privacy"
        html = self.url_open("/after-sales-support").text
        for text in ("HAL Own Model", "Fleet contract", 'href="tel:+255700000001"', "support@hal.example",
                     'href="/privacy"'):
            self.assertIn(text, html)
        self.assertNotIn("Warranty Claim", html)
        with self.assertRaises(ValidationError):
            self.after.as_email = "not an e-mail"

    def test_backend_section_forms(self):
        action = self.env["hal.page"]._hal_open("about", "tk_hal_website.view_hal_page_form_about_heritage")
        self.assertTrue(action["name"].startswith("About Us · Our Heritage"), action["name"])
        action = self.env["hal.page"]._hal_open("after_sales", "tk_hal_website.view_hal_page_form_after_sales_help")
        self.assertTrue(action["name"].startswith("After-Sales Support · Help & Contacts"), action["name"])
