import base64
import io

from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, new_test_user, tagged

PDF_BYTES = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _png_b64(color):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), color).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue())


@tagged("post_install", "-at_install")
class TestHalWebsiteSecurity(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Vehicle = cls.env["hal.vehicle"]
        cls.image = _png_b64("red")
        cls.vehicle_pub = Vehicle.create({
            "name": "HAL Published Cruiser",
            "home_description": "Visible",
            "is_published": True,
            "image_1920": cls.image,
        })
        cls.vehicle_unpub = Vehicle.create({
            "name": "HAL Secret Prototype",
            "home_description": "Hidden",
            "is_published": False,
            "image_1920": cls.image,
            "brochure": base64.b64encode(PDF_BYTES),
            "brochure_filename": "secret.pdf",
        })
        cls.vehicle_archived = Vehicle.create({
            "name": "HAL Archived Cruiser",
            "home_description": "Archived",
            "is_published": True,
            "active": False,
        })
        cls.portal_user = new_test_user(cls.env, login="hal_portal", groups="base.group_portal")
        cls.editor_user = new_test_user(
            cls.env, login="hal_editor",
            groups="base.group_user,tk_hal_website.group_hal_website_editor",
        )

    # ---------------------------------------------------------------- ORM
    def test_public_user_reads_published_vehicles_only(self):
        public = self.env.ref("base.public_user")
        visible = self.env["hal.vehicle"].with_user(public).search([])
        self.assertIn(self.vehicle_pub, visible)
        self.assertNotIn(self.vehicle_unpub, visible)

    def test_internal_user_cannot_edit_without_hal_group(self):
        employee = new_test_user(self.env, login="hal_employee", groups="base.group_user")
        self.assertFalse(self.env["hal.vehicle"].with_user(employee).has_access("write"))
        self.assertTrue(self.env["hal.vehicle"].with_user(self.editor_user).has_access("write"))

    def test_brochure_must_be_pdf(self):
        with self.assertRaises(ValidationError):
            self.vehicle_pub.brochure = base64.b64encode(b"MZ this is not a pdf")

    def test_product_weight_is_native(self):
        field = self.env["product.template"]._fields["weight"]
        self.assertEqual(field.type, "float", "HAL must not override the core product weight")

    # ---------------------------------------------------------------- HTTP
    def test_listing_shows_published_only(self):
        res = self.url_open("/vehicles")
        self.assertEqual(res.status_code, 200)
        self.assertIn(self.vehicle_pub.name, res.text)
        self.assertNotIn(self.vehicle_unpub.name, res.text)
        self.assertNotIn(self.vehicle_archived.name, res.text)

    def test_detail_page_access(self):
        self.assertEqual(self.url_open(self.vehicle_pub.website_url).status_code, 200)
        self.assertEqual(self.url_open(self.vehicle_unpub.website_url).status_code, 404)
        self.assertEqual(self.url_open(
            "/vehicle-details/%s" % self.vehicle_archived.id).status_code, 404)
        self.assertEqual(self.url_open(
            "/vehicle-details/%s" % self.vehicle_unpub.id).status_code, 404, "no redirect revealing the name")

    def test_portal_user_can_view_published_vehicle(self):
        self.authenticate("hal_portal", "hal_portal")
        self.assertEqual(self.url_open(self.vehicle_pub.website_url).status_code, 200)
        res = self.url_open(self.vehicle_unpub.website_url)
        self.assertEqual(res.status_code, 404)
        self.assertNotIn(self.vehicle_unpub.name, res.text)

    def test_editor_can_preview_unpublished_vehicle(self):
        self.authenticate("hal_editor", "hal_editor")
        self.assertEqual(self.url_open(self.vehicle_unpub.website_url).status_code, 200)

    def test_unpublished_files_are_not_served(self):
        brochure = self.url_open("/web/content/hal.vehicle/%s/brochure" % self.vehicle_unpub.id)
        self.assertEqual(brochure.status_code, 404)
        image = self.url_open("/web/image/hal.vehicle/%s/image_1920" % self.vehicle_unpub.id)
        real = self.url_open("/web/image/hal.vehicle/%s/image_1920" % self.vehicle_pub.id)
        self.assertEqual(real.status_code, 200)
        self.assertNotEqual(image.content, real.content, "Unpublished image must be replaced by the placeholder")

    def test_page_routes_are_get_only(self):
        for url in ("/about-us", "/financing", "/contact-us", "/request-quotation", "/after-sales-support"):
            res = self.url_open(url, data={"x": "1"})
            self.assertEqual(res.status_code, 405, url)

    def test_sitemap_lists_published_vehicles_only(self):
        sitemap = self.url_open("/sitemap.xml").text
        self.assertIn(self.vehicle_pub.website_url, sitemap)
        self.assertNotIn(self.vehicle_unpub.website_url, sitemap)
        self.assertIn("/vehicles/compare", sitemap)
