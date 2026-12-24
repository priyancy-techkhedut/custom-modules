# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Owners: revenue share, rental pool, fixed rent, guaranteed minimum, owner stays, expenses, statements and
their bills, the owners' portal, central reservations."""
import re
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from odoo.exceptions import UserError, ValidationError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

SEPT = date(2026, 9, 1)
SEPT_END = date(2026, 9, 30)


class OwnerCase:

    @classmethod
    def _setup_cay(cls):
        env = cls.env
        cls.prop = env['tk.resort.property'].create({'name': 'Owner Cay', 'code': 'OCY'})
        cls.prop.business_date = SEPT
        Type = env['tk.resort.unit.type']
        cls.villa = Type.create({'name': 'Cay Villa', 'code': 'OCV', 'property_id': cls.prop.id, 'max_adults': 4,
                                 'max_occupancy': 4})
        cls.room = Type.create({'name': 'Cay Room', 'code': 'OCR', 'property_id': cls.prop.id})
        Unit = env['tk.resort.unit']
        cls.v1, cls.v2, cls.v3, cls.v4 = Unit.create([{'name': f'CV-{i}', 'unit_type_id': cls.villa.id}
                                                      for i in range(1, 5)])
        cls.v3.tk_pool_points = 2.0
        cls.plan = env['tk.resort.rate.plan'].create({
            'name': 'Cay Rate', 'code': 'OCY', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': cls.villa.id, 'price': 300}),
                          (0, 0, {'unit_type_id': cls.room.id, 'price': 100})]})
        cls.guest = env['res.partner'].create({'name': 'Cay Guest', 'email': 'cay@example.com'})
        cls.agent = env['res.partner'].create({'name': 'Cay Tours', 'is_company': True, 'tk_is_agent': True,
                                               'tk_commission': 10.0})
        Partner = env['res.partner']
        cls.henrik, cls.xena, cls.yuri, cls.tom = (Partner.create({'name': name, 'email': f'{name.lower()}@example.com'})
                                                   for name in ('Henrik', 'Xena', 'Yuri', 'Tom'))
        cls.Contract = env['tk.resort.owner.contract']
        cls.Statement = env['tk.resort.owner.statement']

    @classmethod
    def stay(cls, unit, start, nights, agent=None):
        stay = cls.env['tk.resort.reservation'].create({
            'property_id': cls.prop.id, 'partner_id': cls.guest.id, 'rate_plan_id': cls.plan.id,
            'agent_id': agent.id if agent else False,
            'line_ids': [(0, 0, {'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id, 'rate_plan_id': cls.plan.id,
                                 'date_from': start, 'date_to': start + timedelta(days=nights), 'adults': 2})]})
        stay.action_confirm()
        return stay

    @classmethod
    def stayed(cls, stays):
        """The stays happened: checked out (what the front desk and the night audits would have done)."""
        cls.env.flush_all()
        cls.env.cr.execute("UPDATE tk_resort_reservation SET state = 'checked_out' WHERE id = ANY(%s)", [stays.ids])
        cls.env.cr.execute("UPDATE tk_resort_reservation_line SET state = 'checked_out' WHERE reservation_id = ANY(%s)",
                           [stays.ids])
        cls.env.invalidate_all()


@tagged('post_install', '-at_install', 'tk_resort')
class TestOwners(OwnerCase, TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_cay()
        d = lambda day: date(2026, 9, day)
        # V1, Henrik, revenue share 60%: three stays in September, one ending in October, one cancelled
        cls.share = cls.Contract.create({'owner_id': cls.henrik.id, 'property_id': cls.prop.id, 'unit_ids': [cls.v1.id],
                                         'scheme': 'share', 'owner_percent': 60, 'date_start': date(2026, 1, 1)})
        cls.share.action_activate()
        cls.a = cls.stay(cls.v1, d(2), 5, agent=cls.agent)       # 1,500, agent 10%: 150
        cls.b = cls.stay(cls.v1, d(10), 3)                         # 900
        cls.c = cls.stay(cls.v1, d(28), 4)                         # Sep 28 - Oct 2: 3 nights in September, 900
        cancelled = cls.stay(cls.v1, d(15), 2)
        cancelled._tk_cancel()
        # V2 (Xena, 1 point) and V3 (Yuri, 2 points) in a pool of 60%; V4 stays out
        cls.pool = cls.env['tk.resort.rental.pool'].create({'name': 'Cay Villas', 'property_id': cls.prop.id,
                                                             'owner_percent': 60})
        cls.xena_contract = cls.Contract.create({
            'owner_id': cls.xena.id, 'property_id': cls.prop.id, 'unit_ids': [cls.v2.id], 'scheme': 'pool',
            'pool_id': cls.pool.id, 'minimum_amount': 800, 'owner_nights': 7, 'date_start': date(2026, 1, 1)})
        cls.yuri_contract = cls.Contract.create({
            'owner_id': cls.yuri.id, 'property_id': cls.prop.id, 'unit_ids': [cls.v3.id], 'scheme': 'pool',
            'pool_id': cls.pool.id, 'date_start': date(2026, 1, 1)})
        (cls.xena_contract | cls.yuri_contract).action_activate()
        cls.x1 = cls.stay(cls.v2, d(1), 3)                         # 900
        cls.y1 = cls.stay(cls.v3, d(1), 5)                         # 1,500
        cls.y2 = cls.stay(cls.v3, d(22), 1)                        # 300
        cls.out = cls.stay(cls.v4, d(5), 2)                        # not in the pool
        cls.xena_stay = cls.xena_contract._tk_book_owner_stay(cls.v2, d(20), d(25))   # 5 owner nights
        cls.env['tk.resort.unit.block'].create({'unit_id': cls.v3.id, 'date_from': d(10), 'date_to': d(20),
                                                'reason': 'New roof', 'kind': 'out_of_order'})
        cls.stayed(cls.a | cls.b | cls.c | cls.x1 | cls.y1 | cls.y2 | cls.out | cls.xena_stay)
        cls.prop.business_date = date(2026, 10, 12)

    def statement(self, contract):
        return self.Statement._tk_make(contract, SEPT, SEPT_END)

    def test_revenue_share(self):
        self.env['tk.resort.owner.expense'].create({'contract_id': self.share.id, 'unit_id': self.v1.id,
                                                    'date': date(2026, 9, 30), 'name': 'Water', 'amount': 50})
        repair = self.env['maintenance.request'].create({'name': 'Broken shower', 'tk_unit_id': self.v1.id,
                                                         'tk_owner_charge': 80})
        repair.stage_id = self.env['maintenance.stage'].search([('done', '=', True)], limit=1)
        repair.close_date = date(2026, 9, 18)
        self.env['maintenance.request'].create({'name': 'Not done yet', 'tk_unit_id': self.v1.id, 'tk_owner_charge': 999})
        statement = self.statement(self.share)
        lines = statement.line_ids
        self.assertEqual(lines.filtered(lambda l: l.kind == 'revenue').mapped('amount'), [1500.0, 900.0, 900.0],
                         "three stays; the one ending in October counts its September nights (3 of 4)")
        self.assertEqual(statement.nights_sold, 11)
        self.assertEqual(lines.filtered(lambda l: l.kind == 'commission').amount, -150.0, "the agent's 10% of stay A")
        # net 3,300 - 150 = 3,150; the resort keeps 40%: 1,260; the owner 1,890; expenses 130
        self.assertEqual(lines.filtered(lambda l: l.kind == 'split').amount, -1260.0)
        self.assertEqual((statement.revenue, statement.deductions, statement.expenses, statement.payout),
                         (3300.0, 1410.0, 130.0, 1760.0))
        self.assertEqual(repair.tk_owner_expense_id.statement_id, statement, "the repair charged to the owner")
        self.assertNotIn('Cay Guest', ' '.join(lines.mapped('name')), "no guest's name on a statement")
        statement.action_post()
        bill = statement.move_id
        self.assertEqual((bill.move_type, bill.partner_id, bill.amount_total), ('in_invoice', self.henrik, 1760.0))
        with self.assertRaises(UserError):
            self.env['tk.resort.owner.expense'].search([('statement_id', '=', statement.id)])[:1].unlink()
        self.assertEqual(self.statement(self.share), statement, "one statement per month")

    def test_rental_pool(self):
        xena, yuri = self.statement(self.xena_contract), self.statement(self.yuri_contract)
        # the pot: V2 900 + V3 1,800 = 2,700 (V4 is not in the pool); owners 60%: 1,620
        # weights: V2 1 point x (30 - 5 owner nights) = 25; V3 2 points x (30 - 10 out of order) = 40; total 65
        self.assertEqual(xena.nights_available, 25)
        self.assertEqual(yuri.nights_available, 20)
        self.assertAlmostEqual(yuri.payout, round(1620 * 40 / 65, 2))
        pool = xena.line_ids.filtered(lambda l: l.kind == 'pool')
        self.assertAlmostEqual(pool.amount, round(1620 * 25 / 65, 2))          # 623.08
        self.assertIn('25.0 of 65.0 point-nights', pool.name)
        topup = xena.line_ids.filtered(lambda l: l.kind == 'minimum')
        self.assertAlmostEqual(topup.amount, 800 - round(1620 * 25 / 65, 2), msg="guaranteed 800 a month")
        self.assertEqual(xena.payout, 800.0)
        self.assertEqual(xena.line_ids.filtered(lambda l: l.kind == 'revenue').info_amount, 900.0,
                         "her villa's own stays, for her information")

    def test_fixed_rent_and_an_owner_who_owes(self):
        tom = self.Contract.create({'owner_id': self.tom.id, 'property_id': self.prop.id, 'unit_ids': [self.v4.id],
                                    'scheme': 'fixed', 'fixed_amount': 1800, 'date_start': date(2026, 9, 11)})
        tom.action_activate()
        self.env['tk.resort.owner.expense'].create({'contract_id': tom.id, 'unit_id': self.v4.id,
                                                    'date': date(2026, 9, 12), 'name': 'New sofa', 'amount': 1500})
        statement = self.statement(tom)
        self.assertEqual(statement.line_ids.filtered(lambda l: l.kind == 'fixed').amount, 1200.0, "20 days of 30")
        self.assertEqual(statement.payout, -300.0)
        statement.action_post()
        self.assertEqual((statement.move_id.move_type, statement.move_id.amount_total), ('out_invoice', 300.0),
                         "the owner owes the resort: an invoice")

    def test_an_owner_stay_booked_from_reservations(self):
        """On the Owner Stay plan from Reservations: linked to the owner's contract, with its checks."""
        plan = self.env['tk.resort.rate.plan']._tk_owner_plan(self.prop)
        dec = date(2026, 12, 2)

        def booking(partner, unit, nights):
            return self.env['tk.resort.reservation'].create({
                'property_id': self.prop.id, 'partner_id': partner.id, 'rate_plan_id': plan.id,
                'line_ids': [(0, 0, {'unit_type_id': unit.unit_type_id.id, 'unit_id': unit.id, 'rate_plan_id': plan.id,
                                     'date_from': dec, 'date_to': dec + timedelta(days=nights)})]})
        stay = booking(self.henrik, self.v1, 2)
        stay.action_confirm()
        self.assertEqual(stay.tk_owner_contract_id, self.share, "listed in Owners > Owner Stays")
        with self.assertRaisesRegex(UserError, "has no running contract"):
            booking(self.guest, self.v2, 1).action_confirm()
        with self.assertRaisesRegex(UserError, "5 of 7 owner nights used, 6 more asked"):
            booking(self.xena, self.v2, 6).action_confirm()    # Xena: 7 a year, 5 used in September

    def test_an_expense_falls_in_the_contract(self):
        Expense = self.env['tk.resort.owner.expense']
        with self.assertRaisesRegex(ValidationError, "before the contract"):
            Expense.create({'contract_id': self.share.id, 'date': date(2025, 12, 31), 'name': 'Paint', 'amount': 50})
        Expense.create({'contract_id': self.share.id, 'date': date(2026, 1, 1), 'name': 'Paint', 'amount': 50})

    def test_portal_access_opens_a_saved_wizard(self):
        """Its Grant Access buttons need saved lines ("Please save your changes first" otherwise)."""
        action = self.share.action_portal_access()
        wizard = self.env['portal.wizard'].browse(action['res_id'])
        self.assertEqual(wizard.user_ids.partner_id, self.henrik)

    def test_owner_stays(self):
        stay = self.xena_stay
        self.assertEqual((stay.amount_total, stay.partner_id, stay.rate_plan_id.tk_internal), (0.0, self.xena, True))
        self.assertEqual(self.xena_contract._tk_owner_nights_used(2026), 5)
        later = date(2026, 11, 2)
        with self.assertRaisesRegex(UserError, "5 of 7 owner nights used, 3 more asked"):
            self.xena_contract._tk_book_owner_stay(self.v2, later, later + timedelta(days=3))
        self.xena_contract._tk_book_owner_stay(self.v2, later, later + timedelta(days=2))
        with self.assertRaises(UserError):
            self.share._tk_book_owner_stay(self.v2, later, later + timedelta(days=1))  # not Henrik's unit
        self.stay(self.v1, later, 2)
        with self.assertRaises(UserError):
            self.share._tk_book_owner_stay(self.v1, later, later + timedelta(days=1))  # taken by a guest
        # the owner plan is never sold: not on the rates grid, not offered to the desk
        grid = self.env['tk.resort.rate.grid'].tk_load(self.prop.id)
        self.assertNotIn(stay.rate_plan_id.id, [plan['id'] for row in grid['types'] for plan in row['plans']])
        wizard = self.env['tk.resort.booking.wizard'].create({'property_id': self.prop.id, 'date_from': later + timedelta(days=10),
                                                              'date_to': later + timedelta(days=12)})
        self.assertNotIn(stay.rate_plan_id, wizard.option_ids.rate_plan_id)

    def test_one_unit_one_contract(self):
        with self.assertRaisesRegex(Exception, "already belong"):
            self.Contract.create({'owner_id': self.tom.id, 'property_id': self.prop.id, 'unit_ids': [self.v1.id],
                                  'scheme': 'fixed', 'fixed_amount': 100, 'date_start': date(2026, 6, 1)}).action_activate()

    def test_statement_flow(self):
        statement = self.statement(self.share)
        statement.action_send()
        self.assertEqual(statement.state, 'sent')
        sent = statement.message_ids.filtered(lambda m: m.message_type == 'comment' and statement.name in (m.subject or ''))
        self.assertEqual(sent.partner_ids, self.henrik, "e-mailed to the owner")
        self.assertTrue(sent.attachment_ids, "with the statement attached")
        mail = self.env['mail.mail'].search([('mail_message_id', '=', sent.id)])
        self.assertNotIn('Powered by', mail.body_html, "in the resort's e-mail layout, not Odoo's")
        html = self.env['ir.actions.report']._render_qweb_html('tk_resort.report_owner_statement', statement.ids)[0].decode()
        self.assertIn('September 2026', html, "a statement of one month is named by it")
        self.assertIn('To you', html)
        statement.action_post()
        statement.move_id.action_post()
        with self.assertRaises(UserError):
            statement.action_cancel()
        draft = self.statement(self.yuri_contract)
        draft.action_cancel()
        self.assertEqual(draft.state, 'cancel')
        self.assertNotEqual(self.statement(self.yuri_contract), draft, "a cancelled statement is made again")

    def test_monthly_job(self):
        self.Statement._tk_cron_statements()
        today = date.today()
        end = today.replace(day=1) - timedelta(days=1)
        made = self.Statement.search([('contract_id', 'in', (self.share | self.xena_contract | self.yuri_contract).ids),
                                      ('date_from', '=', end.replace(day=1))])
        self.assertEqual(len(made), 3)
        self.Statement._tk_cron_statements()
        self.assertEqual(self.Statement.search_count([('id', 'not in', made.ids), ('date_from', '=', end.replace(day=1)),
                                                      ('contract_id', 'in', made.contract_id.ids)]), 0, "once")

    def test_central_reservations(self):
        other = self.env['tk.resort.property'].create({'name': 'Other Cay', 'code': 'OC2'})
        other.business_date = date(2026, 10, 12)
        cabin = self.env['tk.resort.unit.type'].create({'name': 'Other Cabin', 'code': 'O2C', 'property_id': other.id})
        self.env['tk.resort.unit'].create({'name': 'OC-1', 'unit_type_id': cabin.id})
        other_plan = self.env['tk.resort.rate.plan'].create({'name': 'Other Rate', 'code': 'O2R', 'property_id': other.id,
                                                             'price_ids': [(0, 0, {'unit_type_id': cabin.id, 'price': 80})]})
        day = date(2026, 12, 1)
        wizard = self.env['tk.resort.booking.wizard'].create({
            'property_id': self.prop.id, 'all_properties': True, 'partner_id': self.guest.id,
            'date_from': day, 'date_to': day + timedelta(days=2)})
        found = wizard.option_ids.filtered(lambda o: o.property_id in (self.prop | other))
        self.assertEqual(set(found.property_id.ids), {self.prop.id, other.id}, "both properties in one search")
        cabin_option = found.filtered(lambda o: o.unit_type_id == cabin)
        self.assertEqual((cabin_option.total, cabin_option.currency_id), (160.0, other.currency_id))
        villa_option = found.filtered(lambda o: o.unit_type_id == self.villa and o.rate_plan_id == self.plan)
        (cabin_option | villa_option).quantity = 1
        with self.assertRaisesRegex(UserError, "one property"):
            wizard.action_book_confirm()
        villa_option.quantity = 0
        action = wizard.action_book_confirm()
        stay = self.env['tk.resort.reservation'].browse(action['res_id'])
        self.assertEqual((stay.property_id, stay.rate_plan_id, stay.state), (other, other_plan, 'confirmed'))


@tagged('post_install', '-at_install', 'tk_resort')
class TestOwnerPortal(OwnerCase, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_cay()
        cls.contract = cls.Contract.create({'owner_id': cls.henrik.id, 'property_id': cls.prop.id,
                                            'unit_ids': [cls.v1.id], 'scheme': 'share', 'owner_nights': 10,
                                            'date_start': date(2026, 1, 1)})
        cls.contract.action_activate()
        stay = cls.stay(cls.v1, date(2026, 9, 3), 4)
        cls.stayed(stay)
        cls.prop.business_date = date(2026, 10, 12)
        cls.statement = cls.Statement._tk_make(cls.contract, SEPT, SEPT_END)
        cls.statement.action_send()
        cls.stay(cls.v1, date(2026, 10, 20), 3)  # a guest coming: three booked days on the owner's calendar
        cls.draft = cls.Statement._tk_make(cls.Contract.create({
            'owner_id': cls.henrik.id, 'property_id': cls.prop.id, 'unit_ids': [cls.v2.id], 'scheme': 'fixed',
            'fixed_amount': 10, 'date_start': date(2026, 1, 1), 'state': 'active'}), SEPT, SEPT_END)
        cls.owner_user = new_test_user(cls.env, login='cay_owner', password='cay_owner_pass',
                                       groups='base.group_portal', partner_id=cls.henrik.id)
        new_test_user(cls.env, login='cay_other', password='cay_other_pass', groups='base.group_portal')

    def csrf(self, page):
        return re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)

    def test_the_owner_pages(self):
        self.authenticate('cay_owner', 'cay_owner_pass')
        page = self.url_open('/my/owner')
        self.assertEqual(page.status_code, 200)
        self.assertIn('CV-1', page.text)
        self.assertIn(self.statement.name, page.text)
        self.assertNotIn(self.draft.name, page.text, "drafts stay with the resort")
        self.assertNotIn('Cay Guest', page.text, "no guest's name")
        self.assertEqual(page.text.count('class="o_tk_owner_day o_tk_owner_guest"'), 3)
        self.assertEqual(self.url_open(f'/my/owner/statement/{self.statement.id}').status_code, 200)
        self.assertEqual(self.url_open(f'/my/owner/statement/{self.draft.id}').status_code, 404)
        csrf = self.csrf(page)
        answer = self.url_open('/my/owner/stay', data={
            'csrf_token': csrf, 'unit_id': self.v1.id, 'date_from': '2026-11-10', 'date_to': '2026-11-13', 'adults': 2})
        self.assertIn('message=stay', answer.url)
        self.contract.invalidate_recordset()
        self.assertEqual(self.contract._tk_owner_nights_used(2026), 3)
        answer = self.url_open('/my/owner/stay', data={
            'csrf_token': csrf, 'unit_id': self.v1.id, 'date_from': '2026-11-20', 'date_to': '2026-11-30'})
        self.assertIn('error=', answer.url, "over the owner nights: told, not booked")
        self.url_open('/my/owner/issue', data={'csrf_token': csrf, 'unit_id': self.v1.id,
                                               'description': 'The terrace light is broken'})
        self.assertTrue(self.env['maintenance.request'].search([('tk_unit_id', '=', self.v1.id),
                                                                ('description', 'ilike', 'terrace light')]))
        self.assertEqual(self.url_open('/my/owner/issue', data={'csrf_token': csrf, 'unit_id': self.v3.id,
                                                                'description': 'Not mine'}).status_code, 404)

    def test_the_owner_dashboard(self):
        self.authenticate('cay_owner', 'cay_owner_pass')
        page = self.url_open('/my/owner').text
        self.assertEqual(page.count('o_tk_owner_kpi"'), 4, "earned, booked, nights sold, the owner's nights")
        self.assertIn('Welcome back', page)
        self.assertNotIn('Your earnings', page, "one month: nothing to compare yet")
        earlier = self.env['tk.resort.owner.statement'].create({
            'contract_id': self.contract.id, 'date_from': self.statement.date_from - relativedelta(months=1),
            'date_to': self.statement.date_from - relativedelta(days=1), 'state': 'sent',
            'line_ids': [(0, 0, {'kind': 'revenue', 'name': 'Rooms', 'amount': 800})]})
        page = self.url_open('/my/owner').text
        self.assertIn('Your earnings', page)
        self.assertEqual(page.count('class="o_tk_owner_bar"'), 2)
        earlier.state = 'draft'
        self.assertNotIn('Your earnings', self.url_open('/my/owner').text, "drafts stay with the resort")

    def test_a_calendar_per_month_of_each_unit(self):
        self.authenticate('cay_owner', 'cay_owner_pass')
        start = self.contract.property_id.business_date
        end = start + timedelta(days=59)
        months = (end.year - start.year) * 12 + end.month - start.month + 1
        page = self.url_open('/my/owner').text
        self.assertEqual(page.count('class="o_tk_owner_month"'), months * page.count('o_tk_owner_unit"'))

    def test_other_people_see_nothing(self):
        self.authenticate('cay_other', 'cay_other_pass')
        self.assertEqual(self.url_open('/my/owner').status_code, 404)
        self.assertEqual(self.url_open(f'/my/owner/statement/{self.statement.id}').status_code, 404)
