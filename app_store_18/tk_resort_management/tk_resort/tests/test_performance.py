# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""The engine budgets of plan section 5 at 1,000 units (Phase 9 exit). Run on purpose, not with the other tests:

    ./odoo-bin -d <db> --addons-path=... --test-tags tk_resort_perf --stop-after-init

Scale Atoll: 20 unit types of 50 units, stays back to back on every unit from 30 days before the business date
to 100 days after (about 22,000 stays), written with SQL, then the availability ledger rebuilt by its own code."""
import logging
import random
import time
from datetime import date, timedelta

from odoo.tests import TransactionCase, tagged
from odoo.tools import SQL

_logger = logging.getLogger(__name__)

TYPES, UNITS_PER_TYPE = 20, 50
DAY = date(2026, 10, 12)


def _timed(function, *args, **kwargs):
    started = time.perf_counter()
    result = function(*args, **kwargs)
    return result, time.perf_counter() - started


@tagged('post_install', '-at_install', '-standard', 'tk_resort_perf')
class TestScale(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        started = time.perf_counter()
        env = cls.env
        cls.prop = env['tk.resort.property'].create({'name': 'Scale Atoll', 'code': 'SCL', 'tk_auto_no_show': False})
        env.cr.execute(SQL("UPDATE tk_resort_property SET business_date = %s WHERE id = %s", DAY, cls.prop.id))
        cls.prop.invalidate_recordset(['business_date'])
        cls.types = env['tk.resort.unit.type'].create([
            {'name': f'Scale Type {i:02d}', 'code': f'S{i:02d}', 'property_id': cls.prop.id} for i in range(TYPES)])
        cls.units = env['tk.resort.unit'].create([
            {'name': f'{t.code}-{u:02d}', 'unit_type_id': t.id, 'sequence': u}
            for t in cls.types for u in range(UNITS_PER_TYPE)])
        cls.prices = {t.id: 100.0 + 10 * i for i, t in enumerate(cls.types)}
        cls.plan = env['tk.resort.rate.plan'].create({
            'name': 'Scale Rate', 'code': 'SCR', 'property_id': cls.prop.id,
            'price_ids': [(0, 0, {'unit_type_id': type_id, 'price': price}) for type_id, price in cls.prices.items()]})
        guests = env['res.partner'].create([{'name': f'Scale Guest {i}', 'tk_is_guest': True} for i in range(300)])
        cls.stays = cls._tk_fill(guests)
        _logger.info("scale: %s units, %s stays ready in %.1f s", len(cls.units), cls.stays,
                     time.perf_counter() - started)

    @classmethod
    def _tk_fill(cls, guests):
        """Stays on every unit, back to back with short gaps; written with SQL, the ledger rebuilt after."""
        env, rng = cls.env, random.Random(9)
        start, end = DAY - timedelta(days=30), DAY + timedelta(days=100)
        rows = []
        for unit in cls.units:
            day = start - timedelta(days=rng.randint(0, 3))
            while day < end:
                nights = rng.randint(1, 6)
                stop = day + timedelta(days=nights)
                state = 'checked_out' if stop <= DAY else 'checked_in' if day < DAY else 'confirmed'
                assigned = state != 'confirmed' or rng.random() > 0.03
                rows.append((unit.unit_type_id.id, unit.id if assigned else None, day, stop, nights, state,
                             rng.choice(guests).id))
                day = stop + timedelta(days=rng.choice((0, 0, 0, 1, 2)))
        env.flush_all()
        uid, company = env.uid, cls.prop.company_id.id
        names = [f'SCL{i:06d}' for i in range(len(rows))]
        price = [cls.prices[row[0]] * row[4] for row in rows]
        env.cr.execute(SQL(
            """INSERT INTO tk_resort_reservation (name, property_id, company_id, partner_id, state, rate_plan_id,
                   date_from, date_to, nights, adults, children, amount_room, amount_tourist_tax, amount_total,
                   override_restrictions, commission_percent, commission_amount, commission_state,
                   create_uid, write_uid, create_date, write_date)
               SELECT n, %s, %s, p, s, %s, f, t, k, 2, 0, a, 0, a, false, 0, 0, 'none', %s, %s,
                      now() at time zone 'utc', now() at time zone 'utc'
                 FROM unnest(%s::varchar[], %s::int[], %s::varchar[], %s::date[], %s::date[], %s::int[], %s::float[])
                      AS v(n, p, s, f, t, k, a)""",
            cls.prop.id, company, cls.plan.id, uid, uid, names, [r[6] for r in rows], [r[5] for r in rows],
            [r[2] for r in rows], [r[3] for r in rows], [r[4] for r in rows], price))
        env.cr.execute(SQL("SELECT name, id FROM tk_resort_reservation WHERE name = ANY(%s)", names))
        reservation = dict(env.cr.fetchall())
        env.cr.execute(SQL(
            """INSERT INTO tk_resort_reservation_line (reservation_id, sequence, property_id, company_id, state,
                   tk_blocking, unit_type_id, unit_id, rate_plan_id, date_from, date_to, nights, adults, children,
                   amount_room, tourist_tax_amount, amount_total, create_uid, write_uid, create_date, write_date)
               SELECT r, 10, %s, %s, s, true, ty, un, %s, f, t, k, 2, 0, a, 0, a, %s, %s,
                      now() at time zone 'utc', now() at time zone 'utc'
                 FROM unnest(%s::int[], %s::varchar[], %s::int[], %s::int[], %s::date[], %s::date[], %s::int[],
                             %s::float[]) AS v(r, s, ty, un, f, t, k, a)
               RETURNING id""",
            cls.prop.id, company, cls.plan.id, uid, uid, [reservation[n] for n in names], [r[5] for r in rows],
            [r[0] for r in rows], [r[1] for r in rows], [r[2] for r in rows], [r[3] for r in rows],
            [r[4] for r in rows], price))
        line_ids = [row[0] for row in env.cr.fetchall()]
        env.cr.execute(SQL(
            """INSERT INTO tk_resort_reservation_night (line_id, reservation_id, property_id, company_id, date,
                   base_amount, extra_amount, amount, services_amount, create_uid, write_uid, create_date, write_date)
               SELECT l.id, l.reservation_id, l.property_id, l.company_id, d::date, p.price, 0, p.price, 0, %s, %s,
                      now() at time zone 'utc', now() at time zone 'utc'
                 FROM tk_resort_reservation_line l
                 JOIN unnest(%s::int[], %s::float[]) AS p(type_id, price) ON p.type_id = l.unit_type_id,
                      generate_series(l.date_from, l.date_to - 1, interval '1 day') AS d
                WHERE l.id = ANY(%s)""",
            uid, uid, list(cls.prices), list(cls.prices.values()), line_ids))
        env.cr.execute(SQL(
            """UPDATE tk_resort_reservation r SET unit_names = u.name
                 FROM tk_resort_reservation_line l JOIN tk_resort_unit u ON u.id = l.unit_id
                WHERE l.reservation_id = r.id AND l.id = ANY(%s)""", line_ids))
        env.invalidate_all()
        env['tk.resort.availability']._tk_sync(env['tk.resort.reservation.line'].browse(line_ids))
        return len(rows)

    def assertBudget(self, what, elapsed, budget):
        _logger.info("budget %s: %.3f s (budget %.3f s)", what, elapsed, budget)
        self.assertLess(elapsed, budget, f"{what}: {elapsed:.3f} s, budget {budget} s")

    # ------------------------------------------------------------------ section 5 and the Phase 9 exit

    def test_tape_chart_payload(self):
        self.env.invalidate_all()
        payload, elapsed = _timed(self.env['tk.resort.tape.chart'].tk_load, self.prop.id,
                                  str(DAY - timedelta(days=2)), 90)
        self.assertGreater(len(payload['bookings']), 15000)
        self.assertEqual(len([row for row in payload['rows'] if row['kind'] == 'unit']), 1000)
        self.assertBudget("tape chart payload, 1,000 units x 90 days", elapsed, 1.0)

    def test_availability_search(self):
        self.env.invalidate_all()
        free, elapsed = _timed(self.env['tk.resort.availability']._tk_free, self.types, DAY + timedelta(days=40),
                               DAY + timedelta(days=70))
        self.assertEqual(len(free), TYPES)
        self.assertBudget("availability, 30 nights x 20 types", elapsed, 0.15)

    def test_quote(self):
        Pricing = self.env['tk.resort.pricing']
        worst = 0.0
        for unit_type in self.types:
            self.env.invalidate_all()
            quote, elapsed = _timed(Pricing._tk_quote, self.plan, unit_type, DAY + timedelta(days=20),
                                    DAY + timedelta(days=27), 2, 0)
            self.assertEqual(len(quote['nights']), 7)
            worst = max(worst, elapsed)
        self.assertBudget("quote of 7 nights (worst of 20)", worst, 0.2)

    def test_postings(self):
        in_house = self.env['tk.resort.reservation'].search([('property_id', '=', self.prop.id),
                                                             ('state', '=', 'checked_in')])
        for stay in in_house:  # the folios exist (opened at check-in)
            stay._tk_main_folio()
        self.env.flush_all()
        product = self.env['product.product'].create({'name': 'Scale Minibar', 'list_price': 5})
        stays = (list(in_house) * 2)[:1000]
        started = time.perf_counter()
        lines = self.env['tk.resort.reservation']._tk_post_many([
            (stay, {'source': 'extra', 'product': product, 'name': 'Minibar', 'price_unit': 5.0}) for stay in stays])
        self.env.flush_all()
        self.assertBudget("1,000 postings", time.perf_counter() - started, 2.0)
        self.assertEqual(len(lines), 1000)
        self.assertEqual(lines[0].folio_id, stays[0].folio_ids.filtered('is_main'))

    def test_night_audit(self):
        in_house = self.env['tk.resort.reservation'].search_count([('property_id', '=', self.prop.id),
                                                                   ('state', '=', 'checked_in')])
        audit, elapsed = _timed(self.env['tk.resort.night.audit']._tk_run, self.prop)
        self.env.flush_all()
        self.assertEqual(audit.nights_posted, in_house)
        self.assertGreater(in_house, 500)
        self.assertBudget("night audit, 1,000 units", elapsed, 60.0)

    def test_forecast(self):
        _result, elapsed = _timed(self.env['tk.resort.forecast']._tk_nightly, self.prop)
        self.assertBudget("snapshots, forecast and rate advice, 1,000 units x 365 days", elapsed, 10.0)
