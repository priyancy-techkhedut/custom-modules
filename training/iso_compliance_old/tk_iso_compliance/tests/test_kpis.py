# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import date

import psycopg2
from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged
from odoo.tools import mute_logger

from ..models.evaluation.iso_kpi import period_bounds, period_label
from .common import IsoCommon

DEFAULT_CODES = {"NCR_RAISED", "NCR_REPEAT", "CAPA_FIRST_TIME", "CMP_RECEIVED", "CMP_ON_TIME", "COPQ", "AUDIT_NC",
                 "CONCERNS"}


class KpiCommon(IsoCommon):
    """The default KPIs of the test company; concerns are seen by their investigator and by ISO managers only."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = cls.iso_users["manager"]
        cls.user = cls.iso_users["user"]
        cls.Kpi = cls.env["tk.iso.kpi"]
        cls.Snapshot = cls.env["tk.iso.kpi.snapshot"]
        cls.kpis = {kpi.code: kpi for kpi in cls.Kpi.search([("company_id", "=", cls.company.id)])}
        cls.today = fields.Date.context_today(cls.Kpi)
        cls.month = period_bounds("month", cls.today)

    def setUp(self):
        super().setUp()
        self.env["tk.iso.dashboard"]._tk_iso_invalidate()

    def concern(self, assignee=None):
        return self.env["tk.iso.concern"].create({"company_id": self.company.id, "description": "Unsafe ladder",
                                                  "assignee_id": assignee.id if assignee else False})

    def new_kpi(self, model, date_field, **vals):
        return self.Kpi.with_user(self.manager).create({
            "name": "Test KPI", "code": vals.pop("code", "TEST"), "company_id": self.company.id,
            "model_id": self.env["ir.model"]._get_id(model),
            "date_field_id": self.env["ir.model.fields"]._get(model, date_field).id, **vals})


@tagged("post_install", "-at_install")
class TestKpis(KpiCommon):

    def test_every_company_gets_kpis_to_approve(self):
        self.assertLessEqual(DEFAULT_CODES, set(self.kpis), "the core's starting KPIs; add-ons may add their own")
        self.assertFalse(any(kpi.approved_by_id for kpi in self.kpis.values()), "nothing is measured unapproved")
        allowed = set(self.company.tk_iso_kpi_model_ids.mapped("model"))
        self.assertIn("tk.iso.nonconformity", allowed)
        self.assertFalse(allowed & {"tk.iso.audit.log", "tk.iso.signature", "tk.iso.kpi.snapshot", "tk.iso.job"})

    def test_default_names_follow_the_installed_languages(self):
        from odoo.tools.translate import code_translations
        self.env["res.lang"]._activate_lang("fr_FR")
        expected = code_translations.get_python_translations("tk_iso_compliance", "fr_FR").get("Nonconformities raised")
        if not expected:
            self.skipTest("no French translation shipped")
        kpi, other = self.kpis["NCR_RAISED"], self.kpis["NCR_REPEAT"]
        other.update_field_translations("name", {"fr_FR": "Nos répétitions"})      # translated by the customer
        self.company._tk_iso_translate_defaults(["fr_FR"])
        self.assertEqual(kpi.with_context(lang="fr_FR").name, expected)
        self.assertEqual(kpi.with_context(lang="en_US").name, "Nonconformities raised")
        self.assertEqual(other.with_context(lang="fr_FR").name, "Nos répétitions", "a customer's own translation stays")
        procedure = self.env["tk.iso.document.type"].search([("company_id", "=", self.company.id), ("prefix", "=", "QP")])
        self.assertNotEqual(procedure.with_context(lang="fr_FR").name, "Procedure")

    def test_definition_is_for_managers_and_any_change_clears_the_approval(self):
        kpi = self.kpis["NCR_RAISED"].with_user(self.manager)
        with self.assertRaises(UserError):
            kpi.approved_by_id = self.manager                     # approved with the button only
        with self.assertRaises(UserError):
            kpi.with_context(tk_iso_approving=True).write({"approved_by_id": self.manager.id})   # F1
        kpi.action_approve()
        self.assertEqual(kpi.approved_by_id, self.manager)
        kpi.target = 4
        self.assertTrue(kpi.approved_by_id, "the target is not part of what is counted")
        kpi.domain = "[('severity', '=', 'major')]"
        self.assertFalse(kpi.approved_by_id or kpi.approved_on, "a new definition needs a new approval")
        with self.assertRaises(AccessError):
            kpi.with_user(self.user).domain = "[]"
        with self.assertRaises(AccessError):
            kpi.with_user(self.user).action_approve()
        self.assertTrue(self.trail(kpi).filtered(lambda entry: "domain" in (entry.payload or "")))

    def test_allowlist_and_valid_definitions(self):
        with self.assertRaises(ValidationError):
            self.new_kpi("res.partner", "create_date")            # not in the allowlist
        with self.assertRaises(ValidationError):
            self.new_kpi("tk.iso.nonconformity", "detected_on", domain="[('no_such_field', '=', 1)]")
        with self.assertRaises(ValidationError):
            self.new_kpi("tk.iso.cost.entry", "date", measure="sum")   # sum of what?
        # widening the allowlist weakens a control: only a signed settings change does it
        with self.assertRaises(UserError):
            self.company.tk_iso_kpi_model_ids = [Command.link(self.env["ir.model"]._get_id("res.partner"))]

    def test_measures(self):
        NC = self.env["tk.iso.nonconformity"]
        for severity in ("major", "minor", "minor", "minor"):
            NC.create({"title": "Weld crack", "company_id": self.company.id, "severity": severity})
        Cost = self.env["tk.iso.cost.entry"]
        for category, amount in (("internal_failure", 100), ("external_failure", 50), ("prevention", 30)):
            Cost.create({"company_id": self.company.id, "category": category, "amount": amount,
                         "description": "Rework"})
        start, end = self.month
        ratio = self.new_kpi("tk.iso.nonconformity", "detected_on", measure="ratio", code="MAJOR_SHARE",
                             numerator_domain="[('severity', '=', 'major')]")
        average = self.new_kpi("tk.iso.cost.entry", "date", measure="avg", code="AVG_COST",
                               field_id=self.env["ir.model.fields"]._get("tk.iso.cost.entry", "amount").id)
        as_manager = {kpi.code: kpi.with_user(self.manager)._tk_iso_value(start, end)
                      for kpi in (self.kpis["NCR_RAISED"], self.kpis["COPQ"], ratio, average)}
        self.assertEqual(as_manager, {"NCR_RAISED": 4.0, "COPQ": 150.0, "MAJOR_SHARE": 25.0, "AVG_COST": 60.0})
        # outside the period nothing is counted
        last_year = (start - relativedelta(years=1), end - relativedelta(years=1))
        self.assertEqual(self.kpis["NCR_RAISED"].with_user(self.manager)._tk_iso_value(*last_year), 0.0)
        self.assertEqual(ratio.with_user(self.manager)._tk_iso_value(*last_year), 0.0)

    def test_evaluated_as_the_viewer(self):
        # F6: a KPI never shows a user more than their own access rights let them read
        self.concern(assignee=self.user)
        self.concern()
        self.concern()
        concerns = self.kpis["CONCERNS"]
        self.assertEqual(concerns.with_user(self.manager)._tk_iso_value(*self.month), 3.0)
        self.assertEqual(concerns.with_user(self.user)._tk_iso_value(*self.month), 1.0, "only the one they investigate")
        self.assertIsNone(self.kpis["COPQ"].with_user(self.user)._tk_iso_value(*self.month), "no access to costs")
        # approved KPIs are measured as the approving manager, whoever runs the job
        concerns.with_user(self.manager).action_approve()
        self.assertEqual(concerns.with_user(self.user)._tk_iso_value(*self.month, as_approver=True), 3.0)
        self.assertIsNone(self.kpis["COPQ"]._tk_iso_value(*self.month, as_approver=True), "not approved")

    def test_snapshot_is_frozen(self):
        self.concern()
        self.kpis["CONCERNS"].with_user(self.manager).action_approve()
        with self.assertRaises(AccessError):
            self.Snapshot.create({"company_id": self.company.id, "kind": "on_demand", "period": "2026-01",
                                  "date_from": "2026-01-01", "date_to": "2026-01-31", "values_json": "{}",
                                  "hash": "x", "taken_by_id": self.manager.id, "taken_at": fields.Datetime.now()})
        with self.assertRaises(AccessError):
            self.Snapshot.with_user(self.user).with_company(self.company).action_snapshot_now()
        action = self.Snapshot.with_user(self.manager).with_company(self.company).action_snapshot_now()
        snapshot = self.Snapshot.browse(action["res_id"])
        values = snapshot._tk_iso_values()
        self.assertEqual(set(values), {"CONCERNS"}, "approved KPIs only")
        self.assertEqual((values["CONCERNS"]["value"], values["CONCERNS"]["on_target"]), (1.0, True))
        self.assertEqual((snapshot.kind, snapshot.taken_by_id, snapshot.period),
                         ("on_demand", self.manager, period_label("month", self.company._tk_iso_today())))
        self.assertTrue(snapshot.hash_ok)
        self.assertIn("Concerns raised", snapshot.values_html)
        with self.assertTrailGuard():
            self.env.cr.execute("UPDATE tk_iso_kpi_snapshot SET values_json = '{}' WHERE id = %s", [snapshot.id])
        with self.assertTrailGuard():
            self.env.cr.execute("DELETE FROM tk_iso_kpi_snapshot WHERE id = %s", [snapshot.id])
        with self.assertRaises(AccessError):
            snapshot.with_user(self.manager).unlink()

    def test_one_scheduled_snapshot_per_period(self):
        self.kpis["NCR_RAISED"].with_user(self.manager).action_approve()
        day = date(2025, 9, 15)
        first = self.Snapshot._tk_iso_take(self.company, "scheduled", day)
        self.assertEqual((first.period, first.date_from, first.date_to), ("2025-09", date(2025, 9, 1), date(2025, 9, 30)))
        with self.assertRaises(psycopg2.IntegrityError), mute_logger("odoo.sql_db"), self.env.cr.savepoint():
            self.Snapshot._tk_iso_take(self.company, "scheduled", day)
        self.assertTrue(self.Snapshot._tk_iso_take(self.company, "on_demand", day), "on demand never collides")
        # the monthly job takes last month's snapshot once
        taken = self.Snapshot._cron_monthly().filtered(lambda snapshot: snapshot.company_id == self.company)
        last_month = self.company._tk_iso_today().replace(day=1) - relativedelta(days=1)
        self.assertEqual((taken.kind, taken.period), ("scheduled", period_label("month", last_month)))
        self.assertFalse(self.Snapshot._cron_monthly().filtered(lambda snapshot: snapshot.company_id == self.company))

    def test_objectives_and_actions_measured_by_kpis(self):
        kpi = self.kpis["CONCERNS"]
        objective = self.env["tk.iso.objective"].create({
            "name": "Speak up more", "company_id": self.company.id, "kpi_id": kpi.id, "target": 1,
            "direction": "increase", "date_start": self.today - relativedelta(months=3),
            "date_end": self.today + relativedelta(months=9),
            "plan_ids": [Command.create({"name": "Toolbox talks on speaking up"})]})
        objective.action_start()
        Measurement = self.env["tk.iso.objective.measurement"]
        self.Kpi._cron_objective_measurements()
        self.assertFalse(objective.measurement_ids, "unapproved KPIs measure nothing")
        kpi.with_user(self.manager).action_approve()
        self.Kpi._cron_objective_measurements()
        self.Kpi._cron_objective_measurements()
        last_month = self.company._tk_iso_today().replace(day=1) - relativedelta(days=1)
        measurement = Measurement.search([("objective_id", "=", objective.id)])
        self.assertEqual(len(measurement), 1, "once per period")
        self.assertEqual((measurement.period, measurement.kpi_id, measurement.value, measurement.date),
                         (period_label("month", last_month), kpi, 0.0, last_month))
        # an action's effectiveness measured on demand, as the person who presses the button
        self.concern()
        capa = self.env["tk.iso.capa"].with_user(self.manager).create({
            "title": "Speak-up campaign", "company_id": self.company.id, "action_type": "improvement",
            "description": "Posters and toolbox talks", "due_date": self.today})
        with self.assertRaises(UserError):
            capa.action_measure_kpi()                             # which KPI?
        capa.effectiveness_kpi_id = kpi
        capa.action_measure_kpi()
        self.assertEqual(capa.effectiveness_value, 1.0)
        capa.effectiveness_kpi_id = self.kpis["COPQ"]
        with self.assertRaises(UserError):
            capa.with_user(self.user).action_measure_kpi()       # may not read the costs


@tagged("post_install", "-at_install")
class TestDashboard(KpiCommon):

    def test_every_role_gets_a_dashboard(self):
        Dashboard = self.env["tk.iso.dashboard"]
        for role, user in self.iso_users.items():
            data = Dashboard.with_user(user).dashboard_data("quarter")
            self.assertEqual(data["period"]["key"], "quarter", role)
            self.assertEqual(data["costs"] is not None, role in ("top_management", "manager", "admin"), role)
            self.assertEqual(data["onboarding"] is not None, role in ("manager", "admin"), role)
        self.assertEqual(Dashboard.with_user(self.manager).dashboard_data("decade")["period"]["key"], "month")

    def test_numbers_are_per_user_and_cached(self):
        self.concern(assignee=self.user)
        self.concern()
        Dashboard = self.env["tk.iso.dashboard"]

        def concerns(user):
            data = Dashboard.with_user(user).dashboard_data("month")
            return next(item["value"] for item in data["kpis"] if item["id"] == self.kpis["CONCERNS"].id)

        self.assertEqual((concerns(self.manager), concerns(self.user)), (2.0, 1.0))
        self.concern()
        self.assertEqual(concerns(self.manager), 2.0, "cached for five minutes")
        Dashboard._tk_iso_invalidate()
        self.assertEqual(concerns(self.manager), 3.0)
        # a snapshot refreshes every dashboard
        self.concern()
        self.kpis["CONCERNS"].with_user(self.manager).action_approve()
        self.Snapshot.with_user(self.manager).with_company(self.company).action_snapshot_now()
        self.assertEqual(concerns(self.manager), 4.0)

    def test_cache_is_per_language(self):
        # labels (severity, cost categories) are translated on the server: one language never gets another's data
        self.env["res.lang"]._activate_lang("fr_FR")
        Dashboard = self.env["tk.iso.dashboard"].with_user(self.manager)
        english = Dashboard.with_context(lang="en_US").dashboard_data("month")
        french = Dashboard.with_context(lang="fr_FR").dashboard_data("month")
        self.assertIsNot(english, french)
        self.assertIs(Dashboard.with_context(lang="fr_FR").dashboard_data("month"), french, "cached per language")

    def test_cards_open_their_records(self):
        nc = self.env["tk.iso.nonconformity"].create({"title": "Weld crack", "company_id": self.company.id,
                                                      "severity": "major"})
        data = self.env["tk.iso.dashboard"].with_user(self.manager).dashboard_data("month")
        card = data["nonconformities"]
        self.assertEqual((card["open"], card["raised"]), (1, 1))
        self.assertEqual(next(item["count"] for item in card["by_severity"] if item["key"] == "major"), 1)
        self.assertEqual(self.env["tk.iso.nonconformity"].search(card["action_open"]["domain"]), nc)
        self.assertEqual(len(card["trend"]), 12)
        self.assertEqual(card["trend"][-1]["count"], 1)
        heatmap = data["heatmap"]
        self.assertEqual((heatmap["size"], len(heatmap["rows"])), (5, 5))

    def test_onboarding(self):
        Dashboard = self.env["tk.iso.dashboard"]
        steps = {step["key"]: step["done"]
                 for step in Dashboard.with_user(self.manager).dashboard_data()["onboarding"]["steps"]}
        self.assertFalse(steps["processes"])
        with self.assertRaises(AccessError):
            Dashboard.with_user(self.user).with_company(self.company).action_load_process_template()
        Dashboard.with_user(self.manager).with_company(self.company).action_load_process_template()
        processes = self.env["tk.iso.process"].search([("company_id", "=", self.company.id)])
        self.assertEqual(len(processes), 9)
        Dashboard.with_user(self.manager).with_company(self.company).action_load_process_template()
        self.assertEqual(self.env["tk.iso.process"].search_count([("company_id", "=", self.company.id)]), 9,
                         "existing codes are kept")
        steps = {step["key"]: step["done"]
                 for step in Dashboard.with_user(self.manager).dashboard_data()["onboarding"]["steps"]}
        self.assertTrue(steps["processes"])
        with self.assertRaises(AccessError):
            Dashboard.with_user(self.user).with_company(self.company).action_dismiss_onboarding()
        Dashboard.with_user(self.manager).with_company(self.company).action_dismiss_onboarding()
        self.assertIsNone(Dashboard.with_user(self.manager).dashboard_data()["onboarding"])

    def test_weekly_digest(self):
        self.env["tk.iso.nonconformity"].create({"title": "Weld crack", "company_id": self.company.id})
        self.kpis["NCR_RAISED"].with_user(self.manager).action_approve()
        self.Snapshot._tk_iso_take(self.company, "on_demand")
        values = self.env["tk.iso.dashboard"]._tk_iso_digest_values(self.company)
        self.assertEqual(values["open_ncs"], 1)
        self.assertEqual([item["name"] for item in values["kpis"]], ["Nonconformities raised"])
        sent = self.env["tk.iso.dashboard"]._cron_weekly_digest()
        self.assertIn(self.company, sent)
        mail = self.env["mail.mail"].search([("email_to", "ilike", self.manager.email)], order="id desc", limit=1)
        self.assertTrue(mail)
        self.assertIn("Nonconformities raised", str(mail.body_html))
