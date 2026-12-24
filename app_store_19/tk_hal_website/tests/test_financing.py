from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestHalFinancing(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.page = cls.website.hal_page("financing")
        cls.page.with_context(active_test=False).item_ids.unlink()   # start from the design's content
        cls.Item = cls.env["hal.section.item"]

    def test_financing_shows_the_design_by_default(self):
        html = self.url_open("/financing").text
        for text in ("Finance Your<br/>Safari Vehicle", "Flexible. Reliable. <span>Hassle-Free</span>.",
                     "How Financing <span>Works</span>", ">01<", ">04<", "Build &amp; Handover", "Competitive <br/>Rates",
                     "USD 120,000", "30% · USD 36,000", "USD 2,212", "USD 22,178", "USD 106,178",
                     'min="20000"', 'step="0.5"', "Six to twelve months of bank statements", "Stanbic Bank",
                     "+ More Partners", "Does HAL lend the money itself?", "Financing <span>FAQ</span>",
                     'href="tel:+255754888111"', "Step 1 of 4"):
            self.assertIn(text, html)
        self.assertEqual(html.count("<details class=\"hal-faq__item\" open"), 1, "only the first question is open")

    def test_estimator_figures_and_settings(self):
        est = self.page.hal_estimator()
        # the design's script shows these on load (its HTML still holds an older "2,211")
        self.assertEqual((est.out["monthly"], est.out["interest"], est.out["total"]),
                         ("USD 2,212", "USD 22,178", "USD 106,178"))
        self.page.write({"fin_est_rate_start": 0.0, "fin_est_rate_min": 0.0, "fin_est_currency": "TZS"})
        est = self.page.hal_estimator()
        self.assertEqual(est.out["monthly"], "TZS 1,750", "no interest: financed amount / months")
        self.assertEqual(est.out["rate"], "0.0% a year")
        for bad in ({"fin_est_price_min": 500000}, {"fin_est_term_start": 72}, {"fin_est_dep_max": 120},
                    {"fin_est_rate_step": 0}):
            with self.assertRaises(ValidationError, msg=bad):
                self.page.write(bad)
        self.assertIn('data-currency="TZS"', self.url_open("/financing").text)
        self.page.with_context(hal_section="financing.estimator").action_hal_reset_section()
        self.assertEqual((self.page.fin_est_rate_start, self.page.fin_est_currency), (12.0, "USD"), "reset restores the sliders")

    def test_own_items_toggles_and_accent(self):
        self.Item.create([
            {"page_id": self.page.id, "section": "faq", "title": "Own question?", "text": "Own answer."},
            {"page_id": self.page.id, "section": "steps", "icon": "check", "title": "Own step", "text": "x"},
        ])
        self.page.write({"fin_hero_tagline": "<b>Safe</b> *red* end", "show_fin_estimator": False})
        html = self.url_open("/financing").text
        self.assertIn("Own question?", html)
        self.assertNotIn("Does HAL lend the money itself?", html)
        self.assertIn("Own step", html)
        self.assertNotIn(">02<", html, "one step: numbered 01 only")
        self.assertIn("&lt;b&gt;Safe&lt;/b&gt; <span>red</span> end", html)
        self.assertNotIn('id="hal-estimator"', html)
        self.assertNotIn('href="#hal-estimator"', html, "the hero button to the hidden estimator goes too")

    def test_partner_logos_are_seeded_and_served(self):
        logos = self.env["hal.logo"].search([("placement", "=", "finance_page"), ("website_id", "=", self.website.id)])
        self.assertEqual(len(logos), 14)
        self.assertEqual(self.url_open(self.website.hal_img(logos[0], "image")).status_code, 200)
        self.page.show_fin_partners_more = False
        self.assertNotIn("hal-logogrid__cell--text", self.url_open("/financing").text)

    def test_backend_section_forms(self):
        action = self.env["hal.page"]._hal_open("financing", "tk_hal_website.view_hal_page_form_financing_estimator")
        self.assertTrue(action["name"].startswith("Financing · Repayment Estimator"), action["name"])
