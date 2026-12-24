from unittest.mock import patch

from odoo.exceptions import ValidationError
from odoo.tests import HttpCase, tagged
from odoo.tools import mute_logger

from odoo.addons.tk_hal_website.models import crm_lead as lead_module
from odoo.addons.tk_hal_website.models import hal_defaults as D
from odoo.addons.tk_hal_website.tests.test_forms import QUOTATION

CONTACT = {"full-name": ["Asha Mushi"], "email": ["asha@example.com"], "phone": ["+255 700 000 000"],
           "subject": ["Spare parts"], "message": ["Do you have a winch?\nFor a LC 79."], "city": ["Arusha"],
           "agree": ["on"]}
FINANCING = {"full-name": ["Juma"], "email": ["juma@example.com"], "phone": ["1"], "country": ["Kenya"],
             "contact-method": ["Email"], "interest": ["Brand New Vehicle"], "details": ["x"], "agree": ["on"]}
AFTER_SALES = {"full-name": ["Neema"], "email": ["neema@example.com"], "company": ["Tours"], "phone": ["1"],
               "vehicle-reg": ["T 123 ABC"], "mileage": ["45000"], "subject": ["Warranty Claim"],
               "message": ["Noise"], "agree": ["on"]}


@tagged("post_install", "-at_install")
class TestHalFormEmails(HttpCase):
    """D2: confirmation email of the website forms, with texts per form and website."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].get_current_website()
        cls.env["hal.page"]._hal_ensure_pages(cls.website)
        cls.company = cls.website.company_id
        cls.company.email = "info@hal.example"
        cls.contact = cls.website.hal_page("contact")
        cls.Lead = cls.env["crm.lead"].with_context(active_test=False)
        cls.Mail = cls.env["mail.mail"].sudo()

    def submit(self, form, values):
        values = dict(values, hal_t=[self.env["hal.form.throttle"]._hal_token(age=10)])
        return self.make_jsonrpc_request("/hal/form/submit", {"form": form, "values": values})

    def last_lead(self):
        return self.Lead.search([("hal_form", "!=", False)], order="id desc", limit=1)

    def mails(self, lead):
        return self.Mail.search([("model", "=", "crm.lead"), ("res_id", "=", lead.id)])

    def test_confirmation_in_the_hal_layout(self):
        self.assertTrue(self.submit("contact", CONTACT)["ok"])
        lead = self.last_lead()
        mail = self.mails(lead)
        self.assertEqual(len(mail), 1)
        self.assertEqual(mail.subject, "Thank you for contacting HAL")
        self.assertEqual(mail.email_to, '"Asha Mushi" <asha@example.com>')
        self.assertIn("info@hal.example", mail.email_from)
        self.assertIn("info@hal.example", mail.reply_to)
        self.assertEqual(mail.author_id, self.company.partner_id)
        html = mail.body_html
        for text in ("Dear Asha Mushi,", "Thank you for contacting Hanspaul Automechs", "Your request", "Spare parts",
                     "Arusha", "#E9282B", "Visit our website", 'src="%s/hal/img/' % self.website.get_base_url()):
            self.assertIn(text, html)
        self.assertNotIn("Do you have a winch", html, "the visitor's own message is not repeated")
        self.assertNotIn("{name}", html)
        self.assertTrue(lead.hal_ack_date)
        self.assertIn(mail.mail_message_id, lead.message_ids, "the email is kept on the lead's chatter")
        self.assertIn("Dear Asha Mushi,", mail.mail_message_id.body)
        self.assertNotIn("Visit our website", mail.mail_message_id.body, "the chatter shows the text, not the layout")

    def test_each_form_has_its_own_email(self):
        for form, values in (("quotation", QUOTATION), ("financing", FINANCING), ("after_sales", AFTER_SALES)):
            self.submit(form, values)
            mail = self.mails(self.last_lead())
            self.assertEqual(mail.subject, D.ACK_DEFAULTS[form][0], form)

    def test_own_texts_and_placeholders(self):
        self.contact.write({"form_ack_subject": "Hello {name} from {company}",
                            "form_ack_body": "<p>We got your {form} on {website}.</p>",
                            "form_ack_answers": False, "form_ack_reply_to": "sales@hal.example"})
        self.submit("contact", CONTACT)
        mail = self.mails(self.last_lead())
        self.assertEqual(mail.subject, "Hello Asha Mushi from %s" % self.company.name)
        self.assertIn("We got your Contact message on %s." % self.website.name, mail.body_html)
        self.assertNotIn("Your request", mail.body_html, "answers switched off")
        self.assertEqual(mail.reply_to, "sales@hal.example")

    def test_switched_off(self):
        self.contact.form_ack_send = False
        self.submit("contact", CONTACT)
        lead = self.last_lead()
        self.assertEqual(lead.email_from, "asha@example.com")
        self.assertFalse(self.mails(lead))
        self.assertFalse(lead.hal_ack_date)

    def test_the_name_is_escaped_and_kept_on_one_line(self):
        self.contact.form_ack_subject = "Hello {name}"
        self.submit("contact", dict(CONTACT, **{"full-name": ["<b>Bad</b>\nBcc: x@evil.example"]}))
        mail = self.mails(self.last_lead())
        self.assertNotIn("<b>Bad</b>", mail.body_html)
        self.assertIn("&lt;b&gt;Bad&lt;/b&gt; Bcc: x@evil.example", mail.body_html)
        self.assertNotIn("\n", mail.subject)
        self.assertNotIn("\n", mail.email_to)

    def test_daily_limit_per_address(self):
        for _i in range(lead_module.ACK_DAILY_LIMIT + 1):
            self.submit("contact", CONTACT)
        leads = self.Lead.search([("email_from", "=", "asha@example.com")])
        self.assertEqual(len(leads), lead_module.ACK_DAILY_LIMIT + 1, "every request is still saved")
        self.assertEqual(len(self.Mail.search([("model", "=", "crm.lead"), ("res_id", "in", leads.ids)])),
                         lead_module.ACK_DAILY_LIMIT)

    def test_blacklisted_address(self):
        self.env["mail.blacklist"].sudo().create({"email": "asha@example.com"})
        self.submit("contact", CONTACT)
        self.assertFalse(self.mails(self.last_lead()))

    def test_an_email_problem_never_blocks_the_form(self):
        with patch.object(type(self.env["crm.lead"]), "_hal_send_confirmation", side_effect=ValueError("boom")), \
                mute_logger("odoo.addons.tk_hal_website.controllers.forms"):
            result = self.submit("contact", CONTACT)
        self.assertTrue(result["ok"])
        self.assertEqual(self.last_lead().email_from, "asha@example.com")

    def test_reply_to_is_checked(self):
        with self.assertRaises(ValidationError):
            self.contact.form_ack_reply_to = "not an email"

    def test_reset_puts_back_the_default_email(self):
        self.contact.write({"form_ack_subject": "Own subject", "form_ack_send": False})
        self.contact.with_context(hal_section="contact.ackmail").action_hal_reset_section()
        self.assertEqual(self.contact.form_ack_subject, D.ACK_DEFAULTS["contact"][0])
        self.assertTrue(self.contact.form_ack_send)

    def test_settings_warn_without_company_email(self):
        self.assertFalse(self.contact.form_ack_no_sender)
        self.company.email = False
        self.contact.invalidate_recordset(["form_ack_no_sender"])
        expected = not (self.company.email_formatted or self.env["ir.mail_server"]._get_default_from_address())
        self.assertEqual(self.contact.form_ack_no_sender, expected)
