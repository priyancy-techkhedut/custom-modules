import base64
import contextlib
import io

from PIL import Image, WebPImagePlugin

from odoo.tests import HttpCase, TransactionCase, tagged
from odoo.tools.image import get_webp_size

from odoo.addons.tk_hal_website.models.hal_webp import to_webp

WEBP = {"Accept": "image/avif,image/webp,*/*"}
NO_WEBP = {"Accept": "image/png,image/*;q=0.8"}


def photo(width=800, height=600, fmt="JPEG", quality=95):
    """A gradient 'photo' (compresses like a real picture)."""
    image = Image.new("RGB", (width, height))
    image.putdata([((x * 3) % 256, (y * 2) % 256, (x + y) % 256) for y in range(height) for x in range(width)])
    buf = io.BytesIO()
    image.save(buf, format=fmt, quality=quality)
    return buf.getvalue()


def logo_with_alpha():
    image = Image.new("RGBA", (300, 120), (0, 0, 0, 0))
    for x in range(40, 260):
        for y in range(30, 90):
            image.putpixel((x, y), (233, 40, 43, 255))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue(), image


@contextlib.contextmanager
def webp_decoding():
    """The module never decodes WebP (security); tests decode their own output only."""
    Image.register_open(WebPImagePlugin.WebPImageFile.format, WebPImagePlugin.WebPImageFile, WebPImagePlugin._accept)
    try:
        yield
    finally:
        Image.OPEN.pop("WEBP", None)
        if "WEBP" in Image.ID:
            Image.ID.remove("WEBP")


def is_webp(data):
    return data[:4] == b"RIFF" and data[8:12] == b"WEBP"


def decode(data):
    return Image.open(io.BytesIO(data))


@tagged("post_install", "-at_install")
class TestWebpConversion(TransactionCase):

    def test_jpeg_becomes_smaller_lossy_webp(self):
        data = photo()
        webp = to_webp(data, quality=80)
        self.assertTrue(is_webp(webp))
        self.assertLess(len(webp), len(data))

    def test_png_becomes_lossless_webp(self):
        data, original = logo_with_alpha()
        webp = to_webp(data)
        self.assertTrue(webp)
        with webp_decoding():
            converted = decode(webp).convert("RGBA")
        self.assertEqual(converted.size, original.size)
        self.assertEqual(converted.tobytes(), original.convert("RGBA").tobytes(), "logos must stay pixel exact")

    def test_resize_never_upscales(self):
        data = photo(800, 600)
        self.assertEqual(get_webp_size(to_webp(data, width=200)), (200, 150))
        self.assertEqual(get_webp_size(to_webp(data, width=4000)), (800, 600))
        self.assertEqual(get_webp_size(to_webp(data, max_width=400)), (400, 300))

    def test_module_never_decodes_webp(self):
        with self.assertRaises(Exception):
            Image.open(io.BytesIO(to_webp(photo())))

    def test_formats_left_alone(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        gif = io.BytesIO()
        Image.new("P", (10, 10)).save(gif, format="GIF")
        webp = to_webp(photo())
        self.assertIsNone(to_webp(svg))
        self.assertIsNone(to_webp(gif.getvalue()))
        self.assertIsNone(to_webp(webp))
        self.assertIsNone(to_webp(b"not an image"))
        self.assertIsNone(to_webp(b""))

    def test_kept_original_when_webp_is_larger(self):
        # an already heavily compressed JPEG: WebP at the configured quality would be bigger
        data = photo(400, 300, quality=5)
        self.assertIsNone(to_webp(data, quality=80))


@tagged("post_install", "-at_install")
class TestWebpRoutes(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        website = cls.env["website"].get_current_website()
        cls.page = website.hal_page("about")
        cls.item = cls.env["hal.section.item"].create({
            "page_id": cls.page.id, "section": "strip", "image": base64.b64encode(photo()),
        })
        cls.url = website.hal_img(cls.item, "image")
        cls.env["ir.config_parameter"].sudo().set_param("tk_hal_website.webp_enabled", "1")

    def test_webp_served_when_accepted(self):
        res = self.url_open(self.url, headers=WEBP)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers["Content-Type"], "image/webp")
        self.assertIn("Accept", res.headers["Vary"])
        self.assertIn("immutable", res.headers["Cache-Control"])
        self.assertTrue(is_webp(res.content))
        self.assertTrue(self.env["hal.webp.cache"].search([("source", "=", "hal.section.item,%s,image" % self.item.id)]))

    def test_original_when_webp_not_accepted_or_disabled(self):
        res = self.url_open(self.url, headers=NO_WEBP)
        self.assertEqual(decode(res.content).format, "JPEG")
        self.env["ir.config_parameter"].sudo().set_param("tk_hal_website.webp_enabled", "0")
        res = self.url_open(self.url, headers=WEBP)
        self.assertEqual(decode(res.content).format, "JPEG")

    def test_original_keeps_its_size(self):
        # Odoo would serve fields named "image" at 1024 px when no width is asked
        data = photo(1536, 900)
        self.item.image = base64.b64encode(data)
        res = self.url_open(self.env["website"].hal_img(self.item, "image"), headers=NO_WEBP)
        self.assertEqual(res.content, data, "the stored image is served untouched")

    def test_width_and_regeneration_after_change(self):
        url = self.env["website"].hal_img(self.item, "image", 320)     # (a width step, see controllers/image.py)
        first = self.url_open(url, headers=WEBP).content
        self.assertEqual(get_webp_size(first), (320, 240))
        self.item.image = base64.b64encode(photo(400, 400))
        second = self.url_open(self.env["website"].hal_img(self.item, "image", 320), headers=WEBP).content
        self.assertEqual(get_webp_size(second), (320, 320), "a changed image must be converted again")

    def test_access_rules_apply(self):
        vehicle = self.env["hal.vehicle"].create({
            "name": "HAL WebP secret", "home_description": "x", "is_published": False,
            "image_1920": base64.b64encode(photo()),
        })
        res = self.url_open("/hal/img/hal.vehicle/%s/image_1920/0/x" % vehicle.id, headers=WEBP)
        self.assertEqual(res.status_code, 404)
        vehicle.is_published = True
        res = self.url_open("/hal/img/hal.vehicle/%s/image_1920/0/x" % vehicle.id, headers=WEBP)
        self.assertEqual(res.status_code, 200)

    def test_only_allowed_models_and_image_fields(self):
        partner = self.env["res.partner"].create({"name": "HAL", "image_1920": base64.b64encode(photo())})
        self.assertEqual(self.url_open("/hal/img/res.partner/%s/image_1920/0/x" % partner.id).status_code, 404)
        self.assertEqual(self.url_open("/hal/img/hal.section.item/%s/title/0/x" % self.item.id).status_code, 404)
        self.assertEqual(self.url_open("/hal/img/hal.section.item/999999/image/0/x").status_code, 404)

    def test_static_default_images(self):
        res = self.url_open("/hal/img/static/hal/hero-about.jpg?v=1", headers=WEBP)
        self.assertEqual(res.headers["Content-Type"], "image/webp")
        res = self.url_open("/hal/img/static/hal/hero-about.jpg", headers=NO_WEBP)
        self.assertEqual(decode(res.content).format, "JPEG")
        for bad in ("/hal/img/static/../../../../etc/passwd", "/hal/img/static/hal/missing.jpg",
                    "/hal/img/static/hal/bg-dots-map.svg", "/hal/img/static/%2e%2e/%2e%2e/__manifest__.py"):
            self.assertEqual(self.url_open(bad).status_code, 404, bad)

    def test_requested_widths_are_rounded(self):
        """P11: any width asked in the address gives one of a few sizes (the cache cannot be flooded)."""
        Cache = self.env["hal.webp.cache"].sudo()
        before = Cache.search([("source", "=", "static:hal/hero-about.jpg")])   # (a database in use has some)
        res = self.url_open("/hal/img/static/hal/hero-about.jpg?w=333", headers=WEBP)
        self.assertEqual(get_webp_size(res.content), (480, 203))
        for width in range(300, 500):
            self.url_open("/hal/img/static/hal/hero-about.jpg?w=%s" % width, headers=WEBP)
        new = Cache.search([("source", "=", "static:hal/hero-about.jpg")]) - before
        self.assertLessEqual(set(new.mapped("width")), {320, 480, 640}, "200 widths asked, at most 3 sizes made")

    def test_settings_screen_and_cache_clean_up(self):
        self.url_open(self.url, headers=WEBP)
        config = self.env["hal.webp.config"].create({"enabled": True, "quality": 60, "max_width": 1200})
        config.action_save()
        get = self.env["ir.config_parameter"].sudo().get_param
        self.assertEqual((get("tk_hal_website.webp_quality"), get("tk_hal_website.webp_max_width")), ("60", "1200"))
        self.assertGreater(config.cache_count, 0)
        config.action_clear_cache()
        self.assertFalse(self.env["hal.webp.cache"].search([]))
        # cron: entries of deleted images go away
        self.url_open(self.url, headers=WEBP)
        self.item.unlink()
        self.env["hal.webp.cache"]._hal_gc()
        self.assertFalse(self.env["hal.webp.cache"].search([("source", "like", "hal.section.item,%")]))
