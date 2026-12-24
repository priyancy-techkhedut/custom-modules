import re
import time
from datetime import timedelta
from urllib.parse import unquote

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

QUOTATION = {
    "full-name": ["Asha Mushi"], "email": ["asha@example.com"], "phone": ["+255 700 000 000"],
    "company": ["Safari Co"], "country": ["Tanzania"], "city": ["Arusha"],
    "interest": ["Safari Vehicle Conversion", "Other"], "quantity": ["2"], "extras": ["Roof Rack", "Winch"],
    "budget": ["USD 50,000 – 100,000"], "timeline": ["Within 3 months"], "financing": ["on"],
    "details": ["Two game viewers.\nWith fridges."], "source": ["Google Search"], "agree": ["on"],
}


@tagged("post_install", "-at_install")
class TestHalForms(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.pages = cls.env["hal.page"].search([("website_id", "=", cls.website.id),
                                                ("key", "in", ("quotation", "financing", "after_sales", "contact"))])
        cls.pages.with_context(active_test=False).item_ids.unlink()   # start from the design's content
        cls.Lead = cls.env["crm.lead"].with_context(active_test=False)
        cls.vehicle = cls.env["hal.vehicle"].create({"name": "HAL Form 7SX", "is_published": True})
        cls.hidden_vehicle = cls.env["hal.vehicle"].create({"name": "HAL Secret", "is_published": False})
        cls.product = cls.env["product.template"].create({"name": "HAL Form Bullbar", "sale_ok": True,
                                                          "is_published": True, "list_price": 100})

    def submit(self, form, values):
        """Post a form as a visitor (JSON-RPC, public user), from a page opened 10 seconds ago."""
        values = dict(values, hal_t=[self.env["hal.form.throttle"]._hal_token(age=10)])
        return self.make_jsonrpc_request("/hal/form/submit", {"form": form, "values": values})

    def post(self, form, values):
        """Post exactly these values (no opening time added)."""
        return self.make_jsonrpc_request("/hal/form/submit", {"form": form, "values": values})

    def leads(self):
        return self.Lead.search([("hal_form", "!=", False)])

    # ---------------------------------------------------------------- lead creation
    def test_quotation_creates_a_lead(self):
        self.website.crm_default_user_id = False
        before = self.leads()
        values = dict(QUOTATION, hal_vehicle=[str(self.vehicle.id)], hal_product=[str(self.product.id)],
                      **{"vehicle-model": ["HAL Form 7SX"]})
        self.assertEqual(self.submit("quotation", values), {"ok": True})
        lead = self.leads() - before
        self.assertEqual(len(lead), 1)
        self.assertEqual((lead.hal_form, lead.contact_name, lead.email_from, lead.partner_name, lead.city),
                         ("quotation", "Asha Mushi", "asha@example.com", "Safari Co", "Arusha"))
        self.assertEqual(lead.country_id, self.env.ref("base.tz"))
        self.assertEqual(lead.name, "Quotation request: Safari Vehicle Conversion, Other")
        self.assertEqual((lead.hal_interest, lead.hal_extras, lead.hal_quantity), ("Safari Vehicle Conversion, Other",
                                                                                   "Roof Rack, Winch", 2))
        self.assertTrue(lead.hal_financing)
        self.assertTrue(lead.hal_consent_date)
        self.assertFalse(lead.user_id, "never assigned to the visitor (public user)")
        self.assertEqual(lead.create_uid, self.env.ref("base.user_root"))
        self.assertEqual((lead.hal_vehicle_id, lead.hal_product_ids), (self.vehicle, self.product))
        self.assertIn(self.env.ref("tk_hal_website.crm_tag_quotation"), lead.tag_ids)
        self.assertEqual(lead.source_id, self.env.ref("tk_hal_website.utm_source_hal_website"))
        self.assertEqual(lead.medium_id, self.env.ref("utm.utm_medium_website"))
        self.assertIn("<p>Two game viewers.</p><p>With fridges.</p>", lead.description)
        self.assertIn("Target delivery", lead.description)
        self.assertIn("Within 3 months", lead.description)

    def test_lead_or_opportunity_follows_the_crm_setting(self):
        self.website.crm_default_team_id = False
        self.website.hal_page("contact").form_team_id = False   # a team set on the form would decide instead
        use_leads = self.env.ref("crm.group_use_lead")
        user_group = self.env.ref("base.group_user")
        user_group.sudo().implied_ids -= use_leads
        self.submit("contact", {"full-name": ["A"], "email": ["a@example.com"], "phone": ["1"], "subject": ["Other"],
                                "message": ["Hi"], "agree": ["on"]})
        self.assertEqual(self.leads().sorted("id")[-1].type, "opportunity")
        user_group.sudo().implied_ids += use_leads
        self.submit("contact", {"full-name": ["B"], "email": ["b@example.com"], "phone": ["1"], "subject": ["Other"],
                                "message": ["Hi"], "agree": ["on"]})
        self.assertEqual(self.leads().sorted("id")[-1].type, "lead")
        # the website's CRM settings (Website > Settings) assign team and salesperson, the team decides the type
        team = self.env["crm.team"].create({"name": "HAL Web Opportunities", "use_leads": False})
        salesman = self.env.ref("base.user_admin")
        self.website.write({"crm_default_team_id": team.id, "crm_default_user_id": salesman.id})
        self.submit("contact", {"full-name": ["C"], "email": ["c@example.com"], "phone": ["1"], "subject": ["Other"],
                                "message": ["Hi"], "agree": ["on"]})
        lead = self.leads().sorted("id")[-1]
        self.assertEqual((lead.type, lead.team_id, lead.user_id), ("opportunity", team, salesman))

    def test_only_visible_records_are_linked(self):
        hidden_product = self.env["product.template"].create({"name": "HAL Hidden", "sale_ok": True,
                                                              "is_published": False})
        values = dict(QUOTATION, hal_vehicle=[str(self.hidden_vehicle.id)], hal_product=[str(hidden_product.id), "x"])
        self.assertTrue(self.submit("quotation", values)["ok"])
        lead = self.leads().sorted("id")[-1]
        self.assertFalse(lead.hal_vehicle_id)
        self.assertFalse(lead.hal_product_ids)

    def test_financing_after_sales_and_contact(self):
        self.submit("financing", {
            "full-name": ["F"], "email": ["f@example.com"], "phone": ["1"], "country": ["Kenya"],
            "contact-method": ["WhatsApp"], "interest": ["Brand New Vehicle"], "details": ["x"], "agree": ["on"],
            "term": ["60 months"], "deposit": ["30 – 50%"], "seating": ["7 Seater"],
            "estimator": ["Price USD 120,000 · Deposit 30% · USD 36,000 · 60 months"]})
        lead = self.leads().sorted("id")[-1]
        self.assertEqual((lead.hal_form, lead.hal_contact_method, lead.hal_term, lead.hal_seating),
                         ("financing", "WhatsApp", "60 months", "7 Seater"))
        self.assertIn("USD 120,000", lead.hal_estimator)
        self.assertFalse(lead.hal_financing, "the financing box was not ticked")

        self.submit("after_sales", {
            "full-name": ["S"], "email": ["s@example.com"], "company": ["Tours"], "phone": ["1"],
            "vehicle-reg": ["T 123 ABC"], "mileage": ["45000"], "subject": ["Warranty Claim"], "message": ["Noise"],
            "agree": ["on"], "vehicle-model": ["LC 7SX"]})
        lead = self.leads().sorted("id")[-1]
        self.assertEqual((lead.hal_form, lead.hal_vehicle_reg, lead.hal_mileage, lead.name),
                         ("after_sales", "T 123 ABC", "45000", "After-sales message: Warranty Claim"))
        self.assertIn(self.env.ref("tk_hal_website.crm_tag_after_sales"), lead.tag_ids)

        office = self.website.hal_offices()[:1]
        team = self.env["crm.team"].create({"name": "HAL Web Team"})
        tag = self.env["crm.tag"].create({"name": "HAL VIP"})
        self.website.hal_page("contact").write({"form_team_id": team.id, "form_tag_ids": [(6, 0, tag.ids)]})
        self.submit("contact", {"full-name": ["C"], "email": ["c@example.com"], "phone": ["1"],
                                "subject": ["Partnership"], "message": ["Hello"], "agree": ["on"],
                                "office": [str(office.id)]})
        lead = self.leads().sorted("id")[-1]
        self.assertEqual((lead.hal_form, lead.team_id, lead.hal_office_id), ("contact", team, office))
        self.assertEqual(lead.tag_ids, self.env.ref("tk_hal_website.crm_tag_contact") | tag)

    # ---------------------------------------------------------------- protection
    def test_country_lists_start_with_the_website_country(self):
        """CR29: the HAL forms preselect the website's country (region, else company), else the backend's choice."""
        def chosen(url, select_id):
            block = re.search(r'id="%s".*?</select>' % select_id, self.url_open(url).text, re.S).group(0)
            return re.findall(r'<option selected="selected">([^<]*)</option>', block)

        forms = (("/request-quotation", "hal-r-country"), ("/financing", "hal-q-country"), ("/contact-us", "hal-c-country"))
        self.website.hal_country_id = self.env.ref("base.ke")
        for url, select_id in forms:
            self.assertEqual(chosen(url, select_id), ["Kenya"], url)
        self.website.hal_country_id = False
        self.website.company_id.country_id = self.env.ref("base.tz")
        for url, select_id in forms:
            self.assertEqual(chosen(url, select_id), ["Tanzania"], url)
        # a country the list does not offer: the backend's choice (the design ticks Tanzania on Financing only)
        self.website.company_id.country_id = self.env.ref("base.fr")
        self.assertEqual(chosen("/financing", "hal-q-country"), ["Tanzania"])
        self.assertEqual(chosen("/contact-us", "hal-c-country"), [])

    def test_validation(self):
        before = self.leads()
        result = self.submit("quotation", dict(QUOTATION, email=["not-an-email"], quantity=["0"], details=[""]))
        self.assertFalse(result["ok"])
        self.assertEqual(set(result["errors"]), {"email", "quantity", "details"})
        result = self.submit("contact", {"full-name": ["C"]})
        self.assertEqual(set(result["errors"]), {"email", "phone", "subject", "message", "agree"})
        self.assertFalse(self.submit("unknown", QUOTATION)["ok"])
        self.post("quotation", "not a dict")          # garbage: dropped like a robot's post
        self.assertEqual(self.leads(), before)

    def test_spam_trap_and_rate_limit(self):
        before = self.leads()
        self.assertEqual(self.submit("quotation", dict(QUOTATION, hal_website_url=["http://spam"])), {"ok": True})
        self.assertEqual(self.leads(), before, "a filled spam trap is silently dropped")
        for _i in range(5):
            self.assertTrue(self.submit("quotation", QUOTATION)["ok"])
        result = self.submit("quotation", QUOTATION)
        self.assertFalse(result["ok"])
        self.assertIn("several forms", result["message"])
        self.assertEqual(len(self.leads() - before), 5)

    def test_signed_opening_time(self):
        """P11: a form must come from a page of the site, opened a few seconds before."""
        Guard = self.env["hal.form.throttle"]
        before = self.leads()
        self.assertEqual(self.post("quotation", QUOTATION), {"ok": True}, "no opening time: a robot")
        forged = "%d.0123456789abcdef01234567" % (time.time() - 60)
        self.assertEqual(self.post("quotation", dict(QUOTATION, hal_t=[forged])), {"ok": True}, "forged signature")
        self.assertEqual(self.leads(), before, "both silently dropped")
        fast = self.post("quotation", dict(QUOTATION, hal_t=[Guard._hal_token()]))
        self.assertFalse(fast["ok"])
        self.assertIn("take a moment", fast["message"])
        old = self.post("quotation", dict(QUOTATION, hal_t=[Guard._hal_token(age=3 * 86400)]))
        self.assertFalse(old["ok"])
        self.assertIn("reload", old["message"])
        self.assertEqual(self.leads(), before)
        self.assertTrue(self.submit("quotation", QUOTATION)["ok"])
        self.assertEqual(len(self.leads() - before), 1)
        for path in ("/request-quotation", "/contact-us", "/financing", "/after-sales-support"):
            token = re.search(r'name="hal_t" value="([^"]+)"', self.url_open(path).text).group(1)
            self.assertEqual(Guard._hal_check_token(token), "fast", "%s: signed when the page is shown" % path)

    def test_visitor_limit(self):
        """P11: at most 5 forms in 10 minutes and 20 a day per visitor (public IP address, stored hashed)."""
        Guard = self.env["hal.form.throttle"]
        for address in ("127.0.0.1", "10.0.0.5", "192.168.1.4", "::1", "not an address", None):
            self.assertFalse(Guard._hal_visitor(address), "%s: not counted (local / proxy)" % address)
        visitor = Guard._hal_visitor("41.59.10.20")
        self.assertTrue(visitor)
        self.assertNotIn("41.59", visitor, "never stored as is")
        self.assertEqual(visitor, Guard._hal_visitor("41.59.10.20"))
        for _i in range(5):
            self.assertTrue(Guard._hal_allowed(visitor))
            Guard._hal_count(visitor)
        self.assertFalse(Guard._hal_allowed(visitor), "5 in 10 minutes")
        self.assertTrue(Guard._hal_allowed(Guard._hal_visitor("41.59.10.21")), "another visitor")
        earlier = fields.Datetime.now() - timedelta(minutes=11)
        Guard.search([("visitor", "=", visitor)]).write({"stamp": earlier})
        self.assertTrue(Guard._hal_allowed(visitor))
        Guard.create([{"visitor": visitor, "stamp": earlier} for _i in range(15)])
        self.assertFalse(Guard._hal_allowed(visitor), "20 a day")
        Guard.search([("visitor", "=", visitor)]).write({"stamp": fields.Datetime.now() - timedelta(days=3)})
        Guard._gc_hal_form_throttle()
        self.assertFalse(Guard.search_count([("visitor", "=", visitor)]), "old entries are removed")

    @mute_logger("odoo.http")
    def test_cross_site_posts_are_refused(self):
        """CSRF: another site can only post a plain HTML form (form-encoded) or a GET; the JSON-RPC
        route refuses both (a JSON post from another site needs a CORS permission Odoo never gives)."""
        before = self.leads()
        values = {"form": "contact", "full-name": "X", "email": "x@example.com", "phone": "1", "subject": "Other",
                  "message": "Hi", "agree": "on"}
        response = self.url_open("/hal/form/submit", data=values)
        self.assertNotEqual(response.status_code, 200)
        self.assertNotEqual(self.url_open("/hal/form/submit").status_code, 200)
        self.assertEqual(self.leads(), before)

    def test_answers_are_escaped_and_bounded(self):
        self.submit("contact", {"full-name": ["<b>X</b>"], "email": ["x@example.com"], "phone": ["1"],
                                "subject": ["<script>alert(1)</script>"], "message": ["<img src=x onerror=alert(1)>"],
                                "agree": ["on"], "city": ["y" * 1000]})
        lead = self.leads().sorted("id")[-1]
        self.assertNotIn("<script>", lead.description)
        self.assertNotIn("<img", lead.description)
        self.assertEqual(len(lead.city), 300)

    def test_visitors_cannot_read_leads(self):
        public = self.env.ref("base.public_user")
        with self.assertRaises(AccessError):
            self.env["crm.lead"].with_user(public).search([])
        with self.assertRaises(AccessError):
            self.website.hal_page("contact").with_user(public).form_tag_ids

    # ---------------------------------------------------------------- pages
    def test_quotation_page_shows_the_design_by_default(self):
        self.env["hal.vehicle"].search([]).write({"is_published": False})
        html = self.url_open("/request-quotation").text
        for text in ("Request<br/>a Quotation", "Build Your Perfect Safari Solution", 'href="tel:+255754888111"',
                     'data-hal-form="quotation"', 'name="hal_website_url"', "Safari Vehicle <br/>Conversion",
                     'value="Other"', "<option>Landrover 7SX</option>", "<option>Not sure yet</option>",
                     "Custom Storage Drawers", "Why Choose Hanspaul Automechs?", "brand-toyota.png", 'alt="Toyota"',
                     "Step 4 of 4", "Submit Request",
                     'data-label="Details" required=""></textarea>'):
            self.assertIn(text, html)
        self.assertNotIn("not wired to a backend", html)

    def test_quotation_prefill(self):
        url = "/request-quotation?vehicle=%s&option=%s&option=Electric+Winch&option=Bogus" % (
            self.vehicle.id, self.product.id)
        html = self.url_open(url).text
        self.assertIn('<option selected="selected">HAL Form 7SX</option>', html)
        self.assertIn('name="hal_vehicle" value="%s"' % self.vehicle.id, html)
        self.assertIn('name="hal_product" value="%s"' % self.product.id, html)
        self.assertIn("Vehicle: HAL Form 7SX\nExtra options: HAL Form Bullbar</textarea>", html, "only real products")
        self.assertEqual(html.count('checked="checked"'), 2, "conversion and accessories cards")
        html = self.url_open("/request-quotation?product=%s" % self.product.id).text
        self.assertIn("Accessories: HAL Form Bullbar</textarea>", html)
        html = self.url_open("/request-quotation?vehicle=%s" % self.hidden_vehicle.id).text
        self.assertNotIn("HAL Secret", html)
        self.assertNotIn('name="hal_vehicle"', html)

    def test_contact_page_shows_the_design_by_default(self):
        html = self.url_open("/contact-us").text
        for text in ("Contact Us", "Our <span>Offices</span>", ">Head Office<", ">Branch<", "Arusha, Tanzania",
                     "HQ, 44 Hanspaul Road<br/>Njiro Industrial Area<br/>Arusha, Tanzania",
                     '<a href="tel:+254713419835">+254 713 419 835</a>', "Mon – Fri\xa0 08:00 – 17:00",
                     "destination=-3.4044619,36.7126719", "maps/dir/?api=1&amp;destination=Xylon+Complex",
                     "Who to <span>Talk To</span>", "Sales &amp; New Builds", 'data-hal-form="contact"',
                     "After-Sales Support", "You get something concrete", "z=15&amp;hl=en&amp;output=embed",
                     "Njiro Industrial Area,<br/>Arusha", "Send Message"):
            self.assertIn(text, html)

    def test_contact_own_content_and_toggles(self):
        page = self.website.hal_page("contact")
        Item = self.env["hal.section.item"]
        Item.create([{"page_id": page.id, "section": "subjects", "title": "Fleet deal"},
                     {"page_id": page.id, "section": "opt_country", "title": "Zambia"}])
        page.write({"show_ct_map": False, "show_ct_departments": False})
        html = self.url_open("/contact-us").text
        self.assertIn('value="Fleet deal"', html)
        self.assertIn("<option>Zambia</option>", html)
        self.assertNotIn('value="Partnership"', html)
        self.assertNotIn("hal-map__card", html)
        self.assertNotIn("hal-deptgrid", html)

    def test_financing_and_after_sales_forms_are_wired(self):
        html = self.url_open("/financing").text
        for text in ('data-hal-form="financing"', 'name="estimator"', "data-hal-estimator-apply",
                     '<option selected="selected">7 Seater</option>', 'value="Email" checked="checked"'):
            self.assertIn(text, html)
        html = self.url_open("/after-sales-support").text
        self.assertIn('data-hal-form="after_sales"', html)
        self.assertIn("Our after-sales team will get back to you shortly.", html)

    def test_website_leads_menu_is_in_crm(self):
        menu = self.env.ref("tk_hal_website.menu_hal_website_leads")
        self.assertEqual(menu.parent_id, self.env.ref("crm.crm_menu_sales"))
        self.assertEqual(menu.action, self.env.ref("tk_hal_website.action_hal_website_leads"))

    def test_backend_section_forms(self):
        Page = self.env["hal.page"]
        for page, view, name in (("quotation", "wizard", "Request Quotation · Request Wizard"),
                                 ("contact", "map", "Contact · Map"),
                                 ("financing", "wizard", "Financing · Request Wizard")):
            action = Page._hal_open(page, "tk_hal_website.view_hal_page_form_%s_%s" % (page, view))
            self.assertTrue(action["name"].startswith(name), action["name"])
        page = self.website.hal_page("quotation")
        page.with_context(hal_section="quotation.wizard").action_hal_reset_section()
        interests = page.opt_interest_item_ids
        self.assertEqual(interests.mapped("subtitle")[-1], "Other")
        self.assertEqual(interests.mapped("value")[0], "conversion")


@tagged("post_install", "-at_install")
class TestHalWhatsapp(HttpCase):
    """CR9: quote buttons offer WhatsApp (click-to-chat) or the online form; WhatsApp creates a CRM lead first."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.site = cls.website.hal_page("global")
        cls.site.site_wa_number = "+255 754 888 111"
        cls.vehicle = cls.env["hal.vehicle"].create({"name": "HAL WA 7SX", "is_published": True,
                                                     "website_id": cls.website.id})

    def submit(self, values):
        values = dict(values, hal_t=[self.env["hal.form.throttle"]._hal_token(age=10)])
        return self.make_jsonrpc_request("/hal/form/submit", {"form": "whatsapp", "values": values})

    def test_whatsapp_enquiry_creates_a_lead_and_opens_the_country_number(self):
        result = self.submit({"full-name": ["Asha Mushi"], "phone": ["+255 700 000 000"],
                              "quote": ["?vehicle=%s" % self.vehicle.id], "page": ["/vehicles"]})
        self.assertTrue(result["ok"])
        url = result["whatsapp_url"]
        self.assertTrue(url.startswith("https://wa.me/255754888111?text="), url)
        self.assertIn("Asha%20Mushi", url)
        self.assertIn("HAL%20WA%207SX", url)
        self.assertIn(self.vehicle.website_url, unquote(url), "the vehicle page is in the message")
        lead = self.env["crm.lead"].search([("hal_form", "=", "whatsapp")], order="id desc", limit=1)
        self.assertEqual(lead.name, "WhatsApp enquiry: HAL WA 7SX")
        self.assertEqual((lead.contact_name, lead.phone, lead.hal_vehicle_id), ("Asha Mushi", "+255 700 000 000",
                                                                               self.vehicle))
        self.assertIn(self.env.ref("tk_hal_website.crm_tag_whatsapp"), lead.tag_ids)

    def test_general_message_and_required_fields(self):
        result = self.submit({"full-name": ["B"], "phone": ["1"], "quote": [""], "page": ["/contact-us"]})
        self.assertIn("I%20would%20like%20a%20quotation.", result["whatsapp_url"])
        result = self.submit({"full-name": [""], "phone": [""]})
        self.assertEqual(set(result["errors"]), {"full-name", "phone"})

    def test_no_number_no_whatsapp(self):
        self.site.site_wa_number = False
        result = self.submit({"full-name": ["B"], "phone": ["1"]})
        self.assertFalse(result["ok"])
        self.assertFalse(self.env["crm.lead"].search_count([("hal_form", "=", "whatsapp"), ("contact_name", "=", "B")]))
        html = self.url_open("/request-quotation").text
        self.assertNotIn("halQuoteModal", html)
        self.assertNotIn("hal-wabox", html)

    def test_switch_turns_whatsapp_off(self):
        self.site.show_site_whatsapp = False
        self.assertFalse(self.submit({"full-name": ["B"], "phone": ["1"]})["ok"])
        html = self.url_open("/request-quotation").text
        self.assertNotIn("halQuoteModal", html)
        self.assertNotIn("hal-wabox", html)

    def test_default_number_is_filled_in(self):
        self.site.site_wa_number = False
        self.env["hal.sample.content"]._hal_load()                  # "Load Design Content"
        self.assertEqual(self.site.site_wa_number, self.env["hal.page"]._hal_default_whatsapp_number(self.website))
        self.assertTrue(self.site.site_wa_title, "the WhatsApp texts are stored, ready to edit")
        self.site.show_site_whatsapp = False
        self.env["hal.sample.content"]._hal_load()
        self.assertFalse(self.site.show_site_whatsapp, "loading again keeps WhatsApp switched off")

    def test_number_must_have_a_country_code(self):
        for bad in ("0754 888 111", "12345", "+255 abc"):
            with self.assertRaises(ValidationError, msg=bad):
                self.site.site_wa_number = bad
        self.site.site_wa_number = "+254 (713) 419-835"

    def test_pop_up_and_boxes(self):
        html = self.url_open(self.vehicle.website_url).text
        self.assertIn('id="halQuoteModal"', html)
        self.assertIn('data-hal-form="whatsapp"', html)
        self.assertIn("How would you like to request your quotation?", html)
        self.assertIn("hal-wabox", self.url_open("/request-quotation").text)
        self.assertIn("hal-wabox", self.url_open("/contact-us").text)
        self.website.hal_page("quotation").show_q_whatsapp = False
        self.website.hal_page("contact").show_ct_whatsapp = False
        self.assertNotIn("hal-wabox", self.url_open("/request-quotation").text)
        self.assertNotIn("hal-wabox", self.url_open("/contact-us").text)
        self.assertIn('id="halQuoteModal"', self.url_open("/contact-us").text, "the quote buttons still ask")

    def test_floating_button(self):
        """CR11: bottom-right WhatsApp button on every page; on a vehicle page it names the vehicle."""
        html = self.url_open("/about-us").text
        self.assertIn("hal-wafloat", html)
        self.assertIn('aria-label="Chat with us on WhatsApp"', html)
        self.assertIn('data-hal-quote="?vehicle=%s"' % self.vehicle.id, self.url_open(self.vehicle.website_url).text)
        self.site.site_wa_float = False
        self.assertNotIn("hal-wafloat", self.url_open("/about-us").text)
        self.site.write({"site_wa_float": True, "show_site_whatsapp": False})
        self.assertNotIn("hal-wafloat", self.url_open("/about-us").text, "only while WhatsApp is offered")

    def test_reset_keeps_the_number(self):
        self.site.write({"site_wa_title": "Own title"})
        self.site.with_context(hal_section="global.whatsapp").action_hal_reset_section()
        self.assertEqual(self.site.site_wa_number, "+255 754 888 111")
        self.assertEqual(self.site.hal_v("site_wa_title"), "How would you like to request your quotation?")

