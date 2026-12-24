import base64
import re
from datetime import date, datetime, timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import mute_logger

from odoo.addons.tk_hal_website.models import hal_booking as booking_module
from odoo.addons.tk_hal_website.models import hal_defaults as D

FRIDAY_8AM = datetime(2026, 10, 9, 5, 0)          # Friday 9 October 2026, 08:00 in Arusha (UTC+3)
VISITOR = {"full-name": ["Asha Mushi"], "email": ["asha@bk-test.example"], "phone": ["+255 700 000 000"],
           "message": ["We are four.\nWe would like to see the fridge."], "agree": ["on"]}


@tagged("post_install", "-at_install")
class TestHalBooking(HttpCase):
    """D5: showroom visits booked on the website, with the settings of each office and the texts of each website."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        cls.website = env["website"].get_current_website()
        env["hal.page"]._hal_ensure_pages(cls.website)
        cls.website.hal_offices().filtered("id").write({"booking_on": False})
        cls.company = cls.website.company_id
        cls.company.email = "info@hal.example"
        cls.page = cls.website.hal_page("booking")
        cls.staff = new_test_user(env, "hal_bk_staff", groups="base.group_user", email="staff@hal.example",
                                  name="Showroom Staff")
        cls.office = env["hal.office"].create({
            "name": "Booking Test", "city_label": "Arusha Showroom", "website_id": cls.website.id,
            "address_inline": "44 Hanspaul Road, Arusha", "email": "arusha@hal.example",
            "phone_ids": [(0, 0, {"number": "+255 700 111 222"})],
            "hours_ids": [
                (0, 0, {"days": "Monday – Friday", "weekday_from": "0", "weekday_to": "4", "hour_from": 8,
                        "hour_to": 12}),
                (0, 0, {"days": "Saturday", "hour_from": 9, "hour_to": 11}),     # weekday read from the text
            ],
            "booking_on": True, "booking_duration": 60, "booking_capacity": 1, "booking_days_ahead": 30,
            "booking_notice_hours": 24, "booking_tz": "Africa/Dar_es_Salaam",
            "booking_user_ids": [(6, 0, cls.staff.ids)],
        })
        cls.vehicle = env["hal.vehicle"].create({"name": "HAL Booking 7SX", "is_published": True,
                                                 "website_id": cls.website.id})
        cls.Booking = env["hal.booking"].sudo()
        cls.Mail = env["mail.mail"].sudo()

    # ---------------------------------------------------------------- helpers
    def _always_open(self, office=None, **vals):
        """Open every day all day, bookable from one hour ahead: free times whenever the test runs."""
        office = office or self.office
        office.hours_ids.unlink()
        office.write({"hours_ids": [(0, 0, {"days": "Every day", "weekday_from": "0", "weekday_to": "6",
                                            "hour_from": 0, "hour_to": 24})],
                      "booking_notice_hours": 1, "booking_days_ahead": 3, **vals})
        return office

    def _slots(self, office=None, after=None):
        """Free local start times of the office (real time), from `after` hours ahead."""
        office = office or self.office
        free = [start for day in sorted(office._hal_free_slots()) for start in office._hal_free_slots()[day]]
        if after:
            limit = fields.Datetime.now() + timedelta(hours=after)
            free = [start for start in free if office._hal_slot_bounds(start)[0] >= limit]
        return free

    def book(self, slot, values=None, office=None):
        values = dict(VISITOR if values is None else values, hal_t=[self.env["hal.form.throttle"]._hal_token(age=10)])
        return self.make_jsonrpc_request("/book-a-visit/submit", {
            "office_id": (office or self.office).id, "slot": slot.strftime("%Y-%m-%d %H:%M"), "values": values})

    def _book_model(self, start, email="neema@bk-test.example", office=None):
        return self.env["hal.booking"].sudo()._hal_book(self.website, office or self.office, start, {
            "name": "Neema", "email": email, "phone": "1", "lang": "en_US"})

    def mails(self, booking):
        return self.Mail.search([("model", "=", "hal.booking"), ("res_id", "=", booking.id)])

    # ---------------------------------------------------------------- free times
    def test_slots_follow_the_opening_hours_and_the_notice(self):
        free = self.office._hal_free_slots(now=FRIDAY_8AM)
        self.assertNotIn(date(2026, 10, 9), free, "24 hours notice: nothing today")
        self.assertEqual([t.strftime("%H:%M") for t in free[date(2026, 10, 10)]], ["09:00", "10:00"],
                         "Saturday 09:00 – 11:00 (weekday read from the text)")
        self.assertNotIn(date(2026, 10, 11), free, "closed on Sunday")
        self.assertEqual([t.strftime("%H:%M") for t in free[date(2026, 10, 12)]], ["08:00", "09:00", "10:00", "11:00"],
                         "the last visit ends at the closing time")
        self.assertEqual(max(free), date(2026, 11, 7), "30 days ahead (8 November is a Sunday)")
        self.office.booking_days_ahead = 3
        self.assertEqual(max(self.office._hal_free_slots(now=FRIDAY_8AM)), date(2026, 10, 12))
        self.office.write({"booking_notice_hours": 0, "booking_duration": 90})
        self.assertEqual([t.strftime("%H:%M") for t in self.office._hal_free_slots(now=FRIDAY_8AM)[date(2026, 10, 9)]],
                         ["08:00", "09:30"], "90 minutes visits from the opening time, ending before 12:00")
        self.office.booking_on = False
        self.assertEqual(self.office._hal_free_slots(now=FRIDAY_8AM), {})

    def test_slots_are_in_the_office_time_zone(self):
        self.office.booking_notice_hours = 0
        now = datetime(2026, 10, 9, 6, 30)            # 09:30 in Arusha, 06:30 in UTC
        friday = date(2026, 10, 9)
        self.assertEqual([t.hour for t in self.office._hal_free_slots(now=now)[friday]], [10, 11])
        self.assertEqual(self.office._hal_slot_bounds(datetime(2026, 10, 9, 10, 0)),
                         (datetime(2026, 10, 9, 7, 0), datetime(2026, 10, 9, 8, 0)), "stored in UTC")
        self.office.booking_tz = "UTC"
        self.assertEqual([t.hour for t in self.office._hal_free_slots(now=now)[friday]], [8, 9, 10, 11])
        self.assertEqual(self.office._hal_slot_bounds(datetime(2026, 10, 9, 10, 0))[0], datetime(2026, 10, 9, 10, 0))

    def test_default_time_zone(self):
        self.company.partner_id.tz = "Africa/Nairobi"
        office = self.env["hal.office"].create({"name": "TZ default", "website_id": self.website.id})
        self.assertEqual(office.booking_tz, "Africa/Nairobi", "the company's time zone")
        self.company.partner_id.tz = False
        self.website.hal_country_id = self.env.ref("base.tz")
        office = self.env["hal.office"].create({"name": "TZ country", "website_id": self.website.id})
        self.assertEqual(office.booking_tz, "Africa/Dar_es_Salaam", "else the website's country")

    def test_closed_dates_and_capacity(self):
        self.office.booking_closed_ids = [(0, 0, {"date_from": "2026-10-12", "date_to": "2026-10-13",
                                                  "reason": "Stock taking"}),
                                          (0, 0, {"date_from": "2026-10-16"})]
        free = self.office._hal_free_slots(now=FRIDAY_8AM)
        for day in (12, 13, 16):
            self.assertNotIn(date(2026, 10, day), free)
        self.assertIn(date(2026, 10, 14), free)
        with self.assertRaises(ValidationError):
            self.office.booking_closed_ids[0].date_to = "2026-10-01"

        self.Booking.create({"name": "A", "email": "a@example.com", "website_id": self.website.id,
                             "office_id": self.office.id, "start": datetime(2026, 10, 14, 6, 0),
                             "stop": datetime(2026, 10, 14, 7, 0)})          # Wednesday 09:00 – 10:00 local
        hours = lambda: [t.hour for t in self.office._hal_free_slots(now=FRIDAY_8AM)[date(2026, 10, 14)]]
        self.assertEqual(hours(), [8, 10, 11], "a full time is not offered")
        self.office.booking_capacity = 2
        self.assertEqual(hours(), [8, 9, 10, 11], "two visits at the same time")
        self.office.booking_capacity = 1
        self.Booking.search([("name", "=", "A")]).state = "cancelled"
        self.assertEqual(hours(), [8, 9, 10, 11], "a cancelled visit frees its time")

    def test_settings_are_checked(self):
        for vals in ({"booking_duration": 5}, {"booking_capacity": 0}, {"booking_days_ahead": 0},
                     {"booking_notice_hours": -1}):
            with self.assertRaises(ValidationError):
                self.office.write(vals)
        with self.assertRaises(ValidationError):
            self.page.bk_reminder_hours = 0
        self.assertFalse(self.office.booking_issue)
        self.office.booking_user_ids = False
        self.assertIn("Nobody receives the visits", self.office.booking_issue)

    # ---------------------------------------------------------------- page and buttons
    def test_page_hidden_while_no_office_takes_visits(self):
        self.office.booking_on = False
        self.assertEqual(self.url_open("/book-a-visit").status_code, 404)
        contact = self.url_open("/contact-us").text
        self.assertNotIn("/book-a-visit", contact)
        self.assertNotIn("hal-office__book", contact)
        vehicle_page = self.url_open(self.vehicle.website_url).text
        self.assertNotIn("/book-a-visit", vehicle_page)
        self.assertEqual(self.make_jsonrpc_request("/book-a-visit/slots", {"office_id": self.office.id})["ok"], False)

    def test_page_and_buttons_when_an_office_takes_visits(self):
        html = self.url_open("/book-a-visit").text
        for text in ("Book a Showroom Visit", "Arusha Showroom", "44 Hanspaul Road, Arusha", "Monday – Friday",
                     self.page.hal_v("bk_step1_title"),
                     'name="hal_t"', 'name="hal_website_url"', "HAL Booking 7SX", 'class="hal-form hal-booking"'):
            self.assertIn(text, html)
        self.assertRegex(html, r'<input type="radio" name="office" value="%s"[^>]*checked' % self.office.id,
                         "the only office is chosen")
        html = self.url_open("/book-a-visit?vehicle=%s" % self.vehicle.id).text
        self.assertRegex(html, r'<option value="%s" selected="selected">HAL Booking 7SX</option>' % self.vehicle.id)
        contact = self.url_open("/contact-us").text
        self.assertIn('<a data-hal-extra="1" class="hal-btn hal-btn--red hal-btn--block hal-office__book" '
                      'href="/book-a-visit?office=%s">' % self.office.id, contact)
        self.assertEqual(contact.count("hal-office__book"), 1, "only under the office that takes visits")
        vehicle_page = self.url_open(self.vehicle.website_url).text
        self.assertIn('<a data-hal-extra="1" class="hal-btn hal-btn--soft hal-btn--upper hal-vd__book" '
                      'href="/book-a-visit?vehicle=%s">Book a Visit to See It' % self.vehicle.id, vehicle_page)
        self.page.write({"bk_vehicle_btn_label": "Come and see it", "bk_hero_title": "Visit Us"})
        self.assertIn("Come and see it", self.url_open(self.vehicle.website_url).text)
        self.assertIn("<h1>Visit Us</h1>", self.url_open("/book-a-visit").text)

    def test_slots_route(self):
        self._always_open()
        days = self.make_jsonrpc_request("/book-a-visit/slots", {"office_id": self.office.id})
        free = self.office._hal_free_slots()
        self.assertTrue(days["ok"])
        self.assertEqual([d["value"] for d in days["days"]], [d.isoformat() for d in sorted(free)])
        first = sorted(free)[0]
        times = self.make_jsonrpc_request("/book-a-visit/slots", {"office_id": self.office.id,
                                                                   "day": first.isoformat()})
        self.assertEqual([s["value"] for s in times["slots"]], [t.strftime("%Y-%m-%d %H:%M") for t in free[first]])
        for params in ({"office_id": self.office.id, "day": "2026-13-45"}, {"office_id": "x"},
                       {"office_id": self.office.id, "day": "<b>"}):
            self.assertFalse(self.make_jsonrpc_request("/book-a-visit/slots", params)["ok"])

    # ---------------------------------------------------------------- booking
    def test_booking_creates_visit_meeting_lead_and_email(self):
        self._always_open()
        self.website.crm_default_user_id = False
        slot = self._slots()[0]
        values = dict(VISITOR, vehicle=[str(self.vehicle.id)])
        result = self.book(slot, values)
        self.assertTrue(result["ok"], result)
        booking = self.Booking.search([("office_id", "=", self.office.id)])
        self.assertEqual(len(booking), 1)
        start, stop = self.office._hal_slot_bounds(slot)
        self.assertEqual((booking.name, booking.email, booking.phone, booking.vehicle_id, booking.state),
                         ("Asha Mushi", "asha@bk-test.example", "+255 700 000 000", self.vehicle, "booked"))
        self.assertEqual((booking.start, booking.stop, booking.website_id), (start, stop, self.website))
        self.assertTrue(booking.consent_date)
        self.assertEqual(result["summary"]["office"], "Arusha Showroom")
        self.assertIn(slot.strftime("%H:%M"), result["summary"]["time"])
        self.assertRegex(booking.cancel_token, r"^[A-Za-z0-9_-]{40,}$")

        lead = booking.lead_id
        self.assertEqual((lead.hal_form, lead.contact_name, lead.email_from, lead.hal_office_id, lead.hal_vehicle_id),
                         ("booking", "Asha Mushi", "asha@bk-test.example", self.office, self.vehicle))
        self.assertIn(self.env.ref("tk_hal_website.crm_tag_booking"), lead.tag_ids)
        self.assertEqual(lead.source_id, self.env.ref("tk_hal_website.utm_source_hal_website"))
        self.assertIn("<p>We are four.</p><p>We would like to see the fridge.</p>", lead.description)
        self.assertIn("Arusha Showroom", lead.description)
        self.assertEqual(lead.hal_booking_ids, booking)
        self.assertFalse(lead.user_id)

        event = booking.event_id
        self.assertEqual((event.start, event.stop, event.opportunity_id, event.user_id),
                         (start, stop, lead, self.staff))
        self.assertEqual(event.partner_ids, self.staff.partner_id)
        self.assertEqual((event.res_model, event.res_id), ("hal.booking", booking.id))
        self.assertEqual(event.location, "44 Hanspaul Road, Arusha")
        self.assertIn("asha@bk-test.example", event.description)
        self.assertIn("HAL Booking 7SX", event.name)

        mail = self.mails(booking)
        self.assertEqual(len(mail), 1)
        when = booking._hal_when("en_US")
        self.assertEqual(mail.subject, "Your showroom visit on %s at %s" % (when["date"], when["time"]))
        self.assertEqual(mail.email_to, '"Asha Mushi" <asha@bk-test.example>')
        self.assertIn("info@hal.example", mail.email_from)
        html = mail.body_html
        for text in ("Dear Asha Mushi,", "Arusha Showroom", "Your visit", "44 Hanspaul Road", "+255 700 111 222",
                     "HAL Booking 7SX", "#E9282B", booking.hal_cancel_url(), "Cancel the visit"):
            self.assertIn(text, html)
        self.assertNotIn(booking.cancel_token, mail.mail_message_id.body, "the chatter does not keep the cancel link")
        self.assertTrue(booking.mail_date)
        ics = mail.attachment_ids
        self.assertEqual((ics.name, ics.mimetype), ("showroom-visit.ics", "text/calendar"))
        content = base64.b64decode(ics.datas).decode()
        self.assertIn("DTSTART:%s" % start.strftime("%Y%m%dT%H%M%SZ"), content)
        self.assertIn("DTEND:%s" % stop.strftime("%Y%m%dT%H%M%SZ"), content)
        self.assertIn("LOCATION:44 Hanspaul Road\\, Arusha", content)
        self.assertTrue(all(len(line.encode()) <= 75 for line in content.split("\r\n")), "folded lines")

    def test_full_time_is_refused(self):
        self._always_open()
        slot = self._slots()[0]
        self.assertTrue(self.book(slot)["ok"])
        result = self.book(slot, dict(VISITOR, email=["juma@bk-test.example"]))
        self.assertFalse(result["ok"])
        self.assertTrue(result["slot_taken"])
        self.assertEqual(self.Booking.search_count([("office_id", "=", self.office.id)]), 1)
        self.assertNotIn(slot, self._slots())
        self.office.booking_capacity = 2
        self.assertTrue(self.book(slot, dict(VISITOR, email=["juma@bk-test.example"]))["ok"])
        # a time that is not offered (not in the opening hours, too soon) is refused too
        self.office.booking_notice_hours = 48
        self.assertTrue(self.book(self._slots()[0] - timedelta(minutes=30))["slot_taken"])
        with self.assertRaises(booking_module.HalBookingError):
            self._book_model(slot)

    def test_upcoming_visits_per_address(self):
        self._always_open()
        slots = self._slots()
        for slot in slots[:booking_module.UPCOMING_PER_EMAIL]:
            self.assertTrue(self.book(slot)["ok"])
        result = self.book(slots[booking_module.UPCOMING_PER_EMAIL])
        self.assertFalse(result["ok"])
        self.assertIn("several visits", result["message"])

    def test_spam_guard_and_validation(self):
        self._always_open()
        slot = self._slots()[0].strftime("%Y-%m-%d %H:%M")
        post = lambda values: self.make_jsonrpc_request("/book-a-visit/submit", {
            "office_id": self.office.id, "slot": slot, "values": values})
        self.assertEqual(post(VISITOR), {"ok": True}, "no signed opening time: dropped silently")
        token = [self.env["hal.form.throttle"]._hal_token(age=10)]
        self.assertEqual(post(dict(VISITOR, hal_t=token, hal_website_url=["http://spam.example"])), {"ok": True},
                         "spam trap filled: dropped silently")
        self.assertFalse(self.Booking.search([("office_id", "=", self.office.id)]))
        fast = post(dict(VISITOR, hal_t=[self.env["hal.form.throttle"]._hal_token(age=0)]))
        self.assertIn("take a moment", fast["message"])
        bad = post(dict(VISITOR, hal_t=token, email=["not-an-email"], agree=[], vehicle=["999999"]))
        self.assertFalse(bad["ok"])
        self.assertEqual(set(bad["errors"]), {"email", "agree", "vehicle"})
        hidden = self.env["hal.vehicle"].create({"name": "HAL Secret", "is_published": False})
        self.assertIn("vehicle", post(dict(VISITOR, hal_t=token, vehicle=[str(hidden.id)]))["errors"])
        self.assertTrue(post(dict(VISITOR, hal_t=token))["ok"], "the same answers, correct: booked")
        for wrong in ("2026-10-09", "tomorrow", "2026-02-30 10:00"):
            result = self.make_jsonrpc_request("/book-a-visit/submit", {
                "office_id": self.office.id, "slot": wrong, "values": dict(VISITOR, hal_t=token)})
            self.assertTrue(result["slot_taken"], wrong)
        self.assertEqual(self.Booking.search_count([("office_id", "=", self.office.id)]), 1)

    def test_visitors_cannot_read_the_visits(self):
        self._always_open()
        self._book_model(self._slots()[0])
        public = self.env.ref("base.public_user")
        portal = new_test_user(self.env, "hal_bk_portal", groups="base.group_portal")
        for user in (public, portal):
            with self.assertRaises(AccessError):
                self.env["hal.booking"].with_user(user).search([])

    def test_an_email_problem_never_blocks_the_booking(self):
        self._always_open()
        with mute_logger("odoo.addons.tk_hal_website.models.hal_booking"):
            self.patch(type(self.env["hal.booking"]), "_hal_ics", lambda self: 1 / 0)
            result = self.book(self._slots()[0])
        self.assertTrue(result["ok"])
        booking = self.Booking.search([("office_id", "=", self.office.id)])
        self.assertTrue(booking.lead_id and booking.event_id)
        self.assertFalse(self.mails(booking))

    def test_own_texts_and_switched_off_email(self):
        self._always_open()
        self.page.write({"form_ack_subject": "See you at {office}, {name}",
                         "form_ack_body": "<p>{name}: {date} {time} on {website} ({company})</p>"})
        self.book(self._slots()[0], dict(VISITOR, **{"full-name": ["<b>Bad</b>\nBcc: x@evil.example"]}))
        booking = self.Booking.search([("office_id", "=", self.office.id)])
        mail = self.mails(booking)
        self.assertEqual(mail.subject, "See you at Arusha Showroom, <b>Bad</b> Bcc: x@evil.example")
        self.assertIn("&lt;b&gt;Bad&lt;/b&gt; Bcc: x@evil.example: %s" % booking._hal_when("en_US")["date"],
                      mail.body_html)
        self.assertIn("on %s (%s)" % (self.website.name, self.company.name), mail.body_html)
        self.page.with_context(hal_section="booking.ackmail").action_hal_reset_section()
        self.assertEqual(self.page.form_ack_subject, D.FIELD_DEFAULTS["booking"]["form_ack_subject"])
        self.page.form_ack_send = False
        self.book(self._slots()[0], dict(VISITOR, email=["juma@bk-test.example"]))
        other = self.Booking.search([("email", "=", "juma@bk-test.example")])
        self.assertTrue(other)
        self.assertFalse(self.mails(other))

    # ---------------------------------------------------------------- cancel
    def test_cancel_link(self):
        self._always_open()
        slot = self._slots()[0]
        self.book(slot)
        booking = self.Booking.search([("office_id", "=", self.office.id)])
        url = "/book-a-visit/cancel/%s" % booking.cancel_token
        res = self.url_open(url)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.headers.get("Referrer-Policy"), "no-referrer")
        self.assertIn("Cancel My Visit", res.text)
        self.assertIn("Arusha Showroom", res.text)
        self.assertEqual(booking.state, "booked", "opening the link does not cancel")
        csrf = re.search(r'name="csrf_token" value="([^"]+)"', res.text).group(1)
        res = self.url_open(url, data={"csrf_token": csrf})
        self.assertIn(D.FIELD_DEFAULTS["booking"]["bk_cancelled_text"], res.text)
        self.assertEqual(booking.state, "cancelled")
        self.assertTrue(booking.cancel_date)
        self.assertFalse(booking.event_id.active, "the meeting is archived")
        cancelled = lambda record: record.message_ids.filtered(lambda m: "The visitor cancelled" in (m.body or ""))
        self.assertTrue(cancelled(booking.lead_id), "noted on the lead")
        self.assertIn(self.staff.partner_id, cancelled(booking).partner_ids, "the staff are told")
        self.assertIn(slot, self._slots(), "the time is free again")
        self.assertIn("already cancelled", self.url_open(url).text)
        self.assertEqual(self.url_open("/book-a-visit/cancel/%s" % ("x" * 43)).status_code, 404)
        self.assertEqual(self.url_open("/book-a-visit/cancel/%s" % booking.cancel_token[:-1]).status_code, 404)

    def test_staff_cancel_and_done(self):
        self._always_open()
        first, second = self._slots()[:2]
        visit = self._book_model(first)
        visit.with_user(self.staff).action_hal_done()
        self.assertEqual(visit.state, "done")
        with self.assertRaises(UserError):
            visit.action_hal_cancel()
        visit.action_hal_reset()
        visit.with_user(self.staff).action_hal_cancel()
        self.assertEqual(visit.state, "cancelled")
        self.assertFalse(visit.event_id.active)
        self.assertIn(first, self._slots())
        self.assertTrue(self._book_model(second, email="juma@bk-test.example").hal_can_cancel())
        with self.assertRaises(UserError):
            visit.action_hal_cancel()

    def test_staff_cancel_tells_the_visitor(self):
        """A coming visit cancelled in the backend: the visitor gets the cancellation email (no cancel link, no
        calendar file, a link to book again); a visitor who cancels online gets none; the switch stops it."""
        self._always_open()
        first, second, third = self._slots()[:3]
        visit = self._book_model(first)
        visit.with_user(self.staff).action_hal_cancel()
        mail = self.mails(visit).filtered(lambda m: m.subject.endswith("is cancelled"))
        self.assertEqual(len(mail), 1)
        self.assertTrue(mail.subject.startswith("Your showroom visit on "))
        self.assertIn("Dear Neema,", mail.body_html)
        self.assertIn("Book a new visit", mail.body_html)
        self.assertIn("/book-a-visit", mail.body_html)
        self.assertNotIn(visit.cancel_token, mail.body_html, "no cancel link in a cancelled visit's email")
        self.assertFalse(mail.attachment_ids, "no calendar file")
        online = self._book_model(second, email="juma@bk-test.example")
        online._hal_cancel(by_visitor=True)
        self.assertFalse(self.mails(online).filtered(lambda m: m.subject.endswith("is cancelled")))
        self.website.hal_page("booking").bk_cancel_mail_on = False
        quiet = self._book_model(third, email="asha@bk-test.example")
        quiet.action_hal_cancel()
        self.assertFalse(self.mails(quiet).filtered(lambda m: m.subject.endswith("is cancelled")))
        self.assertEqual(quiet.state, "cancelled")

    # ---------------------------------------------------------------- reminder
    def test_reminder_sent_once(self):
        self._always_open(booking_days_ahead=4)
        start = self._slots(after=30)[0]
        visit = self._book_model(start)
        late = self._book_model(self._slots()[0], email="late@bk-test.example")     # booked inside the 24 hours
        Booking = self.env["hal.booking"]
        Booking._cron_hal_booking_reminder(now=visit.start - timedelta(hours=25))
        self.assertFalse(visit.reminder_date, "too early")
        Booking._cron_hal_booking_reminder(now=visit.start - timedelta(hours=23))
        self.assertTrue(visit.reminder_date)
        reminders = self.mails(visit).filtered(lambda m: m.subject.startswith("Reminder:"))
        self.assertEqual(len(reminders), 1)
        self.assertIn(visit.hal_cancel_url(), reminders.body_html)
        Booking._cron_hal_booking_reminder(now=visit.start - timedelta(hours=22))
        self.assertEqual(len(self.mails(visit).filtered(lambda m: m.subject.startswith("Reminder:"))), 1, "once")
        Booking._cron_hal_booking_reminder()
        self.assertFalse(late.reminder_date, "a visit booked inside the reminder time only gets the confirmation")

    def test_reminder_switched_off_or_cancelled(self):
        self._always_open(booking_days_ahead=4)
        slots = self._slots(after=30)
        visit = self._book_model(slots[0])
        cancelled = self._book_model(slots[1], email="juma@bk-test.example")
        cancelled._hal_cancel()
        self.page.bk_reminder_on = False
        self.env["hal.booking"]._cron_hal_booking_reminder(now=visit.start - timedelta(hours=23))
        self.assertFalse(visit.reminder_date)
        self.page.bk_reminder_on = True
        self.env["hal.booking"]._cron_hal_booking_reminder(now=visit.start - timedelta(hours=23))
        self.assertTrue(visit.reminder_date)
        self.assertFalse(cancelled.reminder_date)

    # ---------------------------------------------------------------- websites
    def test_each_website_has_its_offices_and_visits(self):
        env = self.env
        self.website.hal_country_id = env.ref("base.tz")
        ke_company = env["res.company"].create({"name": "HAL Kenya (booking test)", "email": "ke@hal.example",
                                                "country_id": env.ref("base.ke").id})
        env.user.company_ids |= ke_company
        ke_site = env["website"].create({"name": "HAL Kenya (booking test)", "company_id": ke_company.id,
                                         "hal_country_id": env.ref("base.ke").id, "sequence": 50})
        ke_office = self._always_open(env["hal.office"].create({
            "name": "Nairobi Test", "city_label": "Nairobi Showroom", "website_id": ke_site.id,
            "booking_on": True, "booking_tz": "Africa/Nairobi"}))
        self._always_open()
        self.assertEqual(self.website.hal_booking_offices(), self.office)
        self.assertEqual(ke_site.hal_booking_offices(), ke_office)
        self.assertEqual(ke_office.booking_tz, "Africa/Nairobi")
        # on the Tanzania website, the Kenya office is not offered
        self.assertFalse(self.make_jsonrpc_request("/book-a-visit/slots", {"office_id": ke_office.id})["ok"])
        self.assertFalse(self.book(self._slots(ke_office)[0], office=ke_office)["ok"])
        self.assertNotIn("Nairobi Showroom", self.url_open("/book-a-visit").text)
        ke_visit = self.env["hal.booking"].sudo()._hal_book(ke_site, ke_office, self._slots(ke_office)[0], {
            "name": "Wanjiru", "email": "wanjiru@bk-test.example", "phone": "1"})
        self.assertEqual(ke_visit.lead_id.company_id, ke_company)
        self.assertEqual(self.url_open("/book-a-visit/cancel/%s" % ke_visit.cancel_token).status_code, 404,
                         "the cancel link works on its own website only")
        # the Kenya website
        self.url_open("/hal/region/%s?path=/" % ke_site.id)
        html = self.url_open("/book-a-visit").text
        self.assertIn("Nairobi Showroom", html)
        self.assertNotIn("Arusha Showroom", html)
        self.assertEqual(self.url_open("/book-a-visit/cancel/%s" % ke_visit.cancel_token).status_code, 200)
