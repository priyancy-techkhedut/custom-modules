from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestHalPagesRender(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        category = cls.env["product.public.category"].create({"name": "HAL Exterior"})
        cls.product = cls.env["product.template"].create({
            "name": "HAL Test Bullbar",
            "public_categ_ids": [(6, 0, category.ids)],
            "sale_ok": True,
            "is_published": True,
            "list_price": 1200,
        })
        cls.vehicle = cls.env["hal.vehicle"].create({
            "name": "HAL Test 7SX",
            "home_description": "Test vehicle",
            "is_published": True,
            "option_product_ids": [(6, 0, cls.product.ids)],
        })

    def test_all_pages_render_for_visitors(self):
        urls = [
            "/", "/about-us", "/vehicles", self.vehicle.website_url, "/vehicles/compare", "/accessories",
            self.product.website_url, "/financing", "/after-sales-support",
            "/request-quotation", "/contact-us",
            "/accessories?availability=in_stock", "/accessories?availability=out_of_stock",
            "/accessories?availability=all&sort_by=top_rated&show=24", "/accessories?q=bullbar&price_min=0",
        ]
        for url in urls:
            res = self.url_open(url)
            self.assertEqual(res.status_code, 200, url)
        # (other published accessories, e.g. the design content, may fill the first page)
        self.assertIn(self.product.name, self.url_open("/accessories?q=%s" % self.product.name).text)

    def test_multi_select_filters_apply_every_value(self):
        seats = self.env["hal.vehicle.seats"].create([{"name": "5"}, {"name": "7"}])
        v5 = self.env["hal.vehicle"].create({
            "name": "HAL Five Seater", "home_description": "x", "is_published": True, "seat_id": seats[0].id})
        v7 = self.env["hal.vehicle"].create({
            "name": "HAL Seven Seater", "home_description": "x", "is_published": True, "seat_id": seats[1].id})
        html = self.url_open("/vehicles?seat_id=%s&seat_id=%s" % (seats[0].id, seats[1].id)).text
        self.assertIn(v5.name, html)
        self.assertIn(v7.name, html)
