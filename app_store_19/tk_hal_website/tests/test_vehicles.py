import base64
import io
import re

from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, new_test_user, tagged

from odoo.addons.tk_hal_website.models import hal_defaults as D

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _jpeg():
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 40, 40)).save(buf, format="JPEG")
    return base64.b64encode(buf.getvalue())


@tagged("post_install", "-at_install")
class TestHalVehicles(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Vehicle = cls.env["hal.vehicle"]
        # list prices as shown: no price list rule (Odoo's demo data adds a 10 % "Christmas" discount)
        cls.env["product.pricelist.item"].search([]).unlink()
        # the tests start from a website without published vehicle
        cls.Vehicle.search([]).write({"is_published": False})
        cls.website = cls.env["website"].get_current_website()
        cls.seat7 = cls.env.ref("tk_hal_website.vehicle_seats_7")
        cls.type_popup = cls.env.ref("tk_hal_website.vehicle_type_popup")
        cls.lc79 = cls.env.ref("tk_hal_website.vehicle_chassis_lc79")
        cls.lc76 = cls.env.ref("tk_hal_website.vehicle_chassis_lc76")

    def _vehicle(self, name, **vals):
        return self.Vehicle.create({"name": name, "is_published": True, **vals})

    # ---------------------------------------------------------------- listing
    def test_listing_shows_the_design_without_vehicles(self):
        html = self.url_open("/vehicles").text
        for text in ("LC Double Cabin with Canopy", "Landrover 7SX", "5 Seater", "Pop-up Roof",
                     "Toyota Land Cruiser 79", "Our Safari Vehicles", "Marketing Rig Truck", "Built in Africa"):
            self.assertIn(text, html)
        self.assertNotIn("hal-pagination", html)

    def test_published_vehicles_replace_the_design_cards(self):
        vehicle = self._vehicle("HAL Test Cruiser", home_description="Own card text")
        html = self.url_open("/vehicles").text
        self.assertIn("HAL Test Cruiser", html)
        self.assertIn("Own card text", html)
        self.assertIn('href="%s"' % vehicle.website_url, html)
        self.assertTrue(vehicle.website_url.startswith("/vehicles/"))
        self.assertNotIn("LC Double Cabin with Canopy", html)

    def test_filters_seat_type_and_chassis(self):
        a = self._vehicle("HAL Alpha", seat_id=self.seat7.id, vehicle_type_id=self.type_popup.id,
                          chassis_ids=[(6, 0, self.lc79.ids)])
        b = self._vehicle("HAL Bravo", chassis_ids=[(6, 0, self.lc76.ids)])
        html = self.url_open("/vehicles?chassis_id=%s" % self.lc79.id).text
        self.assertIn(a.name, html)
        self.assertNotIn(b.name, html)
        html = self.url_open("/vehicles?chassis_id=%s&chassis_id=%s" % (self.lc79.id, self.lc76.id)).text
        self.assertIn(a.name, html)
        self.assertIn(b.name, html)
        html = self.url_open("/vehicles?type_id=%s&seat_id=%s" % (self.type_popup.id, self.seat7.id)).text
        self.assertIn(a.name, html)
        self.assertNotIn(b.name, html)
        self.assertIn('value="%s" checked' % self.type_popup.id, html.replace('checked="checked"', 'checked'))
        html = self.url_open("/vehicles?seat_id=%s&chassis_id=%s" % (self.seat7.id, self.lc76.id)).text
        self.assertIn("No vehicle matches these filters.", html)

    def test_pager_in_the_hal_style(self):
        self.website.hal_page("vehicles").veh_page_size = 2
        for i in range(5):
            self._vehicle("HAL Paged %s" % i, sequence=i)
        html = self.url_open("/vehicles").text
        self.assertIn('class="hal-pagination"', html)
        self.assertIn("/vehicles/page/3", html)
        page2 = self.url_open("/vehicles/page/2").text
        self.assertIn("HAL Paged 2", page2)
        self.assertNotIn("HAL Paged 0", page2)

    # ---------------------------------------------------------------- detail
    def test_detail_shows_only_what_is_filled(self):
        """CR14: an empty block or tab is hidden, no picture = the HAL grey frame (never the LC 7SX sample)."""
        vehicle = self._vehicle("HAL Bare")
        res = self.url_open(vehicle.website_url)
        self.assertEqual(res.status_code, 200)
        html = res.text
        for text in ("HAL Bare", "Speak to a conversion specialist", "Need a Custom<br/>Vehicle Conversion?",
                     "Marketing Rigs", "Genuine Spare <br/>Parts", "hal-card-placeholder.jpg", 'class="hal-vd__nopic"'):
            self.assertIn(text, html)
        for sample in ("Staggered raised seating", "Fuel capacity", "Vehicle &amp; Drivetrain", "Forward-facing seats",
                       "Upgrade to Recycling Sliding Seat", "premium 7-seater safari vehicle", "gallery-lc7sx-1.jpg",
                       "Built to order", "hal-vd__flag", "hal-vd__thumbs", "data-fancybox", "hal-specchips",
                       "hal-vd__highlights", "hal-count", "hal-optiongrid", 'data-tab="#hal-vd-overview"',
                       'data-tab="#hal-vd-specs"', 'data-tab="#hal-vd-features"'):
            self.assertNotIn(sample, html)
        active = re.findall(r'<a [^>]*hal-tabs__link hal-is-active[^>]*>', html)
        self.assertEqual(len(active), 1)
        self.assertIn('data-tab="#hal-vd-support"', active[0], "the only tab left (page-wide content) is open")
        self.assertNotIn("hal-vd__price", html, "prices are hidden unless Show Price is ticked")
        self.assertIn("hal-card-placeholder.jpg", vehicle.hal_card_image())
        vehicle.write({"seats": 9, "drive_type": "4x4"})
        self.assertEqual([c.value for c in vehicle.hal_chips()], ["9 Seats", "4x4"], "only the quick specs filled in")
        vehicle.show_price = True
        self.assertIn('class="hal-val">On request<', self.url_open(vehicle.website_url).text)
        self.assertIn('class="hal-btn hal-btn--soft hal-btn--upper" href="#"', html, "brochure button without PDF")

    def test_detail_shows_four_key_figures(self):
        """CR27: the Overview tab shows the first 4 key figures of the list (one row of the design's 4 boxes)."""
        vehicle = self._vehicle("HAL Five Figures", overview="<p>Text</p>", highlight_ids=[
            (0, 0, {"sequence": i, "value": str(i), "label": "Figure %s" % i}) for i in range(1, 6)])
        html = self.url_open(vehicle.website_url).text
        for i in range(1, 5):
            self.assertIn("Figure %s" % i, html)
        self.assertNotIn("Figure 5", html)

    def test_detail_shows_the_vehicle_data(self):
        group = self.env.ref("tk_hal_website.vehicle_feature_group_comfort")
        product = self.env["product.template"].create({
            "name": "HAL Option Rack", "list_price": 250, "sale_ok": True, "is_published": True, "taxes_id": [(5, 0, 0)]})
        other = self._vehicle("HAL Sibling", home_description="Sibling text")
        vehicle = self._vehicle(
            "HAL Rich", short_name="RX", price=12500, show_price=True, description="Own summary",
            overview="<p>Own overview</p>", eyebrow="Expedition Build", seats=9,
            highlight_ids=[(0, 0, {"value": "99", "label": "Own figure"})],
            spec_title_1="Engine", spec_line_ids=[(0, 0, {"column": "1", "label": "Power", "value": "150 kW"})],
            feature_ids=[(0, 0, {"group_id": group.id, "name": "Heated seats"})],
            gallery_image_ids=[(0, 0, {"title": "Side view", "image": _jpeg()})],
            option_product_ids=[(6, 0, product.ids)], similar_vehicle_ids=[(6, 0, other.ids)])
        html = self.url_open(vehicle.website_url).text
        for text in ("Own summary", "Own overview", "Expedition Build", "9 Seats", "Own figure", "Engine", "Power",
                     "150 kW", "Heated seats", "HAL Option Rack", "%s 250" % self.website.currency_id.name, "Configure Your RX",
                     "HAL Sibling", "%s 12,500" % vehicle.currency_id.name):
            self.assertIn(text, html)
        for sample in ("Staggered raised seating", "Fuel capacity", "Upgrade to Recycling Sliding Seat",
                       "Forward-facing seats", "LC 5 SXL", "gallery-lc7sx-1.jpg"):
            self.assertNotIn(sample, html)
        self.assertIn('name="option" value="%s"' % product.id, html)
        self.assertIn('name="vehicle" value="%s"' % vehicle.id, html)
        self.assertIn(self.website.hal_img(vehicle.gallery_image_ids, "image"), html)
        self.assertIn('aria-label="Side view"', html)

    def test_spec_template_fills_the_table(self):
        vehicle = self._vehicle("HAL Templated", spec_template_id=self.env.ref("tk_hal_website.spec_template_safari").id)
        vehicle.action_apply_spec_template()
        self.assertEqual(len(vehicle.spec_line_ids), len(D.VEHICLE_SAMPLE_SPECS))
        self.assertEqual(vehicle.spec_title_2, "Body & Capacity")
        vehicle.spec_line_ids.filtered(lambda l: l.label == "Fuel capacity").value = "180 L"
        self.assertIn("180 L", self.url_open(vehicle.website_url).text)

    def test_legacy_url_redirects(self):
        vehicle = self._vehicle("HAL Legacy")
        for old in ("/vehicle-details/%s" % vehicle.id, "/vehicle-details/%s" % self.env["ir.http"]._slug(vehicle),
                    "/vehicles/%s" % vehicle.id, "/vehicles/old-name-%s" % vehicle.id):
            res = self.url_open(old, allow_redirects=False)
            self.assertEqual(res.status_code, 301, old)
            self.assertTrue(res.headers["Location"].endswith(vehicle.website_url), old)
        self.assertEqual(self.url_open("/vehicles/not-a-vehicle").status_code, 404)

    def test_brochures(self):
        vehicle = self._vehicle("HAL Brochure")
        self.assertEqual(vehicle.hal_brochure_url(), "#")
        self.assertEqual(self.url_open("/vehicles/brochure").status_code, 404)
        with self.assertRaises(ValidationError):
            vehicle.brochure = base64.b64encode(b"<html>not a pdf</html>")
        page = self.website.hal_page("vehicles")
        page.write({"veh_brochure": base64.b64encode(PDF), "veh_brochure_filename": "range.pdf"})
        self.assertEqual(vehicle.hal_brochure_url(), "/vehicles/brochure")
        res = self.url_open("%s/brochure" % vehicle.website_url)
        self.assertEqual(res.content, PDF, "falls back to the general brochure")
        vehicle.write({"brochure": base64.b64encode(PDF + b"%own"), "brochure_filename": "own"})
        res = self.url_open(vehicle.hal_brochure_url())
        self.assertEqual(res.headers["Content-Type"], "application/pdf")
        self.assertIn("attachment", res.headers["Content-Disposition"])
        self.assertIn("own.pdf", res.headers["Content-Disposition"])
        self.assertTrue(res.content.endswith(b"%own"))
        vehicle.is_published = False
        self.assertEqual(self.url_open("%s/brochure" % vehicle.website_url).status_code, 404)

    # ---------------------------------------------------------------- compare
    def test_compare_page(self):
        a = self._vehicle("HAL Cmp A", spec_line_ids=[(0, 0, {"column": "1", "label": "Winch", "value": "Yes"})])
        b = self._vehicle("HAL Cmp B", seat_id=self.seat7.id)
        hidden = self.Vehicle.create({"name": "HAL Cmp Hidden", "is_published": False})
        html = self.url_open("/vehicles/compare").text
        self.assertIn("HAL Cmp A", html)
        self.assertIn("hal-compare__table", html)
        html = self.url_open("/vehicles/compare?v=%s&v=%s&v=%s" % (b.id, hidden.id, b.id)).text
        self.assertIn("HAL Cmp B", html)
        self.assertNotIn("HAL Cmp Hidden</a>", html)
        self.assertIn("7 Seater", html)
        html = self.url_open("/vehicles/compare?v=%s&v=%s" % (a.id, b.id)).text
        self.assertIn("Winch", html, "rows are the union of the vehicles' specifications")
        self.assertNotIn("Fuel capacity", html, "CR14: a vehicle without specification never shows the sample")
        self.assertNotIn("hal-compare__price", html, "no price unless Show Price is ticked")
        a.write({"show_price": True, "price": 48000})
        html = self.url_open("/vehicles/compare?v=%s&v=%s" % (a.id, b.id)).text
        self.assertEqual(html.count('class="hal-compare__price"'), 1, "only the vehicle that shows its price")
        self.assertIn("%s 48,000" % a.currency_id.name, html)
        empty = self.url_open("/vehicles/compare?v=").text
        self.assertIn("Choose up to three vehicles", empty)
        self.assertNotIn("hal-compare__table", empty)

    # ---------------------------------------------------------------- security, projects, backend
    def test_visitors_only_read_published_vehicle_content(self):
        group = self.env.ref("tk_hal_website.vehicle_feature_group_comfort")
        hidden = self.Vehicle.create({
            "name": "HAL Secret", "is_published": False,
            "feature_ids": [(0, 0, {"group_id": group.id, "name": "Secret feature"})],
            "spec_line_ids": [(0, 0, {"label": "Secret", "value": "x"})]})
        public = self.env.ref("base.public_user")
        self.assertFalse(self.env["hal.vehicle.feature"].with_user(public).search([("vehicle_id", "=", hidden.id)]))
        self.assertFalse(self.env["hal.spec.line"].with_user(public).search([("vehicle_id", "=", hidden.id)]))
        self.assertFalse(self.env["hal.spec.template"].with_user(public).has_access("read"))

    def test_special_projects(self):
        Project = self.env["hal.special.project"]
        self.assertEqual(len(Project.search([("website_id", "=", self.website.id)])), len(D.SPECIAL_PROJECT_DEFAULTS))
        vehicle = self._vehicle("HAL Ambulance")
        project = Project.search([("website_id", "=", self.website.id)], limit=1)
        project.vehicle_id = vehicle
        self.assertEqual(project.hal_url(), vehicle.website_url)
        with self.assertRaises(ValidationError):
            project.url = "javascript:alert(1)"
        self.assertIn('class="hal-project" href="%s"' % vehicle.website_url, self.url_open("/vehicles").text)
        self.assertEqual(self.url_open(self.website.hal_img(project, "image")).status_code, 200)

    def test_backend_section_forms(self):
        Page = self.env["hal.page"]
        action = Page._hal_open("vehicle_detail", "tk_hal_website.view_hal_page_form_vehicle_detail_tabs")
        self.assertTrue(action["name"].startswith("Vehicle Details · Tabs"), action["name"])
        editor = new_test_user(self.env, "hal_vehicle_editor", groups="base.group_user,tk_hal_website.group_hal_website_editor")
        view = self.env.ref("tk_hal_website.view_hal_vehicle_form")
        arch = self.Vehicle.with_user(editor).get_views([(view.id, "form")])["views"]["form"]["arch"]
        self.assertNotIn('placeholder="%s"' % D.VEHICLE_SAMPLE["eyebrow"], arch, "CR14: no sample shown")
