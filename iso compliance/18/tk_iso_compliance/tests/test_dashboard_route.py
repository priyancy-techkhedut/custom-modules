# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.tests import HttpCase, tagged

from ..controllers.dashboard import Ctx
from ..tools.permits import iso_permit
from .common import IsoSetupMixin

ROUTE = "/tk_iso_compliance/dashboard/data"


def _clickables(node, found=None):
    """Every {model, ids, count} the dashboard returns, wherever it sits."""
    found = [] if found is None else found
    if isinstance(node, dict):
        if "ids" in node and "count" in node and "model" in node:
            found.append(node)
        for value in node.values():
            _clickables(value, found)
    elif isinstance(node, list):
        for value in node:
            _clickables(value, found)
    return found


@tagged("post_install", "-at_install")
class TestDashboardRoute(IsoSetupMixin, HttpCase):
    """The dashboard's single route: periods, the records behind each figure, companies, roles and the theme."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._iso_setup()
        today = fields.Date.context_today(cls.env.user)
        NC = cls.env["tk.iso.nonconformity"]
        cls.nc = NC.with_company(cls.company).create({"title": "Dashboard weld crack", "severity": "major",
                                                      "detected_on": today - timedelta(days=3)})
        cls.foreign = NC.create({"title": "Other company crack", "severity": "major"})
        cls.env["tk.iso.cost.entry"].sudo().create({"company_id": cls.company.id, "date": today, "amount": 1200.0,
                                                    "category": "internal_failure", "description": "Rework"})

    def data(self, login, **params):
        self.authenticate(login, login)
        return self.make_jsonrpc_request(ROUTE, params or {"period": "month"})

    def test_every_period_and_figure_opens_what_it_counts(self):
        today = fields.Date.context_today(self.env.user)
        custom = {"period": "custom", "date_from": str(today - timedelta(days=10)), "date_to": str(today)}
        for params in ({"period": key} for key in ("today", "week", "month", "quarter", "year", "all")):
            result = self.data("iso_manager", **params)
            self.assertEqual(set(result["sections"]), {"overview", "problems", "customers", "suppliers", "production",
                                                      "risk", "people"})
            for item in _clickables(result["sections"]):
                self.assertEqual(item["count"], len(item["ids"]), item["name"])
        result = self.data("iso_manager", **custom)
        self.assertEqual((result["period"]["date_from"], result["period"]["key"]), (custom["date_from"], "custom"))
        everything = self.data("iso_manager", period="all")
        self.assertFalse(everything["period"]["compare"], "all time has nothing before it")
        self.assertLessEqual(everything["period"]["date_from"], str(self.nc.detected_on))

    def test_companies_and_attention(self):
        result = self.data("iso_manager")
        counted = {i for item in _clickables(result["sections"]) if item["model"] == "tk.iso.nonconformity"
                   for i in item["ids"]}
        self.assertIn(self.nc.id, counted)
        self.assertNotIn(self.foreign.id, counted, "a company the user did not select is never counted")
        attention = {line["title"]: line for line in result["sections"]["overview"]["attention"]}
        self.assertIn(self.nc.id, attention["Major problems not contained yet"]["open"]["ids"])
        self.assertEqual(result["meta"]["currency"]["name"], self.company.currency_id.name)

    def test_company_switcher(self):
        manager = self.env["res.users"].search([("login", "=", "iso_manager")])
        manager.company_ids |= self.foreign.company_id
        both = [self.company.id, self.foreign.company_id.id]
        counted = {i for item in _clickables(self.data("iso_manager", period="month",
                                                       context={"allowed_company_ids": both})["sections"])
                   if item["model"] == "tk.iso.nonconformity" for i in item["ids"]}
        self.assertTrue({self.nc.id, self.foreign.id} <= counted, "the companies ticked in the switcher count")

    def test_money_is_for_cost_roles(self):
        manager = self.data("iso_manager")
        self.assertTrue(manager["meta"]["sees_costs"])
        self.assertEqual(manager["sections"]["overview"]["cost"]["total"], 1200.0)
        reader = self.data("iso_reader")
        self.assertFalse(reader["meta"]["sees_costs"])
        # what a Reader may not read is left out, the page stays (Readers do not see corrective actions)
        self.assertNotIn("overdue", {kpi["key"] for kpi in reader["sections"]["overview"]["strip"]})
        self.assertEqual(reader["sections"]["problems"]["queue"], [])
        self.assertIsNotNone(reader["sections"]["suppliers"])
        self.assertIsNotNone(reader["sections"]["people"])
        self.assertIsNone(reader["sections"]["overview"]["cost"])
        self.assertNotIn("copq", {kpi["key"] for kpi in reader["sections"]["overview"]["strip"]})

    def kpi(self, section, key, **params):
        return {kpi["key"]: kpi for kpi in self.data("iso_manager", **params)["sections"][section]["kpis"]}[key]

    def test_actions_that_worked_count_the_checks_done(self):
        today = self.company._tk_iso_today()
        Capa = self.env["tk.iso.capa"].with_company(self.company)
        # a correction has no planned check date, its check still counts
        fixed = Capa.create({"title": "Rework the frames", "action_type": "correction", "due_date": today,
                             "description": "Rework"})
        fixed.action_plan()
        fixed.action_start()
        fixed.action_implemented()
        fixed.action_check()
        fixed.effectiveness_result = "Frames reworked and accepted"
        with iso_permit(("signed", "verified"), fixed):
            fixed._iso_move("effective")
        # a failed check still counts once the action is planned again
        failed = Capa.create({"title": "Preheat the welds", "due_date": today, "description": "Preheat",
                              "effectiveness_criterion": "No crack in 500 frames", "effectiveness_check_on": today})
        failed.action_plan()
        failed.action_start()
        failed.action_implemented()
        failed.action_check()
        failed.effectiveness_result = "2 cracks in 500 frames"
        failed.action_not_effective()
        failed.effectiveness_check_on = today + timedelta(days=40)
        failed.action_plan()
        kpi = self.kpi("problems", "effective")
        self.assertEqual((kpi["value"], kpi["open"]["ids"]), (50.0, fixed.ids))

    def test_customer_rating_is_the_satisfaction(self):
        now = fields.Datetime.now()
        complaint = self.env["tk.iso.complaint"].with_company(self.company).create({
            "partner_id": self.env["res.partner"].create({"name": "Rating Customer"}).id, "subject": "Late parcel",
            "description": "Arrived a week late", "received_at": now - timedelta(days=2)})
        with iso_permit("transition", complaint):
            complaint.write({"state": "closed", "acknowledged_at": now - timedelta(days=2),
                             "responded_at": now - timedelta(days=1), "rating": "4"})
        customers = self.data("iso_manager")["sections"]["customers"]
        kpi = {kpi["key"]: kpi for kpi in customers["kpis"]}["satisfaction"]
        self.assertEqual((kpi["value"], kpi["open"]["ids"]), (80.0, complaint.ids), "4 of 5 stars, without a survey")
        self.assertEqual(customers["scatter"], [{"x": 1.0, "y": 80, "id": complaint.id}])

    def test_supplier_quadrant_uses_the_evaluation(self):
        approval = self.env["tk.iso.supplier.approval"].with_company(self.company).create({
            "partner_id": self.env["res.partner"].create({"name": "Scored Supplier"}).id})
        self.env["tk.iso.supplier.evaluation"].create({
            "approval_id": approval.id, "period_from": fields.Date.today() - timedelta(days=180),
            "quality_score": 90, "delivery_score": 76, "responsiveness_score": 80}).action_done()
        quadrant = self.data("iso_manager")["sections"]["suppliers"]["quadrant"]
        # no receipts measured, no purchases this month: the delivery score of the last evaluation
        self.assertEqual([(item["name"], item["otd"], item["spend"]) for item in quadrant],
                         [("Scored Supplier", 76.0, 0.0)])

    def test_defects_per_1000_shipped_compare_with_the_period_before(self):
        if "stock.move" not in self.env:
            self.skipTest("the figure needs the Inventory connection")
        self.iso_users["manager"].groups_id |= self.env.ref("stock.group_stock_user")
        today = fields.Date.context_today(self.env.user)
        NC = self.env["tk.iso.nonconformity"].with_company(self.company)
        NC.create({"title": "Scratched covers", "qty_affected": 2, "detected_on": today - timedelta(days=3)})
        NC.create({"title": "Dented covers", "qty_affected": 4, "detected_on": today - timedelta(days=40)})
        NC.create({"title": "Bad castings received", "qty_affected": 50, "source": "supplier",   # not shipped by us
                   "detected_on": today - timedelta(days=2)})
        with patch.object(Ctx, "shipped", lambda self, start, end: 100.0):     # 100 units shipped in any period
            month = self.kpi("production", "per1k")
            everything = self.kpi("production", "per1k", period="all")
        self.assertEqual((month["value"], month["prev"]), (20.0, 40.0), "this month against last month")
        self.assertEqual(everything["value"], 60.0, "all time is the whole history, not its last part")

    def test_theme_comes_from_settings(self):
        self.assertEqual(self.data("iso_manager")["meta"]["theme"], "pine_l")
        settings = self.env["res.config.settings"].create({"tk_iso_dashboard_theme": "azure_d"})
        settings.execute()
        self.assertEqual(self.data("iso_manager")["meta"]["theme"], "azure_d")
        self.env["ir.config_parameter"].sudo().set_param("tk_iso_compliance.dashboard_theme", "made-up")
        self.assertEqual(self.data("iso_manager")["meta"]["theme"], "pine_l", "an unknown palette falls back")
