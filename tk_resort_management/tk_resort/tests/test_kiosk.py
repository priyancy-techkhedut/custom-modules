# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
import base64
import io
import time
from datetime import timedelta

from PIL import Image

from odoo.exceptions import UserError, ValidationError
from odoo.tests import HttpCase, tagged

from odoo.addons.tk_resort.models.frontdesk.tk_resort_checkin import FIND_LIMIT

from .common import TkResortFolioCase


def png(size=(40, 20)):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'white').save(buffer, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode()


CARD = {'document_type': 'passport', 'document_number': 'X1234567', 'nationality': 'pt', 'document_country': 'PT',
        'birthdate': '1988-05-02', 'document_expiry': '2031-01-31', 'arriving_from': 'Lisbon', 'purpose': 'leisure',
        'marketing_consent': True, 'email': 'ines@example.com', 'signature': png(), 'document_image': png((80, 50))}


@tagged('post_install', '-at_install', 'tk_resort')
class TestKiosk(TkResortFolioCase):
    """Ines arrives today in R-1 and checks herself in at the lobby kiosk."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.kiosk = cls.env['tk.resort.kiosk'].create({'name': 'Lobby', 'property_id': cls.property.id})

    def setUp(self):
        super().setUp()
        self.stay = self.book(start=0, nights=2, unit=self.room_1)
        self.number = self.stay.name.split('/')[-1]

    def test_the_kiosk_shows_who_can_check_in(self):
        self.assertEqual(self.kiosk.business_date, self.today)
        self.assertEqual(self.kiosk.arrival_count, 1)
        self.book(start=1, nights=1, unit=self.room_2)
        self.kiosk.invalidate_recordset(['arrival_count'])
        self.assertEqual(self.kiosk.arrival_count, 1, "tomorrow's arrival waits for the night audit")

    def test_finding_the_booking(self):
        self.assertEqual(self.kiosk._tk_find('duarte', self.stay.name), self.stay)
        self.assertEqual(self.kiosk._tk_find('Duarte', self.number), self.stay, "the number alone")
        with self.assertUserError('could not find'):
            self.kiosk._tk_find('Smith', self.number)
        later = self.book(start=3, nights=1, unit=self.room_2)
        with self.assertUserError('could not find'):
            self.kiosk._tk_find('Duarte', later.name)
        with self.assertUserError('last name and your booking number'):
            self.kiosk._tk_find('D', '1')
        self.kiosk.failed_count = FIND_LIMIT
        with self.assertUserError('see the front desk'):
            self.kiosk._tk_find('Duarte', self.number)

    def test_the_key_of_a_stay(self):
        key = self.kiosk._tk_stay_key(self.stay)
        self.assertEqual(self.kiosk._tk_stay(self.stay.id, key), self.stay)
        with self.assertUserError('expired'):
            self.kiosk._tk_stay(self.stay.id, key[:-1] + ('0' if key[-1] != '0' else '1'))
        other = self.env['tk.resort.kiosk'].create({'name': 'Pool', 'property_id': self.property.id})
        with self.assertUserError('expired'):
            other._tk_stay(self.stay.id, key)
        self.property.business_date += timedelta(days=1)
        with self.assertUserError('expired'):
            self.kiosk._tk_stay(self.stay.id, key)

    def test_the_card(self):
        self.property.tk_registration_definition = [{'name': 'visa', 'string': 'Visa number', 'type': 'char'}]
        payload = self.stay._tk_checkin_payload()
        self.assertEqual((payload['stay']['guest'], payload['stay']['arrival_today']), ('Ines Duarte', True))
        self.assertEqual([q['name'] for q in payload['questions']], ['visa'])
        self.assertIn(['PT', 'Portugal'], payload['countries'])
        with self.assertRaises(ValidationError):
            self.stay._tk_checkin_register(dict(CARD, document_number=''), 'kiosk')
        with self.assertRaises(ValidationError):
            self.stay._tk_checkin_register(dict(CARD, signature=None), 'kiosk')
        with self.assertRaises(ValidationError):
            self.stay._tk_checkin_register(dict(CARD, signature='data:image/png;base64,bm90IGFuIGltYWdl'), 'kiosk')
        card = self.stay._tk_checkin_register(dict(CARD, details={'visa': 'V-77', 'hack': 'x'}), 'kiosk')
        self.assertTrue(card.is_complete)
        self.assertEqual((card.nationality_id.code, card.document_number, str(card.birthdate)), ('PT', 'X1234567', '1988-05-02'))
        self.assertEqual(dict(card.details), {'visa': 'V-77'}, "only the property's questions")
        self.assertTrue(card.signed_on and card.document_image)
        self.assertTrue(self.stay.registration_complete)
        self.assertEqual(self.stay._tk_checkin_payload()['card']['signed'], True)

    def test_checking_in(self):
        self.property.tk_require_registration = True
        result = self.stay._tk_self_check_in('kiosk')
        self.assertFalse(result['done'], "the card first")
        self.assertEqual(self.stay.state, 'confirmed')
        self.assertTrue(self.stay.activity_ids, "the desk is told")
        self.stay._tk_checkin_register(CARD, 'kiosk')
        result = self.stay._tk_self_check_in('kiosk')
        self.assertEqual((result['done'], result['units']), (True, 'R-1'))
        self.assertEqual((self.stay.state, result['pass']), ('checked_in', self.stay.tk_pass_token))
        self.assertEqual(self.stay._tk_self_check_in('kiosk')['done'], True, "twice is fine")

    def test_a_room_not_ready(self):
        self.property.tk_checkin_ready_only = True
        self.room_1._tk_set_hk_state('dirty')
        self.stay._tk_checkin_register(CARD, 'kiosk')
        result = self.stay._tk_self_check_in('kiosk')
        self.assertFalse(result['done'])
        self.assertIn('being prepared', result['message'])
        self.assertEqual(self.stay.state, 'confirmed')

    def test_paying_before_check_in(self):
        payment = self.stay._tk_checkin_payment()
        self.assertEqual((payment['due'], payment['url']), (200.0, False), "no online payment: paid at the desk")
        self.env['payment.provider'].create({'name': 'Card', 'code': 'none', 'state': 'test',
                                             'company_id': self.env.company.id})
        payment = self.stay._tk_checkin_payment()
        self.assertIn('/my/invoices/', payment['url'])
        deposit = self.stay.folio_ids.invoice_ids
        self.assertEqual((deposit.tk_is_deposit, deposit.amount_total), (True, 200.0))
        self.assertEqual(self.stay._tk_checkin_payment()['url'], payment['url'], "the same invoice")
        self.env['account.payment.register'].with_context(active_model='account.move', active_ids=deposit.ids).create(
            {'journal_id': self.bank.id})._create_payments()
        payment = self.stay._tk_checkin_payment()
        self.assertEqual((payment['due'], payment['paid'], payment['url']), (0.0, True, False))


KIOSK_FLOW = """
(async () => {
    const wait = async (selector, text) => {
        for (let i = 0; i < 300; i++) {
            const el = [...document.querySelectorAll(selector)].find((e) => !text || e.textContent.includes(text));
            if (el) { return el; }
            await new Promise((r) => setTimeout(r, 100));
        }
        throw new Error(`Not found: ${selector} ${text || ''}`);
    };
    const type = async (selector, value, event = "input") => {
        const el = await wait(selector);
        el.value = value;
        el.dispatchEvent(new Event(event, { bubbles: true }));
    };
    const click = async (selector, text) => (await wait(selector, text)).click();
    try {
        await type("#tk_last_name", "Okafor");
        await type("#tk_reference", "%(number)s");
        await click(".o_tk_checkin_next", "Find my booking");
        await wait("h1", "Hello Sam Okafor");
        await click(".o_tk_checkin_next", "That's me");
        await type(".o_tk_doc_number", "A9876543");
        await type(".o_tk_nationality", "NG", "change");
        await click(".o_tk_checkin_next", "Continue");
        await wait("h1", "A few details");
        await click(".o_tk_checkin_next", "Continue");
        const canvas = await wait(".o_tk_signature canvas");
        const box = canvas.getBoundingClientRect();
        const at = (x, y) => ({ bubbles: true, clientX: box.left + x, clientY: box.top + y, pointerId: 1 });
        canvas.dispatchEvent(new PointerEvent("pointerdown", at(20, 30)));
        for (const [x, y] of [[60, 80], [120, 40], [180, 100], [240, 60]]) {
            canvas.dispatchEvent(new PointerEvent("pointermove", at(x, y)));
        }
        canvas.dispatchEvent(new PointerEvent("pointerup", at(240, 60)));
        await click("#tk_accept");
        await click(".o_tk_checkin_next", "Sign and check in");
        await wait(".o_tk_checkin_room", "%(unit)s");
        console.log("test successful");
    } catch (error) {
        console.error(error.message);
    }
})();
"""

MRZ_LIBRARY = """
(async () => {
    try {
        const reader = odoo.loader.modules.get("@tk_resort/frontdesk/checkin/mrz/mrz_reader");
        const { extractMrz } = odoo.loader.modules.get("@tk_resort/frontdesk/checkin/mrz/mrz_extract");
        const { ISO3_TO_ISO2 } = odoo.loader.modules.get("@tk_resort/frontdesk/checkin/mrz/iso3");
        const lib = "/tk_resort/static/lib/mrz";
        await reader.loadMrzLibs(lib);
        // the specimen of ICAO Doc 9303, read with a stray character and a missing filler
        const best = extractMrz("P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<\\nL898902C36UTO7408122F1204159ZE184226B<<<<<10 .\\n", window.MRZ.parse);
        const card = reader.mrzToCard(best.result);
        if (!best.allChecksOk || card.document_number !== "L898902C3" || card.birthdate !== "1974-08-12"
                || card.document_expiry !== "2012-04-15" || card.document_type !== "passport"
                || card.name !== "ANNA MARIA ERIKSSON" || ISO3_TO_ISO2.DEU !== "DE" || ISO3_TO_ISO2.D !== "DE") {
            throw new Error("MRZ parsed wrongly: " + JSON.stringify(card));
        }
        const worker = await reader.createMrzWorker(lib);   // the WebAssembly core and the MRZ model load
        const canvas = Object.assign(document.createElement("canvas"), { width: 1000, height: 140 });
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#fff";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = "#000";
        ctx.font = "30px monospace";
        ctx.fillText("P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<", 20, 55);
        ctx.fillText("L898902C36UTO7408122F1204159ZE184226B<<<<<10", 20, 110);
        const started = performance.now();
        const reading = await reader.readMrz(worker, canvas);   // the engine runs (any font, any result)
        if (typeof reading.ok !== "boolean") {
            throw new Error("The reader did not answer");
        }
        console.log(`MRZ engine ran in ${Math.round(performance.now() - started)} ms, read: ${reading.ok}`);
        await worker.terminate();
        console.log("test successful");
    } catch (error) {
        console.error(error.message || String(error));
    }
})();
"""


@tagged('post_install', '-at_install', 'tk_resort')
class TestKioskInBrowser(HttpCase):
    """Phase 7 exit, second half: a guest checks in on the kiosk in under 2 minutes."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.prop = cls.env['tk.resort.property'].create({'name': 'Kiosk Cove', 'code': 'KSK',
                                                         'tk_require_registration': True})
        unit_type = cls.env['tk.resort.unit.type'].create({'name': 'Cove Room', 'code': 'CVR', 'property_id': cls.prop.id})
        cls.unit = cls.env['tk.resort.unit'].create({'name': 'CV-7', 'unit_type_id': unit_type.id})
        plan = cls.env['tk.resort.rate.plan'].create({'name': 'Cove Rate', 'code': 'CVE', 'property_id': cls.prop.id,
                                                      'price_ids': [(0, 0, {'unit_type_id': unit_type.id, 'price': 150})]})
        guest = cls.env['res.partner'].create({'name': 'Sam Okafor', 'tk_is_guest': True})
        day = cls.prop.business_date
        cls.stay = cls.env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': guest.id, 'rate_plan_id': plan.id,
            'line_ids': [(0, 0, {'unit_type_id': unit_type.id, 'unit_id': cls.unit.id, 'rate_plan_id': plan.id,
                                 'date_from': day, 'date_to': day + timedelta(days=2), 'adults': 1})]})
        cls.stay.action_confirm()
        cls.kiosk = cls.env['tk.resort.kiosk'].create({'name': 'Lobby', 'property_id': cls.prop.id})

    def test_a_guest_checks_in_on_the_kiosk(self):
        started = time.monotonic()
        code = KIOSK_FLOW % {'number': self.stay.name.split('/')[-1], 'unit': self.unit.name}
        self.browser_js(f'/tk_resort/kiosk/{self.kiosk.sudo().token}', code,
                        ready="!!document.querySelector('#tk_last_name')", timeout=120)
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, 120, "under two minutes")
        self.assertEqual(self.stay.state, 'checked_in')
        card = self.stay.registration_ids
        self.assertEqual((card.document_number, card.nationality_id.code, card.is_complete), ('A9876543', 'NG', True))
        self.assertTrue(self.stay.tk_pass_token)

    def test_the_passport_reader_loads(self):
        self.browser_js(f'/tk_resort/kiosk/{self.kiosk.sudo().token}', MRZ_LIBRARY,
                        ready="!!document.querySelector('#tk_last_name')", timeout=120)

    def test_the_resort_on_the_screens(self):
        """The kiosk shows the resort: its initials (no logo of its own), its photo by the kiosk's address once it
        has one."""
        token = self.kiosk.sudo().token
        photo = f'/tk_resort/kiosk/{token}/photo'
        page = self.url_open(f'/tk_resort/kiosk/{token}').text
        self.assertIn('"initials": "KC"', page)
        self.assertIn('"cover": ""', page)
        self.assertEqual(self.url_open(photo).status_code, 404, "no photo yet")
        self.prop.image_1920 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
        self.assertIn(f'"cover": "{photo}"', self.url_open(f'/tk_resort/kiosk/{token}').text)
        self.assertEqual(self.url_open(photo).headers['Content-Type'], 'image/png')
        self.assertEqual(self.url_open('/tk_resort/kiosk/not-a-kiosk/photo').status_code, 404)

    def test_an_unknown_kiosk(self):
        self.assertEqual(self.url_open('/tk_resort/kiosk/not-a-kiosk').status_code, 404)


@tagged('post_install', '-at_install', 'tk_resort')
class TestPassportReaderTrials(TkResortFolioCase):
    """The field test of the passport reader: the pass bar is 90 % read correctly within 10 seconds."""

    def test_the_pass_bar(self):
        Trial = self.env['tk.resort.mrz.trial'].with_user(self.user_front_desk)
        for seconds in (2.1, 3.4, 4.0, 5.2, 6.8, 7.5, 8.0, 9.1, 9.9):
            Trial.tk_record('passport', 'good', 'read', seconds, 'iPad Safari')
        summary = Trial.tk_record('passport', 'glare', 'read', 14.0, 'iPad Safari')
        self.assertEqual((summary['count'], summary['in_time_rate'], summary['passed']), (10, 90.0, True))
        self.assertEqual(summary['median_seconds'], 7.2, "rounded to a tenth")
        summary = Trial.tk_record('id_card', 'dim', 'wrong', 4.0)
        self.assertEqual((summary['wrong'], summary['in_time_rate'], summary['passed']), (1, 81.8, False))
        Trial.tk_record('passport', 'good', 'not_read', 20.0, 'x' * 300)
        self.assertEqual(len(Trial.search([], limit=1).device), 200, "the device description is cut")


@tagged('post_install', '-at_install', 'tk_resort')
class TestPassportReaderPage(HttpCase):

    def test_staff_only(self):
        from odoo.tests import new_test_user
        new_test_user(self.env, login='tk_mrz_fd', groups='tk_resort.group_tk_resort_front_desk')
        new_test_user(self.env, login='tk_mrz_user', groups='tk_resort.group_tk_resort_user')
        self.authenticate('tk_mrz_user', 'tk_mrz_user')
        self.assertEqual(self.url_open('/tk_resort/mrz-test').status_code, 404)
        self.authenticate('tk_mrz_fd', 'tk_mrz_fd')
        page = self.url_open('/tk_resort/mrz-test')
        self.assertEqual(page.status_code, 200)
        self.assertIn('"mode": "mrz_test"', page.text)
