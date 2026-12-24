from odoo.tests import HttpCase, tagged


class HalTourData:
    """Published records of the tours (static/tests/tours/hal_tours.js)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ir.config_parameter"].sudo().set_param("tk_hal_website.form_min_seconds", "0")   # the tour is quick
        cls.category = cls.env["product.public.category"].create({"name": "HAL Tour Exterior"})
        cls.product = cls.env["product.template"].create({
            "name": "HAL Tour Bullbar", "list_price": 120.0, "sale_ok": True, "is_published": True,
            "public_categ_ids": [(6, 0, cls.category.ids)],
        })
        # first in the list (the design's sample vehicles fill the first page of a new database); its page has a
        # specification table and an extra option (CR14: empty tabs and sections are hidden)
        cls.vehicle = cls.env["hal.vehicle"].create({
            "name": "HAL Tour 7SX", "is_published": True, "sequence": -1,
            "spec_line_ids": [(0, 0, {"column": "1", "label": "Power", "value": "150 kW"})],
            "option_product_ids": [(6, 0, cls.product.ids)],
        })


@tagged("post_install", "-at_install")
class TestHalTours(HalTourData, HttpCase):
    """P11: the visitor's main flows in Odoo's test browser."""

    def test_shop_cart_wishlist(self):
        self.start_tour("/accessories?availability=all", "hal_tour_shop")

    def test_vehicle_filters_and_detail(self):
        self.start_tour("/vehicles", "hal_tour_vehicles")

    def test_quotation_wizard(self):
        Lead = self.env["crm.lead"].with_context(active_test=False)
        self.start_tour("/request-quotation", "hal_tour_quotation")
        lead = Lead.search([("email_from", "=", "tour@example.com")])
        self.assertEqual(len(lead), 1, "the wizard created one lead")
        self.assertEqual(lead.hal_form, "quotation")

    def test_hal_dropdown(self):
        self.start_tour("/financing", "hal_tour_dropdown")

    def test_financing_estimator_and_request(self):
        self.start_tour("/financing", "hal_tour_financing")
        lead = self.env["crm.lead"].with_context(active_test=False).search([("email_from", "=", "borrower@example.com")])
        self.assertEqual(len(lead), 1)
        self.assertIn("48 months", lead.hal_estimator or "")


@tagged("post_install", "-at_install")
class TestHalPhoneTours(HalTourData, HttpCase):
    browser_size = "390x844"
    touch_enabled = True

    def test_phone_filter_sheet(self):
        self.start_tour("/accessories?availability=all", "hal_tour_phone_filters")
