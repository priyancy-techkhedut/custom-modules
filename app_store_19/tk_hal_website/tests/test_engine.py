from unittest.mock import patch

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged
from odoo.tools import mute_logger

from odoo.addons.tk_hal_website.models import hal_defaults as D


@tagged("post_install", "-at_install")
class TestHalContentEngine(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.Page = cls.env["hal.page"]
        cls.about = cls.website.hal_page("about")
        cls.about.with_context(active_test=False).item_ids.unlink()   # tests start without stored items

    def test_every_website_has_every_page(self):
        keys = set(self.Page.search([("website_id", "=", self.website.id)]).mapped("key"))
        self.assertEqual(keys, set(D.PAGES))
        other = self.env["website"].create({"name": "HAL second site"})
        self.assertEqual(set(self.Page.search([("website_id", "=", other.id)]).mapped("key")), set(D.PAGES))

    @mute_logger("odoo.sql_db")
    def test_page_is_unique_per_website(self):
        with self.assertRaises(Exception), self.cr.savepoint():
            self.Page.create({"key": "about", "website_id": self.website.id})

    def test_seeded_with_default_content(self):
        self.assertEqual(self.about.website_meta_title, D.PAGES["about"]["seo_title"])

    def test_empty_field_falls_back_to_default(self):
        self.about.website_meta_title = "Custom title"
        self.assertEqual(self.about.hal_v("website_meta_title"), "Custom title")
        self.about.website_meta_title = False
        self.assertEqual(self.about.hal_v("website_meta_title"), D.PAGES["about"]["seo_title"])

    def test_missing_page_renders_defaults(self):
        self.about.unlink()
        page = self.website.hal_page("about")
        self.assertFalse(page)
        self.assertEqual(page.hal_v("website_meta_description"), D.PAGES["about"]["seo_description"])

    def test_items_fall_back_then_use_records(self):
        defaults = {("about", "stats"): [{"icon": "factory", "value": "30+", "title": "Years of Excellence"}]}
        with patch.dict(D.ITEM_DEFAULTS, defaults):
            items = self.about.hal_items("stats")
            self.assertEqual(len(items), 1)
            self.assertTrue(items[0].hal_is_default)
            self.assertEqual(items[0].value, "30+")
            self.assertIsNone(items[0].text)
            record = self.env["hal.section.item"].create(
                {"page_id": self.about.id, "section": "stats", "value": "40+", "title": "Years"})
            self.assertEqual(self.about.hal_items("stats"), record)
            # CR15: a switched-off line stays in the backend list (it can be switched on again); all lines off =
            # nothing on the website (not the design); the design's lines only come back when the list is empty
            record.active = False
            self.assertIn(record, self.about.stats_item_ids)
            self.assertIn(record, self.about.item_ids)
            self.assertFalse(self.about.hal_items("stats"))
            record.unlink()
            self.assertTrue(self.about.hal_items("stats")[0].hal_is_default)

    def test_switched_off_lines_are_kept_by_reset_and_shown_grey(self):
        off = self.env["hal.section.item"].create(
            {"page_id": self.about.id, "section": "stats", "value": "1", "active": False})
        self.about.with_context(hal_section="about.heritage").action_hal_reset_section()
        self.assertFalse(off.exists(), "Reset to default also removes the switched-off lines")
        action = self.Page._hal_open("about", "tk_hal_website.view_hal_page_form_about_heritage")
        arch = self.Page.get_views([(action["views"][0][0], "form")])["views"]["form"]["arch"]
        self.assertIn('decoration-muted="not active"', arch)

    def test_reset_section_restores_defaults(self):
        self.about.write({"website_meta_title": "Changed", "website_meta_description": "Changed too"})
        self.about.with_context(hal_section="about.seo").action_hal_reset_section()
        self.assertEqual(self.about.website_meta_title, D.PAGES["about"]["seo_title"])
        self.assertEqual(self.about.website_meta_description, D.PAGES["about"]["seo_description"])

    def test_item_links_must_be_safe(self):
        Item = self.env["hal.section.item"]
        with self.assertRaises(ValidationError):
            Item.create({"page_id": self.about.id, "section": "stats", "url": "javascript:alert(1)"})
        for url in ("/about-us", "#top", "https://hanspaul.co.tz", "tel:+255", "mailto:a@b.c"):
            Item.create({"page_id": self.about.id, "section": "stats", "url": url})

    def test_title_line_breaks_are_escaped(self):
        self.about.website_meta_title = "Line 1\n<b>Line 2</b>"
        self.assertEqual(str(self.about.hal_br("website_meta_title")), "Line 1<br/>&lt;b&gt;Line 2&lt;/b&gt;")

    def test_access_rights(self):
        public = self.env.ref("base.public_user")
        self.assertTrue(self.about.with_user(public).website_meta_title)
        with self.assertRaises(AccessError):
            self.about.with_user(public).write({"website_meta_title": "Hacked"})
        employee = new_test_user(self.env, login="hal_eng_emp", groups="base.group_user")
        with self.assertRaises(AccessError):
            self.about.with_user(employee).write({"website_meta_title": "Nope"})
        designer = new_test_user(self.env, login="hal_eng_designer",
                                 groups="base.group_user,website.group_website_designer")
        self.about.with_user(designer).write({"website_meta_title": "Designer title"})
        with self.assertRaises(AccessError):
            self.about.with_user(designer).unlink()

    def test_backend_action_opens_current_website_page(self):
        action = self.Page._hal_open("contact")
        page = self.Page.browse(action["res_id"])
        self.assertEqual((page.key, page.website_id), ("contact", self.website))

    def test_section_forms_show_title_and_default_placeholders(self):
        action = self.Page._hal_open("home", "tk_hal_website.view_hal_page_form_home_trust")
        page = self.Page.with_context(action["context"]).browse(action["res_id"])
        self.assertTrue(page.display_name.startswith("Home · Quality You Can Trust"))
        self.assertEqual(self.Page.browse(action["res_id"]).display_name, "Home")
        self.assertTrue(self.Page._hal_open("global", "tk_hal_website.view_hal_page_form_global")["name"].startswith(
            "Site Settings"))
        arch = self.Page.get_views([(action["views"][0][0], "form")])["views"]["form"]["arch"]
        self.assertIn('placeholder="%s"' % D.field_default("home", "home_trust_title"), arch)


@tagged("post_install", "-at_install")
class TestHalPageSeo(HttpCase):

    def test_page_title_and_description_come_from_the_backend(self):
        page = self.env["website"].get_current_website().hal_page("financing")
        page.write({"website_meta_title": "Finance a HAL", "website_meta_description": "Custom description"})
        html = self.url_open("/financing").text
        self.assertIn("<title>Finance a HAL</title>", html)
        self.assertIn('content="Custom description"', html)
        page.write({"website_meta_title": False})
        self.assertIn("<title>%s</title>" % D.PAGES["financing"]["seo_title"], self.url_open("/financing").text)


@tagged("post_install", "-at_install")
class TestHalDesignContent(TransactionCase):
    """CR6: "Load Design Content" fills what is empty and never overwrites."""

    def test_load_fills_empty_content_and_keeps_edits(self):
        Sample = self.env["hal.sample.content"]
        website = self.env["website"].get_current_website()
        page = website.hal_page("contact")
        page.write({"ct_hero_title": "Own title", "ct_hero_text": False})
        page.item_ids.filtered(lambda i: i.section == "departments").unlink()
        Sample._hal_load()
        self.assertEqual(page.ct_hero_title, "Own title", "an edited text is kept")
        self.assertEqual(page.ct_hero_text, D.field_default("contact", "ct_hero_text"), "an empty text is filled")
        self.assertEqual(len(page.item_ids.filtered(lambda i: i.section == "departments")), 4)

        lc = self.env.ref("tk_hal_website.sample_vehicle_lc_7sx")
        self.assertTrue(lc.is_published)
        self.assertTrue(lc.gallery_image_ids and lc.spec_line_ids and lc.feature_ids and lc.highlight_ids)
        self.assertEqual(len(lc.similar_vehicle_ids), 3)
        self.assertEqual(len(lc.option_product_ids), 4)
        self.assertFalse(lc.show_price, "prices stay hidden (CR5)")
        bull = self.env.ref("tk_hal_website.sample_product_bull")
        self.assertTrue(bull.is_published and bull.hal_chip_ids and bull.hal_spec_line_ids and bull.hal_fitment_ids)
        self.assertEqual(self.env["blog.post"].search_count([("id", "=", self.env.ref(
            "tk_hal_website.sample_blog_post_1").id), ("is_published", "=", True)]), 1)

        lc.write({"description": "Own summary"})
        counts = (self.env["hal.vehicle"].search_count([]), self.env["product.template"].search_count([]),
                  self.env["hal.vehicle.image"].search_count([]), self.env["hal.section.item"].search_count([]))
        Sample._hal_load()
        self.assertEqual(lc.description, "Own summary")
        self.assertEqual(counts, (self.env["hal.vehicle"].search_count([]), self.env["product.template"].search_count([]),
                                  self.env["hal.vehicle.image"].search_count([]),
                                  self.env["hal.section.item"].search_count([])), "a second run creates nothing")

    def test_pictures_larger_than_odoo_stores_keep_the_original(self):
        """Odoo shrinks stored images above 1920 x 1920: the 2171 px vehicles hero of the design is left
        empty (the page shows the original file), smaller pictures are stored."""
        page = self.env["website"].get_current_website().hal_page("vehicles")
        self.assertFalse(page._hal_default_value("vehicles", "veh_hero_image"))
        self.assertTrue(page._hal_default_value("about", "ab_hero_image"))

    def test_existing_record_of_the_same_name_is_reused(self):
        self.env.ref("tk_hal_website.sample_vehicle_landrover_7sx").unlink()
        own = self.env["hal.vehicle"].create({"name": "Landrover 7SX", "home_description": "Mine"})
        self.env["hal.sample.content"]._hal_load()
        self.assertEqual(self.env.ref("tk_hal_website.sample_vehicle_landrover_7sx"), own)
        self.assertEqual(own.home_description, "Mine")
        self.assertTrue(own.is_published, "adopted, so published once")
        own.is_published = False
        self.env["hal.sample.content"]._hal_load()
        self.assertFalse(own.is_published, "a later run keeps the user's choice")
